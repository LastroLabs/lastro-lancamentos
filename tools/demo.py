"""Demo material (HAR-06): registry through the API, refusal PDF, AI preview and score.

Standard library only: `hx` runs on the developer's Python, without the `lastro` package.
Everything that touches the outside world (the API, the command that creates a firm, the
anonymizer) is injected, so the tests drive the same functions the `hx demo` commands run.

Never print a password or a CNPJ: the password comes only from `LASTRO_DEMO_SENHA` and goes to
the firm command only through its environment; CNPJs come from `cnpjs_dos_clientes`, in memory.
"""

from __future__ import annotations


def nome_de_exibicao(handle: str) -> str:
    """`chefe_1` → "Chefe 1", `contador_a` → "Contador A": invented, never a real name."""
    prefixo, _, sufixo = handle.partition("_")
    return f"{prefixo.capitalize()} {sufixo.upper()}".strip()
