"""Money shown to people; amounts are always integer centavos, never float (rule 8)."""


def format_brl(cents: int) -> str:
    """Format centavos as reais: 1021392 -> 'R$ 10.213,92', -5 -> 'R$ -0,05'.

    Args:
        cents: amount in centavos; must be exactly an `int`.

    Raises:
        TypeError: if `cents` is a float, a bool or anything but an `int`.
    """
    if type(cents) is not int:
        raise TypeError(
            "Valor inválido: use um número inteiro em centavos "
            "(ex.: 1021392 para R$ 10.213,92)."
        )
    reais, centavos = divmod(abs(cents), 100)
    sign = "-" if cents < 0 else ""
    return f"R$ {sign}{reais:,}".replace(",", ".") + f",{centavos:02d}"
