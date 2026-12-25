"""C?lculos e formata??o de totais de presta??o de contas."""

from decimal import Decimal

from django.db.models import Count, DecimalField, Sum
from django.db.models.functions import Coalesce

from ..models import Despesa, PeriodoPrestacao, PeriodoSaldoConta, ReceitaCota, ReceitaExtra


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

    # 2. Receitas Extras do mês (exclui antecipações) e Antecipações (1 query agregada por tipo)
    tipos_antecipacao = set(ReceitaExtra.TIPOS_ANTECIPACAO)
    receitas_extras_por_tipo = {
        row["tipo"]: (row["total"], int(row["qtd"]))
        for row in periodo.receitas_extras.values("tipo")
        .order_by()
        .annotate(
            total=Coalesce(Sum("valor"), Decimal("0.00"), output_field=money),
            qtd=Count("id"),
        )
    }

    total_receitas_extras = sum(
        (tot for tipo, (tot, _qtd) in receitas_extras_por_tipo.items() if tipo not in tipos_antecipacao),
        Decimal("0.00"),
    )
    total_rendimento_cdb = receitas_extras_por_tipo.get(
        ReceitaExtra.TipoReceitaExtra.RENDIMENTO_CDB,
        (Decimal("0.00"), 0),
    )[0].quantize(Decimal("0.01"))
    total_receitas_extras_sem_cdb = (total_receitas_extras - total_rendimento_cdb).quantize(Decimal("0.01"))

    total_aluguel_vaga_antecipada, qtd_aluguel_vaga_antecipada = receitas_extras_por_tipo.get(
        ReceitaExtra.TipoReceitaExtra.ALUGUEL_VAGA_ANTECIPADA,
        (Decimal("0.00"), 0),
    )
    total_cotas_antecipadas, qtd_cotas_antecipadas = receitas_extras_por_tipo.get(
        ReceitaExtra.TipoReceitaExtra.COTA_ANTECIPADA,
        (Decimal("0.00"), 0),
    )
    total_aluguel_vaga_antecipada = total_aluguel_vaga_antecipada.quantize(Decimal("0.01"))
    total_cotas_antecipadas = total_cotas_antecipadas.quantize(Decimal("0.01"))
    total_antecipacoes = (total_aluguel_vaga_antecipada + total_cotas_antecipadas).quantize(Decimal("0.01"))

    total_receitas = total_cotas_regulares + total_receitas_extras

    # 3. Despesas Fixas e Variáveis
    despesas_totais = periodo.despesas.values("tipo").order_by().annotate(
        total=Coalesce(Sum("valor"), Decimal("0.00"), output_field=money)
    )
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

    # 6. Conferência de Saldo Bancário Conciliado e Diferença
    total_saldo_conciliado = (saldo_mes + total_antecipacoes).quantize(Decimal("0.01"))
    diferenca_saldo = (total_saldo_conciliado - total_saldo_bancario).quantize(Decimal("0.01"))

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
        "total_aluguel_vaga_antecipada": total_aluguel_vaga_antecipada,
        "total_cotas_antecipadas": total_cotas_antecipadas,
        "total_antecipacoes": total_antecipacoes,
        "qtd_aluguel_vaga_antecipada": qtd_aluguel_vaga_antecipada,
        "qtd_cotas_antecipadas": qtd_cotas_antecipadas,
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
        "total_saldo_conciliado": total_saldo_conciliado,
        "total_saldo_bancario": total_saldo_bancario.quantize(Decimal("0.01")),
        "diferenca_saldo": diferenca_saldo,
        "diferenca_em_cotas": Decimal(str(diferenca_em_cotas)).quantize(Decimal("0.01")),
        "observacao_diferenca": observacao_diferenca,
    }


