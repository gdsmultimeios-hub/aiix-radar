"""Tradução para português das mensagens de validação geradas automaticamente pelo Pydantic/FastAPI."""
from typing import Any

CAMPOS = {
    "email": "E-mail", "senha": "Senha", "nova_senha": "Nova senha", "nome": "Nome", "empresa": "Empresa",
    "codigo": "Código", "texto": "Texto", "telefone": "Telefone", "mensagem": "Mensagem", "cnpj": "CNPJ",
    "cnpjs": "CNPJs", "justificativa": "Justificativa", "quantidade": "Quantidade", "raio_km": "Raio (km)",
    "preco_mensal": "Mensalidade", "max_usuarios": "Usuários", "creditos_mensais": "Créditos/mês",
}


def _campo(loc: tuple | list) -> str:
    partes = [str(x) for x in loc if x not in ("body", "query", "path")]
    if not partes:
        return ""
    return CAMPOS.get(partes[-1], partes[-1].replace("_", " ").capitalize())


def _mensagem(e: dict[str, Any]) -> str:
    t = e.get("type", "")
    ctx = e.get("ctx") or {}
    if t == "missing":
        return "é obrigatório"
    if t == "string_too_short":
        return f"deve ter ao menos {ctx.get('min_length')} caractere(s)"
    if t == "string_too_long":
        return f"deve ter no máximo {ctx.get('max_length')} caracteres"
    if t in ("too_short",):
        return f"deve ter ao menos {ctx.get('min_length')} item(ns)"
    if t in ("too_long",):
        return f"deve ter no máximo {ctx.get('max_length')} itens"
    if t in ("greater_than_equal",):
        return f"deve ser maior ou igual a {ctx.get('ge')}"
    if t in ("greater_than",):
        return f"deve ser maior que {ctx.get('gt')}"
    if t in ("less_than_equal",):
        return f"deve ser menor ou igual a {ctx.get('le')}"
    if t in ("less_than",):
        return f"deve ser menor que {ctx.get('lt')}"
    if t.startswith("int") or t.startswith("float") or t.startswith("decimal"):
        return "deve ser um número válido"
    if t.startswith("bool"):
        return "deve ser verdadeiro ou falso"
    if t in ("string_type",):
        return "deve ser um texto"
    if t in ("list_type",):
        return "deve ser uma lista"
    if t in ("literal_error", "enum"):
        return f"valor inválido (use: {ctx.get('expected', '')})".replace(" or ", " ou ")
    if t == "string_pattern_mismatch":
        return "está em formato inválido"
    if t == "value_error":
        msg = str(ctx.get("reason") or e.get("msg", ""))
        msg = msg.replace("Value error, ", "")
        if "email address" in msg or "@-sign" in msg or "domain" in msg.lower():
            return "não é um e-mail válido"
        return msg
    if t in ("json_invalid",):
        return "conteúdo enviado não é um JSON válido"
    if t.startswith("date") or t.startswith("datetime"):
        return "deve ser uma data válida"
    if t.startswith("uuid"):
        return "identificador inválido"
    return "valor inválido"


def traduzir_erros_validacao(erros: list[dict[str, Any]]) -> list[dict[str, Any]]:
    saida = []
    for e in erros:
        campo = _campo(e.get("loc", ()))
        msg = _mensagem(e)
        saida.append({"loc": list(e.get("loc", ())), "type": e.get("type"), "msg": f"{campo}: {msg}" if campo else msg.capitalize()})
    return saida
