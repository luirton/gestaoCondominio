"""
Serviços de preparação, agrupamento por proprietário e envio de Boletos Mensais
com anexo automático (e individualizado por unidade) de Aviso de Débito em caso de inadimplência.
"""

import logging
import re
import smtplib
from datetime import date
from decimal import Decimal

from django.core.mail import EmailMultiAlternatives

from core.models import Unidade, CargoCondominial
from core.email_utils import obter_conexao_email_condominio
from financeiro.models import PeriodoPrestacao, HistoricoNotificacaoCobranca
from financeiro.cobranca_services import obter_extrato_inadimplencia_unidade
from financeiro.pdf_services import gerar_pdf_aviso_debito, format_moeda, format_data

logger = logging.getLogger(__name__)


ASSUNTO_BOLETO_PADRAO = "BOLETO ({unidades}) - {condominio} - {mes_referencia}"

MENSAGEM_BOLETO_ADIMPLENTE_PADRAO = (
    "Prezado(a) {nome},\n\n"
    "Encaminhamos em anexo o(s) boleto(s) referente(s) à cota condominial do mês de "
    "{mes_referencia} ({unidades}), com vencimento para {data_vencimento}.\n\n"
    "Permanecemos à disposição para qualquer esclarecimento que se faça necessário.\n\n"
    "Atenciosamente,\n"
    "Administração - {condominio}"
)

MENSAGEM_BOLETO_INADIMPLENTE_PADRAO = (
    "Prezado(a) {nome},\n\n"
    "Encaminhamos em anexo o(s) boleto(s) referente(s) à cota condominial do mês de "
    "{mes_referencia} ({unidades}), com vencimento para {data_vencimento}.\n\n"
    "Verificamos também em nosso sistema pendências financeiras em aberto referentes à(s) unidade(s) "
    "{unidades_inadimplentes}. Por esse motivo, segue(m) em anexo o(s) demonstrativo(s) atualizado(s) "
    "de Aviso de Débito para sua conferência.\n\n"
    "Caso algum valor já tenha sido quitado recentemente, solicitamos a gentileza de nos encaminhar o "
    "comprovante para imediata baixa e regularização cadastral.\n\n"
    "Atenciosamente,\n"
    "Administração - {condominio}"
)


def extrair_numero_unidade(identificador):
    """
    Extrai o número inteiro principal do identificador da unidade.
    Ex: 'CASA 01' -> 1 | 'CASA 42' -> 42 | 'APTO 101' -> 101.
    Retorna None caso não haja dígitos.
    """
    if not identificador:
        return None
    m = re.search(r"(\d+)", str(identificador))
    return int(m.group(1)) if m else None


def extrair_numero_arquivo_boleto(nome_arquivo):
    """
    Extrai o número inicial do arquivo PDF do boleto ignorando zeros à esquerda.
    Ex: '42_LUIRTON_JADSON_ALMEIDA_GURGEL.pdf' -> 42
        '01_NOME.pdf' -> 1
        '1 - NOME.pdf' -> 1
        '07.pdf' -> 7
    """
    if not nome_arquivo:
        return None
    base = str(nome_arquivo).strip().split("/")[-1].split("\\")[-1]
    if not base.lower().endswith(".pdf"):
        return None
    m = re.match(r"^\s*0*(\d+)(?:[\s_\-\.]|$)", base)
    if not m:
        # Caso especial '0.pdf' ou '00_...'
        m_zero = re.match(r"^\s*(0+)(?:[\s_\-\.]|$)", base)
        return 0 if m_zero else None
    return int(m.group(1))


def formatar_lista_unidades_pt(lista_nomes):
    """
    Formata lista de unidades em português natural:
    ['CASA 42'] -> 'CASA 42'
    ['CASA 04', 'CASA 07'] -> 'CASA 04 E CASA 07'
    ['CASA 04', 'CASA 05', 'CASA 07'] -> 'CASA 04, CASA 05 E CASA 07'
    """
    nomes = [str(n).strip() for n in (lista_nomes or []) if str(n).strip()]
    if not nomes:
        return ""
    if len(nomes) == 1:
        return nomes[0]
    if len(nomes) == 2:
        return f"{nomes[0]} E {nomes[1]}"
    return f"{', '.join(nomes[:-1])} E {nomes[-1]}"


