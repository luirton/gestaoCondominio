import io
from decimal import Decimal
from django.utils import timezone
from django.db import transaction
from django.core.exceptions import ValidationError
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm, mm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

from .models import PeriodoPrestacao, ReceitaCota, ReceitaExtra, Despesa, SaldoPeriodo, AuditLog


def calcular_totais_periodo(periodo: PeriodoPrestacao):
    """
    Executa o cálculo preciso e reproduzível das regras da planilha.
    Retorna um dicionário com todos os valores totalizados.
    """
    # 1. Cotas Regulares: soma das cotas pagas no período (exclui isentos de condomínio)
    cotas_pagas = periodo.cotas.filter(data_pagamento__isnull=False, isento=False)
    total_cotas_regulares = Decimal("0.00")
    for c in cotas_pagas:
        if c.cota is not None:
            total_cotas_regulares += Decimal(str(c.cota))
        elif c.valor_titulo is not None:
            total_cotas_regulares += Decimal(str(c.valor_titulo))

    # 2. Receitas Extras (Juros/Multas, Aluguel Vaga, CDB, Atrasos)
    total_receitas_extras = Decimal("0.00")
    for extra in periodo.receitas_extras.all():
        total_receitas_extras += Decimal(str(extra.valor))

    total_receitas = total_cotas_regulares + total_receitas_extras

    # 3. Despesas Fixas e Variáveis
    despesas_fixas = periodo.despesas.filter(tipo=Despesa.TipoDespesa.FIXA)
    total_despesas_fixas = sum((Decimal(str(d.valor)) for d in despesas_fixas), Decimal("0.00"))

    despesas_var = periodo.despesas.filter(tipo=Despesa.TipoDespesa.VARIAVEL)
    total_despesas_variaveis = sum((Decimal(str(d.valor)) for d in despesas_var), Decimal("0.00"))

    total_despesas = total_despesas_fixas + total_despesas_variaveis

    # 4. Saldos Anteriores (Mestre-Detalhe ou legado)
    saldos_contas_qs = periodo.saldos_contas.select_related("conta").all()
    if saldos_contas_qs.exists():
        saldo_anterior_total = sum((Decimal(str(s.saldo_anterior)) for s in saldos_contas_qs), Decimal("0.00"))
        total_saldo_bancario = sum((Decimal(str(s.saldo_final)) for s in saldos_contas_qs), Decimal("0.00"))
        saldo_anterior_cc = sum((Decimal(str(s.saldo_anterior)) for s in saldos_contas_qs if s.conta.tipo_conta == "CORRENTE"), Decimal("0.00"))
        saldo_anterior_aplicacao = sum((Decimal(str(s.saldo_anterior)) for s in saldos_contas_qs if s.conta.tipo_conta == "APLICACAO"), Decimal("0.00"))
        saldo_anterior_porquinho = sum((Decimal(str(s.saldo_anterior)) for s in saldos_contas_qs if s.conta.tipo_conta in ["RESERVA", "POUPANCA"]), Decimal("0.00"))
    else:
        saldo_anterior_cc = Decimal(str(periodo.saldo_anterior_cc))
        saldo_anterior_aplicacao = Decimal(str(periodo.saldo_anterior_aplicacao))
        saldo_anterior_porquinho = Decimal(str(periodo.saldo_anterior_porquinho))
        saldo_anterior_total = saldo_anterior_cc + saldo_anterior_aplicacao + saldo_anterior_porquinho
        total_saldo_bancario = Decimal(str(periodo.total_saldo_bancario))

    # 5. Subtotal e Saldo Mês
    subtotal = saldo_anterior_total + total_receitas
    saldo_mes = subtotal - total_despesas

    # 6. Conferência de Saldo Bancário e Diferença
    diferenca_saldo = saldo_mes - total_saldo_bancario

    cota_padrao = Decimal(str(periodo.valor_cota_total))
    if cota_padrao > Decimal("0.00"):
        diferenca_em_cotas = round(abs(diferenca_saldo) / cota_padrao, 2)
    else:
        diferenca_em_cotas = Decimal("0.00")

    prox_venc = periodo.data_prox_vencimento.strftime("%d/%m/%Y") if periodo.data_prox_vencimento else ""
    rotulo_prox = periodo.mes_prox_vencimento or "MÊS SEGUINTE"

    qtd_formatada = int(diferenca_em_cotas) if diferenca_em_cotas == int(diferenca_em_cotas) else diferenca_em_cotas

    observacao_diferenca = (
        f"A diferença entre o SALDO MÊS e o TOTAL DO SALDO BANCÁRIO é de {qtd_formatada} cota(s) "
        f"referente ao mês de {rotulo_prox} com vencimento em {prox_venc}"
    )

    return {
        "total_cotas_regulares": total_cotas_regulares.quantize(Decimal("0.01")),
        "total_receitas_extras": total_receitas_extras.quantize(Decimal("0.01")),
        "total_receitas": total_receitas.quantize(Decimal("0.01")),
        "total_despesas_fixas": total_despesas_fixas.quantize(Decimal("0.01")),
        "total_despesas_variaveis": total_despesas_variaveis.quantize(Decimal("0.01")),
        "total_despesas": total_despesas.quantize(Decimal("0.01")),
        "saldo_anterior_cc": saldo_anterior_cc.quantize(Decimal("0.01")),
        "saldo_anterior_aplicacao": saldo_anterior_aplicacao.quantize(Decimal("0.01")),
        "saldo_anterior_porquinho": saldo_anterior_porquinho.quantize(Decimal("0.01")),
        "saldo_anterior_total": saldo_anterior_total.quantize(Decimal("0.01")),
        "subtotal": subtotal.quantize(Decimal("0.01")),
        "saldo_mes": saldo_mes.quantize(Decimal("0.01")),
        "total_saldo_bancario": total_saldo_bancario.quantize(Decimal("0.01")),
        "diferenca_saldo": diferenca_saldo.quantize(Decimal("0.01")),
        "diferenca_em_cotas": Decimal(str(diferenca_em_cotas)).quantize(Decimal("0.01")),
        "observacao_diferenca": observacao_diferenca,
    }


