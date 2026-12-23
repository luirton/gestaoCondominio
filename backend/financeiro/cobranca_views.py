"""
Fachada de compatibilidade das views de cobran?a.

As implementa??es vivem no pacote `financeiro.cobranca`; este m?dulo mant?m
os imports hist?ricos de `financeiro.cobranca_views` funcionando.
"""

from financeiro.cobranca import (
    AcordoDescontoCotaViewSet,
    BaixaCotaAtrasadaView,
    BaixaCotasAtrasadasLoteView,
    DestinatariosBoletosView,
    DownloadAvisoDebitoConsolidadoPdfView,
    DownloadAvisoDebitoPdfView,
    DownloadAvisosDebitoLotePdfView,
    DownloadCertidaoNadaConstaConsolidadoPdfView,
    DownloadCertidaoNadaConstaPdfView,
    EmitirNadaConstaConsolidadoMoradorView,
    EmitirNadaConstaView,
    EnviarBoletosLoteView,
    EnviarEmailCobrancaView,
    EnviarEmailsCobrancaLoteView,
    HistoricoNotificacaoCobrancaViewSet,
    InadimplenciaConsolidadaMoradorView,
    InadimplenciaGeralView,
    InadimplenciaUnidadeView,
    ParametroCobrancaViewSet,
    PrepararLinksWhatsAppBoletosView,
    PublicoDownloadAvisoDebitoPdfView,
    PublicoDownloadBoletoPdfView,
)
from financeiro.cobranca._shared import (
    _CONDOMINIO_PARAMETROS,
    _DATA_CORTE_PARAMETRO,
    _snapshot_acordo,
    _snapshot_parametro_cobranca,
)

__all__ = [
    "InadimplenciaGeralView",
    "InadimplenciaUnidadeView",
    "InadimplenciaConsolidadaMoradorView",
    "DownloadAvisoDebitoConsolidadoPdfView",
    "DownloadAvisoDebitoPdfView",
    "EnviarEmailCobrancaView",
    "EnviarEmailsCobrancaLoteView",
    "DownloadAvisosDebitoLotePdfView",
    "DestinatariosBoletosView",
    "EnviarBoletosLoteView",
    "PrepararLinksWhatsAppBoletosView",
    "PublicoDownloadBoletoPdfView",
    "PublicoDownloadAvisoDebitoPdfView",
    "EmitirNadaConstaView",
    "EmitirNadaConstaConsolidadoMoradorView",
    "DownloadCertidaoNadaConstaConsolidadoPdfView",
    "DownloadCertidaoNadaConstaPdfView",
    "BaixaCotaAtrasadaView",
    "BaixaCotasAtrasadasLoteView",
    "ParametroCobrancaViewSet",
    "AcordoDescontoCotaViewSet",
    "HistoricoNotificacaoCobrancaViewSet",
    "_CONDOMINIO_PARAMETROS",
    "_DATA_CORTE_PARAMETRO",
    "_snapshot_parametro_cobranca",
    "_snapshot_acordo",
]
