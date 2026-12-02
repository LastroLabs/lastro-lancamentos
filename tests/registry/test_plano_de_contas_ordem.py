"""CAD-05, review finding of PR #105: access is checked before the multipart body is parsed.

Extra test, outside `verificacao`, apart from `test_plano_de_contas.py` (which stays as it
was). With a `File()` parameter, FastAPI parsed the multipart body before the session and the
client access were checked: a request without session and with a malformed multipart body got
400 `{"detail": "Missing boundary in multipart."}` instead of 401, and the upload was written
to a temporary file before the 404/403. P-09 (5) and plan D2 require 401 -> 404/403 -> body.

The body received is also limited: a body larger than the TXT limit plus the multipart margin
is refused with the reader's message (422) without being parsed. No real data.
"""

from test_plano_de_contas import (  # noqa: F401 (world and emp1_chart are fixtures)
    INVALID_DATA_STATUS,
    MSG_MISSING_FILE,
    MSG_NO_ACCESS,
    MSG_NOT_ASSIGNED,
    MSG_NOT_TEXT,
    MSG_SIGN_IN,
    _assert_problem,
    _chart_path,
    _chart_versions,
    _client,
    _client_chart_config,
    _setup_emp1_with_chart,
    _signed_in,
    emp1_chart,
    world,
)

from lastro.registry.service import MAX_CHART_BYTES

# Content type announces multipart but has no boundary: the parser cannot read it.
MALFORMED_HEADERS = {"Content-Type": "multipart/form-data"}
MALFORMED_BODY = b"--sem-boundary\r\nqualquer coisa\r\n"

# Above MAX_CHART_BYTES plus any reasonable multipart margin (headers of one part).
OVERSIZED_BODY_BYTES = MAX_CHART_BYTES + 1024 * 1024


def _post_malformed(client, client_id: str):
    return client.post(
        _chart_path(client_id), content=MALFORMED_BODY, headers=MALFORMED_HEADERS
    )


def _assert_chart_unchanged(setup, client_id: str, chart_id: str) -> None:
    assert _chart_versions(setup, "ESC-1", client_id) == [(1, "publicado", chart_id)]
    assert _client_chart_config(setup, "ESC-1", client_id)["plano_atual_id"] == chart_id


def test_acesso_checado_antes_do_multipart_malformado(world, emp1_chart):  # noqa: F811
    """401, 404 and 403 come before any multipart error; with access, 422 in Portuguese."""
    emp_1, chart_v1_id, _ = _setup_emp1_with_chart(world, emp1_chart)

    with _client(world.database) as anonymous:
        no_session = _post_malformed(anonymous, emp_1)
    with _signed_in(world, "ESC-1", "contador_b") as contador_b:
        other_portfolio = _post_malformed(contador_b, emp_1)
    with _signed_in(world, "ESC-2", "chefe_2") as chefe_2:
        other_firm = _post_malformed(chefe_2, emp_1)
    with _signed_in(world, "ESC-1", "chefe_1") as chefe_1:
        unassigned = _post_malformed(chefe_1, emp_1)
    with _signed_in(world, "ESC-1", "contador_a") as contador_a:
        with_access = _post_malformed(contador_a, emp_1)

    _assert_problem(no_session, 401, MSG_SIGN_IN)
    _assert_problem(other_portfolio, 404, MSG_NO_ACCESS)
    _assert_problem(other_firm, 404, MSG_NO_ACCESS)
    _assert_problem(unassigned, 403, MSG_NOT_ASSIGNED)
    _assert_problem(with_access, INVALID_DATA_STATUS, MSG_MISSING_FILE)
    _assert_chart_unchanged(world, emp_1, chart_v1_id)


def test_corpo_acima_do_limite_recusado_sem_mudar_o_plano(world, emp1_chart):  # noqa: F811
    """A body above the limit gets the reader's 422; without access, still 404 first."""
    emp_1, chart_v1_id, _ = _setup_emp1_with_chart(world, emp1_chart)
    oversized = {"file": ("plano.txt", b"a" * OVERSIZED_BODY_BYTES, "text/plain")}

    with _signed_in(world, "ESC-2", "chefe_2") as chefe_2:
        other_firm = chefe_2.post(_chart_path(emp_1), files=oversized)
    with _signed_in(world, "ESC-1", "contador_a") as contador_a:
        with_access = contador_a.post(_chart_path(emp_1), files=oversized)

    _assert_problem(other_firm, 404, MSG_NO_ACCESS)
    _assert_problem(with_access, INVALID_DATA_STATUS, MSG_NOT_TEXT)
    _assert_chart_unchanged(world, emp_1, chart_v1_id)