@transaction.atomic
def fechar_periodo_prestacao(periodo: PeriodoPrestacao, usuario=None):
    """
    Fecha o período de prestação, gerando o snapshot imutável.
    """
    if periodo.status in [PeriodoPrestacao.StatusPeriodo.FECHADO, PeriodoPrestacao.StatusPeriodo.PUBLICADO]:
        raise ValidationError("Este período já se encontra fechado ou publicado.")

    totais = calcular_totais_periodo(periodo)
    agora = timezone.now()

    periodo.observacao_diferenca = totais["observacao_diferenca"]
    periodo.status = PeriodoPrestacao.StatusPeriodo.FECHADO
    periodo.fechado_em = agora
    periodo.fechado_por = usuario
    periodo.save()

    # Cria ou atualiza snapshot congelado
    SaldoPeriodo.objects.update_or_create(
        periodo=periodo,
        defaults={
            "saldo_anterior_cc": totais["saldo_anterior_cc"],
            "saldo_anterior_aplicacao": totais["saldo_anterior_aplicacao"],
            "saldo_anterior_porquinho": totais["saldo_anterior_porquinho"],
            "saldo_anterior_total": totais["saldo_anterior_total"],
            "total_cotas_regulares": totais["total_cotas_regulares"],
            "total_receitas_extras": totais["total_receitas_extras"],
            "total_receitas": totais["total_receitas"],
            "subtotal": totais["subtotal"],
            "total_despesas_fixas": totais["total_despesas_fixas"],
            "total_despesas_variaveis": totais["total_despesas_variaveis"],
            "total_despesas": totais["total_despesas"],
            "saldo_mes": totais["saldo_mes"],
            "total_saldo_bancario": totais["total_saldo_bancario"],
            "diferenca_saldo": totais["diferenca_saldo"],
            "diferenca_em_cotas": totais["diferenca_em_cotas"],
            "observacao_diferenca": totais["observacao_diferenca"],
            "fechado_em": agora,
            "fechado_por": usuario,
        }
    )

    # Log de auditoria
    AuditLog.objects.create(
        usuario=usuario,
        condominio=periodo.condominio,
        entidade="PeriodoPrestacao",
        registro_id=str(periodo.id),
        acao=AuditLog.AcaoAudit.FECHAR,
        dados_novos={k: str(v) for k, v in totais.items()},
        detalhes=f"Período {periodo.mes_referencia_rotulo} fechado com sucesso."
    )

    return totais


