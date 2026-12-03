from app.cnpj import compute_dv, format_cnpj, is_valid, normalize


def test_numerico():
    assert is_valid("11.222.333/0001-81")
    assert not is_valid("11.222.333/0001-82")
    assert not is_valid("00000000000000")


def test_alfanumerico_exemplo_oficial_rfb():
    # Exemplo publicado pela Receita Federal para o CNPJ alfanumérico
    assert is_valid("12.ABC.345/01DE-35")
    assert compute_dv("12ABC34501DE") == "35"
    assert normalize("12.abc.345/01de-35") == "12ABC34501DE35"


def test_formatacao():
    assert format_cnpj("11222333000181") == "11.222.333/0001-81"
