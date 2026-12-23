"""Envio da presta??o de contas por e-mail aos cond?minos."""

import logging

from ..models import AuditLog, PeriodoPrestacao
from .exportacao_pdf import exportar_relatorio_pdf

logger = logging.getLogger(__name__)


MESES_PT_NOMES = [
    "JANEIRO",
    "FEVEREIRO",
    "MARÇO",
    "ABRIL",
    "MAIO",
    "JUNHO",
    "JULHO",
    "AGOSTO",
    "SETEMBRO",
    "OUTUBRO",
    "NOVEMBRO",
    "DEZEMBRO",
]


def extrair_mes_ano_prestacao(periodo: PeriodoPrestacao):
    """
    Extrai (rotulo_com_barra, rotulo_com_espaco) em caixa alta para o período.
    Exemplo: ('OUTUBRO/2026', 'OUTUBRO 2026')
    """
    rotulo = (periodo.mes_referencia_rotulo or "").strip().upper()
    if rotulo and "/" in rotulo:
        partes = [p.strip() for p in rotulo.split("/", 1)]
        if len(partes) == 2 and partes[0] and partes[1]:
            return f"{partes[0]}/{partes[1]}", f"{partes[0]} {partes[1]}"

    dt = periodo.mes_referencia or periodo.data_inicio_prestacao
    if dt:
        nome_mes = MESES_PT_NOMES[dt.month - 1]
        return f"{nome_mes}/{dt.year}", f"{nome_mes} {dt.year}"

    texto = rotulo or "PERÍODO ATUAL"
    return texto, texto.replace("/", " ")


def obter_destinatarios_condominos_prestacao(condominio):
    """
    Coleta todos os condôminos com vínculo ativo nas unidades do condomínio
    (agrupados por e-mail único para não enviar mensagens duplicadas ao proprietário
    que possui mais de uma casa/unidade).
    Também considera usuários ativos vinculados ao condomínio que possuam e-mail.
    """
    from core.models import Unidade, UsuarioCondominio

    destinatarios_por_email = {}
    sem_email_unidades = []

    unidades_qs = (
        Unidade.objects.filter(condominio=condominio)
        .prefetch_related("vinculos__pessoa")
        .order_by("identificador")
    )

    for u in unidades_qs:
        vinculos_ativos = [v for v in u.vinculos.all() if v.data_fim is None]
        teve_email = False
        for v in vinculos_ativos:
            pessoa = v.pessoa
            email_raw = (pessoa.email if pessoa else "") or ""
            for em in [e.strip() for e in email_raw.split(",") if e.strip()]:
                teve_email = True
                chave = em.lower()
                if chave not in destinatarios_por_email:
                    destinatarios_por_email[chave] = {
                        "email": em,
                        "nome": pessoa.nome if pessoa else "Condômino(a)",
                        "unidades": [u.identificador],
                    }
                else:
                    if u.identificador not in destinatarios_por_email[chave]["unidades"]:
                        destinatarios_por_email[chave]["unidades"].append(u.identificador)

        if vinculos_ativos and not teve_email:
            nomes_sem = ", ".join(v.pessoa.nome for v in vinculos_ativos if v.pessoa)
            sem_email_unidades.append(
                {
                    "unidade": u.identificador,
                    "responsavel": nomes_sem or "Sem responsável",
                }
            )

    # Complementa com usuários ativos vinculados ao condomínio que tenham e-mail cadastrado
    usuarios_condo = (
        UsuarioCondominio.objects.filter(condominio=condominio, ativo=True, usuario__is_active=True)
        .select_related("usuario", "usuario__pessoa")
    )
    for uc in usuarios_condo:
        usr = uc.usuario
        email_usr = (usr.email or (usr.pessoa.email if usr.pessoa else "") or "").strip()
        if email_usr:
            chave = email_usr.lower()
            if chave not in destinatarios_por_email:
                nome_usr = (
                    (usr.pessoa.nome if usr.pessoa else "")
                    or usr.get_full_name()
                    or usr.username
                )
                destinatarios_por_email[chave] = {
                    "email": email_usr,
                    "nome": nome_usr,
                    "unidades": [],
                }

    return list(destinatarios_por_email.values()), sem_email_unidades


