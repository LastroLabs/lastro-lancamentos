"""Adapter of the `LLMClient` port for OpenAI-compatible chat APIs (IA-05, D-A, plan D1).

Serves Gemini (Google AI Studio) and Groq through `POST {base_url}/chat/completions`, with
`httpx` and no provider SDK. Synchronous on purpose: the caller runs it out of the event loop.

The request arrives already anonymized (`service.suggest_accounts`). Logs never carry a
description, an account name, the body, the URL or the key (SECURITY.md §5).
"""

import contextlib
import hashlib
import json
import logging
import os
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

import httpx
from pydantic import SecretStr

from lastro.ai.anonymization import fold
from lastro.ai.contracts import InvalidLLMResponseError, LLMRequest
from lastro.ai.prompt import PROMPT_VERSION, build_messages, parse_answers

logger = logging.getLogger(__name__)

RETRY_WAIT_SECONDS = 2
MAX_RETRY_AFTER_SECONDS = 30
_TRANSITORY_MARK = "TRANSITORI"  # plan D8: account name, compared after fold()
_ANSWERS_KEY = "respostas"


class _CallFailedError(Exception):
    """One attempt failed; `category` goes to the log, `wait` is None when not worth retrying."""

    def __init__(self, category: str, wait: float | None) -> None:
        super().__init__(category)
        self.category = category
        self.wait = wait


def _retry_after(response: httpx.Response) -> float:
    """Seconds asked by a 429 in `Retry-After`, up to 30; 2 when absent or not in seconds."""
    value = response.headers.get("Retry-After", "").strip()
    if value.isascii() and value.isdigit():
        return min(int(value), MAX_RETRY_AFTER_SECONDS)
    return RETRY_WAIT_SECONDS


def _message_content(response: httpx.Response) -> str | None:
    """`choices[0].message.content` of a chat answer, or None when it is missing."""
    try:
        content = response.json()["choices"][0]["message"]["content"]
    except ValueError, LookupError, TypeError:
        return None
    return content if isinstance(content, str) else None


def _valid_cached(data: object, expected: int) -> list[str | None] | None:
    """The answers of a cache file, or None when the file is not one we wrote."""
    if not isinstance(data, dict):
        return None
    answers = data.get(_ANSWERS_KEY)
    if not isinstance(answers, list) or len(answers) != expected:
        return None
    if not all(answer is None or isinstance(answer, str) for answer in answers):
        return None
    return answers