def _substituir_variaveis_boleto(
    texto,
    *,
    nome,
    unidades,
    unidades_inadimplentes,
    condominio,
    mes_referencia,
    data_vencimento,
    valor_inadimplencia,
):
    if not texto:
        return ""
    return (
        texto.replace("{nome}", nome or "Condômino(a)")
        .replace("{unidades}", unidades or "")
        .replace("{unidades_inadimplentes}", unidades_inadimplentes or "")
        .replace("{condominio}", condominio or "")
        .replace("{mes_referencia}", mes_referencia or "")
        .replace("{data_vencimento}", data_vencimento or "")
        .replace("{valor_inadimplencia}", valor_inadimplencia or "R$ 0,00")
    )


def _montar_html_email_boleto(
    *,
    condominio_nome,
    unidades_rotulo,
    mes_referencia,
    data_vencimento,
    mensagem_corpo,
    unidades_inadimplentes_info,
):
    bloco_inadimplencia = ""
    if unidades_inadimplentes_info:
        linhas_html = "".join(
            f"<li><strong>{u['identificador']}</strong>: {u['qtd_titulos']} cota(s) em aberto "
            f"(Total atualizado: <strong>{format_moeda(u['total'])}</strong>)</li>"
            for u in unidades_inadimplentes_info
        )
        bloco_inadimplencia = f"""
        <div style="background-color: #fef2f2; padding: 14px 16px; border-left: 4px solid #b91c1c; border-radius: 6px; margin-bottom: 18px; font-size: 13px; color: #7f1d1d;">
            <strong>Demonstrativo(s) de Débito em Anexo:</strong>
            <ul style="margin: 6px 0 0 0; padding-left: 18px;">
                {linhas_html}
            </ul>
        </div>
        """

    return f"""
    <html>
    <body style="font-family: Arial, sans-serif; color: #1e293b; line-height: 1.6;">
        <div style="max-width: 650px; margin: 0 auto; padding: 24px; border: 1px solid #e2e8f0; border-radius: 12px;">
            <h3 style="color: #0f172a; margin-top: 0; margin-bottom: 14px;">{condominio_nome}</h3>
            <div style="background-color: #f8fafc; padding: 14px 16px; border-left: 4px solid #2563eb; border-radius: 6px; margin-bottom: 18px; font-size: 13.5px;">
                <strong style="color: #1e3a8a;">Boleto de Cota Condominial</strong><br/>
                Unidade(s): <strong>{unidades_rotulo}</strong><br/>
                Referência: <strong>{mes_referencia}</strong> &nbsp;|&nbsp; Vencimento: <strong>{data_vencimento}</strong>
            </div>
            {bloco_inadimplencia}
            <div style="white-space: pre-wrap; font-size: 14px; margin-bottom: 22px; color: #334155;">{mensagem_corpo}</div>
            <p style="font-size: 12px; color: #64748b; border-top: 1px solid #e2e8f0; padding-top: 12px; margin-bottom: 0;">
                Mensagem enviada pela administração do <strong>{condominio_nome}</strong> via Sistema CondoGestão.
            </p>
        </div>
    </body>
    </html>
    """


