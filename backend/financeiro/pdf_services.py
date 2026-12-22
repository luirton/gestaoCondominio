"""
Geração de PDFs executivos para o Módulo de Inadimplência e Certidões:
1. Aviso de Débito em Atraso (Individual e Consolidado)
2. Declaração de Nada Consta (Individual e Consolidada)
"""

import io
import re
from decimal import Decimal
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm, mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable,
    KeepTogether,
    PageBreak,
)


MESES_PT_BR = {
    1: "Janeiro", 2: "Fevereiro", 3: "Março", 4: "Abril",
    5: "Maio", 6: "Junho", 7: "Julho", 8: "Agosto",
    9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro",
}

OBS_PADRAO_PRAZO = "O PRAZO PARA NEGOCIAÇÃO OU RENEGOCIAÇÃO DE DÍVIDAS ENCERRA-SE NO FINAL DESTE MÊS."
OBS_PADRAO_PROTESTO = "OS TÍTULOS VENCIDOS E NÃO PAGOS SERÃO PROTESTADOS."
OBS_PADRAO_AJUIZAMENTO = "DÉBITOS COM 6 (SEIS) OU MAIS PARCELAS EM ATRASO ESTÃO SUJEITOS A AJUIZAMENTO."


def format_moeda(valor):
    if valor is None:
        return "R$ 0,00"
    v = Decimal(str(valor))
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def format_data(d):
    if not d:
        return "—"
    if isinstance(d, str):
        if len(d) >= 10 and d[4] == "-" and d[7] == "-":
            return f"{d[8:10]}/{d[5:7]}/{d[0:4]}"
        return d
    return d.strftime("%d/%m/%Y")


def _normalizar_linha_obs(texto):
    """
    Garante que a linha de observação comece exatamente com 'OBS.: ' sem duplicação.
    """
    if not texto:
        return ""
    limpo = re.sub(r"^\s*OBS\.?\s*:?\s*", "", str(texto).strip(), flags=re.IGNORECASE).strip()
    return f"OBS.: {limpo}" if limpo else ""


def _desenhar_moldura_aviso_debito(canv, doc):
    """
    Desenha barra superior institucional e rodapé paginado no PDF de Aviso de Débito.
    """
    canv.saveState()
    largura, altura = A4

    # Barra superior dupla (Azul Marinho + Filete Carmim)
    canv.setFillColor(colors.HexColor("#0F172A"))
    canv.rect(0, altura - 4.5 * mm, largura, 4.5 * mm, stroke=0, fill=1)
    canv.setFillColor(colors.HexColor("#B91C1C"))
    canv.rect(0, altura - 5.6 * mm, largura, 1.1 * mm, stroke=0, fill=1)

    # Rodapé institucional discreto
    y_rodape = 1.05 * cm
    canv.setStrokeColor(colors.HexColor("#E2E8F0"))
    canv.setLineWidth(0.6)
    canv.line(1.4 * cm, y_rodape + 3.5 * mm, largura - 1.4 * cm, y_rodape + 3.5 * mm)

    canv.setFont("Helvetica", 7.5)
    canv.setFillColor(colors.HexColor("#64748B"))
    canv.drawString(
        1.4 * cm,
        y_rodape,
        "CondoGestão • Demonstrativo Oficial de Cobrança e Encargos Condominiais",
    )
    canv.drawRightString(
        largura - 1.4 * cm,
        y_rodape,
        f"Página {doc.page}",
    )
    canv.restoreState()


