"""
Serviço de Links Públicos Temporários Assinados (Token único) para download de PDFs
de Boletos e Avisos de Débito via WhatsApp sem necessidade de autenticação (Custo Zero).
"""

import os
import secrets
from datetime import timedelta

from django.conf import settings
from django.core import signing
from django.core.files.base import ContentFile
from django.utils import timezone

from financeiro.models import BoletoTemporarioPublico

AVISO_DEBITO_SIGN_SALT = "condominio.publico.aviso_debito.v1"
VALIDADE_PADRAO_DIAS = int(os.getenv("PUBLIC_PDF_LINK_EXPIRY_DAYS", "15"))


def _usar_banco_serverless_para_pdf() -> bool:
    """
    Em ambientes serverless (como Vercel Functions) ou quando conectado ao Turso remoto,
    o sistema de arquivos local é efêmero/somente-leitura. Nesses casos, armazenamos os bytes
    temporários do PDF diretamente no banco (coluna BinaryField `conteudo_pdf`), que também é
    limpo automaticamente após a expiração de 15 dias.
    """
    try:
        from config.db_switcher import get_active_target_name

        if get_active_target_name() == "turso":
            return True
    except Exception:
        pass
    if os.getenv("VERCEL") or os.getenv("TURSO_DATABASE_URL") or os.getenv("TURSO_DB_URL"):
        return True
    modo = os.getenv("PUBLIC_PDF_STORAGE_MODE", "").strip().lower()
    return modo in ("db", "database", "turso")


def limpar_boletos_publicos_expirados():
    """
    Remove do disco e do banco de dados os boletos temporários cuja validade já expirou.
    """
    agora = timezone.now()
    expirados = BoletoTemporarioPublico.objects.filter(expira_em__lt=agora)
    removidos = 0
    for item in expirados:
        if item.arquivo_pdf:
            try:
                item.arquivo_pdf.delete(save=False)
            except Exception:
                pass
        item.delete()
        removidos += 1
    return removidos


def obter_base_url_publica(request=None):
    """
    Determina a URL base pública para compor links clicáveis enviados no WhatsApp.
    Prioridades:
    1. PUBLIC_BASE_URL no .env (caso configurado explicitamente para produção)
    2. Origin / Host do request HTTP (funciona em produção sob mesmo domínio e no proxy Vite local)
    3. settings.FRONTEND_BASE_URL como fallback
    """
    env_public = os.getenv("PUBLIC_BASE_URL", "").strip().rstrip("/")
    if env_public:
        return env_public

    if request is not None:
        origin = (request.headers.get("Origin") or "").strip().rstrip("/")
        if origin.startswith("http://") or origin.startswith("https://"):
            return origin
        try:
            scheme = "https" if request.is_secure() else request.scheme
            host = request.get_host()
            if host:
                return f"{scheme}://{host}".rstrip("/")
        except Exception:
            pass

    return getattr(settings, "FRONTEND_BASE_URL", "http://localhost:5173").rstrip("/")


def gerar_token_aviso_debito(unidade_id: int, condominio_id: int) -> str:
    """
    Gera um token criptograficamente assinado (HMAC TimestampSigner do Django)
    para download público do PDF atualizado de Aviso de Débito da unidade.
    Não ocupa espaço em disco pois o PDF é renderizado sob demanda na leitura do token.
    """
    payload = {"u": int(unidade_id), "c": int(condominio_id)}
    return signing.dumps(payload, salt=AVISO_DEBITO_SIGN_SALT, compress=True)


def validar_token_aviso_debito(token: str, dias_validade: int = VALIDADE_PADRAO_DIAS):
    """
    Valida a assinatura e expiração (padrão 15 dias) do token de Aviso de Débito.
    Retorna dict {'u': unidade_id, 'c': condominio_id} ou levanta BadSignature / SignatureExpired.
    """
    max_age_seconds = int(dias_validade) * 86400
    return signing.loads(token, salt=AVISO_DEBITO_SIGN_SALT, max_age=max_age_seconds)


def criar_ou_atualizar_boleto_temporario(
    *,
    condominio,
    unidade,
    nome_arquivo: str,
    conteudo_bytes: bytes,
    periodo=None,
    mes_referencia: str = "",
    data_vencimento: str = "",
    usuario=None,
    dias_validade: int = VALIDADE_PADRAO_DIAS,
) -> BoletoTemporarioPublico:
    """
    Salva o PDF do boleto temporariamente com um token curto URL-safe (22 chars ~ 128 bits de entropia)
    válido por `dias_validade` (padrão: 15 dias).
    Se já existir um boleto temporário com o mesmo nome original para a mesma unidade e mês de referência,
    substitui o arquivo anterior renovando o prazo para evitar acúmulo de duplicatas.
    """
    agora = timezone.now()
    expira_em = agora + timedelta(days=int(dias_validade))
    nome_limpo = os.path.basename(nome_arquivo or f"boleto_{unidade.id}.pdf")

    existentes = BoletoTemporarioPublico.objects.filter(
        condominio=condominio,
        unidade=unidade,
        mes_referencia=mes_referencia or "",
        nome_arquivo_original=nome_limpo,
    )
    for antigo in existentes:
        if antigo.arquivo_pdf:
            try:
                antigo.arquivo_pdf.delete(save=False)
            except Exception:
                pass
        antigo.delete()

    token = secrets.token_urlsafe(16)
    while BoletoTemporarioPublico.objects.filter(token=token).exists():
        token = secrets.token_urlsafe(16)

    registro = BoletoTemporarioPublico(
        token=token,
        condominio=condominio,
        unidade=unidade,
        periodo=periodo,
        mes_referencia=mes_referencia or "",
        data_vencimento=data_vencimento or "",
        nome_arquivo_original=nome_limpo,
        expira_em=expira_em,
        criado_por=usuario if (usuario and getattr(usuario, "is_authenticated", False)) else None,
    )
    if _usar_banco_serverless_para_pdf():
        registro.conteudo_pdf = bytes(conteudo_bytes)
        registro.save()
    else:
        nome_storage = f"{token}_{nome_limpo}"
        registro.arquivo_pdf.save(nome_storage, ContentFile(conteudo_bytes), save=True)
    return registro


def montar_url_publica_boleto(token: str, request=None) -> str:
    base = obter_base_url_publica(request)
    return f"{base}/api/publico/boleto/{token}/"


def montar_url_publica_aviso_debito(token: str, request=None) -> str:
    base = obter_base_url_publica(request)
    return f"{base}/api/publico/aviso-debito/{token}/"