@transaction.atomic
def gerar_cotas_iniciais(periodo: PeriodoPrestacao):
    """
    Gera as cotas para todas as unidades ativas do condomínio para o período.
    Verifica se ocupantes/responsáveis das unidades possuem mandato ativo com isenção (isento_condominio=True).
    """
    from core.models import CargoCondominial

    unidades = periodo.condominio.unidades.all().order_by("bloco_torre", "identificador")
    criadas = 0

    # Busca unidades cujos ocupantes possuem mandato ativo com isenção de condomínio
    # Ex: Síndico ou Subsíndico com isento_condominio=True
    unidades_isentas_ids = set(
        CargoCondominial.objects.filter(
            condominio=periodo.condominio,
            ativo=True,
            isento_condominio=True,
            pessoa__vinculos_unidade__data_fim__isnull=True,
        ).values_list("pessoa__vinculos_unidade__unidade_id", flat=True)
    )

    for idx, unidade in enumerate(unidades, start=1):
        is_isento = unidade.id in unidades_isentas_ids
        status_inicial = ReceitaCota.StatusCota.ISENTO if is_isento else ReceitaCota.StatusCota.PENDENTE
        obs_inicial = "Isento de taxa de condomínio (Mandato de Gestão)" if is_isento else ""
        cota_val = Decimal("0.00") if is_isento else None
        pago_val = Decimal("0.00") if is_isento else None

        cota, created = ReceitaCota.objects.get_or_create(
            periodo=periodo,
            unidade=unidade,
            defaults={
                "numero_ordem": idx,
                "isento": is_isento,
                "mes_referencia": periodo.mes_referencia,
                "data_vencimento": periodo.data_vencimento,
                "valor_titulo": periodo.valor_cota_total,
                "cota": cota_val,
                "valor_pago": pago_val,
                "juros_multa": Decimal("0.00"),
                "status": status_inicial,
                "observacao": obs_inicial,
            }
        )
        if not created and is_isento and not cota.isento:
            cota.isento = True
            cota.status = ReceitaCota.StatusCota.ISENTO
            cota.cota = Decimal("0.00")
            cota.valor_pago = Decimal("0.00")
            if not cota.observacao:
                cota.observacao = obs_inicial
            cota.save()
        elif created:
            criadas += 1

    return criadas


