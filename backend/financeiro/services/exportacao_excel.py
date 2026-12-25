"""Exporta??o da presta??o de contas em Excel (.xlsx)."""

import io
from decimal import Decimal

from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from ..models import Despesa, PeriodoPrestacao, ReceitaExtra
from .calculos import calcular_totais_periodo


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
    if periodo.condominio.cnpj:
        ws_prestacao.append([f"CNPJ: {periodo.condominio.cnpj}"])
    else:
        ws_prestacao.append([])
    ws_prestacao.append([])
    ws_prestacao.append([f"PRESTAÇÃO DE CONTAS DO PERÍODO DE {periodo.data_inicio_prestacao.strftime('%d/%m/%Y')} A {periodo.data_fim_prestacao.strftime('%d/%m/%Y')}"])
    ws_prestacao.append([])

    # Receitas
    ws_prestacao.append(["RECEITAS", "VALOR (R$)"])
    ws_prestacao.append([f"COTAS – REFERENTES AO MÊS DE {periodo.mes_referencia_rotulo} COM VENC. EM {periodo.data_vencimento.strftime('%d/%m/%Y')}", float(totais["total_cotas_regulares"])])
    
    # Extras agrupados (fonte única de verdade via totais)
    ws_prestacao.append(["COTAS – (RECEBIMENTO EM ATRASO / ACORDO / OUTROS)", float(totais["total_receitas_extras_sem_cdb"])])
    ws_prestacao.append(["RENDIMENTO INVESTIMENTO CDB", float(totais["total_rendimento_cdb"])])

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
    if totais["total_aluguel_vaga_antecipada"] > Decimal("0.00"):
        ws_prestacao.append([
            f"ALUGUEL DE VAGAS ANTECIPADAS ({totais['qtd_aluguel_vaga_antecipada']} UN.) (+)",
            float(totais["total_aluguel_vaga_antecipada"]),
        ])
    if totais["total_cotas_antecipadas"] > Decimal("0.00"):
        ws_prestacao.append([
            f"COTAS ANTECIPADAS ({totais['qtd_cotas_antecipadas']} UN.) (+)",
            float(totais["total_cotas_antecipadas"]),
        ])
    data_saldo_str = periodo.data_saldo_bancario.strftime('%d/%m/%Y') if periodo.data_saldo_bancario else periodo.data_fim_prestacao.strftime('%d/%m/%Y')
    ws_prestacao.append([f"TOTAL DO SALDO BANCÁRIO CONCILIADO EM {data_saldo_str}", float(totais["total_saldo_conciliado"])])
    ws_prestacao.append([])
    if totais.get("observacao_diferenca"):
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

    # Receitas extras do mês (exclui antecipações) no final da aba pagamentos
    for extra in periodo.receitas_extras.exclude(tipo__in=ReceitaExtra.TIPOS_ANTECIPACAO):
        ws_pagamentos.append([extra.descricao, "", "", "", "", float(extra.valor)])
    ws_pagamentos.append(["TOTAL OUTRAS RECEITAS", "", "", "", "", float(totais["total_receitas_extras"])])

    antecipacoes = list(
        periodo.receitas_extras.filter(tipo__in=ReceitaExtra.TIPOS_ANTECIPACAO).select_related("unidade")
    )
    if antecipacoes:
        ws_pagamentos.append([])
        ws_pagamentos.append(["ANTECIPAÇÕES (CONCILIAÇÃO BANCÁRIA)", "TIPO", "UNIDADE", "", "", "VALOR (R$)"])
        for a in antecipacoes:
            ws_pagamentos.append([
                a.descricao,
                a.get_tipo_display(),
                a.unidade.identificador if a.unidade else "",
                "",
                "",
                float(a.valor),
            ])
        ws_pagamentos.append(["TOTAL ANTECIPAÇÕES", "", "", "", "", float(totais["total_antecipacoes"])])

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
    ws_prop.append(["VALOR RENDIMENTO LÍQUIDO (APLICAÇÃO)", float(totais["saldo_anterior_aplicacao"])])
    ws_prop.append(["PORQUINHO INTER (FÉRIAS/DÉCIMO)", float(totais["saldo_anterior_porquinho"])])

    ws_prop.column_dimensions['A'].width = 40
    ws_prop.column_dimensions['B'].width = 25

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer
