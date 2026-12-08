"""FIX-01 c2: the api service receives the link and upload variables from the .env.

Proved statically (plan FIX-01, D1): the test reads docker-compose.yml, resolves the
`${VAR:-default}` references with an environment map of its own (never the real .env) and
builds `Settings` from the result. Bringing the stack up is the manual check in the PR.
"""

import re

import pytest
import yaml
from conftest import REPO_ROOT

from lastro.core.config import Settings

COMPOSE = REPO_ROOT / "docker-compose.yml"
# Compose variable -> (Settings field, Settings default).
VARIABLES = {
    "LASTRO_LINK_DIAS": ("link_days", 7),
    "LASTRO_LINK_TENTATIVAS": ("link_attempts", 20),
    "LASTRO_ENVIO_MB": ("upload_max_mb", 20),
}
REFERENCE = re.compile(r"\$\{(?P<name>[A-Z_][A-Z0-9_]*)(?::?-(?P<default>[^}]*))?\}")
# Fake values, only to let Settings be built; they are never a real address or password.
FAKE_DATABASE_URL = "driver://user:senha-falsa@host-falso/banco_falso"


def _api_environment():
    compose = yaml.safe_load(COMPOSE.read_text(encoding="utf-8"))
    env = compose["services"]["api"].get("environment") or {}
    if isinstance(env, list):
        return dict(item.split("=", 1) if "=" in item else (item, "") for item in env)
    return {key: "" if value is None else str(value) for key, value in env.items()}


def _interpolate(value, ambiente):
    """Resolve ${VAR} and ${VAR:-default} like compose does (blank counts as unset for :-)."""

    def troca(match):
        atual = ambiente.get(match["name"])
        if atual:
            return atual
        return match["default"] or ""

    return REFERENCE.sub(troca, value)


def _settings_do_conteiner(monkeypatch, ambiente):
    """Settings as the api container would build it, given the .env map `ambiente`."""
    resolvido = {
        chave: _interpolate(valor, ambiente)
        for chave, valor in _api_environment().items()
    }
    for nome in VARIABLES:
        monkeypatch.delenv(nome, raising=False)
    monkeypatch.setenv("DATABASE_URL", FAKE_DATABASE_URL)
    monkeypatch.delenv("MIGRATIONS_DATABASE_URL", raising=False)
    for chave, valor in resolvido.items():
        if chave in VARIABLES:
            monkeypatch.setenv(chave, valor)
    return Settings()


def test_fix01_c2_variaveis_chegam_conteiner(monkeypatch):
    environment = _api_environment()

    # The three variables are listed in the api service, with a default equal to Settings.
    for nome, (campo, padrao) in VARIABLES.items():
        assert nome in environment, f"{nome} não é repassada ao serviço api"
        assert f"${{{nome}:-{padrao}}}" == environment[nome], nome

    # Each key refers to the variable of the same name (catches typos).
    for chave, valor in environment.items():
        nomes = [m["name"] for m in REFERENCE.finditer(valor)]
        assert nomes == [chave], f"{chave} referencia {nomes}"

    # Values of the .env reach Settings.
    assert (
        _settings_do_conteiner(monkeypatch, {"LASTRO_ENVIO_MB": "1"}).upload_max_mb == 1
    )
    assert _settings_do_conteiner(monkeypatch, {"LASTRO_LINK_DIAS": "3"}).link_days == 3
    assert (
        _settings_do_conteiner(
            monkeypatch, {"LASTRO_LINK_TENTATIVAS": "5"}
        ).link_attempts
        == 5
    )

    # Without them, the defaults hold and nothing arrives blank.
    vazio = _settings_do_conteiner(monkeypatch, {})
    for campo, padrao in VARIABLES.values():
        assert getattr(vazio, campo) == padrao


def test_fix01_c2_valor_acima_do_limite_continua_recusado(monkeypatch):
    with pytest.raises(ValueError):
        _settings_do_conteiner(monkeypatch, {"LASTRO_ENVIO_MB": "25"})
