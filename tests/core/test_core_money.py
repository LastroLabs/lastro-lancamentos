"""DB-05 c12: money is shown in reais using integers only (rule 8, centavos never float).

The test names the function by its contract in `planos/DB-05/tasks.md` (T4):
`lastro.core.money.format_brl(cents: int) -> str`. Only invented amounts. No real data.
"""

import pytest

CASES = (
    (1021392, "R$ 10.213,92"),
    (-1000033, "R$ -10.000,33"),
    (0, "R$ 0,00"),
    (5, "R$ 0,05"),
    (-5, "R$ -0,05"),
    (123456789012, "R$ 1.234.567.890,12"),
)


def test_nuc04_dinheiro_formatado_so_com_inteiros():
    from lastro.core.money import format_brl

    for cents, expected in CASES:
        assert format_brl(cents) == expected, f"format_brl({cents!r})"

    # float and bool are refused: bool is an int in Python, so the check is on the exact type.
    for refused in (1.5, True, False):
        with pytest.raises(TypeError):
            format_brl(refused)