def obter_destinatarios_boletos(condominio, periodo=None, data_corte=None):
    """
    Lista todas as unidades do condomínio agrupadas por proprietário/responsável
    (ex: CASA 04 E CASA 07 juntas quando pertencem à mesma Pessoa), incluindo:
    - número extraído de cada unidade (para casamento automático com '42_NOME.pdf')
    - status de isenção (mandato ativo com isento_condominio ou cota isenta no período)
    - situação individual de inadimplência de cada unidade do grupo.
    """
    if data_corte is None:
        data_corte = date.today()

    if periodo is None:
        periodo = PeriodoPrestacao.objects.filter(condominio=condominio).order_by("-data_inicio_prestacao").first()

    # Pessoas com mandato ativo isento de condomínio
    pessoas_isentas_ids = set(
        CargoCondominial.objects.filter(
            condominio=condominio,
            ativo=True,
            data_fim__isnull=True,
            isento_condominio=True,
        ).values_list("pessoa_id", flat=True)
    )

    cotas_isentas_unidades_ids = set()
    if periodo:
        cotas_isentas_unidades_ids = set(
            periodo.cotas.filter(isento=True).values_list("unidade_id", flat=True)
        )

    unidades_qs = list(
        Unidade.objects.filter(condominio=condominio)
        .prefetch_related("vinculos__pessoa")
        .order_by("identificador")
    )

    # Ordena numericamente pelo número da unidade (CASA 01, CASA 02, ..., CASA 42)
    unidades_qs.sort(key=lambda u: (extrair_numero_unidade(u.identificador) or 999999, u.identificador))

    grupos_map = {}
    grupos_ordem = []

    for u in unidades_qs:
        vinculos_ativos = [v for v in u.vinculos.all() if v.data_fim is None]
        vinculos_ativos.sort(key=lambda v: (not v.responsavel, v.tipo != "PROPRIETARIO", v.id))

        principal = vinculos_ativos[0] if vinculos_ativos else None
        pessoa = principal.pessoa if principal else None

        emails_unidade = []
        telefones_unidade = []
        for v in vinculos_ativos:
            if v.pessoa and v.pessoa.email and v.pessoa.email.strip():
                em = v.pessoa.email.strip()
                if em not in emails_unidade:
                    emails_unidade.append(em)
            if v.pessoa and v.pessoa.telefone and v.pessoa.telefone.strip():
                tel = v.pessoa.telefone.strip()
                if tel not in telefones_unidade:
                    telefones_unidade.append(tel)

        if pessoa:
            chave_grupo = f"pessoa_{pessoa.id}"
            nome_resp = pessoa.nome
            cpf_resp = pessoa.cpf or ""
            email_principal = (pessoa.email or "").strip() or (emails_unidade[0] if emails_unidade else "")
            telefone_principal = (pessoa.telefone or "").strip() or (telefones_unidade[0] if telefones_unidade else "")
        else:
            chave_grupo = f"unidade_{u.id}"
            nome_resp = f"Responsável não vinculado ({u.identificador})"
            cpf_resp = ""
            email_principal = ""
            telefone_principal = ""

        isento_unidade = (u.id in cotas_isentas_unidades_ids) or (
            pessoa is not None and pessoa.id in pessoas_isentas_ids
        )

        extrato_u = obter_extrato_inadimplencia_unidade(u, data_corte=data_corte)
        inadimplente_u = not extrato_u["esta_em_dia"]
        num_unidade = extrair_numero_unidade(u.identificador)

        if chave_grupo not in grupos_map:
            grupos_map[chave_grupo] = {
                "grupo_id": chave_grupo,
                "pessoa_id": pessoa.id if pessoa else None,
                "sem_vinculo": pessoa is None,
                "responsavel": {
                    "nome": nome_resp,
                    "cpf": cpf_resp,
                    "email": email_principal,
                    "emails_todos": list(emails_unidade),
                    "telefone": telefone_principal,
                    "telefones_todos": list(telefones_unidade),
                },
                "unidades": [],
            }
            grupos_ordem.append(chave_grupo)
        else:
            for em in emails_unidade:
                if em not in grupos_map[chave_grupo]["responsavel"]["emails_todos"]:
                    grupos_map[chave_grupo]["responsavel"]["emails_todos"].append(em)
            if not grupos_map[chave_grupo]["responsavel"]["email"] and email_principal:
                grupos_map[chave_grupo]["responsavel"]["email"] = email_principal
            for tel in telefones_unidade:
                if tel not in grupos_map[chave_grupo]["responsavel"]["telefones_todos"]:
                    grupos_map[chave_grupo]["responsavel"]["telefones_todos"].append(tel)
            if not grupos_map[chave_grupo]["responsavel"]["telefone"] and telefone_principal:
                grupos_map[chave_grupo]["responsavel"]["telefone"] = telefone_principal

        grupos_map[chave_grupo]["unidades"].append(
            {
                "id": u.id,
                "identificador": u.identificador,
                "bloco_torre": u.bloco_torre or "",
                "numero_unidade": num_unidade,
                "isento": isento_unidade,
                "inadimplente": inadimplente_u,
                "qtd_titulos_atraso": extrato_u["qtd_titulos"],
                "total_atraso": float(extrato_u["totais"]["total_geral"]),
            }
        )

    destinatarios = []
    for chave in grupos_ordem:
        g = grupos_map[chave]
        nomes_unidades = [u["identificador"] for u in g["unidades"]]
        unidades_inad = [u for u in g["unidades"] if u["inadimplente"]]
        nomes_unidades_inad = [u["identificador"] for u in unidades_inad]

        g["unidades_rotulo"] = formatar_lista_unidades_pt(nomes_unidades)
        g["unidades_inadimplentes_rotulo"] = formatar_lista_unidades_pt(nomes_unidades_inad)
        g["qtd_unidades"] = len(g["unidades"])
        g["possui_inadimplencia"] = len(unidades_inad) > 0
        g["qtd_unidades_inadimplentes"] = len(unidades_inad)
        g["total_inadimplencia"] = round(sum(u["total_atraso"] for u in unidades_inad), 2)
        g["todos_isentos"] = all(u["isento"] for u in g["unidades"])
        destinatarios.append(g)

    mes_ref = periodo.mes_referencia_rotulo if periodo else ""
    data_venc = format_data(periodo.data_vencimento) if (periodo and periodo.data_vencimento) else ""

    return {
        "condominio": {
            "id": condominio.id,
            "nome": condominio.nome,
        },
        "periodo": {
            "id": periodo.id if periodo else None,
            "mes_referencia_rotulo": mes_ref,
            "data_vencimento": str(periodo.data_vencimento) if (periodo and periodo.data_vencimento) else "",
            "data_vencimento_formatada": data_venc,
        },
        "templates_padrao": {
            "assunto": ASSUNTO_BOLETO_PADRAO,
            "mensagem_adimplente": MENSAGEM_BOLETO_ADIMPLENTE_PADRAO,
            "mensagem_inadimplente": MENSAGEM_BOLETO_INADIMPLENTE_PADRAO,
        },
        "total_grupos": len(destinatarios),
        "total_unidades": len(unidades_qs),
        "destinatarios": destinatarios,
    }