def calcular_totais_periodos_em_lote(periodos):
    periodos = list(periodos)
    if not periodos:
        return {}
    ids = [p.id for p in periodos]
    money = DecimalField(max_digits=18, decimal_places=2)
    tipos_antecipacao = set(ReceitaExtra.TIPOS_ANTECIPACAO)
    cotas = dict(
        ReceitaCota.objects.filter(periodo_id__in=ids, data_pagamento__isnull=False, isento=False)
        .values("periodo_id")
        .order_by()
        .annotate(total=Coalesce(Sum(Coalesce("cota", "valor_titulo")), Decimal("0.00"), output_field=money))
        .values_list("periodo_id", "total")
    )
    receitas_extras_por_periodo = {}
    for row in (
        ReceitaExtra.objects.filter(periodo_id__in=ids)
        .values("periodo_id", "tipo")
        .order_by()
        .annotate(
            total=Coalesce(Sum("valor"), Decimal("0.00"), output_field=money),
            qtd=Count("id"),
        )
    ):
        receitas_extras_por_periodo.setdefault(row["periodo_id"], {})[row["tipo"]] = (
            row["total"],
            int(row["qtd"]),
        )
    despesas = {}
    for row in (
        Despesa.objects.filter(periodo_id__in=ids)
        .values("periodo_id", "tipo")
        .order_by()
        .annotate(total=Coalesce(Sum("valor"), Decimal("0.00"), output_field=money))
    ):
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
        tc = cotas.get(p.id, Decimal("0.00"))
        por_tipo = receitas_extras_por_periodo.get(p.id, {})
        te = sum(
            (tot for tipo, (tot, _qtd) in por_tipo.items() if tipo not in tipos_antecipacao),
            Decimal("0.00"),
        )
        te_cdb = por_tipo.get(ReceitaExtra.TipoReceitaExtra.RENDIMENTO_CDB, (Decimal("0.00"), 0))[0].quantize(Decimal("0.01"))
        te_sem_cdb = (te - te_cdb).quantize(Decimal("0.01"))
        tot_vaga_ant, qtd_vaga_ant = por_tipo.get(
            ReceitaExtra.TipoReceitaExtra.ALUGUEL_VAGA_ANTECIPADA,
            (Decimal("0.00"), 0),
        )
        tot_cota_ant, qtd_cota_ant = por_tipo.get(
            ReceitaExtra.TipoReceitaExtra.COTA_ANTECIPADA,
            (Decimal("0.00"), 0),
        )
        tot_vaga_ant = tot_vaga_ant.quantize(Decimal("0.01"))
        tot_cota_ant = tot_cota_ant.quantize(Decimal("0.01"))
        tot_antecipacoes = (tot_vaga_ant + tot_cota_ant).quantize(Decimal("0.01"))
        scs = saldos.get(p.id, [])
        if scs:
            ant = sum((Decimal(str(s.saldo_anterior)) for s in scs), Decimal("0.00"))
            banc = sum((Decimal(str(s.saldo_final)) for s in scs), Decimal("0.00"))
            cc = sum((Decimal(str(s.saldo_anterior)) for s in scs if s.conta.tipo_conta == "CORRENTE"), Decimal("0.00"))
            apl = sum((Decimal(str(s.saldo_anterior)) for s in scs if s.conta.tipo_conta == "APLICACAO"), Decimal("0.00"))
            por = sum((Decimal(str(s.saldo_anterior)) for s in scs if s.conta.tipo_conta in ["RESERVA", "POUPANCA"]), Decimal("0.00"))
        else:
            cc, apl, por = (Decimal(str(getattr(p, a))) for a in ("saldo_anterior_cc", "saldo_anterior_aplicacao", "saldo_anterior_porquinho"))
            ant = cc + apl + por
            banc = Decimal(str(p.total_saldo_bancario))
        rec = tc + te
        td = tf + tv
        subtotal = ant + rec
        mes = subtotal - td
        conciliado = (mes + tot_antecipacoes).quantize(Decimal("0.01"))
        dif = (conciliado - banc).quantize(Decimal("0.01"))
        padrao = Decimal(str(p.valor_cota_total))
        cotas_dif = round(abs(dif) / padrao, 2) if padrao > Decimal("0.00") else Decimal("0.00")
        result[p.id] = {
            "total_cotas_regulares": tc.quantize(Decimal("0.01")),
            "total_receitas_extras": te.quantize(Decimal("0.01")),
            "total_rendimento_cdb": te_cdb,
            "total_receitas_extras_sem_cdb": te_sem_cdb,
            "total_aluguel_vaga_antecipada": tot_vaga_ant,
            "total_cotas_antecipadas": tot_cota_ant,
            "total_antecipacoes": tot_antecipacoes,
            "qtd_aluguel_vaga_antecipada": qtd_vaga_ant,
            "qtd_cotas_antecipadas": qtd_cota_ant,
            "total_receitas": rec.quantize(Decimal("0.01")),
            "total_despesas_fixas": tf.quantize(Decimal("0.01")),
            "total_despesas_variaveis": tv.quantize(Decimal("0.01")),
            "total_despesas": td.quantize(Decimal("0.01")),
            "saldo_anterior_cc": cc.quantize(Decimal("0.01")),
            "saldo_anterior_aplicacao": apl.quantize(Decimal("0.01")),
            "saldo_anterior_porquinho": por.quantize(Decimal("0.01")),
            "saldo_anterior_total": ant.quantize(Decimal("0.01")),
            "subtotal": subtotal.quantize(Decimal("0.01")),
            "saldo_mes": mes.quantize(Decimal("0.01")),
            "total_saldo_conciliado": conciliado,
            "total_saldo_bancario": banc.quantize(Decimal("0.01")),
            "diferenca_saldo": dif,
            "diferenca_em_cotas": Decimal(str(cotas_dif)).quantize(Decimal("0.01")),
            "observacao_diferenca": (getattr(p, "observacao_diferenca", None) or "").strip(),
        }
    return result
