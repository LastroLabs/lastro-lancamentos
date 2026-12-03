"""ACE-06: simultaneous requests of one valid session are never refused as ended (c1 to c4).

Found while checking the PR #133 against the real API: with parallel requests of the same
session, part of them got 401 "Sua sessão terminou. Entre de novo." and the cookie was
deleted, signing the user out, while the session was still open in the database.

Each worker has its own app and `TestClient` (own engine, own connections), like separate
API processes, and every worker sends the same session cookie at the same time (a barrier
per round). The cookie goes in the `Cookie` header and each client's jar is cleared after
every answer, so a 401 that deletes the cookie does not change the next round.

Reuses the database and the ESC-1 people of `test_login.py`. No real data; passwords
generated at run time.
"""

import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from datetime import timedelta

import pytest
from test_login import (  # noqa: F401 (fixtures, resolved by name below)
    SESSION_ENDED,
    SESSION_PATH,
    _assert_problem,
    _client,
    _connect,
    _sign_in,
    head_database,
    office,
)

CLIENTS_PATH = "/api/v1/clients"
COOKIE = "lastro_session"
PARALLEL = 8
ROUNDS = 20
IDLE = timedelta(hours=2)
MAX_DURATION = timedelta(hours=12)
TOLERANCE = timedelta(minutes=1)


@pytest.fixture
def esc1(request):
    """The ESC-1 of `test_login.py` (fixture `office`), resolved by name."""
    return request.getfixturevalue("office")


def _open_session(esc):
    """Sign contador_a in and return the session token from the cookie."""
    with _client(esc.database) as client:
        response = _sign_in(client, "contador_a", esc.passwords["contador_a"])
        assert response.status_code == 200, response.text
        token = client.cookies.get(COOKIE)
    assert token, "the sign-in did not set the session cookie"
    return token


def _simultaneous(esc, token, paths, rounds):
    """Send `paths` at the same time, one per worker, `rounds` times; return every answer."""
    answers = []
    lock = threading.Lock()
    barrier = threading.Barrier(len(paths))

    with ExitStack() as stack:
        clients = [stack.enter_context(_client(esc.database)) for _ in paths]

        def worker(client, path):
            for _ in range(rounds):
                barrier.wait(timeout=60)
                response = client.get(path, headers={"Cookie": f"{COOKIE}={token}"})
                client.cookies.clear()
                with lock:
                    answers.append(response)

        with ThreadPoolExecutor(len(paths)) as pool:
            futures = [
                pool.submit(worker, c, p) for c, p in zip(clients, paths, strict=True)
            ]
            for future in futures:
                future.result()
    return answers


def _deletes_cookie(response):
    return any(
        header.startswith(f"{COOKIE}=") and "max-age=0" in header.lower()
        for header in response.headers.get_list("set-cookie")
    )


def _session_times(database):
    with _connect(database) as conn:
        return conn.execute("SELECT criada_em, expira_em, now() FROM sessao").fetchone()


def _set_session_times(database, created_ago, expires_in):
    with _connect(database) as conn:
        conn.execute(
            "UPDATE sessao SET criada_em = now() - %s, expira_em = now() + %s",
            (created_ago, expires_in),
        )


def test_pedidos_simultaneos_da_mesma_sessao_sao_aceitos(esc1):
    token = _open_session(esc1)
    paths = [SESSION_PATH, CLIENTS_PATH] * (PARALLEL // 2)

    answers = _simultaneous(esc1, token, paths, ROUNDS)

    assert len(answers) == PARALLEL * ROUNDS
    refused = [a for a in answers if a.status_code != 200]
    assert not refused, (
        f"{len(refused)} of {len(answers)} simultaneous requests refused; first: "
        f"{refused[0].status_code} {refused[0].text}"
    )
    assert not [a for a in answers if _deletes_cookie(a)], (
        "an answer deleted the cookie"
    )


def test_sessao_vencida_recusada_e_cookie_apagado(esc1):
    token = _open_session(esc1)
    _set_session_times(esc1.database, timedelta(hours=3), -timedelta(minutes=1))

    with _client(esc1.database) as client:
        response = client.get(SESSION_PATH, headers={"Cookie": f"{COOKIE}={token}"})

    _assert_problem(response, 401, SESSION_ENDED)
    assert _deletes_cookie(response), response.headers.get_list("set-cookie")
    assert any(
        "path=/api" in h.lower() for h in response.headers.get_list("set-cookie")
    )


def test_sessao_encerrada_recusada_com_pedidos_simultaneos(esc1):
    token = _open_session(esc1)
    with _client(esc1.database) as client:
        signed_out = client.delete(
            SESSION_PATH, headers={"Cookie": f"{COOKIE}={token}"}
        )
    assert signed_out.status_code == 204, signed_out.text

    answers = _simultaneous(esc1, token, [SESSION_PATH] * PARALLEL, 1)

    assert len(answers) == PARALLEL
    for answer in answers:
        _assert_problem(answer, 401, SESSION_ENDED)


def test_pedidos_simultaneos_renovam_a_expiracao(esc1):
    token = _open_session(esc1)
    _set_session_times(esc1.database, timedelta(hours=3), timedelta(minutes=5))

    answers = _simultaneous(esc1, token, [SESSION_PATH] * PARALLEL, 1)

    assert [a.status_code for a in answers] == [200] * PARALLEL, [
        a.text for a in answers
    ]
    created_at, expires_at, now = _session_times(esc1.database)
    assert abs(expires_at - (now + IDLE)) < TOLERANCE, (
        "requests must renew to now + 2 h"
    )
    assert expires_at <= created_at + MAX_DURATION
