"""Par?metros OpenAPI e snapshots compartilhados das views de cobran?a."""

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter


# Parâmetros OpenAPI reutilizados pelas views deste módulo.
_CONDOMINIO_PARAMETROS = [
    OpenApiParameter(
        name="condominio",
        type=OpenApiTypes.INT,
        location=OpenApiParameter.QUERY,
        required=False,
        description="ID do condomínio consultado (alternativa ao cabeçalho X-Condominio-Id).",
    ),
    OpenApiParameter(
        name="X-Condominio-Id",
        type=OpenApiTypes.INT,
        location=OpenApiParameter.HEADER,
        required=False,
        description="ID do condomínio consultado via cabeçalho.",
    ),
]
_DATA_CORTE_PARAMETRO = OpenApiParameter(
    name="data_corte",
    type=OpenApiTypes.DATE,
    location=OpenApiParameter.QUERY,
    required=False,
    description="Data de corte (AAAA-MM-DD) usada no cálculo dos débitos.",
)


def _snapshot_parametro_cobranca(parametro):
    return {
        "data_inicio": parametro.data_inicio,
        "data_fim": parametro.data_fim,
        "tipo_multa": parametro.tipo_multa,
        "valor_multa": parametro.valor_multa,
        "percentual_juros_dia": parametro.percentual_juros_dia,
    }


def _snapshot_acordo(acordo):
    return {
        "cota_id": acordo.cota_id,
        "valor_acordado": acordo.valor_acordado,
        "desconto_juros_multa": acordo.desconto_juros_multa,
        "status": acordo.status,
    }