def _sanitizar_html_mensagem_email(mensagem_html: str) -> str:
    """
    Remove tags/atributos potencialmente inseguros (script, iframe, event handlers, javascript:)
    mantendo a formatação visual criada no editor de texto rico (negrito, itálico, listas, cores, links, alinhamento).
    """
    import re

    if not mensagem_html:
        return ""

    limpo = re.sub(
        r"<\s*(script|iframe|object|embed|form|input|button|meta|link|style)[^>]*>.*?<\s*/\s*\1\s*>",
        "",
        mensagem_html,
        flags=re.IGNORECASE | re.DOTALL,
    )
    limpo = re.sub(
        r"<\s*/?\s*(script|iframe|object|embed|form|input|button|meta|link|style)[^>]*>",
        "",
        limpo,
        flags=re.IGNORECASE,
    )
    limpo = re.sub(r"\son\w+\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)", "", limpo, flags=re.IGNORECASE)
    limpo = re.sub(r"(href|src)\s*=\s*([\"'])\s*javascript:[^\"']*\2", r'\1="#"', limpo, flags=re.IGNORECASE)
    return limpo.strip()


def _converter_html_para_texto_plano(mensagem_html: str) -> str:
    """
    Gera uma versão legível em texto puro a partir do HTML formatado para clientes de e-mail sem suporte HTML.
    """
    import re
    import html as html_lib

    if not mensagem_html:
        return ""

    txt = re.sub(r"<\s*br\s*/?\s*>", "\n", mensagem_html, flags=re.IGNORECASE)
    txt = re.sub(r"<\s*/\s*(p|div|h[1-6]|tr|blockquote)\s*>", "\n", txt, flags=re.IGNORECASE)
    txt = re.sub(r"<\s*li[^>]*>", "• ", txt, flags=re.IGNORECASE)
    txt = re.sub(r"<\s*/\s*li\s*>", "\n", txt, flags=re.IGNORECASE)
    txt = re.sub(r"<[^>]+>", "", txt)
    txt = html_lib.unescape(txt)
    txt = re.sub(r"\n{3,}", "\n\n", txt)
    return txt.strip()


def _montar_html_email_prestacao(condominio_nome, rotulo_barra, mensagem_corpo, nome_arquivo, mensagem_html=None):
    import html as html_lib

    html_sanitizado = _sanitizar_html_mensagem_email(mensagem_html or "")
    if html_sanitizado:
        bloco_mensagem = f'<div style="font-size: 14px; margin-bottom: 22px; color: #334155; line-height: 1.6;">{html_sanitizado}</div>'
    else:
        corpo_escapado = html_lib.escape(mensagem_corpo or "")
        bloco_mensagem = f'<div style="white-space: pre-wrap; font-size: 14px; margin-bottom: 22px; color: #334155;">{corpo_escapado}</div>'

    return f"""
    <html>
    <body style="font-family: Arial, sans-serif; color: #1e293b; line-height: 1.6;">
        <div style="max-width: 650px; margin: 0 auto; padding: 24px; border: 1px solid #e2e8f0; border-radius: 12px;">
            <h3 style="color: #0f172a; margin-top: 0; margin-bottom: 14px;">{html_lib.escape(condominio_nome)}</h3>
            <div style="background-color: #f0fdf4; padding: 14px 16px; border-left: 4px solid #059669; border-radius: 6px; margin-bottom: 18px; font-size: 13.5px;">
                <strong style="color: #065f46;">Prestação de Contas Resumida • {html_lib.escape(rotulo_barra)}</strong><br/>
                <span style="color: #334155; font-size: 12.5px;">Documento em anexo: <strong>{html_lib.escape(nome_arquivo)}</strong></span>
            </div>
            {bloco_mensagem}
            <p style="font-size: 12px; color: #64748b; border-top: 1px solid #e2e8f0; padding-top: 12px; margin-bottom: 0;">
                Mensagem enviada pela administração do <strong>{html_lib.escape(condominio_nome)}</strong> via Sistema CondoGestão.
            </p>
        </div>
    </body>
    </html>
    """


