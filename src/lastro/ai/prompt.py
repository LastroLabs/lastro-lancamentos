"""Prompt of the AI adapter and the reading of its answer (IA-05, plan D2, D3, D8, D10, D12).

The text sent to the AI has a version: changing a word of `_SYSTEM_TEMPLATE` or of the user
message means a new `PROMPT_VERSION`, which also invalidates the answer cache (`provider.py`).

Nothing here logs, and no exception carries the text sent or received (SECURITY.md §5).
"""

import json
import re

from lastro.ai.contracts import InvalidLLMResponseError, LLMRequest

PROMPT_VERSION = "v2"

_COUNT_MARK = "{count}"
_SYSTEM_TEMPLATE = (
    "Você classifica movimentações bancárias de uma empresa brasileira no plano de contas "
    "dela. Para cada movimentação numerada, escolha o código de UMA conta da lista de contas, "
    "ou responda null quando não tiver segurança. Nunca invente código fora da lista. "
    "Nunca escolha a conta transitória; se nenhuma outra servir, responda null. "
    "Responder null é normal e esperado: escolher a conta errada é pior que não responder. "
    "Escolha uma conta quando a descrição indicar a que se refere a movimentação: o que foi "
    "pago ou recebido, ou o papel da outra parte, como cliente ou fornecedor. Quando ela só "
    "mostrar que o dinheiro saiu ou entrou e com quem, sem essa indicação, responda null. "
    "Recebimento que a descrição identifica como de cliente vai para a conta de clientes a "
    "receber, se ela estiver na lista. "
    "Valor negativo é saída de dinheiro; positivo é entrada. Textos entre colchetes, como "
    "[CPF], e nomes como PESSOA_001 ou EMPRESA_001 substituem dados removidos. Responda "
    'apenas com JSON no formato {"respostas": [...]}, com exatamente '
    f"{_COUNT_MARK}, na mesma ordem das movimentações."
)
_ANSWERS_KEY = "respostas"
_CODE_FENCE = re.compile(r"^```[a-zA-Z]*\s*(.*?)\s*```$", re.DOTALL)


def _format_cents(amount_cents: int) -> str:
    """-61163 → '-611,63'; 800000 → '8000,00': no thousands separator, no 'R$' (plan D2)."""
    sign = "-" if amount_cents < 0 else ""
    whole, cents = divmod(abs(amount_cents), 100)
    return f"{sign}{whole},{cents:02d}"


def build_messages(request: LLMRequest) -> list[dict[str, str]]:
    """Messages of the chat call: the fixed system prompt and the client's request.

    Args:
        request: anonymized entries and candidate accounts of one client.

    Returns:
        `[system, user]`. The user message lists the accounts (`4101 | Despesas bancárias`)
        and the numbered entries (`1 | -611,63 | TARIFA PACOTE SERVICOS`).
    """
    count = len(request.entries)
    items = f"{count} item" if count == 1 else f"{count} itens"
    accounts = "\n".join(
        f"{account.code} | {account.name}" for account in request.accounts
    )
    entries = "\n".join(
        f"{number} | {_format_cents(entry.amount_cents)} | {entry.description}"
        for number, entry in enumerate(request.entries, start=1)
    )
    return [
        {"role": "system", "content": _SYSTEM_TEMPLATE.replace(_COUNT_MARK, items)},
        {
            "role": "user",
            "content": f"Contas:\n{accounts}\n\nMovimentações:\n{entries}",
        },
    ]


def _find_answers(text: str) -> object:
    """The answers list inside the text, or None when there is none (plan D3).

    The whole text may be `{"respostas": [...]}` or a bare list. With other text around, only
    a JSON object with `respostas` counts: a loose list such as `[CPF]` or `[1]` would mislead.
    """
    text = text.strip()
    fenced = _CODE_FENCE.match(text)
    if fenced:
        text = fenced.group(1)
    try:
        parsed = json.loads(text)
    except ValueError:
        parsed = None
    else:
        if isinstance(parsed, list):
            return parsed
        return parsed.get(_ANSWERS_KEY) if isinstance(parsed, dict) else None

    decoder = json.JSONDecoder()
    for match in re.finditer(r"\{", text):
        try:
            candidate, _end = decoder.raw_decode(text, match.start())
        except ValueError:
            continue
        if isinstance(candidate, dict) and _ANSWERS_KEY in candidate:
            return candidate[_ANSWERS_KEY]
    return None


def _normalize(item: object) -> str | None:
    """One answer as an account code, or None ("não sei") for anything else (plan D3).

    `null`, `""` and "não sei" fall in "anything else": only digits, dots and spaces make a code.
    """
    if isinstance(item, bool):
        return None
    if isinstance(item, int):
        return str(item)
    if isinstance(item, float):
        return str(int(item)) if item.is_integer() and item >= 0 else None
    if not isinstance(item, str):
        return None
    compact = item.strip().replace(".", "").replace(" ", "")
    return compact if compact.isascii() and compact.isdigit() else None


def parse_answers(text: str, expected: int) -> list[str | None]:
    """Read the AI answer: one account code or None per entry, in order.

    Accepts `{"respostas": [...]}`, a bare list, either inside a code fence, and the object
    with text around it. Each item becomes a code (`4103`, `"4.1.03"` → `'4103'`) or None
    (`null`, `""`, "não sei", any other text). Checking the codes against the client's
    accounts is `gateway.accept_answers`'s job.

    Args:
        text: content of the AI message.
        expected: number of entries sent.

    Returns:
        `expected` items, each a code made only of digits or None.

    Raises:
        InvalidLLMResponseError: with `received=0` if no answer list is found; with the list
            size if it does not have `expected` items. The message never has the text.
    """
    answers = _find_answers(text)
    if not isinstance(answers, list):
        raise InvalidLLMResponseError(expected=expected, received=0)
    if len(answers) != expected:
        raise InvalidLLMResponseError(expected=expected, received=len(answers))
    return [_normalize(item) for item in answers]
