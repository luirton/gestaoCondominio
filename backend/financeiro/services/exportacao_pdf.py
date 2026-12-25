"""Exporta??o da presta??o de contas em PDF (ReportLab)."""

import io
from decimal import Decimal
from xml.sax.saxutils import escape as xml_escape

from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from ..models import Despesa, PeriodoPrestacao
from .calculos import (
    calcular_totais_periodo,
    formatar_cidade_uf_condominio,
    formatar_endereco_condominio,
)


def _desenhar_moldura_prestacao(canv, doc):
    """
    Desenha barra institucional superior e rodapé paginado no Relatório de Prestação de Contas.
    """
    canv.saveState()
    largura, altura = A4

    canv.setFillColor(colors.HexColor("#0F1C33"))
    canv.rect(0, altura - 4.5 * mm, largura, 4.5 * mm, stroke=0, fill=1)
    canv.setFillColor(colors.HexColor("#0F766E"))
    canv.rect(0, altura - 5.6 * mm, largura, 1.1 * mm, stroke=0, fill=1)

    y_rodape = 0.95 * cm
    canv.setStrokeColor(colors.HexColor("#E2E8F0"))
    canv.setLineWidth(0.6)
    canv.line(1.3 * cm, y_rodape + 3.2 * mm, largura - 1.3 * cm, y_rodape + 3.2 * mm)

    canv.setFont("Helvetica", 7.5)
    canv.setFillColor(colors.HexColor("#475569"))
    canv.drawString(
        1.3 * cm,
        y_rodape,
        "CondoGestão • Demonstrativo Mensal de Prestação de Contas Condominial",
    )
    canv.drawRightString(
        largura - 1.3 * cm,
        y_rodape,
        f"Página {doc.page}",
    )
    canv.restoreState()