def enviar_prestacao_email_condominos(
    periodo: PeriodoPrestacao,
    *,
    assunto: str,
    mensagem: str = "",
    mensagem_html: str = "",
    usuario=None,
):
    """
    Gera o PDF oficial da prestação de contas e envia por e-mail para todos os condôminos
    com e-mail cadastrado no condomínio, reutilizando uma única conexão SMTP.
    Suporta tanto texto puro (`mensagem`) quanto texto rico formatado em HTML (`mensagem_html`).
    """
    import smtplib
    from django.core.mail import EmailMultiAlternatives
    from core.email_utils import obter_conexao_email_condominio

    condominio = periodo.condominio
    rotulo_barra, rotulo_espaco = extrair_mes_ano_prestacao(periodo)

    assunto_final = (assunto or "").strip() or f"PRESTAÇÃO DE CONTAS RESUMIDA - {rotulo_barra}"
    html_limpo = _sanitizar_html_mensagem_email(mensagem_html or "")
    texto_extraido = _converter_html_para_texto_plano(html_limpo) if html_limpo else ""

    mensagem_final = (mensagem or "").strip() or texto_extraido or (
        "Boa noite , prezados condôminos.\n"
        f"Estou encaminhando em anexo a prestação de contas resumida, referente ao mês de  {rotulo_espaco}.\n"
        "Atenciosamente, Administração"
    )

    destinatarios, sem_email_unidades = obter_destinatarios_condominos_prestacao(condominio)
    if not destinatarios:
        return {
            "sucesso": False,
            "erro": "Nenhum condômino com endereço de e-mail cadastrado foi encontrado neste condomínio.",
            "enviados": 0,
            "falhas": 0,
            "sem_email": len(sem_email_unidades),
            "detalhes": [],
        }

    pdf_buffer = exportar_relatorio_pdf(periodo)
    pdf_bytes = pdf_buffer.getvalue()
    nome_arquivo = f"Prestacao_Contas_{rotulo_barra.replace('/', '_')}.pdf"

    connection, remetente, reply_to, _origem = obter_conexao_email_condominio(condominio)

    try:
        connection.open()
    except Exception as exc:
        host_lower = (getattr(connection, "host", "") or "").lower()
        if isinstance(exc, (smtplib.SMTPAuthenticationError, smtplib.SMTPServerDisconnected)) and (
            "gmail.com" in host_lower or "googlemail.com" in host_lower
        ):
            usuario_smtp = getattr(connection, "username", "") or "da conta Google"
            erro_msg = (
                f"O Gmail recusou a autenticação SMTP (535 BadCredentials). "
                f"Configure uma 'Senha de App' de 16 letras da conta {usuario_smtp} na tela E-mail / SMTP."
            )
        else:
            erro_msg = str(exc)
        return {
            "sucesso": False,
            "erro": f"Falha ao conectar ao servidor SMTP: {erro_msg}",
            "enviados": 0,
            "falhas": len(destinatarios),
            "sem_email": len(sem_email_unidades),
            "detalhes": [],
        }

    html_content = _montar_html_email_prestacao(
        condominio_nome=condominio.nome,
        rotulo_barra=rotulo_barra,
        mensagem_corpo=mensagem_final,
        nome_arquivo=nome_arquivo,
        mensagem_html=html_limpo,
    )

    enviados = 0
    falhas = 0
    detalhes = []

    try:
        for dest in destinatarios:
            email_addr = dest["email"]
            unidades_str = ", ".join(dest["unidades"]) if dest["unidades"] else "-"
            try:
                msg = EmailMultiAlternatives(
                    subject=assunto_final,
                    body=mensagem_final,
                    from_email=remetente,
                    to=[email_addr],
                    reply_to=reply_to,
                    connection=connection,
                )
                msg.attach_alternative(html_content, "text/html")
                msg.attach(nome_arquivo, pdf_bytes, "application/pdf")
                msg.send(fail_silently=False)
                enviados += 1
                detalhes.append(
                    {
                        "nome": dest["nome"],
                        "email": email_addr,
                        "unidades": unidades_str,
                        "status": "ENVIADO",
                        "erro": None,
                    }
                )
            except Exception as send_err:
                falhas += 1
                detalhes.append(
                    {
                        "nome": dest["nome"],
                        "email": email_addr,
                        "unidades": unidades_str,
                        "status": "FALHA",
                        "erro": str(send_err),
                    }
                )
    finally:
        try:
            connection.close()
        except Exception:
            logger.debug("Erro ao fechar conexão SMTP", exc_info=True)

    if enviados > 0:
        AuditLog.objects.create(
            usuario=usuario,
            condominio=condominio,
            entidade="PeriodoPrestacao",
            registro_id=str(periodo.id),
            acao=AuditLog.AcaoAudit.UPDATE,
            dados_novos={
                "assunto": assunto_final,
                "enviados": enviados,
                "falhas": falhas,
                "anexo": nome_arquivo,
            },
            detalhes=f"Prestação {rotulo_barra} enviada por e-mail para {enviados} condômino(s).",
        )

    return {
        "sucesso": enviados > 0,
        "enviados": enviados,
        "falhas": falhas,
        "sem_email": len(sem_email_unidades),
        "total_destinatarios": len(destinatarios),
        "nome_arquivo": nome_arquivo,
        "detalhes": detalhes,
    }