# ---------------------------------------------------------------------------
# GERAÇÃO DE EXCEL (.xlsx)
# ---------------------------------------------------------------------------
def exportar_relatorio_excel(periodo: PeriodoPrestacao) -> io.BytesIO:
    """
    Exporta a prestação de contas no formato Excel (.xlsx),
    reproduzindo as abas e estrutura da planilha original do condomínio.
    """
    wb = Workbook()
    
    # Cores e estilos
    fill_header = PatternFill(start_color="1F497D", end_color="1F497D", fill_type="solid")
    fill_sub_blue = PatternFill(start_color="DCE6F1", end_color="DCE6F1", fill_type="solid")
    fill_sub_gray = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
    font_header = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    font_bold = Font(name="Calibri", size=10, bold=True)
    font_normal = Font(name="Calibri", size=10)
    thin_border = Border(
        left=Side(style='thin', color='BFBFBF'),
        right=Side(style='thin', color='BFBFBF'),
        top=Side(style='thin', color='BFBFBF'),
        bottom=Side(style='thin', color='BFBFBF')
    )

    totais = calcular_totais_periodo(periodo)

    # ------------------ ABA 1: PRESTAÇÃO ------------------
    ws_prestacao = wb.active
    ws_prestacao.title = "PRESTAÇÃO"

    ws_prestacao.append([periodo.condominio.nome.upper()])
    ws_prestacao.append([f"{periodo.condominio.endereco}, nº {periodo.condominio.numero} - {periodo.condominio.bairro} - {periodo.condominio.cidade}/{periodo.condominio.uf}"])
    ws_prestacao.append([f"CNPJ: {periodo.condominio.cnpj or '06.275.266/0001-23'}"])
    ws_prestacao.append([])
    ws_prestacao.append([f"PRESTAÇÃO DE CONTAS DO PERÍODO DE {periodo.data_inicio_prestacao.strftime('%d/%m/%Y')} A {periodo.data_fim_prestacao.strftime('%d/%m/%Y')}"])
    ws_prestacao.append([])

    # Receitas
    ws_prestacao.append(["RECEITAS", "VALOR (R$)"])
    ws_prestacao.append([f"COTAS – REFERENTES AO MÊS DE {periodo.mes_referencia_rotulo} COM VENC. EM {periodo.data_vencimento.strftime('%d/%m/%Y')}", float(totais["total_cotas_regulares"])])
    
    # Extras agrupados
    extras_atraso = periodo.receitas_extras.filter(tipo__in=[ReceitaExtra.TipoReceitaExtra.JUROS_MULTA, ReceitaExtra.TipoReceitaExtra.COTA_ATRASADA, ReceitaExtra.TipoReceitaExtra.ALUGUEL_VAGA, ReceitaExtra.TipoReceitaExtra.OUTRO])
    val_extras_atraso = sum((e.valor for e in extras_atraso), Decimal("0.00"))
    ws_prestacao.append(["COTAS – (RECEBIMENTO EM ATRASO / ACORDO / ANTECIPAÇÃO / OUTROS)", float(val_extras_atraso)])

    cdb_extras = periodo.receitas_extras.filter(tipo=ReceitaExtra.TipoReceitaExtra.RENDIMENTO_CDB)
    val_cdb = sum((e.valor for e in cdb_extras), Decimal("0.00"))
    ws_prestacao.append(["RENDIMENTO INVESTIMENTO CDB", float(val_cdb)])

    ws_prestacao.append(["TOTAL DAS RECEITAS", float(totais["total_receitas"])])
    ws_prestacao.append([])

    # Despesas Fixas
    ws_prestacao.append(["DESPESAS FIXAS", "VALOR (R$)"])
    for d in periodo.despesas.filter(tipo=Despesa.TipoDespesa.FIXA):
        ws_prestacao.append([d.descricao, float(d.valor)])
    ws_prestacao.append(["TOTAL DAS DESPESAS FIXAS", float(totais["total_despesas_fixas"])])
    ws_prestacao.append([])

    # Despesas Variáveis
    ws_prestacao.append(["DESPESAS VARIÁVEIS", "VALOR (R$)"])
    for d in periodo.despesas.filter(tipo=Despesa.TipoDespesa.VARIAVEL):
        ws_prestacao.append([d.descricao, float(d.valor)])
    ws_prestacao.append(["TOTAL DAS DESPESAS VARIÁVEIS", float(totais["total_despesas_variaveis"])])
    ws_prestacao.append([])

    # Resultado Conta Corrente
    ws_prestacao.append(["RESULTADO CONTA CORRENTE", "VALOR (R$)"])
    ws_prestacao.append(["SALDO ANTERIOR INTER (CC)", float(totais["saldo_anterior_cc"])])
    ws_prestacao.append(["SALDO ANTERIOR INTER (APLICAÇÃO)", float(totais["saldo_anterior_aplicacao"])])
    ws_prestacao.append(["SALDO PORQUINHO (FÉRIAS/DÉCIMO)", float(totais["saldo_anterior_porquinho"])])
    ws_prestacao.append(["SALDO ANTERIOR TOTAL", float(totais["saldo_anterior_total"])])
    ws_prestacao.append(["RECEITAS", float(totais["total_receitas"])])
    ws_prestacao.append(["SUB TOTAL", float(totais["subtotal"])])
    ws_prestacao.append(["TOTAL DAS DESPESAS DO MÊS", float(totais["total_despesas"])])
    ws_prestacao.append(["SALDO MÊS", float(totais["saldo_mes"])])
    data_saldo_str = periodo.data_saldo_bancario.strftime('%d/%m/%Y') if periodo.data_saldo_bancario else periodo.data_fim_prestacao.strftime('%d/%m/%Y')
    ws_prestacao.append([f"TOTAL DO SALDO BANCÁRIO (INTER CONTA CORRENTE) {data_saldo_str}", float(totais["total_saldo_bancario"])])
    ws_prestacao.append([])
    ws_prestacao.append([f"OBS: {totais['observacao_diferenca']}"])
    ws_prestacao.append([])
    ws_prestacao.append([f"Data: {timezone.now().strftime('%d/%m/%Y')}"])
    ws_prestacao.append(["____________________________________________________________"])
    ws_prestacao.append(["Síndico"])
    ws_prestacao.append([periodo.sindico_nome])
    ws_prestacao.append([periodo.sindico_cpf])

    ws_prestacao.column_dimensions['A'].width = 85
    ws_prestacao.column_dimensions['B'].width = 20

    # ------------------ ABA 2: PAGAMENTOS ------------------
    ws_pagamentos = wb.create_sheet(title="PAGAMENTOS")
    ws_pagamentos.append([periodo.condominio.nome.upper()])
    ws_pagamentos.append([f"COTAS – REFERENTES AO MÊS DE {periodo.mes_referencia_rotulo} COM VENC. EM {periodo.data_vencimento.strftime('%d/%m/%Y')}"])
    ws_pagamentos.append([])
    ws_pagamentos.append([
        "Nº", "MÊS DE REFERÊNCIA", "DATA DE VENCIMENTO", "VALOR DO TÍTULO (R$)",
        "DATA DE PAGAMENTO", "COTA (R$)", "VL. PAGAMENTO TÍTULO (R$)", "OBSERVAÇÃO"
    ])

    for row_idx, col_name in enumerate(["A", "B", "C", "D", "E", "F", "G", "H"], 1):
        cell = ws_pagamentos[f"{col_name}4"]
        cell.fill = fill_header
        cell.font = font_header
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for cota in periodo.cotas.all().order_by("numero_ordem"):
        ws_pagamentos.append([
            cota.numero_ordem,
            cota.mes_referencia.strftime('%d/%m/%Y') if cota.mes_referencia else '',
            cota.data_vencimento.strftime('%d/%m/%Y') if cota.data_vencimento else '',
            float(cota.valor_titulo),
            cota.data_pagamento.strftime('%d/%m/%Y') if cota.data_pagamento else '',
            float(cota.cota) if cota.cota is not None else '',
            float(cota.valor_pago) if cota.valor_pago is not None else '',
            cota.observacao
        ])

    ws_pagamentos.append([])
    ws_pagamentos.append(["TOTAL RECEITA", "", "", "", "", float(totais["total_cotas_regulares"])])
    ws_pagamentos.append([])

    # Receitas extras no final da aba pagamentos
    for extra in periodo.receitas_extras.all():
        ws_pagamentos.append([extra.descricao, "", "", "", "", float(extra.valor)])
    ws_pagamentos.append(["TOTAL OUTRAS RECEITAS", "", "", "", "", float(totais["total_receitas_extras"])])

    ws_pagamentos.column_dimensions['A'].width = 8
    ws_pagamentos.column_dimensions['B'].width = 20
    ws_pagamentos.column_dimensions['C'].width = 20
    ws_pagamentos.column_dimensions['D'].width = 22
    ws_pagamentos.column_dimensions['E'].width = 20
    ws_pagamentos.column_dimensions['F'].width = 15
    ws_pagamentos.column_dimensions['G'].width = 26
    ws_pagamentos.column_dimensions['H'].width = 30

    # ------------------ ABA 3: PROPRIEDADES ------------------
    ws_prop = wb.create_sheet(title="PROPRIEDADES")
    ws_prop.append(["TABELA DE DATAS E PARÂMETROS"])
    ws_prop.append([])
    ws_prop.append(["MÊS DATA DE VENCIMENTO", periodo.data_vencimento.strftime('%Y-%m-%d')])
    ws_prop.append(["MÊS DE REFERÊNCIA", periodo.mes_referencia.strftime('%Y-%m-%d')])
    ws_prop.append(["MÊS PRÓX. VENCIMENTO", periodo.mes_prox_vencimento])
    ws_prop.append(["DATA PRÓX. VENCIMENTO", periodo.data_prox_vencimento.strftime('%Y-%m-%d')])
    ws_prop.append(["DATAS PRESTAÇÃO INÍCIO MÊS", periodo.data_inicio_prestacao.strftime('%Y-%m-%d')])
    ws_prop.append(["DATAS PRESTAÇÃO FINAL DO MÊS", periodo.data_fim_prestacao.strftime('%Y-%m-%d')])
    ws_prop.append(["VALOR CONDOMINIO", float(periodo.valor_cota_padrao)])
    if periodo.cota_extra:
        ws_prop.append(["COTA EXTRA", float(periodo.cota_extra)])
        ws_prop.append(["VALOR TOTAL COTA", float(periodo.valor_cota_total)])
    ws_prop.append(["VALOR RENDIMENTO LÍQUIDO (APLICAÇÃO)", float(periodo.saldo_anterior_aplicacao)])
    ws_prop.append(["PORQUINHO INTER (FÉRIAS/DÉCIMO)", float(periodo.saldo_anterior_porquinho)])

    ws_prop.column_dimensions['A'].width = 40
    ws_prop.column_dimensions['B'].width = 25

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer


# ---------------------------------------------------------------------------
# GERAÇÃO DE PDF PROFISSIONAL (ReportLab)
# ---------------------------------------------------------------------------
def _desenhar_moldura_prestacao(canv, doc):
    """
    Desenha barra institucional superior e rodapé paginado no Relatório de Prestação de Contas.
    """
    canv.saveState()
    largura, altura = A4

    canv.setFillColor(colors.HexColor("#0F172A"))
    canv.rect(0, altura - 4.5 * mm, largura, 4.5 * mm, stroke=0, fill=1)
    canv.setFillColor(colors.HexColor("#0F766E"))
    canv.rect(0, altura - 5.6 * mm, largura, 1.1 * mm, stroke=0, fill=1)

    y_rodape = 0.95 * cm
    canv.setStrokeColor(colors.HexColor("#E2E8F0"))
    canv.setLineWidth(0.6)
    canv.line(1.3 * cm, y_rodape + 3.2 * mm, largura - 1.3 * cm, y_rodape + 3.2 * mm)

    canv.setFont("Helvetica", 7.5)
    canv.setFillColor(colors.HexColor("#64748B"))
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
        textColor=colors.HexColor("#64748B"),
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
        textColor=colors.HexColor("#64748B"),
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
    partes_end = [p for p in [condo.endereco, f"nº {condo.numero}" if condo.numero else ""] if p]
    endereco_str = ", ".join(partes_end)
    if condo.bairro:
        endereco_str += f" – {condo.bairro}"
    if condo.cidade:
        uf_part = f"/{condo.uf}" if condo.uf else ""
        endereco_str += f" - {condo.cidade}{uf_part}"

    bloco_esq = [Paragraph(condo.nome.upper(), style_condo_title)]
    if endereco_str:
        bloco_esq.append(Paragraph(endereco_str, style_condo_sub))
    if condo.cnpj:
        bloco_esq.append(Paragraph(f"CNPJ: <b>{condo.cnpj}</b>", style_condo_sub))

    status_map = {
        "ABERTO": "EM ELABORAÇÃO",
        "FECHADO": "FECHADO",
        "PUBLICADO": "PUBLICADO OFICIAL",
    }
    bloco_dir = [
        Paragraph("COMPETÊNCIA / REFERÊNCIA", style_badge_lbl),
        Paragraph(periodo.mes_referencia_rotulo, style_badge_val),
        Spacer(1, 2),
        Paragraph("SITUAÇÃO", style_badge_lbl),
        Paragraph(status_map.get(periodo.status, periodo.status), style_condo_sub),
    ]
    bloco_dir[-1] = Paragraph(
        f"<para align='right'><b>{status_map.get(periodo.status, periodo.status)}</b></para>",
        style_condo_sub,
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
                [Paragraph("SALDO FINAL MÊS", style_kpi_lbl), Paragraph(f_curr(totais["saldo_mes"]), ParagraphStyle("KpiSaldo", parent=style_kpi_val, textColor=colors.HexColor("#1E3A8A")))],
            ],
        ],
        colWidths=[4.6 * cm, 4.6 * cm, 4.6 * cm, 4.6 * cm],
    )
    resumo_strip.setStyle(
        TableStyle(
            [
                ("SPAN", (0, 0), (3, 0)),
                ("BACKGROUND", (0, 0), (3, 0), colors.HexColor("#0F172A")),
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
    def criar_bloco(titulo, itens, cor_fundo="#1E3A8A", cor_total_bg="#F1F5F9"):
        data = [
            [
                Paragraph(titulo, style_section),
                Paragraph("VALOR (R$)", ParagraphStyle("HVal", parent=style_section, alignment=2)),
            ]
        ]
        bold_rows = []
        for idx, (rotulo, valor, is_bold) in enumerate(itens, start=1):
            st_r = style_item_bold if is_bold else style_item
            st_v = style_val_bold if is_bold else style_val
            data.append([Paragraph(rotulo or "—", st_r), Paragraph(f_curr(valor), st_v)])
            if is_bold:
                bold_rows.append(idx)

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
            t_style.append(("BACKGROUND", (0, r_idx), (-1, r_idx), colors.HexColor(cor_total_bg)))
            t_style.append(("LINEABOVE", (0, r_idx), (-1, r_idx), 0.7, colors.HexColor("#94A3B8")))
        t.setStyle(TableStyle(t_style))
        return t

    # 3. RECEITAS
    itens_receitas = [
        (
            f"COTAS – REFERENTES AO MÊS DE {periodo.mes_referencia_rotulo} COM VENC. EM {periodo.data_vencimento.strftime('%d/%m/%Y')}",
            totais["total_cotas_regulares"],
            False,
        ),
    ]
    extras_atraso = periodo.receitas_extras.filter(
        tipo__in=[
            ReceitaExtra.TipoReceitaExtra.JUROS_MULTA,
            ReceitaExtra.TipoReceitaExtra.COTA_ATRASADA,
            ReceitaExtra.TipoReceitaExtra.ALUGUEL_VAGA,
            ReceitaExtra.TipoReceitaExtra.OUTRO,
        ]
    )
    val_extras_atraso = sum((e.valor for e in extras_atraso), Decimal("0.00"))
    itens_receitas.append(
        ("COTAS – (RECEBIMENTO EM ATRASO / ACORDO / ANTECIPAÇÃO / OUTROS)", val_extras_atraso, False)
    )

    cdb_extras = periodo.receitas_extras.filter(tipo=ReceitaExtra.TipoReceitaExtra.RENDIMENTO_CDB)
    val_cdb = sum((e.valor for e in cdb_extras), Decimal("0.00"))
    itens_receitas.append(("RENDIMENTO INVESTIMENTO CDB", val_cdb, False))
    itens_receitas.append(("TOTAL DAS RECEITAS", totais["total_receitas"], True))

    elements.append(criar_bloco("1. RECEITAS DO PERÍODO", itens_receitas, cor_fundo="#0F766E", cor_total_bg="#ECFDF5"))
    elements.append(Spacer(1, 7))

    # 4. DESPESAS FIXAS
    itens_fixas = [(d.descricao, d.valor, False) for d in periodo.despesas.filter(tipo=Despesa.TipoDespesa.FIXA)]
    if not itens_fixas:
        itens_fixas.append(("Sem lançamentos de despesas fixas no período", Decimal("0.00"), False))
    itens_fixas.append(("TOTAL DAS DESPESAS FIXAS", totais["total_despesas_fixas"], True))
    elements.append(criar_bloco("2. DESPESAS FIXAS", itens_fixas, cor_fundo="#1E3A8A", cor_total_bg="#EFF6FF"))
    elements.append(Spacer(1, 7))

    # 5. DESPESAS VARIÁVEIS
    itens_var = [(d.descricao, d.valor, False) for d in periodo.despesas.filter(tipo=Despesa.TipoDespesa.VARIAVEL)]
    if not itens_var:
        itens_var.append(("Sem lançamentos de despesas variáveis no período", Decimal("0.00"), False))
    itens_var.append(("TOTAL DAS DESPESAS VARIÁVEIS", totais["total_despesas_variaveis"], True))
    elements.append(criar_bloco("3. DESPESAS VARIÁVEIS", itens_var, cor_fundo="#334155", cor_total_bg="#F1F5F9"))
    elements.append(Spacer(1, 7))

    # 6. RESULTADO E CONCILIAÇÃO BANCÁRIA
    saldos_contas_qs = list(periodo.saldos_contas.select_related("conta").all())
    itens_res = []
    if saldos_contas_qs:
        for sc in saldos_contas_qs:
            nome_conta = (sc.conta.descricao or f"{sc.conta.banco_nome} ({sc.conta.get_tipo_conta_display()})").upper()
            itens_res.append((f"SALDO ANTERIOR – {nome_conta}", sc.saldo_anterior, False))
    else:
        itens_res.extend(
            [
                ("SALDO ANTERIOR INTER (CONTA CORRENTE)", totais["saldo_anterior_cc"], False),
                ("SALDO ANTERIOR INTER (APLICAÇÃO CDB)", totais["saldo_anterior_aplicacao"], False),
                ("SALDO PORQUINHO (FÉRIAS/13º)", totais["saldo_anterior_porquinho"], False),
            ]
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
            (f"TOTAL DO SALDO BANCÁRIO CONCILIADO EM {data_ref_banco}", totais["total_saldo_bancario"], True),
        ]
    )
    elements.append(
        criar_bloco("4. RESULTADO E CONCILIAÇÃO BANCÁRIA", itens_res, cor_fundo="#0F172A", cor_total_bg="#E2E8F0")
    )
    elements.append(Spacer(1, 9))

    # 7. Quadro de Observação Contábil e Assinatura
    obs_style = ParagraphStyle(
        "ObsStyle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#334155"),
    )
    obs_card = Table(
        [[Paragraph(f"<b>NOTA DE CONCILIAÇÃO:</b> {totais['observacao_diferenca']}", obs_style)]],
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

    cidade_uf = f"{condo.cidade}/{condo.uf}" if (condo.cidade and condo.uf) else (condo.cidade or "Fortaleza/CE")
    data_ass_str = (
        periodo.data_assinatura.strftime("%d/%m/%Y")
        if periodo.data_assinatura
        else timezone.now().strftime("%d/%m/%Y")
    )
    sindico_nome = periodo.sindico_nome or "Administração do Condomínio"
    sindico_cpf_linha = f"CPF: {periodo.sindico_cpf}" if periodo.sindico_cpf else ""

    assinatura_data = [
        ["", f"{cidade_uf}, {data_ass_str}"],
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
    elements.append(KeepTogether([obs_card, Spacer(1, 14), t_ass]))

    doc.build(elements, onFirstPage=_desenhar_moldura_prestacao, onLaterPages=_desenhar_moldura_prestacao)
    buffer.seek(0)
    return buffer