class OpenAICompatibleClient:
    """Real `LLMClient`: one chat call per request, one retry, and a cache of codes only.

    Args:
        base_url: API base, with or without a final `/` (e.g. the provider's `.../openai/v1`).
        api_key: provider key; only read to build the `Authorization` header.
        model: model name in the provider.
        timeout_seconds: wait for one call.
        transport: `httpx` transport; tests pass an `httpx.MockTransport`.
        cache_dir: folder of the answer cache; None turns the cache off.
        sleep: wait function before the retry; tests pass a fake.
    """

    def __init__(
        self,
        base_url: str,
        api_key: SecretStr,
        model: str,
        timeout_seconds: int,
        transport: httpx.BaseTransport | None = None,
        cache_dir: Path | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._model = model
        self._timeout = httpx.Timeout(timeout_seconds)
        self._transport = transport
        self._cache_dir = Path(cache_dir) if cache_dir is not None else None
        self._sleep = sleep

    def __repr__(self) -> str:
        return f"OpenAICompatibleClient(model={self._model!r}, base_url={self._base_url!r})"

    def suggest(self, request: LLMRequest) -> list[str | None]:
        """One account code or None per entry, in order (plan D4, D6, D8).

        A cached answer is returned without calling the API. A timeout, a transport error, a
        429 or a 5xx gets one retry; when the call still fails, or on another 4xx, every entry
        becomes None and one warning is logged. A code of the transitory account becomes None.

        Raises:
            InvalidLLMResponseError: if the API answers with content that is not one answer
                per entry. Nothing is cached.
        """
        expected = len(request.entries)
        cache_file = self._cache_file(request)
        cached = self._read_cache(cache_file, expected)
        if cached is not None:
            logger.info("ia: resposta do cache")
            return cached

        try:
            content = self._call_with_retry(build_messages(request))
        except _CallFailedError as failure:
            logger.warning("ia: falha %s em %d entradas", failure.category, expected)
            return [None] * expected
        if content is None:
            raise InvalidLLMResponseError(expected=expected, received=0)

        transitory = {
            account.code
            for account in request.accounts
            if _TRANSITORY_MARK in fold(account.name)
        }
        answers = [
            None if answer in transitory else answer
            for answer in parse_answers(content, expected)
        ]
        self._write_cache(cache_file, answers)
        return answers

    # --- HTTP -------------------------------------------------------------------------------

    def _call_with_retry(self, messages: list[dict[str, str]]) -> str | None:
        """Content of the answer after at most one retry; raises `_CallFailedError`."""
        try:
            return self._call(messages)
        except _CallFailedError as failure:
            if failure.wait is None:
                raise
            self._sleep(failure.wait)
        return self._call(messages)

    def _call(self, messages: list[dict[str, str]]) -> str | None:
        """One POST to the chat endpoint; the message content of a 2xx answer, if any."""
        body = {"model": self._model, "temperature": 0, "messages": messages}
        headers = {"Authorization": f"Bearer {self._api_key.get_secret_value()}"}
        # `from None`: the httpx error carries the request; only its class name leaves here.
        try:
            with httpx.Client(
                transport=self._transport, timeout=self._timeout
            ) as client:
                response = client.post(
                    f"{self._base_url}/chat/completions", json=body, headers=headers
                )
        except httpx.TimeoutException:
            raise _CallFailedError("TimeoutException", RETRY_WAIT_SECONDS) from None
        except httpx.TransportError as error:
            raise _CallFailedError(type(error).__name__, RETRY_WAIT_SECONDS) from None
        except httpx.RequestError as error:
            raise _CallFailedError(type(error).__name__, None) from None

        status = response.status_code
        if response.is_success:
            return _message_content(response)
        if status == httpx.codes.TOO_MANY_REQUESTS:
            wait: float | None = _retry_after(response)
        elif status >= httpx.codes.INTERNAL_SERVER_ERROR:
            wait = RETRY_WAIT_SECONDS
        else:
            wait = None
        raise _CallFailedError(f"HTTP {status}", wait)

    # --- Cache (plan D6) --------------------------------------------------------------------

    def _cache_file(self, request: LLMRequest) -> Path | None:
        """`<cache_dir>/<sha256>.json`; the key changes with model, prompt version and request."""
        if self._cache_dir is None:
            return None
        key = json.dumps(
            {
                "model": self._model,
                "prompt_version": PROMPT_VERSION,
                "entries": [[e.description, e.amount_cents] for e in request.entries],
                "accounts": [[a.code, a.name] for a in request.accounts],
            },
            sort_keys=True,
            ensure_ascii=False,
        )
        return (
            self._cache_dir / f"{hashlib.sha256(key.encode('utf-8')).hexdigest()}.json"
        )

    @staticmethod
    def _read_cache(cache_file: Path | None, expected: int) -> list[str | None] | None:
        """Cached answers, or None when there is no cache, no file or an unreadable one."""
        if cache_file is None:
            return None
        try:
            data = json.loads(cache_file.read_text(encoding="utf-8"))
        except OSError, ValueError:
            return None
        return _valid_cached(data, expected)

    @staticmethod
    def _write_cache(cache_file: Path | None, answers: list[str | None]) -> None:
        """Keep only the codes; written to a temporary file and then renamed."""
        if cache_file is None:
            return
        temporary = None
        try:
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                "w",
                encoding="utf-8",
                dir=cache_file.parent,
                suffix=".tmp",
                delete=False,
            ) as handle:
                temporary = Path(handle.name)
                json.dump({_ANSWERS_KEY: answers}, handle)
            os.replace(temporary, cache_file)
        except OSError:
            logger.warning("ia: cache indisponível")
            if temporary is not None:
                with contextlib.suppress(OSError):
                    temporary.unlink()