def _formatar_erro_conexao(exc, connection):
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


def enviar_boletos_lote(
    *,
    condominio,
    itens_envio,
    arquivos_por_unidade,
    arquivos_extras_por_grupo=None,
    mes_referencia_texto="",
    data_vencimento_texto="",
    assunto_template=None,
    mensagem_adimplente_template=None,
    mensagem_inadimplente_template=None,
    anexar_inadimplencia=True,
    usuario=None,
    data_corte=None,
):
    """
    Dispara os e-mails de boletos agrupados por proprietário:
    - Anexa todos os PDFs de boleto correspondentes às unidades daquele proprietário.
    - Caso `anexar_inadimplencia` esteja ativo e o proprietário possua unidades em atraso,
      gera e anexa UM PDF DE AVISO DE DÉBITO SEPARADO para cada unidade inadimplente.
    """
    if not itens_envio:
        return {
            "sucesso": False,
            "erro": "Nenhum destinatário informado para o envio.",
            "enviados": 0,
            "falhas": 0,
            "detalhes": [],
        }

    arquivos_extras_por_grupo = arquivos_extras_por_grupo or {}
    connection, remetente, reply_to, _origem = obter_conexao_email_condominio(condominio)

    try:
        connection.open()
    except Exception as open_err:
        return {
            "sucesso": False,
            "erro": f"Falha ao conectar ao servidor SMTP: {_formatar_erro_conexao(open_err, connection)}",
            "enviados": 0,
            "falhas": len(itens_envio),
            "detalhes": [],
        }

    enviados = 0
    falhas = 0
    detalhes = []

    try:
        for item in itens_envio:
            grupo_id = item.get("grupo_id") or ""
            nome_resp = (item.get("nome") or "Condômino(a)").strip()
            email_str = (item.get("email") or "").strip()
            unidades_ids = [int(uid) for uid in (item.get("unidades_ids") or []) if str(uid).isdigit()]
            incluir_inad_item = bool(item.get("anexar_inadimplencia", anexar_inadimplencia))

            lista_emails = [e.strip() for e in email_str.split(",") if e.strip()]
            unidades_objs = list(Unidade.objects.filter(condominio=condominio, id__in=unidades_ids).order_by("identificador"))
            unidades_objs.sort(key=lambda u: (extrair_numero_unidade(u.identificador) or 999999, u.identificador))
            unidades_rotulo = formatar_lista_unidades_pt([u.identificador for u in unidades_objs])

            if not lista_emails:
                falhas += 1
                detalhes.append(
                    {
                        "grupo_id": grupo_id,
                        "responsavel": nome_resp,
                        "unidades": unidades_rotulo,
                        "email": "",
                        "status": "SEM_EMAIL",
                        "erro": "Nenhum endereço de e-mail informado.",
                    }
                )
                continue

            # Coleta anexos de boletos das unidades deste proprietário + eventuais extras do grupo
            anexos_boletos = []
            for u in unidades_objs:
                for arq in arquivos_por_unidade.get(u.id, []):
                    anexos_boletos.append(arq)
            for arq_extra in arquivos_extras_por_grupo.get(grupo_id, []):
                anexos_boletos.append(arq_extra)

            # Verifica inadimplência por unidade e gera 1 PDF de Aviso de Débito separado por unidade em atraso
            anexos_inadimplencia = []
            unidades_inad_info = []
            total_inad_grupo = Decimal("0.00")

            if incluir_inad_item:
                for u in unidades_objs:
                    ext_u = obter_extrato_inadimplencia_unidade(u, data_corte=data_corte)
                    if not ext_u["esta_em_dia"]:
                        pdf_aviso_u = gerar_pdf_aviso_debito(ext_u)
                        nome_pdf_aviso = f"aviso_debito_{u.identificador.replace(' ', '_').lower()}.pdf"
                        anexos_inadimplencia.append((nome_pdf_aviso, pdf_aviso_u, "application/pdf", u, ext_u))
                        unidades_inad_info.append(
                            {
                                "identificador": u.identificador,
                                "qtd_titulos": ext_u["qtd_titulos"],
                                "total": ext_u["totais"]["total_geral"],
                            }
                        )
                        total_inad_grupo += ext_u["totais"]["total_geral"]

            if not anexos_boletos and not anexos_inadimplencia:
                falhas += 1
                detalhes.append(
                    {
                        "grupo_id": grupo_id,
                        "responsavel": nome_resp,
                        "unidades": unidades_rotulo,
                        "email": ", ".join(lista_emails),
                        "status": "SEM_ANEXO",
                        "erro": "Nenhum boleto PDF vinculado para as unidades deste proprietário.",
                    }
                )
                continue

            unidades_inad_rotulo = formatar_lista_unidades_pt([x["identificador"] for x in unidades_inad_info])
            tem_aviso_anexo = len(anexos_inadimplencia) > 0

            # Assunto e mensagem customizada do item (envio individual) ou template do lote
            assunto_raw = item.get("assunto_custom") or assunto_template or ASSUNTO_BOLETO_PADRAO
            if item.get("mensagem_custom"):
                msg_raw = item["mensagem_custom"]
            elif tem_aviso_anexo:
                msg_raw = mensagem_inadimplente_template or MENSAGEM_BOLETO_INADIMPLENTE_PADRAO
            else:
                msg_raw = mensagem_adimplente_template or MENSAGEM_BOLETO_ADIMPLENTE_PADRAO

            assunto_final = _substituir_variaveis_boleto(
                assunto_raw,
                nome=nome_resp,
                unidades=unidades_rotulo.upper(),
                unidades_inadimplentes=unidades_inad_rotulo,
                condominio=condominio.nome.upper(),
                mes_referencia=(mes_referencia_texto or "").upper(),
                data_vencimento=data_vencimento_texto,
                valor_inadimplencia=format_moeda(total_inad_grupo),
            )
            mensagem_final = _substituir_variaveis_boleto(
                msg_raw,
                nome=nome_resp,
                unidades=unidades_rotulo,
                unidades_inadimplentes=unidades_inad_rotulo,
                condominio=condominio.nome,
                mes_referencia=(mes_referencia_texto or "").lower(),
                data_vencimento=data_vencimento_texto,
                valor_inadimplencia=format_moeda(total_inad_grupo),
            )

            html_content = _montar_html_email_boleto(
                condominio_nome=condominio.nome,
                unidades_rotulo=unidades_rotulo,
                mes_referencia=mes_referencia_texto,
                data_vencimento=data_vencimento_texto,
                mensagem_corpo=mensagem_final,
                unidades_inadimplentes_info=unidades_inad_info,
            )

            status_item = "ENVIADO"
            erro_item = ""

            try:
                email_msg = EmailMultiAlternatives(
                    subject=assunto_final,
                    body=mensagem_final,
                    from_email=remetente,
                    to=lista_emails,
                    reply_to=reply_to,
                    connection=connection,
                )
                email_msg.attach_alternative(html_content, "text/html")

                nomes_anexados = set()
                for nome_arq, conteudo_bytes, mime in anexos_boletos:
                    nome_unico = nome_arq
                    if nome_unico in nomes_anexados:
                         nome_unico = f"2_{nome_arq}"
                    nomes_anexados.add(nome_unico)
                    email_msg.attach(nome_unico, conteudo_bytes, mime or "application/pdf")

                for nome_pdf_aviso, pdf_bytes, mime, _u_obj, _ext_u in anexos_inadimplencia:
                    email_msg.attach(nome_pdf_aviso, pdf_bytes, mime)

                email_msg.send(fail_silently=False)
                enviados += 1
            except Exception as send_err:
                logger.exception("Erro ao enviar boleto para %s (%s)", nome_resp, unidades_rotulo)
                status_item = "FALHA"
                erro_item = _formatar_erro_conexao(send_err, connection)
                falhas += 1

            # Registra no histórico de notificações de cobrança cada unidade que recebeu Aviso de Débito anexo
            for _nome_pdf, _pdf_b, _mime, u_inad_obj, ext_u in anexos_inadimplencia:
                HistoricoNotificacaoCobranca.objects.create(
                    condominio=condominio,
                    unidade=u_inad_obj,
                    enviado_por=usuario,
                    destinatario_nome=nome_resp,
                    destinatario_email=", ".join(lista_emails),
                    assunto=assunto_final,
                    mensagem_enviada=mensagem_final,
                    valor_total_devedor=ext_u["totais"]["total_geral"],
                    qtd_titulos=ext_u["qtd_titulos"],
                    status_envio=status_item,
                    erro_detalhe=erro_item,
                )

            detalhes.append(
                {
                    "grupo_id": grupo_id,
                    "responsavel": nome_resp,
                    "unidades": unidades_rotulo,
                    "email": ", ".join(lista_emails),
                    "qtd_boletos_anexados": len(anexos_boletos),
                    "qtd_avisos_inadimplencia_anexados": len(anexos_inadimplencia),
                    "status": status_item,
                    "erro": erro_item or None,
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
        "detalhes": detalhes,
    }