def _montar_elementos_aviso_debito(dados_extrato):
    """
    Constrói a lista de elementos Platypus de uma unidade para o PDF de Aviso de Débito.
    Reutilizado tanto na emissão individual quanto na emissão em lote.
    """

    # Estilos tipográficos
    style_condo_nome = ParagraphStyle(
        "CondoNome",
        fontName="Helvetica-Bold",
        fontSize=12.5,
        leading=15,
        textColor=colors.HexColor("#0F172A"),
    )
    style_condo_sub = ParagraphStyle(
        "CondoSub",
        fontName="Helvetica",
        fontSize=8.5,
        leading=11.5,
        textColor=colors.HexColor("#475569"),
    )
    style_meta_label = ParagraphStyle(
        "MetaLabel",
        fontName="Helvetica-Bold",
        fontSize=7,
        leading=9,
        alignment=2,
        textColor=colors.HexColor("#64748B"),
    )
    style_meta_val = ParagraphStyle(
        "MetaVal",
        fontName="Helvetica-Bold",
        fontSize=9.5,
        leading=12,
        alignment=2,
        textColor=colors.HexColor("#0F172A"),
    )
    style_banner_title = ParagraphStyle(
        "BannerTitle",
        fontName="Helvetica-Bold",
        fontSize=12.5,
        leading=15,
        alignment=1,
        textColor=colors.white,
    )
    style_banner_sub = ParagraphStyle(
        "BannerSub",
        fontName="Helvetica",
        fontSize=8,
        leading=10,
        alignment=1,
        textColor=colors.HexColor("#FEE2E2"),
    )
    style_kpi_label = ParagraphStyle(
        "KpiLabel",
        fontName="Helvetica-Bold",
        fontSize=7,
        leading=9,
        textColor=colors.HexColor("#7F1D1D"),
    )
    style_kpi_val = ParagraphStyle(
        "KpiVal",
        fontName="Helvetica-Bold",
        fontSize=9.5,
        leading=12,
        textColor=colors.HexColor("#0F172A"),
    )
    style_kpi_total = ParagraphStyle(
        "KpiTotal",
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=13,
        alignment=2,
        textColor=colors.HexColor("#991B1B"),
    )
    style_body = ParagraphStyle(
        "BodyTextCustom",
        fontName="Helvetica",
        fontSize=9,
        leading=13.5,
        alignment=4,  # Justificado
        textColor=colors.HexColor("#1E293B"),
    )
    style_section_title = ParagraphStyle(
        "SectionTitle",
        fontName="Helvetica-Bold",
        fontSize=9.5,
        leading=12,
        textColor=colors.HexColor("#0F172A"),
    )
    style_th_center = ParagraphStyle(
        "THCenter",
        fontName="Helvetica-Bold",
        fontSize=7.5,
        leading=9.5,
        alignment=1,
        textColor=colors.white,
    )
    style_th_right = ParagraphStyle(
        "THRight",
        fontName="Helvetica-Bold",
        fontSize=7.5,
        leading=9.5,
        alignment=2,
        textColor=colors.white,
    )
    style_th_left = ParagraphStyle(
        "THLeft",
        fontName="Helvetica-Bold",
        fontSize=7.5,
        leading=9.5,
        alignment=0,
        textColor=colors.white,
    )
    style_td_center = ParagraphStyle(
        "TDCenter",
        fontName="Helvetica",
        fontSize=7.8,
        leading=10,
        alignment=1,
        textColor=colors.HexColor("#1E293B"),
    )
    style_td_right = ParagraphStyle(
        "TDRight",
        fontName="Helvetica",
        fontSize=7.8,
        leading=10,
        alignment=2,
        textColor=colors.HexColor("#1E293B"),
    )
    style_td_right_bold = ParagraphStyle(
        "TDRightBold",
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=10,
        alignment=2,
        textColor=colors.HexColor("#991B1B"),
    )
    style_td_left = ParagraphStyle(
        "TDLeft",
        fontName="Helvetica",
        fontSize=7.5,
        leading=9.5,
        alignment=0,
        textColor=colors.HexColor("#334155"),
    )
    style_obs_header = ParagraphStyle(
        "ObsHeader",
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#991B1B"),
    )
    style_obs_line = ParagraphStyle(
        "ObsLine",
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=11.5,
        textColor=colors.HexColor("#7F1D1D"),
    )
    style_contact = ParagraphStyle(
        "ContactText",
        fontName="Helvetica",
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#334155"),
    )

    story = []

    condominio = dados_extrato["condominio"]
    responsavel = dados_extrato["responsavel"]
    unidade = dados_extrato["unidade"]
    data_atual = dados_extrato["data_atualizacao"]
    totais = dados_extrato["totais"]
    qtd_titulos = dados_extrato.get("qtd_titulos", len(dados_extrato.get("itens", [])))

    # 1. Cabeçalho Institucional (2 Colunas: Dados do Condomínio | Metadados do Extrato)
    linhas_condo = [Paragraph(f"<b>{condominio['nome'].upper()}</b>", style_condo_nome)]
    if condominio.get("endereco"):
        linhas_condo.append(Paragraph(condominio["endereco"], style_condo_sub))
    if condominio.get("cnpj"):
        linhas_condo.append(Paragraph(f"CNPJ: <b>{condominio['cnpj']}</b>", style_condo_sub))

    data_str = format_data(data_atual)
    bloco_meta = [
        Paragraph("DATA DE ATUALIZAÇÃO", style_meta_label),
        Paragraph(data_str, style_meta_val),
        Spacer(1, 3),
        Paragraph("TÍTULOS EM ABERTO", style_meta_label),
        Paragraph(f"{qtd_titulos} parcela(s)", style_meta_val),
    ]

    header_table = Table(
        [[linhas_condo, bloco_meta]],
        colWidths=[12.6 * cm, 5.6 * cm],
    )
    header_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BACKGROUND", (1, 0), (1, 0), colors.HexColor("#F8FAFC")),
                ("BOX", (1, 0), (1, 0), 0.6, colors.HexColor("#CBD5E1")),
                ("TOPPADDING", (0, 0), (0, 0), 2),
                ("BOTTOMPADDING", (0, 0), (0, 0), 2),
                ("LEFTPADDING", (0, 0), (0, 0), 0),
                ("TOPPADDING", (1, 0), (1, 0), 6),
                ("BOTTOMPADDING", (1, 0), (1, 0), 6),
                ("LEFTPADDING", (1, 0), (1, 0), 8),
                ("RIGHTPADDING", (1, 0), (1, 0), 8),
            ]
        )
    )
    story.append(header_table)
    story.append(Spacer(1, 10))

    # 2. Faixa Principal de Título + Resumo Executivo do Débito
    nome_proprietario = (responsavel.get("nome") or "PROPRIETÁRIO(A)").upper()
    identificador_unidade = unidade.get("identificador") or "—"
    bloco_str = f" (Bloco {unidade['bloco_torre']})" if unidade.get("bloco_torre") else ""

    banner_table = Table(
        [
            [
                [
                    Paragraph("AVISO DE DÉBITO EM ATRASO", style_banner_title),
                    Paragraph("DEMONSTRATIVO ANALÍTICO DE COTAS E ENCARGOS ATUALIZADOS", style_banner_sub),
                ],
                "",
                "",
            ],
            [
                [
                    Paragraph("RESPONSÁVEL / CONDÔMINO(A)", style_kpi_label),
                    Paragraph(nome_proprietario, style_kpi_val),
                ],
                [
                    Paragraph("UNIDADE(S) VINCULADA(S)", style_kpi_label),
                    Paragraph(f"{identificador_unidade}{bloco_str}", style_kpi_val),
                ],
                [
                    Paragraph("<para align='right'>TOTAL ATUALIZADO A PAGAR</para>", style_kpi_label),
                    Paragraph(format_moeda(totais["total_geral"]), style_kpi_total),
                ],
            ],
        ],
        colWidths=[7.8 * cm, 5.2 * cm, 5.2 * cm],
    )
    banner_table.setStyle(
        TableStyle(
            [
                ("SPAN", (0, 0), (2, 0)),
                ("BACKGROUND", (0, 0), (2, 0), colors.HexColor("#991B1B")),
                ("TOPPADDING", (0, 0), (2, 0), 8),
                ("BOTTOMPADDING", (0, 0), (2, 0), 8),
                ("BACKGROUND", (0, 1), (2, 1), colors.HexColor("#FEF2F2")),
                ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#991B1B")),
                ("LINEINNER", (0, 1), (2, 1), 0.5, colors.HexColor("#FECACA")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 1), (2, 1), 7),
                ("BOTTOMPADDING", (0, 1), (2, 1), 7),
                ("LEFTPADDING", (0, 1), (2, 1), 8),
                ("RIGHTPADDING", (0, 1), (2, 1), 8),
            ]
        )
    )
    story.append(banner_table)
    story.append(Spacer(1, 12))

    # 3. Saudação e Orientação
    if dados_extrato.get("multi_unidades"):
        saudacao = (
            f"Prezado(a) Sr(a). <b>{nome_proprietario}</b>, responsável pelas unidades "
            f"<b>{identificador_unidade}</b>."
        )
    else:
        saudacao = (
            f"Prezado(a) Sr(a). <b>{nome_proprietario}</b>, responsável pela unidade "
            f"<b>{identificador_unidade}{bloco_str}</b>."
        )
    story.append(Paragraph(saudacao, style_body))
    story.append(Spacer(1, 5))

    texto_aviso = (
        "Com base nos registros financeiros do sistema de gestão condominial, encaminhamos abaixo o demonstrativo "
        "detalhado dos títulos pendentes em aberto, acrescidos dos encargos contratuais atualizados até a presente data. "
        "Caso algum dos títulos listados já tenha sido quitado recentemente ou identifique qualquer divergência, "
        "solicitamos a gentileza de encaminhar os respectivos comprovantes à administração para imediata baixa e regularização."
    )
    story.append(Paragraph(texto_aviso, style_body))
    story.append(Spacer(1, 11))

    # 4. Tabela Analítica de Débitos (Largura total = 18.2 cm)
    story.append(Paragraph("RELAÇÃO DE TÍTULOS EM ABERTO", style_section_title))
    story.append(Spacer(1, 5))

    table_data = [
        [
            Paragraph("#", style_th_center),
            Paragraph("Atualiz. Até", style_th_center),
            Paragraph("Vencimento", style_th_center),
            Paragraph("Atraso", style_th_center),
            Paragraph("Taxa Orig.", style_th_right),
            Paragraph("Multa", style_th_right),
            Paragraph("Juros", style_th_right),
            Paragraph("Total a Pagar", style_th_right),
            Paragraph("Observações / Ref.", style_th_left),
        ]
    ]

    for item in dados_extrato["itens"]:
        dias = item.get("dias_atraso", 0)
        table_data.append(
            [
                Paragraph(str(item["item"]), style_td_center),
                Paragraph(format_data(item["data_atualizacao"]), style_td_center),
                Paragraph(f"<b>{format_data(item['vencimento'])}</b>", style_td_center),
                Paragraph(f"{dias}d", style_td_center),
                Paragraph(format_moeda(item["taxa"]), style_td_right),
                Paragraph(format_moeda(item["multa"]), style_td_right),
                Paragraph(format_moeda(item["juros"]), style_td_right),
                Paragraph(format_moeda(item["total"]), style_td_right_bold),
                Paragraph(item.get("observacao") or "—", style_td_left),
            ]
        )

    # Linha de Totais (Saldo Devedor)
    table_data.append(
        [
            Paragraph("<b>SALDO DEVEDOR ATUALIZADO</b>", style_th_left),
            "",
            "",
            "",
            Paragraph(f"<b>{format_moeda(totais['taxa'])}</b>", style_th_right),
            Paragraph(f"<b>{format_moeda(totais['multa'])}</b>", style_th_right),
            Paragraph(f"<b>{format_moeda(totais['juros'])}</b>", style_th_right),
            Paragraph(f"<b>{format_moeda(totais['total_geral'])}</b>", style_th_right),
            "",
        ]
    )

    col_widths = [
        0.9 * cm,
        2.0 * cm,
        2.0 * cm,
        1.3 * cm,
        2.2 * cm,
        1.8 * cm,
        1.8 * cm,
        2.5 * cm,
        3.7 * cm,
    ]
    t = Table(table_data, colWidths=col_widths, repeatRows=1)
    t.setStyle(
        TableStyle(
            [
                # Cabeçalho escuro executivo
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, 0), 6),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
                # Corpo zebrado
                ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#F8FAFC")]),
                ("TOPPADDING", (0, 1), (-1, -2), 5),
                ("BOTTOMPADDING", (0, 1), (-1, -2), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("LINEBELOW", (0, 1), (-1, -2), 0.4, colors.HexColor("#E2E8F0")),
                ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#CBD5E1")),
                # Linha final de saldo devedor
                ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#991B1B")),
                ("SPAN", (0, -1), (3, -1)),
                ("TOPPADDING", (0, -1), (-1, -1), 7),
                ("BOTTOMPADDING", (0, -1), (-1, -1), 7),
                ("LEFTPADDING", (0, -1), (0, -1), 8),
            ]
        )
    )
    story.append(t)
    story.append(Spacer(1, 13))

    # 5. Quadro de Observações Legais (com as 3 OBS padronizadas)
    param = dados_extrato.get("parametro") or {}
    texto_obs_1 = param.get("prazo_negociacao_info") or OBS_PADRAO_PRAZO
    texto_obs_2 = param.get("aviso_protesto_info") or OBS_PADRAO_PROTESTO
    texto_obs_3 = param.get("aviso_ajuizamento_info") or OBS_PADRAO_AJUIZAMENTO

    # Caso algum registro legado tenha ficado com texto de teste, garante o texto oficial
    if texto_obs_1.strip().upper() in ("PRAZO TESTE", "PRAZO DE TESTE"):
        texto_obs_1 = OBS_PADRAO_PRAZO

    obs_lines = [
        _normalizar_linha_obs(texto_obs_1),
        _normalizar_linha_obs(texto_obs_2),
        _normalizar_linha_obs(texto_obs_3),
    ]

    obs_content = [
        Paragraph("AVISOS E CONDIÇÕES DE REGULARIZAÇÃO", style_obs_header),
        Spacer(1, 4),
    ]
    for idx, line in enumerate(obs_lines):
        if line:
            obs_content.append(Paragraph(line, style_obs_line))
            if idx < len(obs_lines) - 1:
                obs_content.append(Spacer(1, 3))

    obs_card = Table([[obs_content]], colWidths=[18.2 * cm])
    obs_card.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FEF2F2")),
                ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#FECACA")),
                ("LINEBEFORE", (0, 0), (0, -1), 3.2, colors.HexColor("#B91C1C")),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )

    # 6. Quadro de Contatos / Atendimento
    contato_elems = [
        Paragraph(
            "Estamos à disposição para esclarecimentos e formalização de propostas de negociação pelos canais oficiais:",
            style_contact,
        )
    ]
    partes_contato = []
    if param.get("email_cobranca"):
        partes_contato.append(f"<b>E-mail:</b> {param['email_cobranca']}")
    if param.get("telefone_cobranca"):
        partes_contato.append(f"<b>Telefone / WhatsApp:</b> {param['telefone_cobranca']}")
    if partes_contato:
        contato_elems.append(Spacer(1, 3))
        contato_elems.append(Paragraph(" &nbsp;&bull;&nbsp; ".join(partes_contato), style_contact))

    contato_card = Table([[contato_elems]], colWidths=[18.2 * cm])
    contato_card.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#CBD5E1")),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )

    story.append(KeepTogether([obs_card, Spacer(1, 8), contato_card]))
    return story


