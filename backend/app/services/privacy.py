"""Regras de minimização (LGPD) aplicadas na exibição e exportação."""
import re

WEBMAIL = {"gmail.com", "hotmail.com", "outlook.com", "live.com", "yahoo.com", "yahoo.com.br", "bol.com.br",
           "uol.com.br", "terra.com.br", "ig.com.br", "icloud.com", "msn.com", "globo.com", "globomail.com",
           "zipmail.com.br", "r7.com", "protonmail.com", "proton.me", "aol.com", "me.com"}

_CPF_TAIL = re.compile(r"\s*\d{11}\s*$")


def razao_social_publica(razao: str | None) -> str | None:
    """Empresários individuais/MEI têm o CPF no fim da razão social: removemos."""
    if not razao:
        return razao
    return _CPF_TAIL.sub("", razao).strip()


def email_corporativo(email: str | None, mei: bool | None) -> str | None:
    """Só exibe e-mail cadastral se for de domínio corporativo e a empresa não for MEI."""
    if not email or mei:
        return None
    email = email.strip().lower()
    dominio = email.rsplit("@", 1)[-1] if "@" in email else ""
    if not dominio or dominio in WEBMAIL:
        return None
    return email


def telefone_comercial(ddd: str | None, tel: str | None, mei: bool | None) -> str | None:
    if mei or not tel:
        return None
    return f"({ddd}) {tel}" if ddd else tel
