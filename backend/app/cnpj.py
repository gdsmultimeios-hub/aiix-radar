"""Validação e formatação de CNPJ numérico e alfanumérico (IN RFB nº 2.229/2024).

No formato alfanumérico, as 12 primeiras posições aceitam [0-9A-Z]; os 2 dígitos verificadores
continuam numéricos. O valor de cada caractere no módulo 11 é (código ASCII - 48).
"""
import re

_W1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
_W2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]


def normalize(value: str) -> str:
    return re.sub(r"[^0-9A-Za-z]", "", value or "").upper()


def _dv(base: str, weights: list[int]) -> str:
    total = sum((ord(c) - 48) * w for c, w in zip(base, weights))
    r = total % 11
    return "0" if r < 2 else str(11 - r)


def is_valid(value: str) -> bool:
    c = normalize(value)
    if not re.fullmatch(r"[0-9A-Z]{12}[0-9]{2}", c):
        return False
    if len(set(c)) == 1:
        return False
    d1 = _dv(c[:12], _W1)
    d2 = _dv(c[:12] + d1, _W2)
    return c[12:] == d1 + d2


def compute_dv(base12: str) -> str:
    base12 = normalize(base12)
    d1 = _dv(base12, _W1)
    return d1 + _dv(base12 + d1, _W2)


def format_cnpj(value: str) -> str:
    c = normalize(value)
    if len(c) != 14:
        return value
    return f"{c[:2]}.{c[2:5]}.{c[5:8]}/{c[8:12]}-{c[12:]}"