def gerar_pdf_aviso_debito(dados_extrato):
    """
    Gera o PDF de 'AVISO DE DÉBITO EM ATRASO' com layout corporativo de alta legibilidade.
    Retorna os bytes do PDF gerado.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=1.4 * cm,
        rightMargin=1.4 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.7 * cm,
        title="Aviso de Débito em Atraso",
    )
    story = _montar_elementos_aviso_debito(dados_extrato)
    doc.build(story, onFirstPage=_desenhar_moldura_aviso_debito, onLaterPages=_desenhar_moldura_aviso_debito)
    pdf = buffer.getvalue()
    buffer.close()
    return pdf


def gerar_pdf_avisos_debito_lote(lista_extratos):
    """
    Gera um único PDF contendo todos os Avisos de Débito das unidades inadimplentes (separados por quebra de página).
    Ideal para impressão e entrega física em lote.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=1.4 * cm,
        rightMargin=1.4 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.7 * cm,
        title="Avisos de Débito em Atraso - Lote",
    )
    story = []
    for idx, extrato in enumerate(lista_extratos):
        story.extend(_montar_elementos_aviso_debito(extrato))
        if idx < len(lista_extratos) - 1:
            story.append(PageBreak())

    doc.build(story, onFirstPage=_desenhar_moldura_aviso_debito, onLaterPages=_desenhar_moldura_aviso_debito)
    pdf = buffer.getvalue()
    buffer.close()
    return pdf


