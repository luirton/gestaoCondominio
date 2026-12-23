"""Ciclo de vida do per?odo de presta??o: fechamento e gera??o de cotas."""

from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from ..exceptions import ConflitoEstadoFinanceiroError
from ..models import AuditLog, PeriodoPrestacao, ReceitaCota, SaldoPeriodo
from .calculos import calcular_totais_periodo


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
