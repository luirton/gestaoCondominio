"""
Serviço de envio de e-mail de cobrança com PDF anexado (individual e em lote).
Permite edição livre do corpo da mensagem pelo síndico e suporte a variáveis dinâmicas.
"""

import logging
import smtplib
from django.core.mail import EmailMultiAlternatives
from core.models import Unidade
from core.email_utils import obter_conexao_email_condominio
from financeiro.models import HistoricoNotificacaoCobranca
from financeiro.pdf_services import gerar_pdf_aviso_debito, format_moeda
from financeiro.cobranca_services import obter_extrato_inadimplencia_unidade

logger = logging.getLogger(__name__)


def _formatar_erro_smtp_amigavel(exc, connection):
    host_lower = (getattr(connection, "host", "") or "").lower()
    if isinstance(exc, (smtplib.SMTPAuthenticationError, smtplib.SMTPServerDisconnected)) and (
        "gmail.com" in host_lower or "googlemail.com" in host_lower
    ):
        usuario = getattr(connection, "username", "") or "da conta Google"
        return (
            f"O Gmail recusou a autenticação SMTP (535 BadCredentials). "
            f"Configure uma 'Senha de App' de 16 letras da conta {usuario} na tela E-mail / SMTP."
        )
    return str(exc)


def _aplicar_variaveis_template(texto, *, condominio_nome, unidade_ident, nome_destinatario, qtd_titulos, valor_total_fmt):
    if not texto:
        return ""
    return (
        texto.replace("{condominio}", condominio_nome)
        .replace("{unidade}", unidade_ident)
        .replace("{nome}", nome_destinatario)
        .replace("{qtd_titulos}", str(qtd_titulos))
        .replace("{valor_total}", valor_total_fmt)
    )


def _montar_html_email_cobranca(condominio_nome, unidade_ident, qtd_titulos, valor_total_fmt, mensagem_corpo):
    return f"""
    <html>
    <body style="font-family: Arial, sans-serif; color: #1e293b; line-height: 1.6;">
        <div style="max-width: 650px; margin: 0 auto; padding: 22px; border: 1px solid #e2e8f0; border-radius: 10px;">
            <h3 style="color: #0f172a; margin-top: 0; margin-bottom: 12px;">{condominio_nome}</h3>
            <div style="background-color: #fef2f2; padding: 14px 16px; border-left: 4px solid #b91c1c; border-radius: 4px; margin-bottom: 20px;">
                <strong style="color: #991b1b;">Aviso de Cobrança Condominial</strong><br/>
                Unidade: <strong>{unidade_ident}</strong><br/>
                Títulos em Atraso: <strong>{qtd_titulos}</strong> &nbsp;|&nbsp; Total Atualizado: <strong style="color: #991b1b;">{valor_total_fmt}</strong>
            </div>
            <div style="white-space: pre-wrap; font-size: 14px; margin-bottom: 24px; color: #334155;">{mensagem_corpo}</div>
            <p style="font-size: 12px; color: #64748b; border-top: 1px solid #e2e8f0; padding-top: 12px; margin-bottom: 0;">
                O demonstrativo detalhado com o cálculo de multas e juros por vencimento segue anexado em formato PDF.<br/>
                Para dúvidas, envio de comprovantes ou propostas de negociação, responda a este e-mail ou entre em contato com a administração.
            </p>
        </div>
    </body>
    </html>
    """