# ===========================================================================
# 2. DECLARAÇÃO DE NADA CONSTA (CERTIDÃO DE QUITAÇÃO CONDOMINIAL)
# ===========================================================================
def _desenhar_moldura_certidao(canv, doc):
    """
    Desenha moldura diplomática/institucional discreta para a Declaração de Nada Consta.
    """
    canv.saveState()
    largura, altura = A4

    # Barra superior institucional (Azul Marinho + Verde Esmeralda)
    canv.setFillColor(colors.HexColor("#0F172A"))
    canv.rect(0, altura - 4.5 * mm, largura, 4.5 * mm, stroke=0, fill=1)
    canv.setFillColor(colors.HexColor("#059669"))
    canv.rect(0, altura - 5.7 * mm, largura, 1.2 * mm, stroke=0, fill=1)

    # Moldura dupla sutil ao redor da página
    margem_ext = 1.05 * cm
    canv.setStrokeColor(colors.HexColor("#CBD5E1"))
    canv.setLineWidth(0.9)
    canv.rect(
        margem_ext,
        margem_ext,
        largura - 2 * margem_ext,
        altura - 2 * margem_ext - 4 * mm,
        stroke=1,
        fill=0,
    )
    margem_int = 1.18 * cm
    canv.setStrokeColor(colors.HexColor("#E2E8F0"))
    canv.setLineWidth(0.4)
    canv.rect(
        margem_int,
        margem_int,
        largura - 2 * margem_int,
        altura - 2 * margem_int - 4 * mm,
        stroke=1,
        fill=0,
    )
    canv.restoreState()


