"""Helper de auditoria desacoplado do app financeiro.

Usa ``apps.get_model`` para evitar import circular com ``financeiro.models``.
"""
from __future__ import annotations

import ipaddress
import json
from decimal import Decimal
from typing import Any

from django.apps import apps
from django.core.serializers.json import DjangoJSONEncoder

SENSITIVE_KEY_FRAGMENTS = (
    "password",
    "senha",
    "token",
    "secret",
    "refresh",
    "access",
)


def _sanitizar(valor: Any) -> Any:
    """Substitui recursivamente valores de chaves sensíveis por ``[REDACTED]``."""
    if isinstance(valor, dict):
        sanitizado = {}
        for chave, item in valor.items():
            chave_str = str(chave)
            if any(fragmento in chave_str.lower() for fragmento in SENSITIVE_KEY_FRAGMENTS):
                sanitizado[chave] = "[REDACTED]"
            else:
                sanitizado[chave] = _sanitizar(item)
        return sanitizado
    if isinstance(valor, (list, tuple)):
        return [_sanitizar(item) for item in valor]
    return valor


def _normalizar_json(valor: Any) -> Any:
    """Converte Decimals, datas, UUIDs e estruturas aninhadas para JSON seguro."""
    if valor is None:
        return None
    return json.loads(json.dumps(valor, cls=DjangoJSONEncoder))


def _preparar_dados(valor: Any) -> Any:
    if valor is None:
        return None
    return _normalizar_json(_sanitizar(valor))


def _extrair_ip(request) -> str | None:
    if request is None:
        return None
    meta = getattr(request, "META", None) or {}
    candidato = None
    encaminhado = meta.get("HTTP_X_FORWARDED_FOR")
    if encaminhado:
        candidato = str(encaminhado).split(",")[0].strip()
    if not candidato:
        candidato = meta.get("REMOTE_ADDR")
    if not candidato:
        return None
    try:
        ipaddress.ip_address(str(candidato).strip())
    except ValueError:
        return None
    return str(candidato).strip()


def registrar_auditoria(
    *,
    entidade: str,
    registro_id,
    acao: str,
    request=None,
    usuario=None,
    condominio=None,
    dados_anteriores=None,
    dados_novos=None,
    detalhes: str = "",
):
    """Cria um registro de auditoria financeira com dados sanitizados."""
    AuditLog = apps.get_model("financeiro", "AuditLog")

    if usuario is None and request is not None:
        usuario_request = getattr(request, "user", None)
        if usuario_request is not None and getattr(usuario_request, "is_authenticated", False):
            usuario = usuario_request

    return AuditLog.objects.create(
        usuario=usuario,
        condominio=condominio,
        entidade=entidade,
        registro_id="" if registro_id is None else str(registro_id),
        acao=acao,
        dados_anteriores=_preparar_dados(dados_anteriores),
        dados_novos=_preparar_dados(dados_novos),
        detalhes=detalhes or "",
        ip_address=_extrair_ip(request),
    )