def enviar_email_cobranca(
    unidade,
    destinatario_email,
    mensagem_corpo,
    assunto=None,
    usuario=None,
    data_corte=None,
    anexos_extras=None,
):
    """
    Gera o PDF de cobrança da unidade e envia por e-mail para o destinatário informado.
    Registra a notificação em HistoricoNotificacaoCobranca.
    """
    extrato = obter_extrato_inadimplencia_unidade(unidade, data_corte=data_corte)

    if extrato["esta_em_dia"]:
        return {
            "sucesso": False,
            "erro": f"A unidade {unidade.identificador} não possui débitos pendentes em atraso.",
        }

    condominio = unidade.condominio
    nome_destinatario = extrato["responsavel"]["nome"]
    valor_total = extrato["totais"]["total_geral"]
    valor_total_fmt = format_moeda(valor_total)
    qtd_titulos = extrato["qtd_titulos"]

    if not assunto:
        assunto = f"[{condominio.nome}] Aviso de Débito em Atraso - {unidade.identificador}"

    try:
        pdf_bytes = gerar_pdf_aviso_debito(extrato)
    except Exception as e:
        logger.exception("Erro ao gerar PDF de cobrança")
        return {
            "sucesso": False,
            "erro": f"Erro na geração do PDF de cobrança: {str(e)}",
        }

    connection, remetente, reply_to, _origem_smtp = obter_conexao_email_condominio(condominio)

    lista_destinatarios = [e.strip() for e in destinatario_email.split(",") if e.strip()]
    if not lista_destinatarios:
        return {
            "sucesso": False,
            "erro": "Nenhum endereço de e-mail destinatário foi fornecido.",
        }

    status_envio = "ENVIADO"
    erro_detalhe = ""
    html_content = _montar_html_email_cobranca(
        condominio.nome, unidade.identificador, qtd_titulos, valor_total_fmt, mensagem_corpo
    )

    try:
        email = EmailMultiAlternatives(
            subject=assunto,
            body=mensagem_corpo,
            from_email=remetente,
            to=lista_destinatarios,
            reply_to=reply_to,
            connection=connection,
        )
        email.attach_alternative(html_content, "text/html")
        nome_arquivo = f"aviso_debito_{unidade.identificador.replace(' ', '_').lower()}.pdf"
        email.attach(nome_arquivo, pdf_bytes, "application/pdf")
        for nome_ext, bytes_ext, mime_ext in (anexos_extras or []):
            email.attach(nome_ext, bytes_ext, mime_ext or "application/pdf")
        email.send(fail_silently=False)

    except Exception as e:
        logger.exception("Falha ao enviar e-mail de cobrança")
        status_envio = "FALHA"
        erro_detalhe = _formatar_erro_smtp_amigavel(e, connection)

    historico = HistoricoNotificacaoCobranca.objects.create(
        condominio=condominio,
        unidade=unidade,
        enviado_por=usuario,
        destinatario_nome=nome_destinatario,
        destinatario_email=", ".join(lista_destinatarios),
        assunto=assunto,
        mensagem_enviada=mensagem_corpo,
        valor_total_devedor=valor_total,
        qtd_titulos=qtd_titulos,
        status_envio=status_envio,
        erro_detalhe=erro_detalhe,
    )

    return {
        "sucesso": status_envio == "ENVIADO",
        "historico_id": historico.id,
        "status_envio": status_envio,
        "erro": erro_detalhe if status_envio == "FALHA" else None,
    }