def _obter_estilos_nada_consta():
    return {
        "header_title": ParagraphStyle(
            "NCHeaderTitle",
            fontName="Helvetica-Bold",
            fontSize=12.5,
            leading=15,
            textColor=colors.HexColor("#0F172A"),
        ),
        "header_sub": ParagraphStyle(
            "NCHeaderSub",
            fontName="Helvetica",
            fontSize=8.5,
            leading=12,
            textColor=colors.HexColor("#475569"),
        ),
        "badge_status": ParagraphStyle(
            "NCBadgeStatus",
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=10,
            alignment=1,
            textColor=colors.HexColor("#065F46"),
        ),
        "data_top": ParagraphStyle(
            "NCDataTop",
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            alignment=2,
            textColor=colors.HexColor("#334155"),
        ),
        "title": ParagraphStyle(
            "NCTitle",
            fontName="Helvetica-Bold",
            fontSize=15,
            leading=19,
            alignment=1,
            textColor=colors.HexColor("#0F172A"),
        ),
        "subtitle": ParagraphStyle(
            "NCSubtitle",
            fontName="Helvetica",
            fontSize=8.5,
            leading=11,
            alignment=1,
            textColor=colors.HexColor("#64748B"),
        ),
        "card_label": ParagraphStyle(
            "NCCardLabel",
            fontName="Helvetica-Bold",
            fontSize=7,
            leading=9,
            textColor=colors.HexColor("#64748B"),
        ),
        "card_val": ParagraphStyle(
            "NCCardVal",
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=11.5,
            textColor=colors.HexColor("#0F172A"),
        ),
        "body": ParagraphStyle(
            "NCBody",
            fontName="Helvetica",
            fontSize=11,
            leading=21,
            alignment=4,
            firstLineIndent=24,
            textColor=colors.HexColor("#0F172A"),
        ),
        "validade": ParagraphStyle(
            "NCValidade",
            fontName="Helvetica-Bold",
            fontSize=10,
            leading=14,
            alignment=1,
            textColor=colors.HexColor("#065F46"),
        ),
        "signature": ParagraphStyle(
            "NCSignature",
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=15,
            alignment=1,
            textColor=colors.HexColor("#0F172A"),
        ),
        "signature_sub": ParagraphStyle(
            "NCSignatureSub",
            fontName="Helvetica",
            fontSize=9.5,
            leading=13,
            alignment=1,
            textColor=colors.HexColor("#475569"),
        ),
        "auth_title": ParagraphStyle(
            "NCAuthTitle",
            fontName="Helvetica-Bold",
            fontSize=7.5,
            leading=10,
            textColor=colors.HexColor("#0F766E"),
        ),
        "auth_code": ParagraphStyle(
            "NCAuthCode",
            fontName="Courier-Bold",
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#0F172A"),
        ),
        "autenticacao": ParagraphStyle(
            "NCAuth",
            fontName="Helvetica",
            fontSize=7.5,
            leading=10.5,
            textColor=colors.HexColor("#64748B"),
        ),
    }


def _montar_pagina_nada_consta(certidao, unidades_adicionais=None, styles=None):
    if styles is None:
        styles = _obter_estilos_nada_consta()

    elementos = []
    condominio = certidao.condominio

    # 1. Cabeçalho Institucional (Largura útil = 17.4 cm com margens de 1.8 cm)
    partes_end = [p for p in [escape(condominio.endereco or ""), f"nº {escape(condominio.numero)}" if condominio.numero else ""] if p]
    end_text = ", ".join(partes_end)
    if condominio.bairro:
        end_text += f" – {escape(condominio.bairro)}"
    uf_str = getattr(condominio, "uf", "")
    if condominio.cidade and uf_str:
        end_text += f" - {escape(condominio.cidade)}/{escape(uf_str)}"
    elif condominio.cidade:
        end_text += f" - {escape(condominio.cidade)}"
    if condominio.cnpj:
        end_text += f"<br/>CNPJ: <b>{escape(condominio.cnpj)}</b>"

    bloco_esq = [
        Paragraph(f"<b>{escape(condominio.nome.upper())}</b>", styles["header_title"]),
        Spacer(1, 2),
        Paragraph(end_text, styles["header_sub"]),
    ]
    selo_adimplente = Table(
        [[Paragraph("SITUAÇÃO FINANCEIRA<br/><b>REGULAR / ADIMPLENTE</b>", styles["badge_status"])]],
        colWidths=[4.6 * cm],
    )
    selo_adimplente.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#ECFDF5")),
                ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#6EE7B7")),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )

    topo_table = Table([[bloco_esq, selo_adimplente]], colWidths=[12.8 * cm, 4.6 * cm])
    topo_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    elementos.append(topo_table)
    elementos.append(Spacer(1, 8))
    elementos.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#CBD5E1"), spaceAfter=14))

    # 2. Local e Data da Emissão
    data_emissao = certidao.data_emissao
    dia_str = f"{data_emissao.day:02d}"
    mes_str = MESES_PT_BR.get(data_emissao.month, "")
    ano_str = str(data_emissao.year)
    cidade_str = escape(condominio.cidade or "Fortaleza")

    data_formatada_topo = f"{cidade_str}, {dia_str} de {mes_str} de {ano_str}."
    elementos.append(Paragraph(data_formatada_topo, styles["data_top"]))
    elementos.append(Spacer(1, 26))

    # 3. Título Central
    elementos.append(Paragraph("DECLARAÇÃO DE NADA CONSTA", styles["title"]))
    elementos.append(Spacer(1, 3))
    elementos.append(Paragraph("CERTIDÃO DE QUITAÇÃO DE OBRIGAÇÕES CONDOMINIAIS", styles["subtitle"]))
    elementos.append(Spacer(1, 6))
    elementos.append(
        HRFlowable(width="28%", thickness=2, color=colors.HexColor("#059669"), hAlign="CENTER", spaceAfter=22)
    )

    sindico_nome = escape((certidao.sindico_nome or "SÍNDICO(A)").upper())
    sindico_cpf = escape(certidao.sindico_cpf or "---")
    sindico_end = escape(certidao.sindico_endereco or f"{condominio.endereco}, {condominio.numero}".strip(", "))

    prop_nome = escape((certidao.proprietario_nome or "CONDÔMINO(A)").upper())
    prop_cpf = escape(certidao.proprietario_cpf or "---")

    if unidades_adicionais:
        unidade_ident = ", ".join(
            [certidao.unidade.identificador]
            + [u.identificador for u in unidades_adicionais if u.id != certidao.unidade_id]
        )
        prop_label = "proprietário(a) das unidades"
    else:
        unidade_ident = certidao.unidade.identificador
        prop_label = f"proprietário(a) da {unidade_ident}"
    unidade_ident = escape(unidade_ident)
    prop_label = escape(prop_label)

    cota_ref = escape(certidao.ultima_cota_referencia or "MÊS ANTERIOR")
    cota_venc = escape(format_data(certidao.ultima_cota_vencimento) if certidao.ultima_cota_vencimento else "---")
    validade_str = escape(format_data(certidao.data_validade))
    condominio_nome = escape(condominio.nome)
    condominio_endereco = escape(condominio.endereco)
    condominio_numero = escape(condominio.numero or "")

    # 4. Quadro Resumo de Identificação
    resumo_table = Table(
        [
            [
                [Paragraph("UNIDADE(S)", styles["card_label"]), Paragraph(unidade_ident, styles["card_val"])],
                [Paragraph("PROPRIETÁRIO(A)", styles["card_label"]), Paragraph(prop_nome, styles["card_val"])],
                [Paragraph("ÚLTIMA COTA QUITADA", styles["card_label"]), Paragraph(cota_ref, styles["card_val"])],
                [Paragraph("VÁLIDA ATÉ", styles["card_label"]), Paragraph(validade_str, styles["card_val"])],
            ]
        ],
        colWidths=[3.8 * cm, 6.2 * cm, 4.2 * cm, 3.2 * cm],
    )
    resumo_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#CBD5E1")),
                ("LINEINNER", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    elementos.append(resumo_table)
    elementos.append(Spacer(1, 24))

    # 5. Texto Formal da Declaração
    if unidades_adicionais:
        texto_declaracao = (
            f"Eu, <b>{sindico_nome}</b>, residente em {sindico_end}, inscrito(a) no CPF sob o nº <b>{sindico_cpf}</b>, "
            f"na qualidade de Síndico(a) do <b>{condominio_nome}</b> na presente data, declaro para os devidos fins que o(a) "
            f"Sr(a). <b>{prop_nome}</b>, CPF <b>{prop_cpf}</b>, {prop_label} <b>{unidade_ident}</b> do {condominio_nome}, "
            f"situado em {condominio_endereco}, nº {condominio_numero}, <b>não possui nenhuma pendência financeira em aberto junto ao condomínio para as referidas unidades</b>. "
            f"Consta registrada como última obrigação quitada a cota condominial referente ao mês de <b>{cota_ref}</b>, com vencimento em <b>{cota_venc}</b>."
        )
    else:
        texto_declaracao = (
            f"Eu, <b>{sindico_nome}</b>, residente em {sindico_end}, inscrito(a) no CPF sob o nº <b>{sindico_cpf}</b>, "
            f"na qualidade de Síndico(a) do <b>{condominio_nome}</b> na presente data, declaro para os devidos fins que o(a) "
            f"Sr(a). <b>{prop_nome}</b>, CPF <b>{prop_cpf}</b>, {prop_label} do {condominio_nome}, "
            f"situado em {condominio_endereco}, nº {condominio_numero}, <b>não possui nenhuma pendência financeira em aberto junto ao condomínio</b>. "
            f"Consta registrada como última obrigação quitada a cota condominial referente ao mês de <b>{cota_ref}</b>, com vencimento em <b>{cota_venc}</b>."
        )

    elementos.append(Paragraph(texto_declaracao, styles["body"]))
    elementos.append(Spacer(1, 24))

    # 6. Faixa de Validade
    validade_card = Table(
        [[Paragraph(f"Declaração válida até <b>{validade_str}</b>", styles["validade"])]],
        colWidths=[8.5 * cm],
        hAlign="RIGHT",
    )
    validade_card.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#ECFDF5")),
                ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#A7F3D0")),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elementos.append(validade_card)
    elementos.append(Spacer(1, 45))

    # 7. Assinatura + Selo de Autenticação Digital
    selo_auth = Table(
        [
            [
                [
                    Paragraph("SELO DE AUTENTICAÇÃO ELETRÔNICA", styles["auth_title"]),
                    Spacer(1, 2),
        Paragraph(escape(certidao.codigo_autenticacao or ""), styles["auth_code"]),
                    Spacer(1, 2),
                    Paragraph(
                        f"Documento emitido eletronicamente em {format_data(certidao.data_emissao)} pelo Sistema CondoGestão.",
                        styles["autenticacao"],
                    ),
                ]
            ]
        ],
        colWidths=[17.4 * cm],
    )
    selo_auth.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#CBD5E1")),
                ("LINEBEFORE", (0, 0), (0, -1), 3, colors.HexColor("#059669")),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )

    assinatura_box = [
        HRFlowable(width="58%", thickness=0.9, color=colors.HexColor("#0F172A"), hAlign="CENTER", spaceAfter=7),
        Paragraph(sindico_nome, styles["signature"]),
        Paragraph(f"CPF: {sindico_cpf}", styles["signature_sub"]),
        Paragraph(f"Síndico(a) • {condominio_nome}", styles["signature_sub"]),
        Spacer(1, 28),
        selo_auth,
    ]
    elementos.append(KeepTogether(assinatura_box))
    return elementos


