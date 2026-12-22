import io
import logging
from decimal import Decimal
from xml.sax.saxutils import escape as xml_escape
from django.utils import timezone
from django.db import transaction
from django.db.models import Sum, DecimalField
from django.db.models.functions import Coalesce
from django.core.exceptions import ValidationError
from openpyxl import Workbook
from .exceptions import ConflitoEstadoFinanceiroError
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm, mm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

from .models import PeriodoPrestacao, ReceitaCota, ReceitaExtra, Despesa, SaldoPeriodo, AuditLog, PeriodoSaldoConta

logger = logging.getLogger(__name__)


def formatar_endereco_condominio(condo) -> str:
    """Monta o endereço completo do condomínio em uma linha, ignorando campos vazios."""
    partes = [condo.endereco, f"nº {condo.numero}" if condo.numero else ""]
    endereco = ", ".join(p for p in partes if p)
    if condo.bairro:
        endereco = f"{endereco} – {condo.bairro}" if endereco else condo.bairro
    if condo.cidade:
        cidade_uf = f"{condo.cidade}/{condo.uf}" if condo.uf else condo.cidade
        endereco = f"{endereco} - {cidade_uf}" if endereco else cidade_uf
    return endereco


def formatar_cidade_uf_condominio(condo) -> str:
    """Retorna 'Cidade/UF' quando ambos existem, senão apenas a cidade."""
    if condo.cidade and condo.uf:
        return f"{condo.cidade}/{condo.uf}"
    return (condo.cidade or "").strip()