def enviar_emails_cobranca_lote(
    condominio,
    unidades_ids=None,
    mensagem_template=None,
    assunto_template=None,
    usuario=None,
    data_corte=None,
    anexos_extras_por_unidade=None,
):
    """
    Envia de uma só vez os Avisos de Débito (com PDF individual anexado) para todas as unidades
    inadimplentes do condomínio (ou para o subconjunto `unidades_ids` selecionado), reutilizando
    uma única conexão SMTP aberta.
    """
    unidades_qs = Unidade.objects.filter(condominio=condominio).order_by("identificador")
    if unidades_ids:
        unidades_qs = unidades_qs.filter(id__in=unidades_ids)

    extratos_devedores = []
    for u in unidades_qs:
        ext = obter_extrato_inadimplencia_unidade(u, data_corte=data_corte)
        if not ext["esta_em_dia"]:
            extratos_devedores.append((u, ext))

    if not extratos_devedores:
        return {
            "sucesso": False,
            "erro": "Nenhuma unidade com débitos em atraso foi encontrada para o envio em lote.",
            "enviados": 0,
            "falhas": 0,
            "sem_email": 0,
            "detalhes": [],
        }

    # Separa unidades que possuem e-mail cadastrado das que não possuem
    prontos_para_envio = []
    detalhes = []
    sem_email_count = 0

    for u, ext in extratos_devedores:
        resp = ext["responsavel"]
        emails_todos = [e.strip() for e in (resp.get("emails_todos") or []) if e and e.strip()]
        if not emails_todos and resp.get("email"):
            emails_todos = [e.strip() for e in resp["email"].split(",") if e.strip()]

        if not emails_todos:
            sem_email_count += 1
            detalhes.append(
                {
                    "unidade_id": u.id,
                    "unidade": u.identificador,
                    "responsavel": resp.get("nome") or "",
                    "email": "",
                    "status": "SEM_EMAIL",
                    "erro": "Responsável sem e-mail cadastrado.",
                }
            )
        else:
            prontos_para_envio.append((u, ext, emails_todos))

    if not prontos_para_envio:
        return {
            "sucesso": False,
            "erro": "Nenhuma das unidades inadimplentes selecionadas possui endereço de e-mail cadastrado.",
            "enviados": 0,
            "falhas": 0,
            "sem_email": sem_email_count,
            "detalhes": detalhes,
        }

    connection, remetente, reply_to, _origem_smtp = obter_conexao_email_condominio(condominio)

    # Abre uma única sessão SMTP para todo o lote (evita reconexão TLS a cada unidade e falha rápido se credencial inválida)
    try:
        connection.open()
    except Exception as open_err:
        erro_conexao = _formatar_erro_smtp_amigavel(open_err, connection)
        return {
            "sucesso": False,
            "erro": f"Falha ao conectar no servidor SMTP antes do disparo em lote: {erro_conexao}",
            "enviados": 0,
            "falhas": len(prontos_para_envio),
            "sem_email": sem_email_count,
            "detalhes": detalhes,
        }

    enviados = 0
    falhas = 0

    try:
        for u, ext, lista_destinatarios in prontos_para_envio:
            nome_destinatario = ext["responsavel"]["nome"]
            valor_total = ext["totais"]["total_geral"]
            valor_total_fmt = format_moeda(valor_total)
            qtd_titulos = ext["qtd_titulos"]

            assunto_base = assunto_template or "[{condominio}] Aviso de Débito em Atraso - {unidade}"
            assunto_final = _aplicar_variaveis_template(
                assunto_base,
                condominio_nome=condominio.nome,
                unidade_ident=u.identificador,
                nome_destinatario=nome_destinatario,
                qtd_titulos=qtd_titulos,
                valor_total_fmt=valor_total_fmt,
            )

            msg_padrao = ext.get("parametro", {}).get("mensagem_email_padrao") or (
                "Prezado(a) {nome},\n\n"
                "Constatamos em nosso sistema títulos pendentes referentes à unidade {unidade} no {condominio}.\n"
                "Em anexo enviamos o demonstrativo atualizado de débitos com os cálculos de encargos.\n\n"
                "Atenciosamente,\nAdministração do Condomínio"
            )
            mensagem_base = mensagem_template if (mensagem_template and mensagem_template.strip()) else msg_padrao
            mensagem_final = _aplicar_variaveis_template(
                mensagem_base,
                condominio_nome=condominio.nome,
                unidade_ident=u.identificador,
                nome_destinatario=nome_destinatario,
                qtd_titulos=qtd_titulos,
                valor_total_fmt=valor_total_fmt,
            )

            status_envio = "ENVIADO"
            erro_detalhe = ""

            try:
                pdf_bytes = gerar_pdf_aviso_debito(ext)
                html_content = _montar_html_email_cobranca(
                    condominio.nome, u.identificador, qtd_titulos, valor_total_fmt, mensagem_final
                )
                email = EmailMultiAlternatives(
                    subject=assunto_final,
                    body=mensagem_final,
                    from_email=remetente,
                    to=lista_destinatarios,
                    reply_to=reply_to,
                    connection=connection,
                )
                email.attach_alternative(html_content, "text/html")
                nome_arquivo = f"aviso_debito_{u.identificador.replace(' ', '_').lower()}.pdf"
                email.attach(nome_arquivo, pdf_bytes, "application/pdf")
                if anexos_extras_por_unidade:
                    for nome_ext, bytes_ext, mime_ext in anexos_extras_por_unidade.get(u.id, []):
                        email.attach(nome_ext, bytes_ext, mime_ext or "application/pdf")
                email.send(fail_silently=False)
                enviados += 1
            except Exception as e:
                logger.exception("Falha ao enviar e-mail em lote para %s", u.identificador)
                status_envio = "FALHA"
                erro_detalhe = _formatar_erro_smtp_amigavel(e, connection)
                falhas += 1

            HistoricoNotificacaoCobranca.objects.create(
                condominio=condominio,
                unidade=u,
                enviado_por=usuario,
                destinatario_nome=nome_destinatario,
                destinatario_email=", ".join(lista_destinatarios),
                assunto=assunto_final,
                mensagem_enviada=mensagem_final,
                valor_total_devedor=valor_total,
                qtd_titulos=qtd_titulos,
                status_envio=status_envio,
                erro_detalhe=erro_detalhe,
            )

            detalhes.append(
                {
                    "unidade_id": u.id,
                    "unidade": u.identificador,
                    "responsavel": nome_destinatario,
                    "email": ", ".join(lista_destinatarios),
                    "status": status_envio,
                    "erro": erro_detalhe or None,
                }
            )
    finally:
        try:
            connection.close()
        except Exception:
            logger.debug("Erro ao fechar conexão SMTP", exc_info=True)

    return {
        "sucesso": enviados > 0,
        "enviados": enviados,
        "falhas": falhas,
        "sem_email": sem_email_count,
        "total_avaliados": len(extratos_devedores),
        "detalhes": detalhes,
    }