def gerar_pdf_nada_consta(certidao, unidades_adicionais=None):
    """
    Gera o PDF de 'DECLARAÇÃO DE NADA CONSTA' com layout institucional refinado.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.9 * cm,
        bottomMargin=1.8 * cm,
        title="Declaração de Nada Consta",
    )

    styles = _obter_estilos_nada_consta()
    story = _montar_pagina_nada_consta(certidao, unidades_adicionais, styles=styles)
    doc.build(story, onFirstPage=_desenhar_moldura_certidao, onLaterPages=_desenhar_moldura_certidao)
    pdf = buffer.getvalue()
    buffer.close()
    return pdf


def gerar_pdf_nada_consta_lista(certidoes_list):
    """
    Gera um único PDF concatenando as declarações de Nada Consta de cada unidade adimplente (1 página por unidade).
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.9 * cm,
        bottomMargin=1.8 * cm,
        title="Declaração de Nada Consta Consolidada",
    )

    styles = _obter_estilos_nada_consta()
    story = []
    for idx, cert in enumerate(certidoes_list):
        story.extend(_montar_pagina_nada_consta(cert, styles=styles))
        if idx < len(certidoes_list) - 1:
            story.append(PageBreak())

    doc.build(story, onFirstPage=_desenhar_moldura_certidao, onLaterPages=_desenhar_moldura_certidao)
    pdf = buffer.getvalue()
    buffer.close()
    return pdf