def calcular_totais_periodo(periodo: PeriodoPrestacao):
    """
    Executa o cálculo preciso e reproduzível das regras da planilha.
    Retorna um dicionário com todos os valores totalizados.
    """
    # 1. Cotas Regulares: soma das cotas pagas no período (exclui isentos de condomínio)
    money = DecimalField(max_digits=18, decimal_places=2)
    total_cotas_regulares = periodo.cotas.filter(data_pagamento__isnull=False, isento=False).aggregate(
        total=Coalesce(Sum(Coalesce("cota", "valor_titulo")), Decimal("0.00"), output_field=money)
    )["total"]

    # 2. Receitas Extras (Juros/Multas, Aluguel Vaga, CDB, Atrasos)
    total_receitas_extras = periodo.receitas_extras.aggregate(
        total=Coalesce(Sum("valor"), Decimal("0.00"), output_field=money)
    )["total"]

    total_rendimento_cdb = periodo.receitas_extras.filter(
        tipo=ReceitaExtra.TipoReceitaExtra.RENDIMENTO_CDB
    ).aggregate(
        total=Coalesce(Sum("valor"), Decimal("0.00"), output_field=money)
    )["total"].quantize(Decimal("0.01"))
    total_receitas_extras_sem_cdb = (total_receitas_extras - total_rendimento_cdb).quantize(Decimal("0.01"))

    total_receitas = total_cotas_regulares + total_receitas_extras

    # 3. Despesas Fixas e Variáveis
    despesas_totais = periodo.despesas.values("tipo").annotate(total=Coalesce(Sum("valor"), Decimal("0.00"), output_field=money))
    despesas_por_tipo = {row["tipo"]: row["total"] for row in despesas_totais}
    total_despesas_fixas = despesas_por_tipo.get(Despesa.TipoDespesa.FIXA, Decimal("0.00"))
    total_despesas_variaveis = despesas_por_tipo.get(Despesa.TipoDespesa.VARIAVEL, Decimal("0.00"))

    total_despesas = total_despesas_fixas + total_despesas_variaveis

    # 4. Saldos Anteriores (Mestre-Detalhe ou legado)
    cache = getattr(periodo, "_prefetched_objects_cache", {})
    saldos_contas_qs = list(periodo.saldos_contas.all()) if "saldos_contas" in cache else list(periodo.saldos_contas.select_related("conta").all())
    if saldos_contas_qs:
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

    # Observação automática da diferença entre SALDO MÊS e TOTAL DO SALDO BANCÁRIO
    # temporariamente desabilitada até a revisão da regra de cálculo.
    # Quando não há observação calculada, preserva a observação manual do período
    # para que Tela, PDF e Fechamento exibam o mesmo texto.
    observacao_diferenca = ""
    observacao_diferenca = observacao_diferenca or (getattr(periodo, "observacao_diferenca", None) or "").strip()

    return {
        "total_cotas_regulares": total_cotas_regulares.quantize(Decimal("0.01")),
        "total_receitas_extras": total_receitas_extras.quantize(Decimal("0.01")),
        "total_rendimento_cdb": total_rendimento_cdb,
        "total_receitas_extras_sem_cdb": total_receitas_extras_sem_cdb,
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


def calcular_totais_periodos_em_lote(periodos):
    periodos = list(periodos)
    if not periodos:
        return {}
    ids = [p.id for p in periodos]
    money = DecimalField(max_digits=18, decimal_places=2)
    cotas = dict(ReceitaCota.objects.filter(periodo_id__in=ids, data_pagamento__isnull=False, isento=False)
        .values("periodo_id").annotate(total=Coalesce(Sum(Coalesce("cota", "valor_titulo")), Decimal("0.00"), output_field=money)).values_list("periodo_id", "total"))
    extras = dict(ReceitaExtra.objects.filter(periodo_id__in=ids).values("periodo_id")
        .annotate(total=Coalesce(Sum("valor"), Decimal("0.00"), output_field=money)).values_list("periodo_id", "total"))
    extras_cdb = dict(ReceitaExtra.objects.filter(periodo_id__in=ids, tipo=ReceitaExtra.TipoReceitaExtra.RENDIMENTO_CDB).values("periodo_id")
        .annotate(total=Coalesce(Sum("valor"), Decimal("0.00"), output_field=money)).values_list("periodo_id", "total"))
    despesas = {}
    for row in Despesa.objects.filter(periodo_id__in=ids).values("periodo_id", "tipo").annotate(total=Coalesce(Sum("valor"), Decimal("0.00"), output_field=money)):
        despesas[(row["periodo_id"], row["tipo"])] = row["total"]
    saldos = {p.id: list(p.saldos_contas.all()) for p in periodos if "saldos_contas" in getattr(p, "_prefetched_objects_cache", {})}
    missing = [p.id for p in periodos if p.id not in saldos]
    if missing:
        for saldo in PeriodoSaldoConta.objects.filter(periodo_id__in=missing).select_related("conta"):
            saldos.setdefault(saldo.periodo_id, []).append(saldo)
    result = {}
    for p in periodos:
        tf = despesas.get((p.id, Despesa.TipoDespesa.FIXA), Decimal("0.00"))
        tv = despesas.get((p.id, Despesa.TipoDespesa.VARIAVEL), Decimal("0.00"))
        tc = cotas.get(p.id, Decimal("0.00")); te = extras.get(p.id, Decimal("0.00"))
        te_cdb = extras_cdb.get(p.id, Decimal("0.00")).quantize(Decimal("0.01"))
        te_sem_cdb = (te - te_cdb).quantize(Decimal("0.01"))
        scs = saldos.get(p.id, [])
        if scs:
            ant = sum((Decimal(str(s.saldo_anterior)) for s in scs), Decimal("0.00"))
            banc = sum((Decimal(str(s.saldo_final)) for s in scs), Decimal("0.00"))
            cc = sum((Decimal(str(s.saldo_anterior)) for s in scs if s.conta.tipo_conta == "CORRENTE"), Decimal("0.00"))
            apl = sum((Decimal(str(s.saldo_anterior)) for s in scs if s.conta.tipo_conta == "APLICACAO"), Decimal("0.00"))
            por = sum((Decimal(str(s.saldo_anterior)) for s in scs if s.conta.tipo_conta in ["RESERVA", "POUPANCA"]), Decimal("0.00"))
        else:
            cc, apl, por = (Decimal(str(getattr(p, a))) for a in ("saldo_anterior_cc", "saldo_anterior_aplicacao", "saldo_anterior_porquinho"))
            ant = cc + apl + por; banc = Decimal(str(p.total_saldo_bancario))
        rec = tc + te; td = tf + tv; subtotal = ant + rec; mes = subtotal - td; dif = mes - banc
        padrao = Decimal(str(p.valor_cota_total)); cotas_dif = round(abs(dif) / padrao, 2) if padrao > Decimal("0.00") else Decimal("0.00")
        result[p.id] = {"total_cotas_regulares": tc.quantize(Decimal("0.01")), "total_receitas_extras": te.quantize(Decimal("0.01")), "total_rendimento_cdb": te_cdb, "total_receitas_extras_sem_cdb": te_sem_cdb, "total_receitas": rec.quantize(Decimal("0.01")), "total_despesas_fixas": tf.quantize(Decimal("0.01")), "total_despesas_variaveis": tv.quantize(Decimal("0.01")), "total_despesas": td.quantize(Decimal("0.01")), "saldo_anterior_cc": cc.quantize(Decimal("0.01")), "saldo_anterior_aplicacao": apl.quantize(Decimal("0.01")), "saldo_anterior_porquinho": por.quantize(Decimal("0.01")), "saldo_anterior_total": ant.quantize(Decimal("0.01")), "subtotal": subtotal.quantize(Decimal("0.01")), "saldo_mes": mes.quantize(Decimal("0.01")), "total_saldo_bancario": banc.quantize(Decimal("0.01")), "diferenca_saldo": dif.quantize(Decimal("0.01")), "diferenca_em_cotas": Decimal(str(cotas_dif)).quantize(Decimal("0.01")), "observacao_diferenca": (getattr(p, "observacao_diferenca", None) or "").strip()}
    return result


@transaction.atomic
def fechar_periodo_prestacao(periodo: PeriodoPrestacao, usuario=None):
    """
    Fecha o período de prestação, gerando o snapshot imutável.
    """
    if periodo.status in [PeriodoPrestacao.StatusPeriodo.FECHADO, PeriodoPrestacao.StatusPeriodo.PUBLICADO]:
        raise ConflitoEstadoFinanceiroError("Este período já se encontra fechado ou publicado.")

    totais = calcular_totais_periodo(periodo)
    saldos_contas_snapshot = [
        {
            "conta_id": saldo.conta_id,
            "banco_nome": saldo.conta.banco_nome,
            "descricao": saldo.conta.descricao,
            "tipo_conta": saldo.conta.tipo_conta,
            "saldo_anterior": f"{Decimal(str(saldo.saldo_anterior)):.2f}",
            "saldo_final": f"{Decimal(str(saldo.saldo_final)):.2f}",
        }
        for saldo in periodo.saldos_contas.select_related("conta").all()
    ]
    agora = timezone.now()

    campos_update = {
        "status": PeriodoPrestacao.StatusPeriodo.FECHADO,
        "fechado_em": agora,
        "fechado_por": usuario if (usuario and usuario.is_authenticated) else None,
        "updated_at": agora,
    }
    # Só sobrescreve a observação do período quando o cálculo produziu um valor
    # não-vazio, preservando uma observação manual já preenchida.
    if totais["observacao_diferenca"]:
        campos_update["observacao_diferenca"] = totais["observacao_diferenca"]

    updated = PeriodoPrestacao.objects.filter(
        pk=periodo.pk,
        status=PeriodoPrestacao.StatusPeriodo.ABERTO,
    ).update(**campos_update)
    if updated != 1:
        raise ConflitoEstadoFinanceiroError("Este período já foi fechado ou publicado por outra requisição.")
    periodo.refresh_from_db()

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
            "saldos_contas_snapshot": saldos_contas_snapshot,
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
    ws_prop.append(["VALOR RENDIMENTO LÍQUIDO (APLICAÇÃO)", float(totais["saldo_anterior_aplicacao"])])
    ws_prop.append(["PORQUINHO INTER (FÉRIAS/DÉCIMO)", float(totais["saldo_anterior_porquinho"])])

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
        ("COTAS – (RECEBIMENTO EM ATRASO / ACORDO / ANTECIPAÇÃO / OUTROS)", totais["total_receitas_extras_sem_cdb"], False)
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


# ---------------------------------------------------------------------------
# ENVIO DA PRESTAÇÃO DE CONTAS POR E-MAIL PARA TODOS OS CONDÔMINOS
# ---------------------------------------------------------------------------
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
