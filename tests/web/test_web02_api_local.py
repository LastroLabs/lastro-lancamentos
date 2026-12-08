"""PR #133 adjustments found by the WEB-06 diagnosis (F7): Vite inside the `dev` container.

Inside the container, `localhost:8000` is the container itself; the API is reached as
`http://api:8000`. The proxy target is a dev-server-only variable, never a `VITE_` one.
"""

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def _default(value: str) -> str:
    """`${NAME:-default}` → default; a literal stays as it is."""
    match = re.fullmatch(r"\$\{LASTRO_API_PROXY:-(.+)\}", value)
    return match.group(1) if match else value


def test_web02_f7_conteiner_dev_encaminha_api_pelo_nome_do_servico():
    compose = yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf-8"))
    environment = compose["services"]["dev"].get("environment") or {}
    assert "LASTRO_API_PROXY" in environment, (
        "o serviço dev não define LASTRO_API_PROXY"
    )
    assert _default(str(environment["LASTRO_API_PROXY"])) == "http://api:8000"
    assert not any(name.startswith("VITE_") and "PROXY" in name for name in environment)