def exportar_relatorio_pdf(periodo: PeriodoPrestacao) -> io.BytesIO:
    """
    Gera o relatório em PDF com alta fidelidade visual à aba PRESTAÇÃO.
    Design executivo, estruturado e pronto para assinatura e auditoria.
    """
    buffer = io.BytesIO()
    # Largura útil = 21.0 - 2.6 = 18.4 cm (521.57 pt)
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=1.3 * cm,
        leftMargin=1.3 * cm,
        topMargin=1.45 * cm,
        bottomMargin=1.6 * cm,
        title=f"Prestação de Contas - {periodo.mes_referencia_rotulo}",
    )

    totais = calcular_totais_periodo(periodo)
    styles = getSampleStyleSheet()

    style_condo_title = ParagraphStyle(
        "DocTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=12.5,
        leading=15,
        textColor=colors.HexColor("#0F172A"),
    )
    style_condo_sub = ParagraphStyle(
        "DocSub",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=11.5,
        textColor=colors.HexColor("#475569"),
    )
    style_badge_lbl = ParagraphStyle(
        "BadgeLbl",
        fontName="Helvetica-Bold",
        fontSize=7,
        leading=9,
        alignment=2,
        textColor=colors.HexColor("#475569"),
    )
    style_badge_val = ParagraphStyle(
        "BadgeVal",
        fontName="Helvetica-Bold",
        fontSize=9.5,
        leading=12,
        alignment=2,
        textColor=colors.HexColor("#0F766E"),
    )
    style_banner = ParagraphStyle(
        "BannerPeriod",
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=13,
        alignment=1,
        textColor=colors.white,
    )
    style_kpi_lbl = ParagraphStyle(
        "KpiLbl",
        fontName="Helvetica-Bold",
        fontSize=6.8,
        leading=8.5,
        textColor=colors.HexColor("#475569"),
    )
    style_kpi_val = ParagraphStyle(
        "KpiVal",
        fontName="Helvetica-Bold",
        fontSize=9.2,
        leading=11.5,
        textColor=colors.HexColor("#0F172A"),
    )
    style_section = ParagraphStyle(
        "SectionHeader",
        parent=styles["Heading3"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11,
        textColor=colors.white,
    )
    style_item = ParagraphStyle(
        "ItemText",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=10.5,
        textColor=colors.HexColor("#1E293B"),
    )
    style_item_bold = ParagraphStyle(
        "ItemTextBold",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.2,
        leading=10.5,
        textColor=colors.HexColor("#0F172A"),
    )
    style_val = ParagraphStyle(
        "ValText",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=10.5,
        alignment=2,
        textColor=colors.HexColor("#1E293B"),
    )
    style_val_bold = ParagraphStyle(
        "ValTextBold",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.2,
        leading=10.5,
        alignment=2,
        textColor=colors.HexColor("#0F172A"),
    )

    def f_curr(val):
        return f"R$ {Decimal(str(val)):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    elements = []
    condo = periodo.condominio

    # 1. Cabeçalho Institucional (2 Colunas: Condomínio | Competência & Status)
    endereco_str = formatar_endereco_condominio(condo)

    bloco_esq = [Paragraph(xml_escape(str(condo.nome).upper()), style_condo_title)]
    if endereco_str:
        bloco_esq.append(Paragraph(xml_escape(str(endereco_str)), style_condo_sub))
    if condo.cnpj:
        bloco_esq.append(Paragraph(f"CNPJ: <b>{xml_escape(str(condo.cnpj))}</b>", style_condo_sub))

    status_map = {
        "ABERTO": "EM ELABORAÇÃO",
        "FECHADO": "FECHADO",
        "PUBLICADO": "PUBLICADO OFICIAL",
    }
    status_cores = {
        "ABERTO": "#B45309",
        "FECHADO": "#1D4ED8",
        "PUBLICADO": "#0F766E",
    }
    bloco_dir = [
        Paragraph("COMPETÊNCIA / REFERÊNCIA", style_badge_lbl),
        Paragraph(xml_escape(str(periodo.mes_referencia_rotulo)), style_badge_val),
        Spacer(1, 2),
        Paragraph("SITUAÇÃO", style_badge_lbl),
    ]
    bloco_dir.append(
        Paragraph(
            f"<para align='right'><b>{status_map.get(periodo.status, periodo.status)}</b></para>",
            ParagraphStyle(
                "StatusVal",
                parent=style_condo_sub,
                textColor=colors.HexColor(status_cores.get(periodo.status, "#475569")),
            ),
        )
    )

    topo_table = Table([[bloco_esq, bloco_dir]], colWidths=[12.8 * cm, 5.6 * cm])
    topo_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BACKGROUND", (1, 0), (1, 0), colors.HexColor("#F8FAFC")),
                ("BOX", (1, 0), (1, 0), 0.6, colors.HexColor("#CBD5E1")),
                ("LEFTPADDING", (0, 0), (0, 0), 0),
                ("TOPPADDING", (1, 0), (1, 0), 5),
                ("BOTTOMPADDING", (1, 0), (1, 0), 5),
                ("LEFTPADDING", (1, 0), (1, 0), 8),
                ("RIGHTPADDING", (1, 0), (1, 0), 8),
            ]
        )
    )
    elements.append(topo_table)
    elements.append(Spacer(1, 7))

    # 2. Faixa do Período + Cards de Resumo Financeiro
    titulo_periodo = (
        f"PRESTAÇÃO DE CONTAS • PERÍODO DE "
        f"{periodo.data_inicio_prestacao.strftime('%d/%m/%Y')} A {periodo.data_fim_prestacao.strftime('%d/%m/%Y')}"
    )
    resumo_strip = Table(
        [
            [Paragraph(titulo_periodo, style_banner), "", "", ""],
            [
                [Paragraph("SALDO ANTERIOR", style_kpi_lbl), Paragraph(f_curr(totais["saldo_anterior_total"]), style_kpi_val)],
                [Paragraph("TOTAL RECEITAS (+)", style_kpi_lbl), Paragraph(f_curr(totais["total_receitas"]), ParagraphStyle("KpiRec", parent=style_kpi_val, textColor=colors.HexColor("#0F766E")))],
                [Paragraph("TOTAL DESPESAS (-)", style_kpi_lbl), Paragraph(f_curr(totais["total_despesas"]), ParagraphStyle("KpiDesp", parent=style_kpi_val, textColor=colors.HexColor("#B91C1C")))],
                [Paragraph("SALDO FINAL MÊS", style_kpi_lbl), Paragraph(f_curr(totais["saldo_mes"]), ParagraphStyle("KpiSaldo", parent=style_kpi_val, textColor=colors.HexColor("#1E3A8A" if totais["saldo_mes"] >= 0 else "#B91C1C")))],
            ],
        ],
        colWidths=[4.6 * cm, 4.6 * cm, 4.6 * cm, 4.6 * cm],
    )
    resumo_strip.setStyle(
        TableStyle(
            [
                ("SPAN", (0, 0), (3, 0)),
                ("BACKGROUND", (0, 0), (3, 0), colors.HexColor("#0F1C33")),
                ("TOPPADDING", (0, 0), (3, 0), 6),
                ("BOTTOMPADDING", (0, 0), (3, 0), 6),
                ("BACKGROUND", (0, 1), (3, 1), colors.HexColor("#F8FAFC")),
                ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#CBD5E1")),
                ("LINEINNER", (0, 1), (3, 1), 0.5, colors.HexColor("#E2E8F0")),
                ("TOPPADDING", (0, 1), (3, 1), 6),
                ("BOTTOMPADDING", (0, 1), (3, 1), 6),
                ("LEFTPADDING", (0, 1), (3, 1), 8),
                ("RIGHTPADDING", (0, 1), (3, 1), 8),
            ]
        )
    )
    elements.append(resumo_strip)
    elements.append(Spacer(1, 8))

    # Helper para montar tabelas padronizadas (Largura útil = 18.4 cm)
    def criar_bloco(titulo, itens, cor_fundo="#1E3A8A", cor_total_bg="#F1F5F9", estilos_linhas=None):
        estilos_linhas = estilos_linhas or {}
        data = [
            [
                Paragraph(titulo, style_section),
                Paragraph("VALOR (R$)", ParagraphStyle("HVal", parent=style_section, alignment=2)),
            ]
        ]
        bold_rows = []
        linhas_estilo = {}
        for idx, (rotulo, valor, is_bold) in enumerate(itens, start=1):
            est = estilos_linhas.get(rotulo, {})
            st_r = style_item_bold if is_bold else style_item
            st_v = style_val_bold if is_bold else style_val
            if est.get("valor_cor"):
                st_v = ParagraphStyle(f"Val{idx}", parent=st_v, textColor=colors.HexColor(est["valor_cor"]))
            data.append([Paragraph(rotulo or "—", st_r), Paragraph(f_curr(valor), st_v)])
            if is_bold:
                bold_rows.append(idx)
            if est:
                linhas_estilo[idx] = est

        t = Table(data, colWidths=[14.5 * cm, 3.9 * cm], repeatRows=1)
        t_style = [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(cor_fundo)),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, 0), 5),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 5),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
            ("TOPPADDING", (0, 1), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 1), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ("LINEBELOW", (0, 1), (-1, -2), 0.4, colors.HexColor("#E2E8F0")),
            ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#CBD5E1")),
        ]
        for r_idx in bold_rows:
            est = linhas_estilo.get(r_idx, {})
            t_style.append(("BACKGROUND", (0, r_idx), (-1, r_idx), colors.HexColor(est.get("bg", cor_total_bg))))
            t_style.append((
                "LINEABOVE", (0, r_idx), (-1, r_idx),
                est.get("line_above_width", 0.7),
                colors.HexColor(est.get("line_above_color", "#94A3B8")),
            ))
        for r_idx, est in linhas_estilo.items():
            if r_idx not in bold_rows and est.get("bg"):
                t_style.append(("BACKGROUND", (0, r_idx), (-1, r_idx), colors.HexColor(est["bg"])))
        t.setStyle(TableStyle(t_style))
        return t

    # 3. RECEITAS
    itens_receitas = [
        (
            f"COTAS – REFERENTES AO MÊS DE {xml_escape(str(periodo.mes_referencia_rotulo))} COM VENC. EM {periodo.data_vencimento.strftime('%d/%m/%Y')}",
            totais["total_cotas_regulares"],
            False,
        ),
    ]
    itens_receitas.append(
        ("COTAS – (RECEBIMENTO EM ATRASO / ACORDO / OUTROS)", totais["total_receitas_extras_sem_cdb"], False)
    )

    itens_receitas.append(("RENDIMENTO INVESTIMENTO CDB", totais["total_rendimento_cdb"], False))
    itens_receitas.append(("TOTAL DAS RECEITAS", totais["total_receitas"], True))

    elements.append(criar_bloco("1. RECEITAS DO PERÍODO", itens_receitas, cor_fundo="#0F766E", cor_total_bg="#ECFDF5"))
    elements.append(Spacer(1, 7))

    # 4. DESPESAS FIXAS
    itens_fixas = [(xml_escape(str(d.descricao)), d.valor, False) for d in periodo.despesas.filter(tipo=Despesa.TipoDespesa.FIXA)]
    if not itens_fixas:
        itens_fixas.append(("Sem lançamentos de despesas fixas no período", Decimal("0.00"), False))
    itens_fixas.append(("TOTAL DAS DESPESAS FIXAS", totais["total_despesas_fixas"], True))
    elements.append(criar_bloco("2. DESPESAS FIXAS", itens_fixas, cor_fundo="#1E3A8A", cor_total_bg="#EFF6FF"))
    elements.append(Spacer(1, 7))

    # 5. DESPESAS VARIÁVEIS
    itens_var = [(xml_escape(str(d.descricao)), d.valor, False) for d in periodo.despesas.filter(tipo=Despesa.TipoDespesa.VARIAVEL)]
    if not itens_var:
        itens_var.append(("Sem lançamentos de despesas variáveis no período", Decimal("0.00"), False))
    itens_var.append(("TOTAL DAS DESPESAS VARIÁVEIS", totais["total_despesas_variaveis"], True))
    elements.append(criar_bloco("3. DESPESAS VARIÁVEIS", itens_var, cor_fundo="#334155", cor_total_bg="#F1F5F9"))
    elements.append(Spacer(1, 7))

    # 6. RESULTADO E CONCILIAÇÃO BANCÁRIA
    saldos_contas_qs = list(periodo.saldos_contas.select_related("conta").order_by("id"))
    itens_res = []
    if saldos_contas_qs:
        for sc in saldos_contas_qs:
            nome_conta = xml_escape((sc.conta.descricao or f"{sc.conta.banco_nome} ({sc.conta.get_tipo_conta_display()})").upper())
            itens_res.append((f"SALDO ANTERIOR – {nome_conta}", sc.saldo_anterior, False))
    else:
        saldos_legados = ("saldo_anterior_cc", "saldo_anterior_aplicacao", "saldo_anterior_porquinho")
        if any(Decimal(str(totais[k] or 0)) != 0 for k in saldos_legados):
            itens_res.extend(
                [
                    ("SALDO ANTERIOR INTER (CONTA CORRENTE)", totais["saldo_anterior_cc"], False),
                    ("SALDO ANTERIOR INTER (APLICAÇÃO CDB)", totais["saldo_anterior_aplicacao"], False),
                    ("SALDO PORQUINHO (FÉRIAS/13º)", totais["saldo_anterior_porquinho"], False),
                ]
            )
        else:
            itens_res.append(
                ("Nenhuma conta bancária vinculada a este período", Decimal("0.00"), False)
            )

    data_ref_banco = (
        periodo.data_saldo_bancario.strftime("%d/%m/%Y")
        if periodo.data_saldo_bancario
        else periodo.data_fim_prestacao.strftime("%d/%m/%Y")
    )
    itens_res.extend(
        [
            ("SALDO ANTERIOR TOTAL", totais["saldo_anterior_total"], True),
            ("RECEITAS DO MÊS (+)", totais["total_receitas"], False),
            ("SUBTOTAL DISPONÍVEL", totais["subtotal"], True),
            ("TOTAL DAS DESPESAS DO MÊS (-)", totais["total_despesas"], False),
            ("SALDO CONTÁBIL DO MÊS", totais["saldo_mes"], True),
        ]
    )
    saldo_negativo = totais["saldo_mes"] < 0
    estilos_res = {
        "SALDO ANTERIOR TOTAL": {"bg": "#F1F5F9"},
        "RECEITAS DO MÊS (+)": {"valor_cor": "#0F766E"},
        "SUBTOTAL DISPONÍVEL": {"bg": "#EFF6FF"},
        "TOTAL DAS DESPESAS DO MÊS (-)": {"valor_cor": "#B91C1C"},
        "SALDO CONTÁBIL DO MÊS": {
            "bg": "#FFF1F2" if saldo_negativo else "#ECFDF5",
            "line_above_width": 1.2,
            "line_above_color": "#B91C1C" if saldo_negativo else "#0F766E",
        },
        f"TOTAL DO SALDO BANCÁRIO CONCILIADO EM {data_ref_banco}": {"bg": "#E2E8F0"},
    }
    if totais["total_aluguel_vaga_antecipada"] > Decimal("0.00"):
        qtd_vaga = totais["qtd_aluguel_vaga_antecipada"]
        rotulo_vaga = (
            f"ALUGUEL DE VAGAS ANTECIPADAS ({qtd_vaga} UN.) (+)"
            if qtd_vaga > 0
            else "ALUGUEL DE VAGAS ANTECIPADAS (+)"
        )
        itens_res.append((rotulo_vaga, totais["total_aluguel_vaga_antecipada"], False))
        estilos_res[rotulo_vaga] = {"valor_cor": "#0F766E"}
    if totais["total_cotas_antecipadas"] > Decimal("0.00"):
        qtd_cota = totais["qtd_cotas_antecipadas"]
        rotulo_cota = (
            f"COTAS ANTECIPADAS ({qtd_cota} UN.) (+)"
            if qtd_cota > 0
            else "COTAS ANTECIPADAS (+)"
        )
        itens_res.append((rotulo_cota, totais["total_cotas_antecipadas"], False))
        estilos_res[rotulo_cota] = {"valor_cor": "#0F766E"}
    itens_res.append(
        (f"TOTAL DO SALDO BANCÁRIO CONCILIADO EM {data_ref_banco}", totais["total_saldo_conciliado"], True)
    )
    elements.append(
        criar_bloco(
            "4. RESULTADO E CONCILIAÇÃO BANCÁRIA",
            itens_res,
            cor_fundo="#0F1C33",
            cor_total_bg="#E2E8F0",
            estilos_linhas=estilos_res,
        )
    )
    elements.append(Spacer(1, 9))

    # 7. Assinatura (e Quadro de Observação Contábil apenas se habilitado/preenchido)
    bloco_final = []
    if totais.get("observacao_diferenca"):
        obs_style = ParagraphStyle(
            "ObsStyle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#334155"),
        )
        obs_card = Table(
            [[Paragraph(f"<b>NOTA DE CONCILIAÇÃO:</b> {xml_escape(str(totais['observacao_diferenca']))}", obs_style)]],
            colWidths=[18.4 * cm],
        )
        obs_card.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                    ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#CBD5E1")),
                    ("LINEBEFORE", (0, 0), (0, -1), 3, colors.HexColor("#0F766E")),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("LEFTPADDING", (0, 0), (-1, -1), 9),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                ]
            )
        )
        bloco_final.extend([obs_card, Spacer(1, 14)])

    cidade_uf = formatar_cidade_uf_condominio(condo)
    data_ass_str = (
        periodo.data_assinatura.strftime("%d/%m/%Y")
        if periodo.data_assinatura
        else timezone.now().strftime("%d/%m/%Y")
    )
    sindico_nome = periodo.sindico_nome or "Administração do Condomínio"
    sindico_cpf_linha = f"CPF: {periodo.sindico_cpf}" if periodo.sindico_cpf else ""
    data_local = f"{cidade_uf}, {data_ass_str}" if cidade_uf else data_ass_str

    assinatura_data = [
        ["", data_local],
        ["", ""],
        ["", "________________________________________________________"],
        ["", sindico_nome],
        ["", f"Síndico(a){' • ' + sindico_cpf_linha if sindico_cpf_linha else ''}"],
    ]
    t_ass = Table(assinatura_data, colWidths=[7.4 * cm, 11.0 * cm])
    t_ass.setStyle(
        TableStyle(
            [
                ("ALIGN", (1, 0), (1, -1), "CENTER"),
                ("FONTNAME", (1, 0), (1, 2), "Helvetica"),
                ("FONTNAME", (1, 3), (1, 3), "Helvetica-Bold"),
                ("FONTNAME", (1, 4), (1, 4), "Helvetica"),
                ("FONTSIZE", (1, 0), (1, -1), 8.5),
                ("TEXTCOLOR", (1, 0), (1, -1), colors.HexColor("#1E293B")),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
                ("TOPPADDING", (0, 0), (-1, -1), 1.5),
            ]
        )
    )
    bloco_final.append(t_ass)
    elements.append(KeepTogether(bloco_final))

    doc.build(elements, onFirstPage=_desenhar_moldura_prestacao, onLaterPages=_desenhar_moldura_prestacao)
    buffer.seek(0)
    return buffer
