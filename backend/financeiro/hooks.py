"""Adaptadores do app financeiro registrados no core via core.integrations."""

import logging
from datetime import date

from financeiro.models import PeriodoPrestacao, ReceitaCota
from financeiro.services import calcular_totais_periodo

logger = logging.getLogger(__name__)


def obter_resumo_ultima_prestacao_adapter(*, condos, pode_ver_nao_publicada: bool):
    """Monta o resumo da ultima prestacao de contas visivel para o usuario."""
    try:
        periodos_qs = PeriodoPrestacao.objects.select_related("condominio").all()
        if condos is not None:
            periodos_qs = periodos_qs.filter(condominio_id__in=condos)

        # Gestores (Síndico e Subsíndico) visualizam períodos em qualquer status; demais apenas PUBLICADA
        if not pode_ver_nao_publicada:
            periodos_qs = periodos_qs.filter(status=PeriodoPrestacao.StatusPeriodo.PUBLICADO)

        p = periodos_qs.order_by("-data_inicio_prestacao").first()
        if not p:
            return None

        t = calcular_totais_periodo(p)
        return {
            "id": p.id,
            "condominio_id": p.condominio.id,
            "condominio_nome": p.condominio.nome,
            "mes_referencia_rotulo": p.mes_referencia_rotulo,
            "status": p.status,
            "data_inicio_prestacao": p.data_inicio_prestacao,
            "data_fim_prestacao": p.data_fim_prestacao,
            "data_vencimento": p.data_vencimento,
            "data_assinatura": p.data_assinatura,
            "sindico_nome": p.sindico_nome,
            "valor_cota_padrao": float(p.valor_cota_padrao),
            "cota_extra": float(p.cota_extra) if p.cota_extra else None,
            "valor_cota_total": float(p.valor_cota_total),
            "totais": {
                "total_receitas": float(t["total_receitas"]),
                "total_cotas_regulares": float(t["total_cotas_regulares"]),
                "total_receitas_extras": float(t["total_receitas_extras"]),
                "total_despesas": float(t["total_despesas"]),
                "total_despesas_fixas": float(t["total_despesas_fixas"]),
                "total_despesas_variaveis": float(t["total_despesas_variaveis"]),
                "saldo_mes": float(t["saldo_mes"]),
                "total_saldo_bancario": float(t["total_saldo_bancario"]),
                "diferenca_saldo": float(t["diferenca_saldo"]),
                "observacao_diferenca": t.get("observacao_diferenca", ""),
            },
            "cotas_pagas": p.cotas.filter(data_pagamento__isnull=False, isento=False).count() if pode_ver_nao_publicada else None,
            "cotas_pendentes": p.cotas.filter(data_pagamento__isnull=True, isento=False).count() if pode_ver_nao_publicada else None,
            "cotas_isentas": p.cotas.filter(isento=True).count() if pode_ver_nao_publicada else None,
            "cotas_total": p.cotas.filter(isento=False).count() if pode_ver_nao_publicada else None,
            "unidades_total": p.cotas.count() if pode_ver_nao_publicada else None,
        }
    except Exception:
        logger.exception("Falha ao montar ultima_prestacao no dashboard")
        return None


def unidade_possui_inadimplencia_adapter(unidade) -> bool:
    """Verifica se a unidade possui cota vencida e nao paga/isentada/em acordo."""
    try:
        hoje = date.today()
        return ReceitaCota.objects.filter(
            unidade=unidade,
            isento=False,
            data_pagamento__isnull=True,
            data_vencimento__lt=hoje,
        ).exclude(
            status__in=[
                ReceitaCota.StatusCota.PAGO,
                ReceitaCota.StatusCota.ISENTO,
                ReceitaCota.StatusCota.ACORDO,
            ]
        ).exists()
    except Exception:
        logger.warning(
            "Falha ao verificar inadimplencia da unidade %s",
            getattr(unidade, "id", None),
            exc_info=True,
        )
        return False
