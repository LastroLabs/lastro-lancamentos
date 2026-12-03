def test_cla01_tipo_por_palavra_inteira_das_e_precedencia():
    from lastro.classification.rules import match_rule_kind, normalize_pattern
    from lastro.registry.contracts import RuleKind

    cases = (
        ("PIX RECEBIDO MARIA DAS DORES TESTE", None),
        ("PAGTO DAS SIMPLES", RuleKind.TAX),
        ("TARIFA IOF", RuleKind.IOF),
        ("PAGTO DARF IMPOSTOS", RuleKind.TAX),
        ("TAR PACOTE", RuleKind.BANK_FEE),
        ("PIX TARDE", None),
        ("RESGATE APLICACAO CDB", RuleKind.INVESTMENT),
    )
    for description, expected_kind in cases:
        assert match_rule_kind(description) is expected_kind, description

    assert normalize_pattern("Pagto Aluguel - Out/2026") == "PAGTO ALUGUEL OUT"
