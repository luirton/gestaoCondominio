"""
Views da API para o Módulo de Inadimplência e Declaração de Nada Consta.
"""

import logging
import uuid
import json
import calendar
import re
from datetime import date
from decimal import Decimal
from django.db import transaction
from django.core import signing
from django.db.models import Q, F
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers, viewsets, permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from rest_framework.decorators import action
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
    inline_serializer,
)

from core.models import Unidade, Condominio, VinculoPessoaUnidade
from core.audit import registrar_auditoria
from core.validators import validate_pdf_uploaded_file, validate_comprovante_file
from core.permissions import (
    CobrancaModulePermission,
    get_request_condominios,
    resolve_request_condominio,
    can_read_financeiro_gestao,
    is_condominio_manager,
)
from financeiro.models import (
    ParametroCobranca,
    AcordoDescontoCota,
    CertidaoNadaConsta,
    HistoricoNotificacaoCobranca,
    ReceitaCota,
    PeriodoPrestacao,
    BoletoTemporarioPublico,
)
from financeiro.serializers import (
    ParametroCobrancaSerializer,
    AcordoDescontoCotaSerializer,
    CertidaoNadaConstaSerializer,
    HistoricoNotificacaoCobrancaSerializer,
    ReceitaCotaSerializer
)
from financeiro.cobranca_services import (
    obter_extrato_inadimplencia_unidade,
    obter_extrato_consolidado_unidades,
    obter_responsaveis_unidade,
    obter_relatorio_geral_inadimplencia,
    obter_sindico_ativo,
    obter_ultima_cota_paga,
    calcular_encargos_cota,
    executar_baixa_cota_atrasada
)
from financeiro.exceptions import ConflitoEstadoFinanceiroError
from financeiro.pdf_services import (
    gerar_pdf_aviso_debito,
    gerar_pdf_avisos_debito_lote,
    gerar_pdf_nada_consta,
    gerar_pdf_nada_consta_lista,
)
from financeiro.email_services import enviar_email_cobranca, enviar_emails_cobranca_lote
from financeiro.boleto_services import obter_destinatarios_boletos, enviar_boletos_lote
from financeiro.whatsapp_services import (
    VALIDADE_PADRAO_DIAS,
    limpar_boletos_publicos_expirados,
    gerar_token_aviso_debito,
    validar_token_aviso_debito,
    criar_ou_atualizar_boleto_temporario,
    _gerar_nome_publico_boleto,
    montar_url_publica_boleto,
    montar_url_publica_aviso_debito,
)

logger = logging.getLogger(__name__)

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


class InadimplenciaGeralView(APIView):
    """
    Retorna o relatório geral de inadimplência do condomínio (Visão Síndico).
    GET /api/financeiro/inadimplencia/
    """
    permission_classes = [permissions.IsAuthenticated, CobrancaModulePermission]

    @extend_schema(
        summary="Relatório geral de inadimplência do condomínio",
        parameters=[*_CONDOMINIO_PARAMETROS, _DATA_CORTE_PARAMETRO],
        responses={
            200: OpenApiTypes.OBJECT,
            403: inline_serializer(
                name="InadimplenciaGeralForbidden",
                fields={"detail": serializers.CharField()},
            ),
        },
    )
    def get(self, request):
        condominio = resolve_request_condominio(request, allow_body=False)
        if not condominio:
            return Response({"detail": "Condomínio não informado ou sem permissão."}, status=status.HTTP_403_FORBIDDEN)

        if not can_read_financeiro_gestao(request.user, request=request, condominio_id=condominio.id):
            return Response({"detail": "Não autorizado."}, status=status.HTTP_403_FORBIDDEN)

        data_corte_param = request.query_params.get("data_corte")
        data_corte = None
        if data_corte_param:
            try:
                data_corte = date.fromisoformat(data_corte_param)
            except ValueError:
                logger.debug("data_corte inválida ignorada: %r", data_corte_param)

        relatorio = obter_relatorio_geral_inadimplencia(condominio, data_corte=data_corte)
        for dev in relatorio.get("devedores", []):
            uid = dev.get("unidade", {}).get("id")
            if uid:
                tk = gerar_token_aviso_debito(unidade_id=uid, condominio_id=condominio.id)
                dev["aviso_debito_public_url"] = montar_url_publica_aviso_debito(tk, request=request)
                dev["aviso_debito_token"] = tk
        return Response(relatorio)


class InadimplenciaUnidadeView(APIView):
    """
    Retorna o extrato de débitos detalhado da unidade com cálculos de juros e multas.
    GET /api/financeiro/inadimplencia/unidade/<id>/
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary="Extrato de débitos de uma unidade",
        parameters=[_DATA_CORTE_PARAMETRO],
        responses={
            200: OpenApiTypes.OBJECT,
            403: inline_serializer(
                name="InadimplenciaUnidadeForbidden",
                fields={"detail": serializers.CharField()},
            ),
        },
    )
    def get(self, request, unidade_id):
        unidade = get_object_or_404(Unidade, id=unidade_id)

        user = request.user
        condominio = unidade.condominio

        if not can_read_financeiro_gestao(user, request=request, condominio_id=condominio.id):
            vinculos_usuario = VinculoPessoaUnidade.objects.filter(
                pessoa=user.pessoa,
                unidade=unidade,
                data_fim__isnull=True
            ) if hasattr(user, "pessoa") and user.pessoa else []
            if not vinculos_usuario:
                return Response(
                    {"detail": "Você não tem permissão para visualizar débitos desta unidade."},
                    status=status.HTTP_403_FORBIDDEN
                )

        data_corte_param = request.query_params.get("data_corte")
        data_corte = None
        if data_corte_param:
            try:
                data_corte = date.fromisoformat(data_corte_param)
            except ValueError:
                logger.debug("data_corte inválida ignorada: %r", data_corte_param)

        extrato = obter_extrato_inadimplencia_unidade(unidade, data_corte=data_corte)
        return Response(extrato)


class InadimplenciaConsolidadaMoradorView(APIView):
    """
    Retorna o extrato consolidado de débitos de todas as unidades vinculadas ao morador autenticado ('Tudo Junto').
    GET /api/financeiro/inadimplencia/morador/consolidado/
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary="Extrato consolidado de débitos do morador",
        responses={
            200: OpenApiTypes.OBJECT,
            400: inline_serializer(
                name="InadimplenciaConsolidadaBadRequest",
                fields={"detail": serializers.CharField()},
            ),
            404: inline_serializer(
                name="InadimplenciaConsolidadaNotFound",
                fields={"detail": serializers.CharField()},
            ),
        },
    )
    def get(self, request):
        user = request.user
        if not hasattr(user, "pessoa") or not user.pessoa:
            return Response({"detail": "Usuário não possui cadastro de pessoa vinculado."}, status=status.HTTP_400_BAD_REQUEST)

        unidades_ids = VinculoPessoaUnidade.objects.filter(
            pessoa=user.pessoa,
            data_fim__isnull=True
        ).values_list("unidade_id", flat=True)

        unidades = list(Unidade.objects.filter(id__in=unidades_ids).order_by("identificador"))
        if not unidades:
            return Response({"detail": "Nenhuma unidade vinculada encontrada."}, status=status.HTTP_404_NOT_FOUND)

        extrato_cons = obter_extrato_consolidado_unidades(unidades)
        return Response(extrato_cons)


class DownloadAvisoDebitoConsolidadoPdfView(APIView):
    """
    Download do PDF de Aviso de Débito Consolidado com todas as unidades do morador ('Tudo Junto').
    GET /api/financeiro/inadimplencia/morador/consolidado/pdf/
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary="PDF do aviso de débito consolidado do morador",
        parameters=_CONDOMINIO_PARAMETROS,
        responses={
            200: OpenApiResponse(
                response=OpenApiTypes.BINARY,
                description="PDF do aviso de débito consolidado.",
            ),
            403: inline_serializer(
                name="DownloadAvisoDebitoConsolidadoForbidden",
                fields={"detail": serializers.CharField()},
            ),
            404: inline_serializer(
                name="DownloadAvisoDebitoConsolidadoNotFound",
                fields={"detail": serializers.CharField()},
            ),
        },
    )
    def get(self, request):
        user = request.user
        if not hasattr(user, "pessoa") or not user.pessoa:
            return Response({"detail": "N\u00e3o autorizado."}, status=status.HTTP_403_FORBIDDEN)
        unidades_ids = VinculoPessoaUnidade.objects.filter(
            pessoa=user.pessoa,
            data_fim__isnull=True,
        ).values_list("unidade_id", flat=True)
        condominios = get_request_condominios(request)
        unidades_qs = Unidade.objects.filter(id__in=unidades_ids)
        if condominios is not None:
            unidades_qs = unidades_qs.filter(condominio_id__in=condominios)
        unidades = list(unidades_qs.order_by("identificador"))

        extrato_cons = obter_extrato_consolidado_unidades(unidades)
        if not extrato_cons:
            return Response({"detail": "Nenhum dado encontrado."}, status=status.HTTP_404_NOT_FOUND)

        pdf_bytes = gerar_pdf_aviso_debito(extrato_cons)
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        filename = f"aviso_debito_consolidado_{user.username}.pdf"
        response["Content-Disposition"] = f'inline; filename="{filename}"'
        return response


class DownloadAvisoDebitoPdfView(APIView):
    """
    Gera e faz download do PDF de Aviso de Débito em Atraso da unidade.
    GET /api/financeiro/inadimplencia/unidade/<id>/pdf/
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary="PDF do aviso de débito de uma unidade",
        responses={
            200: OpenApiResponse(
                response=OpenApiTypes.BINARY,
                description="PDF do aviso de débito da unidade.",
            ),
            403: inline_serializer(
                name="DownloadAvisoDebitoForbidden",
                fields={"detail": serializers.CharField()},
            ),
        },
    )
    def get(self, request, unidade_id):
        unidade = get_object_or_404(Unidade, id=unidade_id)
        user = request.user
        condominio = unidade.condominio

        if not can_read_financeiro_gestao(user, request=request, condominio_id=condominio.id):
            vinculos_usuario = VinculoPessoaUnidade.objects.filter(
                pessoa=user.pessoa,
                unidade=unidade,
                data_fim__isnull=True
            ) if hasattr(user, "pessoa") and user.pessoa else []
            if not vinculos_usuario:
                return Response({"detail": "Não autorizado."}, status=status.HTTP_403_FORBIDDEN)

        extrato = obter_extrato_inadimplencia_unidade(unidade)
        pdf_bytes = gerar_pdf_aviso_debito(extrato)

        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        filename = f"aviso_debito_{unidade.identificador.replace(' ', '_').lower()}.pdf"
        response["Content-Disposition"] = f'inline; filename="{filename}"'
        return response


class EnviarEmailCobrancaView(APIView):
    """
    Dispara o e-mail de cobrança para os responsáveis da unidade com texto customizado e PDF anexado.
    POST /api/financeiro/inadimplencia/unidade/<id>/enviar-email/
    Body:
    {
       "destinatario_email": "morador@exemplo.com",
       "mensagem": "Texto personalizado digitado pelo síndico",
       "assunto": "Assunto opcional"
    }
    """
    permission_classes = [permissions.IsAuthenticated, CobrancaModulePermission]

    @extend_schema(
        summary="Envia e-mail de cobrança para os responsáveis da unidade",
        request=inline_serializer(
            name="EnviarEmailCobrancaPayload",
            fields={
                "destinatario_email": serializers.EmailField(
                    help_text="E-mail do destinatário."
                ),
                "mensagem": serializers.CharField(help_text="Corpo do e-mail."),
                "assunto": serializers.CharField(
                    required=False, help_text="Assunto opcional."
                ),
                "boletos": serializers.ListField(
                    child=serializers.FileField(),
                    required=False,
                    help_text="PDFs anexados enviados em multipart/form-data.",
                ),
            },
        ),
        responses={
            200: OpenApiTypes.OBJECT,
            400: OpenApiTypes.OBJECT,
            403: inline_serializer(
                name="EnviarEmailCobrancaForbidden",
                fields={"detail": serializers.CharField()},
            ),
        },
    )
    def post(self, request, unidade_id):
        unidade = get_object_or_404(Unidade, id=unidade_id)
        user = request.user
        condominio = unidade.condominio

        if not is_condominio_manager(user, request=request, condominio_id=condominio.id):
            return Response(
                {"detail": "Apenas o síndico, subsíndico ou gestores podem disparar e-mails de cobrança."},
                status=status.HTTP_403_FORBIDDEN
            )

        destinatario = request.data.get("destinatario_email")
        mensagem = request.data.get("mensagem")
        assunto = request.data.get("assunto")

        if not destinatario or not mensagem:
            return Response(
                {"detail": "Informe o destinatário e a mensagem do e-mail."},
                status=status.HTTP_400_BAD_REQUEST
            )

        anexos_extras = []
        if hasattr(request, "FILES") and request.FILES:
            for f in request.FILES.getlist("boletos"):
                try:
                    validate_pdf_uploaded_file(f)
                except DjangoValidationError as exc:
                    return Response({"detail": exc.messages}, status=status.HTTP_400_BAD_REQUEST)
                anexos_extras.append((f.name, f.read(), f.content_type or "application/pdf"))

        resultado = enviar_email_cobranca(
            unidade=unidade,
            destinatario_email=destinatario,
            mensagem_corpo=mensagem,
            assunto=assunto,
            usuario=user,
            anexos_extras=anexos_extras,
        )

        if not resultado["sucesso"]:
            return Response(resultado, status=status.HTTP_400_BAD_REQUEST)

        return Response(resultado, status=status.HTTP_200_OK)


class EnviarEmailsCobrancaLoteView(APIView):
    """
    Dispara os avisos de débito por e-mail em lote para todas as unidades inadimplentes
    do condomínio (ou apenas para `unidades_ids` selecionadas).
    POST /api/financeiro/inadimplencia/enviar-emails-lote/
    """
    permission_classes = [permissions.IsAuthenticated, CobrancaModulePermission]

    @extend_schema(
        summary="Envia avisos de débito por e-mail em lote",
        parameters=_CONDOMINIO_PARAMETROS,
        request=inline_serializer(
            name="EnviarEmailsCobrancaLotePayload",
            fields={
                "condominio": serializers.IntegerField(
                    required=False, help_text="ID do condomínio."
                ),
                "unidades_ids": serializers.ListField(
                    child=serializers.IntegerField(),
                    required=False,
                    help_text="Unidades alvo; se omitido, todas as inadimplentes.",
                ),
                "assunto": serializers.CharField(
                    required=False, help_text="Assunto do e-mail."
                ),
                "mensagem": serializers.CharField(
                    required=False, help_text="Corpo do e-mail."
                ),
            },
        ),
        responses={
            200: OpenApiTypes.OBJECT,
            400: OpenApiTypes.OBJECT,
            403: inline_serializer(
                name="EnviarEmailsCobrancaLoteForbidden",
                fields={"detail": serializers.CharField()},
            ),
        },
    )
    def post(self, request):
        condominio_id = (
            request.data.get("condominio")
            or request.headers.get("x-condominio-id")
            or request.query_params.get("condominio")
        )

        condominio = resolve_request_condominio(request, condominio_id=condominio_id, allow_body=True)
        if not condominio:
            return Response({"detail": "Condomínio não informado ou sem permissão."}, status=status.HTTP_403_FORBIDDEN)

        if not is_condominio_manager(request.user, request=request, condominio_id=condominio.id):
            return Response(
                {"detail": "Apenas o síndico, subsíndico ou gestores podem disparar avisos de cobrança em lote."},
                status=status.HTTP_403_FORBIDDEN,
            )

        unidades_ids = request.data.get("unidades_ids") or None
        if isinstance(unidades_ids, str):
            try:
                unidades_ids = json.loads(unidades_ids)
            except ValueError:
                unidades_ids = [int(i.strip()) for i in unidades_ids.split(",") if i.strip().isdigit()]

        assunto_template = request.data.get("assunto")
        mensagem_template = request.data.get("mensagem")

        anexos_extras_por_unidade = {}
        if hasattr(request, "FILES") and request.FILES:
            for chave in request.FILES.keys():
                if chave.startswith("boleto_"):
                    for f in request.FILES.getlist(chave):
                        try:
                            validate_pdf_uploaded_file(f)
                        except DjangoValidationError as exc:
                            return Response({"detail": exc.messages}, status=status.HTTP_400_BAD_REQUEST)
                    uid_str = chave.replace("boleto_", "").strip()
                    if uid_str.isdigit():
                        uid = int(uid_str)
                        anexos_extras_por_unidade.setdefault(uid, [])
                        for f in request.FILES.getlist(chave):
                            anexos_extras_por_unidade[uid].append(
                                (f.name, f.read(), f.content_type or "application/pdf")
                            )

        resultado = enviar_emails_cobranca_lote(
            condominio=condominio,
            unidades_ids=unidades_ids,
            mensagem_template=mensagem_template,
            assunto_template=assunto_template,
            usuario=request.user,
            anexos_extras_por_unidade=anexos_extras_por_unidade,
        )

        if not resultado["sucesso"]:
            return Response(resultado, status=status.HTTP_400_BAD_REQUEST)

        return Response(resultado, status=status.HTTP_200_OK)


class DownloadAvisosDebitoLotePdfView(APIView):
    """
    Gera um único arquivo PDF contendo os Avisos de Débito de todas as unidades inadimplentes
    do condomínio (ou de `unidades` filtradas por IDs separados por vírgula), ideal para impressão.
    GET /api/financeiro/inadimplencia/avisos-lote/pdf/?unidades=1,2,3
    """
    permission_classes = [permissions.IsAuthenticated, CobrancaModulePermission]

    @extend_schema(
        summary="PDF em lote dos avisos de débito das unidades inadimplentes",
        parameters=[
            *_CONDOMINIO_PARAMETROS,
            OpenApiParameter(
                name="unidades",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                required=False,
                description="IDs de unidades separados por vírgula (ex.: 1,2,3).",
            ),
        ],
        responses={
            200: OpenApiResponse(
                response=OpenApiTypes.BINARY,
                description="PDF único com os avisos de débito em lote.",
            ),
            403: inline_serializer(
                name="DownloadAvisosDebitoLoteForbidden",
                fields={"detail": serializers.CharField()},
            ),
            404: inline_serializer(
                name="DownloadAvisosDebitoLoteNotFound",
                fields={"detail": serializers.CharField()},
            ),
        },
    )
    def get(self, request):
        condominio = resolve_request_condominio(request, allow_body=False)
        if not condominio:
            return Response({"detail": "Condomínio não informado ou sem permissão."}, status=status.HTTP_403_FORBIDDEN)

        if not can_read_financeiro_gestao(request.user, request=request, condominio_id=condominio.id):
            return Response({"detail": "Não autorizado."}, status=status.HTTP_403_FORBIDDEN)

        unidades_qs = Unidade.objects.filter(condominio=condominio).order_by("identificador")
        unidades_param = request.query_params.get("unidades")
        if unidades_param:
            ids = [int(i.strip()) for i in unidades_param.split(",") if i.strip().isdigit()]
            if ids:
                unidades_qs = unidades_qs.filter(id__in=ids)

        extratos = []
        for u in unidades_qs:
            ext = obter_extrato_inadimplencia_unidade(u)
            if not ext["esta_em_dia"]:
                extratos.append(ext)

        if not extratos:
            return Response(
                {"detail": "Nenhuma unidade inadimplente encontrada para gerar o PDF em lote."},
                status=status.HTTP_404_NOT_FOUND,
            )

        pdf_bytes = gerar_pdf_avisos_debito_lote(extratos)
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        filename = f"avisos_debito_lote_{date.today().strftime('%Y%m%d')}.pdf"
        response["Content-Disposition"] = f'inline; filename="{filename}"'
        return response


class DestinatariosBoletosView(APIView):
    """
    Retorna a lista de destinatários agrupada por proprietário (ex: CASA 04 E CASA 07 juntas),
    com número de unidade extraído para vínculo automático dos PDFs da pasta local e situação de inadimplência.
    GET /api/financeiro/boletos/destinatarios/?periodo_id=4
    """
    permission_classes = [permissions.IsAuthenticated, CobrancaModulePermission]

    @extend_schema(
        summary="Lista destinatários de boletos agrupados por proprietário",
        parameters=[
            *_CONDOMINIO_PARAMETROS,
            OpenApiParameter(
                name="periodo_id",
                type=OpenApiTypes.INT,
                location=OpenApiParameter.QUERY,
                required=False,
                description="ID do período de prestação para filtrar os destinatários.",
            ),
        ],
        responses={
            200: OpenApiTypes.OBJECT,
            403: inline_serializer(
                name="DestinatariosBoletosForbidden",
                fields={"detail": serializers.CharField()},
            ),
        },
    )
    def get(self, request):
        condominio = resolve_request_condominio(request, allow_body=False)
        if not condominio:
            return Response({"detail": "Condomínio não informado ou sem permissão."}, status=status.HTTP_403_FORBIDDEN)

        if not can_read_financeiro_gestao(request.user, request=request, condominio_id=condominio.id):
            return Response({"detail": "Não autorizado."}, status=status.HTTP_403_FORBIDDEN)

        periodo = None
        periodo_id = request.query_params.get("periodo_id")
        if periodo_id and str(periodo_id).isdigit():
            periodo = PeriodoPrestacao.objects.filter(condominio=condominio, id=int(periodo_id)).first()

        dados = obter_destinatarios_boletos(condominio=condominio, periodo=periodo)
        for grupo in dados.get("destinatarios", []):
            for u in grupo.get("unidades", []):
                if u.get("inadimplente"):
                    tk = gerar_token_aviso_debito(unidade_id=u["id"], condominio_id=condominio.id)
                    u["aviso_debito_public_url"] = montar_url_publica_aviso_debito(tk, request=request)
                    u["aviso_debito_token"] = tk
        return Response(dados, status=status.HTTP_200_OK)


class EnviarBoletosLoteView(APIView):
    """
    Recebe via multipart/form-data (ou JSON) os PDFs dos boletos selecionados pelo Síndico/Subsíndico
    e dispara os e-mails agrupados por proprietário, anexando também 1 PDF de Aviso de Débito separado
    para cada unidade que possua inadimplência (quando habilitado).
    POST /api/financeiro/boletos/enviar-lote/
    """
    permission_classes = [permissions.IsAuthenticated, CobrancaModulePermission]

    @extend_schema(
        summary="Envia boletos em lote por e-mail",
        parameters=_CONDOMINIO_PARAMETROS,
        request=inline_serializer(
            name="EnviarBoletosLotePayload",
            fields={
                "payload": serializers.JSONField(
                    required=False,
                    help_text="Objeto (ou string JSON) com os dados do envio.",
                ),
                "condominio": serializers.IntegerField(required=False),
                "itens": serializers.ListField(
                    child=serializers.DictField(), required=False
                ),
                "mes_referencia": serializers.CharField(required=False),
                "data_vencimento": serializers.CharField(required=False),
                "assunto_template": serializers.CharField(required=False),
                "mensagem_adimplente_template": serializers.CharField(required=False),
                "mensagem_inadimplente_template": serializers.CharField(required=False),
                "anexar_inadimplencia": serializers.BooleanField(required=False),
            },
        ),
        responses={
            200: OpenApiTypes.OBJECT,
            400: OpenApiTypes.OBJECT,
            403: inline_serializer(
                name="EnviarBoletosLoteForbidden",
                fields={"detail": serializers.CharField()},
            ),
        },
    )
    def post(self, request):
        raw_payload = request.data.get("payload")
        if isinstance(raw_payload, str):
            try:
                dados = json.loads(raw_payload)
            except ValueError:
                return Response({"detail": "Formato de payload JSON inválido."}, status=status.HTTP_400_BAD_REQUEST)
        elif isinstance(raw_payload, dict):
            dados = raw_payload
        else:
            dados = request.data

        condominio_id = (
            dados.get("condominio")
            or request.headers.get("x-condominio-id")
            or request.query_params.get("condominio")
        )

        condominio = resolve_request_condominio(request, condominio_id=condominio_id, allow_body=True)
        if not condominio:
            return Response({"detail": "Condomínio não informado ou sem permissão."}, status=status.HTTP_403_FORBIDDEN)

        if not is_condominio_manager(request.user, request=request, condominio_id=condominio.id):
            return Response(
                {"detail": "Apenas o síndico, subsíndico ou gestores podem disparar boletos."},
                status=status.HTTP_403_FORBIDDEN,
            )

        arquivos_por_unidade = {}
        arquivos_extras_por_grupo = {}

        if hasattr(request, "FILES") and request.FILES:
            for chave in request.FILES.keys():
                if chave.startswith(("boleto_unidade_", "boleto_grupo_")):
                    for f in request.FILES.getlist(chave):
                        try:
                            validate_pdf_uploaded_file(f)
                        except DjangoValidationError as exc:
                            return Response({"detail": exc.messages}, status=status.HTTP_400_BAD_REQUEST)
            for chave in request.FILES.keys():
                if chave.startswith("boleto_unidade_"):
                    uid_str = chave.replace("boleto_unidade_", "").strip()
                    if uid_str.isdigit():
                        uid = int(uid_str)
                        arquivos_por_unidade.setdefault(uid, [])
                        for f in request.FILES.getlist(chave):
                            arquivos_por_unidade[uid].append(
                                (f.name, f.read(), f.content_type or "application/pdf")
                            )
                elif chave.startswith("boleto_grupo_"):
                    gid = chave.replace("boleto_grupo_", "").strip()
                    arquivos_extras_por_grupo.setdefault(gid, [])
                    for f in request.FILES.getlist(chave):
                        arquivos_extras_por_grupo[gid].append(
                            (f.name, f.read(), f.content_type or "application/pdf")
                        )

        resultado = enviar_boletos_lote(
            condominio=condominio,
            itens_envio=dados.get("itens") or [],
            arquivos_por_unidade=arquivos_por_unidade,
            arquivos_extras_por_grupo=arquivos_extras_por_grupo,
            mes_referencia_texto=dados.get("mes_referencia") or "",
            data_vencimento_texto=dados.get("data_vencimento") or "",
            assunto_template=dados.get("assunto_template"),
            mensagem_adimplente_template=dados.get("mensagem_adimplente_template"),
            mensagem_inadimplente_template=dados.get("mensagem_inadimplente_template"),
            anexar_inadimplencia=bool(dados.get("anexar_inadimplencia", True)),
            usuario=request.user,
        )

        if not resultado["sucesso"]:
            return Response(resultado, status=status.HTTP_400_BAD_REQUEST)

        return Response(resultado, status=status.HTTP_200_OK)


class EmitirNadaConstaView(APIView):
    """
    Valida a adimplência e emite a Declaração de Nada Consta (Quitação).
    Válida até o último dia do mês corrente.
    POST /api/financeiro/nada-consta/emitir/
    Body: { "unidade_id": 1 }
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary="Emite a Declaração de Nada Consta de uma unidade",
        request=inline_serializer(
            name="EmitirNadaConstaPayload",
            fields={"unidade_id": serializers.IntegerField()},
        ),
        responses={
            201: inline_serializer(
                name="EmitirNadaConstaResponse",
                fields={
                    "sucesso": serializers.BooleanField(),
                    "certidao": serializers.DictField(),
                    "download_url": serializers.CharField(),
                },
            ),
            400: OpenApiTypes.OBJECT,
            403: inline_serializer(
                name="EmitirNadaConstaForbidden",
                fields={"detail": serializers.CharField()},
            ),
        },
    )
    def post(self, request):
        unidade_id = request.data.get("unidade_id")
        if not unidade_id:
            return Response({"detail": "unidade_id é obrigatório."}, status=status.HTTP_400_BAD_REQUEST)

        unidade = get_object_or_404(Unidade, id=unidade_id)
        user = request.user

        # Se for morador, só pode emitir para a sua unidade
        condominio = unidade.condominio
        if not is_condominio_manager(user, request=request, condominio_id=condominio.id):
            vinculos_usuario = VinculoPessoaUnidade.objects.filter(
                pessoa=user.pessoa,
                unidade=unidade,
                data_fim__isnull=True
            ) if hasattr(user, "pessoa") and user.pessoa else []
            if not vinculos_usuario:
                return Response({"detail": "Não autorizado para emitir certidão desta unidade."}, status=status.HTTP_403_FORBIDDEN)

        # Validação de inadimplência
        extrato = obter_extrato_inadimplencia_unidade(unidade)
        if not extrato["esta_em_dia"]:
            return Response(
                {
                    "sucesso": False,
                    "detail": "Não é possível emitir a Certidão de Nada Consta pois a unidade possui títulos pendentes em atraso.",
                    "qtd_titulos": extrato["qtd_titulos"],
                    "saldo_devedor": extrato["totais"]["total_geral"],
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        hoje = date.today()
        # Calcula último dia do mês vigente
        _, ultimo_dia = calendar.monthrange(hoje.year, hoje.month)
        data_validade = date(hoje.year, hoje.month, ultimo_dia)

        # Obtém síndico em exercício
        sindico_info = obter_sindico_ativo(unidade.condominio)
        
        # Dados do proprietário
        responsavel = extrato["responsavel"]

        # Última cota paga
        ultima_cota = obter_ultima_cota_paga(unidade)
        ultima_ref = ultima_cota["referencia"] if ultima_cota else "ANTERIOR"
        ultima_venc = ultima_cota["vencimento"] if ultima_cota else None

        # Gera código único
        codigo_autenticacao = f"NC-{unidade.identificador.replace(' ', '')}-{hoje.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

        certidao = CertidaoNadaConsta.objects.create(
            condominio=unidade.condominio,
            unidade=unidade,
            solicitante=user,
            codigo_autenticacao=codigo_autenticacao,
            data_validade=data_validade,
            proprietario_nome=responsavel["nome"],
            proprietario_cpf=responsavel["cpf"],
            sindico_nome=sindico_info["nome"],
            sindico_cpf=sindico_info["cpf"],
            sindico_endereco=sindico_info["endereco"],
            ultima_cota_referencia=ultima_ref,
            ultima_cota_vencimento=ultima_venc,
        )

        registrar_auditoria(
            entidade="CertidaoNadaConsta",
            registro_id=certidao.id,
            acao="CREATE",
            request=request,
            condominio=unidade.condominio,
            dados_novos={
                "unidade_id": unidade.id,
                "codigo_autenticacao": codigo_autenticacao,
                "data_validade": data_validade,
            },
            detalhes="Certidão de Nada Consta emitida.",
        )
        serializer = CertidaoNadaConstaSerializer(certidao)
        return Response({
            "sucesso": True,
            "certidao": serializer.data,
            "download_url": f"/api/financeiro/nada-consta/{certidao.id}/pdf/"
        }, status=status.HTTP_201_CREATED)


class EmitirNadaConstaConsolidadoMoradorView(APIView):
    """
    Emite a Declaração de Nada Consta individual para cada uma das unidades adimplentes do morador ('Tudo Junto').
    POST /api/financeiro/nada-consta/morador/consolidado/
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary="Emite Nada Consta consolidado das unidades adimplentes do morador",
        request=None,
        responses={
            201: inline_serializer(
                name="EmitirNadaConstaConsolidadoResponse",
                fields={
                    "sucesso": serializers.BooleanField(),
                    "qtd_adimplentes": serializers.IntegerField(),
                    "unidades_adimplentes": serializers.ListField(
                        child=serializers.CharField()
                    ),
                    "unidades_concatenadas": serializers.CharField(),
                    "ids": serializers.ListField(child=serializers.IntegerField()),
                    "download_url": serializers.CharField(),
                },
            ),
            400: OpenApiTypes.OBJECT,
        },
    )
    def post(self, request):
        user = request.user
        if not hasattr(user, "pessoa") or not user.pessoa:
            return Response({"detail": "Usuário não possui cadastro de pessoa vinculado."}, status=status.HTTP_400_BAD_REQUEST)

        unidades_ids = VinculoPessoaUnidade.objects.filter(
            pessoa=user.pessoa,
            data_fim__isnull=True
        ).values_list("unidade_id", flat=True)

        unidades = list(Unidade.objects.filter(id__in=unidades_ids).order_by("identificador"))
        condominios = get_request_condominios(request)
        if condominios is not None:
            unidades = [u for u in unidades if u.condominio_id in condominios]
        unidades_adimplentes = [u for u in unidades if obter_extrato_inadimplencia_unidade(u)["esta_em_dia"]]

        if not unidades_adimplentes:
            return Response(
                {
                    "sucesso": False,
                    "detail": "Todas as suas unidades possuem pendências em aberto. Não há unidades adimplentes para emissão de Nada Consta.",
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        hoje = date.today()
        _, ultimo_dia = calendar.monthrange(hoje.year, hoje.month)
        data_validade = date(hoje.year, hoje.month, ultimo_dia)

        certidoes_emitidas = []
        for u in unidades_adimplentes:
            sindico_info = obter_sindico_ativo(u.condominio)
            responsavel = obter_responsaveis_unidade(u)
            ultima_cota = obter_ultima_cota_paga(u)
            ultima_ref = ultima_cota["referencia"] if ultima_cota else "ANTERIOR"
            ultima_venc = ultima_cota["vencimento"] if ultima_cota else None
            codigo_autenticacao = f"NC-{u.identificador.replace(' ', '')}-{hoje.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

            certidao = CertidaoNadaConsta.objects.create(
                condominio=u.condominio,
                unidade=u,
                solicitante=user,
                codigo_autenticacao=codigo_autenticacao,
                data_validade=data_validade,
                proprietario_nome=responsavel["nome"],
                proprietario_cpf=responsavel["cpf"],
                sindico_nome=sindico_info["nome"],
                sindico_cpf=sindico_info["cpf"],
                sindico_endereco=sindico_info["endereco"],
                ultima_cota_referencia=ultima_ref,
                ultima_cota_vencimento=ultima_venc,
            )
            certidoes_emitidas.append(certidao)

        unidades_adimplentes_ids = [u.id for u in unidades_adimplentes]
        for certidao in certidoes_emitidas:
            registrar_auditoria(
                entidade="CertidaoNadaConsta",
                registro_id=certidao.id,
                acao="CREATE",
                request=request,
                condominio=certidao.condominio,
                dados_novos={
                    "unidade_id": certidao.unidade_id,
                    "unidades_ids": unidades_adimplentes_ids,
                    "codigo_autenticacao": certidao.codigo_autenticacao,
                    "data_validade": certidao.data_validade,
                },
                detalhes="Certidão de Nada Consta consolidada emitida para o morador.",
            )
        nomes_concatenados = ", ".join(u.identificador for u in unidades_adimplentes)
        ids_str = ",".join(str(c.id) for c in certidoes_emitidas)

        return Response({
            "sucesso": True,
            "qtd_adimplentes": len(unidades_adimplentes),
            "unidades_adimplentes": [u.identificador for u in unidades_adimplentes],
            "unidades_concatenadas": nomes_concatenados,
            "ids": [c.id for c in certidoes_emitidas],
            "download_url": f"/api/financeiro/nada-consta/morador/consolidado/pdf/?ids={ids_str}"
        }, status=status.HTTP_201_CREATED)


class DownloadCertidaoNadaConstaConsolidadoPdfView(APIView):
    """
    Download do PDF consolidado (concatenado) com as certidões de cada unidade adimplente do morador.
    GET /api/financeiro/nada-consta/morador/consolidado/pdf/?ids=1,2,3
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary="PDF consolidado das certidões de Nada Consta do morador",
        parameters=[
            *_CONDOMINIO_PARAMETROS,
            OpenApiParameter(
                name="ids",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                required=False,
                description="IDs das certidões separados por vírgula.",
            ),
        ],
        responses={
            200: OpenApiResponse(
                response=OpenApiTypes.BINARY,
                description="PDF consolidado das certidões.",
            ),
            400: inline_serializer(
                name="DownloadCertidaoNadaConstaConsolidadoBadRequest",
                fields={"detail": serializers.CharField()},
            ),
            403: inline_serializer(
                name="DownloadCertidaoNadaConstaConsolidadoForbidden",
                fields={"detail": serializers.CharField()},
            ),
            404: inline_serializer(
                name="DownloadCertidaoNadaConstaConsolidadoNotFound",
                fields={"detail": serializers.CharField()},
            ),
        },
    )
    def get(self, request):
        user = request.user
        ids_param = request.query_params.get("ids")
        if ids_param:
            try:
                ids = [int(i.strip()) for i in ids_param.split(",") if i.strip()]
            except ValueError:
                ids = []
            certidoes = list(CertidaoNadaConsta.objects.filter(id__in=ids).select_related("condominio", "unidade"))
        else:
            if not hasattr(user, "pessoa") or not user.pessoa:
                return Response({"detail": "Usu\u00e1rio n\u00e3o possui pessoa associada."}, status=status.HTTP_400_BAD_REQUEST)
            unidades_ids = VinculoPessoaUnidade.objects.filter(
                pessoa=user.pessoa,
                data_fim__isnull=True,
            ).values_list("unidade_id", flat=True)
            condominios = get_request_condominios(request)
            base_qs = CertidaoNadaConsta.objects.filter(
                unidade_id__in=unidades_ids,
                data_validade__gte=date.today(),
            )
            if condominios is not None:
                base_qs = base_qs.filter(condominio_id__in=condominios)
            certidoes_map = {}
            for c in base_qs.order_by("-created_at").select_related("condominio", "unidade"):
                if c.unidade_id not in certidoes_map:
                    certidoes_map[c.unidade_id] = c
            certidoes = sorted(certidoes_map.values(), key=lambda x: x.unidade.identificador)

        if not certidoes:
            return Response({"detail": "Nenhuma certidão encontrada para download consolidado."}, status=status.HTTP_404_NOT_FOUND)

        for c in certidoes:
            if not can_read_financeiro_gestao(user, request=request, condominio_id=c.condominio_id):
                tem_vinculo = VinculoPessoaUnidade.objects.filter(
                    pessoa=user.pessoa,
                    unidade=c.unidade,
                    data_fim__isnull=True
                ).exists() if hasattr(user, "pessoa") and user.pessoa else False
                if not tem_vinculo:
                    return Response({"detail": f"Você não tem autorização para a certidão da {c.unidade.identificador}."}, status=status.HTTP_403_FORBIDDEN)

        pdf_bytes = gerar_pdf_nada_consta_lista(certidoes)
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        filename = f"nada_consta_consolidado_{date.today().strftime('%Y%m%d')}.pdf"
        response["Content-Disposition"] = f'inline; filename="{filename}"'
        return response


class DownloadCertidaoNadaConstaPdfView(APIView):
    """
    Download do PDF de uma Certidão de Nada Consta emitida.
    GET /api/financeiro/nada-consta/<id>/pdf/
    """
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary="PDF de uma certidão de Nada Consta",
        parameters=[
            OpenApiParameter(
                name="unidades_multi",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                required=False,
                description="Parâmetro descontinuado; retorna 400 quando informado.",
            ),
            OpenApiParameter(
                name="unidades_ids",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                required=False,
                description="IDs de unidades adicionais separados por vírgula.",
            ),
        ],
        responses={
            200: OpenApiResponse(
                response=OpenApiTypes.BINARY,
                description="PDF da certidão.",
            ),
            400: inline_serializer(
                name="DownloadCertidaoNadaConstaBadRequest",
                fields={"detail": serializers.CharField()},
            ),
            403: inline_serializer(
                name="DownloadCertidaoNadaConstaForbidden",
                fields={"detail": serializers.CharField()},
            ),
        },
    )
    def get(self, request, certidao_id):
        certidao = get_object_or_404(CertidaoNadaConsta, id=certidao_id)
        
        user = request.user
        condominio = certidao.condominio
        if not can_read_financeiro_gestao(user, request=request, condominio_id=condominio.id):
            vinculos_usuario = VinculoPessoaUnidade.objects.filter(
                pessoa=user.pessoa,
                unidade=certidao.unidade,
                data_fim__isnull=True
            ) if hasattr(user, "pessoa") and user.pessoa else []
            if not vinculos_usuario:
                return Response({"detail": "Não autorizado."}, status=status.HTTP_403_FORBIDDEN)

        if request.query_params.get("unidades_multi") is not None:
            return Response(
                {"detail": "Par\u00e2metro 'unidades_multi' descontinuado por seguran\u00e7a. Utilize 'unidades_ids' com IDs num\u00e9ricos de unidades v\u00e1lidas ou o endpoint consolidado."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        unidades_ids_raw = request.query_params.get("unidades_ids")
        unidades_validadas = []
        if unidades_ids_raw is not None:
            tokens = unidades_ids_raw.split(",")
            if not tokens or any(
                not token.strip().isascii() or not token.strip().isdigit()
                for token in tokens
            ):
                return Response(
                    {"detail": "Informe unidades_ids como uma lista CSV de IDs inteiros."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            ids = [int(token.strip()) for token in tokens]
            unidades_validadas = list(
                Unidade.objects.filter(
                    id__in=set(ids), condominio_id=certidao.condominio_id
                ).order_by("identificador")
            )
            if len(unidades_validadas) != len(set(ids)):
                return Response(
                    {"detail": "Uma ou mais unidades informadas s\u00e3o inv\u00e1lidas para esta certid\u00e3o."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            eh_gestor = can_read_financeiro_gestao(
                user, request=request, condominio_id=certidao.condominio_id
            )
            responsaveis_base = set(
                VinculoPessoaUnidade.objects.filter(
                    unidade_id=certidao.unidade_id,
                    data_fim__isnull=True,
                ).filter(Q(responsavel=True) | Q(tipo="PROPRIETARIO")).values_list(
                    "pessoa_id", flat=True
                )
            )
            for unidade_adicional in unidades_validadas:
                if unidade_adicional.id == certidao.unidade_id:
                    continue
                if not eh_gestor:
                    tem_vinculo = bool(getattr(user, "pessoa_id", None)) and VinculoPessoaUnidade.objects.filter(
                        pessoa_id=user.pessoa_id,
                        unidade=unidade_adicional,
                        data_fim__isnull=True,
                    ).exists()
                    if not tem_vinculo:
                        return Response(
                            {"detail": "Sem v\u00ednculo ativo com uma das unidades informadas."},
                            status=status.HTTP_403_FORBIDDEN,
                        )

                if responsaveis_base:
                    responsaveis_unidade = set(
                        VinculoPessoaUnidade.objects.filter(
                            unidade=unidade_adicional,
                            data_fim__isnull=True,
                        ).filter(Q(responsavel=True) | Q(tipo="PROPRIETARIO")).values_list(
                            "pessoa_id", flat=True
                        )
                    )
                    mesmo_responsavel = bool(responsaveis_base.intersection(responsaveis_unidade))
                else:
                    mesmo_responsavel = True
                extrato_adicional = obter_extrato_inadimplencia_unidade(unidade_adicional)
                if not mesmo_responsavel or extrato_adicional.get("esta_em_dia") is not True:
                    return Response(
                        {"detail": f"A unidade {unidade_adicional.identificador} n\u00e3o est\u00e1 eleg\u00edvel para inclus\u00e3o na certid\u00e3o de Nada Consta."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

        pdf_bytes = gerar_pdf_nada_consta(
            certidao, unidades_adicionais=unidades_validadas
        )
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        filename = f"nada_consta_{certidao.unidade.identificador.replace(' ', '_').lower()}_{certidao.codigo_autenticacao}.pdf"
        response["Content-Disposition"] = f'inline; filename="{filename}"'
        return response


class ParametroCobrancaViewSet(viewsets.ModelViewSet):
    """
    CRUD com histórico e vigência dos parâmetros de cobrança (juros, multas, mensagens padrão).
    """
    queryset = ParametroCobranca.objects.all().order_by("-data_inicio")
    serializer_class = ParametroCobrancaSerializer
    permission_classes = [CobrancaModulePermission]

    def get_queryset(self):
        condominios = get_request_condominios(self.request)
        if condominios is None:
            return self.queryset
        return self.queryset.filter(condominio_id__in=condominios)

    def perform_create(self, serializer):
        condominio = resolve_request_condominio(self.request, allow_body=True)
        if not condominio:
            raise PermissionDenied("Condomínio não informado ou sem permissão.")
        if not is_condominio_manager(self.request.user, request=self.request, condominio_id=condominio.id):
            raise PermissionDenied("Somente gestores podem criar parâmetros de cobrança.")

        data_inicio = serializer.validated_data.get("data_inicio")

        # Regra 2: Fechamento automático da vigência anterior aberta
        if data_inicio:
            from datetime import timedelta
            vigencia_aberta = ParametroCobranca.objects.filter(
                condominio=condominio,
                data_fim__isnull=True,
                data_inicio__lt=data_inicio
            ).order_by("-data_inicio").first()

            if vigencia_aberta:
                vigencia_aberta.data_fim = data_inicio - timedelta(days=1)
                vigencia_aberta.save(update_fields=["data_fim", "updated_at"])

        parametro = serializer.save(condominio=condominio)
        registrar_auditoria(
            entidade="ParametroCobranca",
            registro_id=parametro.pk,
            acao="CREATE",
            request=self.request,
            condominio=condominio,
            dados_novos=_snapshot_parametro_cobranca(parametro),
            detalhes="Parâmetro de cobrança criado.",
        )

    def perform_update(self, serializer):
        instance = serializer.instance
        novo_cond = serializer.validated_data.get("condominio", instance.condominio)
        condominios = get_request_condominios(self.request)
        if condominios is not None and novo_cond.id not in condominios:
            raise PermissionDenied("Sem permissao para alterar parametros neste condominio.")
        if not is_condominio_manager(self.request.user, condominio_id=novo_cond.id, request=self.request):
            raise PermissionDenied("Sem permissao para alterar parametros neste condominio.")
        dados_anteriores = _snapshot_parametro_cobranca(instance)
        parametro = serializer.save(condominio=novo_cond)
        registrar_auditoria(
            entidade="ParametroCobranca",
            registro_id=parametro.pk,
            acao="UPDATE",
            request=self.request,
            condominio=parametro.condominio,
            dados_anteriores=dados_anteriores,
            dados_novos=_snapshot_parametro_cobranca(parametro),
            detalhes="Parâmetro de cobrança atualizado.",
        )

    def perform_destroy(self, instance):
        registro_id = instance.pk
        condominio = instance.condominio
        dados_anteriores = _snapshot_parametro_cobranca(instance)
        instance.delete()
        registrar_auditoria(
            entidade="ParametroCobranca",
            registro_id=registro_id,
            acao="DELETE",
            request=self.request,
            condominio=condominio,
            dados_anteriores=dados_anteriores,
            detalhes="Parâmetro de cobrança excluído.",
        )

    @action(detail=False, methods=["get", "post"])
    def atual(self, request):
        condominio = resolve_request_condominio(request, allow_body=True)
        if not condominio:
            return Response({"detail": "Condomínio não informado ou sem permissão."}, status=status.HTTP_403_FORBIDDEN)

        if request.method == "GET":
            if not can_read_financeiro_gestao(request.user, request=request, condominio_id=condominio.id):
                return Response({"detail": "Não autorizado."}, status=status.HTTP_403_FORBIDDEN)
        elif not is_condominio_manager(request.user, request=request, condominio_id=condominio.id):
            return Response({"detail": "Somente gestores podem atualizar parâmetros de cobrança."}, status=status.HTTP_403_FORBIDDEN)

        hoje = date.today()
        # Busca vigência ativa hoje
        param = ParametroCobranca.objects.filter(
            condominio=condominio,
            data_inicio__lte=hoje
        ).filter(
            Q(data_fim__gte=hoje) | Q(data_fim__isnull=True)
        ).order_by("-data_inicio").first()

        if not param:
            param = ParametroCobranca.objects.filter(
                condominio=condominio
            ).order_by("-data_inicio").first()

        if not param:
            if request.method == "GET":
                param = ParametroCobranca(
                    condominio=condominio,
                    data_inicio=date(2024, 1, 1),
                    tipo_multa=ParametroCobranca.TipoMulta.FIXO,
                    valor_multa=Decimal("10.00"),
                    percentual_juros_dia=Decimal("0.0024"),
                )
                return Response(self.get_serializer(param).data)
            param = ParametroCobranca.objects.create(
                condominio=condominio,
                data_inicio=date(2024, 1, 1),
                tipo_multa=ParametroCobranca.TipoMulta.FIXO,
                valor_multa=Decimal("10.00"),
                percentual_juros_dia=Decimal("0.0024"),
            )
            registrar_auditoria(
                entidade="ParametroCobranca",
                registro_id=param.pk,
                acao="CREATE",
                request=request,
                condominio=condominio,
                dados_novos=_snapshot_parametro_cobranca(param),
                detalhes="Parâmetro de cobrança padrão criado.",
            )

        if request.method == "POST":
            # Se for cadastrada uma nova data de início para criar nova vigência
            nova_data_inicio = request.data.get("nova_data_inicio")
            if nova_data_inicio:
                dt_inicio = date.fromisoformat(nova_data_inicio)
                from datetime import timedelta
                # Fecha vigência atual
                dados_anteriores_vigencia = _snapshot_parametro_cobranca(param)
                if not param.data_fim or param.data_fim >= dt_inicio:
                    param.data_fim = dt_inicio - timedelta(days=1)
                    param.save(update_fields=["data_fim", "updated_at"])
                    registrar_auditoria(
                        entidade="ParametroCobranca",
                        registro_id=param.pk,
                        acao="UPDATE",
                        request=request,
                        condominio=condominio,
                        dados_anteriores=dados_anteriores_vigencia,
                        dados_novos=_snapshot_parametro_cobranca(param),
                        detalhes="Vigência do parâmetro de cobrança encerrada.",
                    )

                # Cria novo parâmetro
                novo_param = ParametroCobranca.objects.create(
                    condominio=condominio,
                    data_inicio=dt_inicio,
                    data_fim=None,
                    tipo_multa=request.data.get("tipo_multa", param.tipo_multa),
                    valor_multa=Decimal(str(request.data.get("valor_multa", param.valor_multa))),
                    percentual_juros_dia=Decimal(str(request.data.get("percentual_juros_dia", param.percentual_juros_dia))),
                    qtd_parcelas_ajuizamento=int(request.data.get("qtd_parcelas_ajuizamento", param.qtd_parcelas_ajuizamento)),
                    email_cobranca=request.data.get("email_cobranca", param.email_cobranca),
                    telefone_cobranca=request.data.get("telefone_cobranca", param.telefone_cobranca),
                    prazo_negociacao_info=request.data.get("prazo_negociacao_info", param.prazo_negociacao_info),
                    aviso_protesto_info=request.data.get("aviso_protesto_info", param.aviso_protesto_info),
                    aviso_ajuizamento_info=request.data.get("aviso_ajuizamento_info", param.aviso_ajuizamento_info),
                )
                registrar_auditoria(
                    entidade="ParametroCobranca",
                    registro_id=novo_param.pk,
                    acao="CREATE",
                    request=request,
                    condominio=condominio,
                    dados_novos=_snapshot_parametro_cobranca(novo_param),
                    detalhes="Novo parâmetro de cobrança criado.",
                )
                serializer = self.get_serializer(novo_param)
                return Response(serializer.data, status=status.HTTP_201_CREATED)

            # Caso contrário, apenas atualiza a regra atual
            dados_anteriores = _snapshot_parametro_cobranca(param)
            serializer = self.get_serializer(param, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            parametro = serializer.save()
            registrar_auditoria(
                entidade="ParametroCobranca",
                registro_id=parametro.pk,
                acao="UPDATE",
                request=request,
                condominio=condominio,
                dados_anteriores=dados_anteriores,
                dados_novos=_snapshot_parametro_cobranca(parametro),
                detalhes="Parâmetro de cobrança atualizado pela ação atual.",
            )
            return Response(serializer.data)

        serializer = self.get_serializer(param)
        return Response(serializer.data)

    @action(detail=False, methods=["get"])
    def historico(self, request):
        qs = self.get_queryset()
        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)


class AcordoDescontoCotaViewSet(viewsets.ModelViewSet):
    """
    CRUD de acordos e descontos negociados pelo síndico.
    """
    queryset = AcordoDescontoCota.objects.all()
    serializer_class = AcordoDescontoCotaSerializer
    permission_classes = [CobrancaModulePermission]

    def get_queryset(self):
        condominios = get_request_condominios(self.request)
        if condominios is None:
            return self.queryset
        return self.queryset.filter(cota__unidade__condominio_id__in=condominios).select_related("cota", "cota__unidade", "cota__periodo")

    def _validate_write(self, cota):
        cid = cota.unidade.condominio_id
        condominios = get_request_condominios(self.request)
        if condominios is not None and cid not in condominios:
            raise PermissionDenied("Sem permissão para este condomínio.")
        if not is_condominio_manager(self.request.user, request=self.request, condominio_id=cid):
            raise PermissionDenied("Somente gestores podem criar ou alterar acordos.")

    def perform_create(self, serializer):
        self._validate_write(serializer.validated_data["cota"])
        acordo = serializer.save(sindico_autorizador=self.request.user)
        registrar_auditoria(
            entidade="AcordoDescontoCota",
            registro_id=acordo.pk,
            acao="CREATE",
            request=self.request,
            condominio=acordo.cota.unidade.condominio,
            dados_novos=_snapshot_acordo(acordo),
            detalhes="Acordo de desconto criado.",
        )

    def perform_update(self, serializer):
        self._validate_write(serializer.validated_data.get("cota", serializer.instance.cota))
        dados_anteriores = _snapshot_acordo(serializer.instance)
        acordo = serializer.save()
        registrar_auditoria(
            entidade="AcordoDescontoCota",
            registro_id=acordo.pk,
            acao="UPDATE",
            request=self.request,
            condominio=acordo.cota.unidade.condominio,
            dados_anteriores=dados_anteriores,
            dados_novos=_snapshot_acordo(acordo),
            detalhes="Acordo de desconto atualizado.",
        )

    def perform_destroy(self, instance):
        registro_id = instance.pk
        condominio = instance.cota.unidade.condominio
        dados_anteriores = _snapshot_acordo(instance)
        instance.delete()
        registrar_auditoria(
            entidade="AcordoDescontoCota",
            registro_id=registro_id,
            acao="DELETE",
            request=self.request,
            condominio=condominio,
            dados_anteriores=dados_anteriores,
            detalhes="Acordo de desconto excluído.",
        )


class HistoricoNotificacaoCobrancaViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Consulta do histórico de e-mails de cobrança disparados.
    """
    queryset = HistoricoNotificacaoCobranca.objects.all()
    serializer_class = HistoricoNotificacaoCobrancaSerializer
    permission_classes = [CobrancaModulePermission]

    def get_queryset(self):
        qs = self.queryset
        condominios = get_request_condominios(self.request)
        if condominios is not None:
            qs = qs.filter(condominio_id__in=condominios)
        unidade_id = self.request.query_params.get("unidade")
        if unidade_id:
            qs = qs.filter(unidade_id=unidade_id)
        return qs.select_related("unidade", "enviado_por")


class BaixaCotaAtrasadaView(APIView):
    """
    Dá baixa em uma cota individual em atraso (Abordagem A).
    POST /api/financeiro/cotas/<int:cota_id>/dar-baixa-atrasada/
    """
    permission_classes = [permissions.IsAuthenticated, CobrancaModulePermission]

    @extend_schema(
        summary="Dá baixa em uma cota em atraso",
        request=inline_serializer(
            name="BaixaCotaAtrasadaPayload",
            fields={
                "data_pagamento": serializers.DateField(required=False),
                "valor_pago": serializers.DecimalField(
                    max_digits=12, decimal_places=2, required=False
                ),
                "cota": serializers.DecimalField(
                    max_digits=12, decimal_places=2, required=False
                ),
                "juros_multa": serializers.DecimalField(
                    max_digits=12, decimal_places=2, required=False
                ),
                "observacao": serializers.CharField(required=False),
                "comprovante": serializers.FileField(required=False),
            },
        ),
        responses={
            200: inline_serializer(
                name="BaixaCotaAtrasadaResponse",
                fields={
                    "message": serializers.CharField(),
                    "cota": serializers.DictField(),
                    "receitas_extras_geradas": serializers.IntegerField(),
                    "periodo_destino_id": serializers.IntegerField(allow_null=True),
                },
            ),
            400: inline_serializer(
                name="BaixaCotaAtrasadaBadRequest",
                fields={
                    "error": serializers.CharField(required=False),
                    "detail": serializers.JSONField(required=False),
                },
            ),
            403: inline_serializer(
                name="BaixaCotaAtrasadaForbidden",
                fields={"error": serializers.CharField()},
            ),
            409: inline_serializer(
                name="BaixaCotaAtrasadaConflict",
                fields={
                    "error": serializers.CharField(),
                    "code": serializers.CharField(),
                },
            ),
        },
    )
    def post(self, request, cota_id):
        cota = get_object_or_404(ReceitaCota.objects.select_related("periodo", "unidade"), id=cota_id)

        condominio_id_cota = cota.periodo.condominio_id if cota.periodo_id else cota.unidade.condominio_id
        if not is_condominio_manager(request.user, request=request, condominio_id=condominio_id_cota):
            return Response(
                {"error": "Acesso não autorizado para dar baixa em cotas."},
                status=status.HTTP_403_FORBIDDEN
            )

        if cota.isento:
            return Response(
                {"error": "Cota isenta não permite baixa de pagamento."},
                status=status.HTTP_400_BAD_REQUEST
            )

        data_pgto_str = request.data.get("data_pagamento")
        if data_pgto_str:
            try:
                data_pgto = date.fromisoformat(str(data_pgto_str)[:10])
            except ValueError:
                data_pgto = date.today()
        else:
            data_pgto = date.today()

        valor_pago_raw = request.data.get("valor_pago")
        cota_val_raw = request.data.get("cota")
        juros_multa_raw = request.data.get("juros_multa")

        cota_val = Decimal(str(cota_val_raw)) if cota_val_raw is not None else cota.valor_titulo
        if valor_pago_raw is not None:
            valor_pago = Decimal(str(valor_pago_raw))
        else:
            valor_pago = cota_val

        juros_multa_val = Decimal(str(juros_multa_raw)) if juros_multa_raw is not None else None

        observacao = request.data.get("observacao", "")
        comprovante = request.FILES.get("comprovante")
        try:
            validate_comprovante_file(comprovante)
        except DjangoValidationError as exc:
            return Response({"detail": exc.messages}, status=status.HTTP_400_BAD_REQUEST)

        try:
            resultado = executar_baixa_cota_atrasada(
                cota=cota,
                data_pagamento=data_pgto,
                valor_pago=valor_pago,
                cota_val=cota_val,
                juros_multa_val=juros_multa_val,
                observacao=observacao,
                comprovante_file=comprovante,
                usuario=request.user,
                request=request,
            )
        except ConflitoEstadoFinanceiroError as e:
            return Response({"error": str(e), "code": "conflict"}, status=status.HTTP_409_CONFLICT)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        serializer = ReceitaCotaSerializer(resultado["cota"])
        return Response({
            "message": "Cota baixada com sucesso.",
            "cota": serializer.data,
            "receitas_extras_geradas": len(resultado["receitas_extras"]),
            "periodo_destino_id": resultado["periodo_destino_id"]
        }, status=status.HTTP_200_OK)


class BaixaCotasAtrasadasLoteView(APIView):
    """
    Dá baixa em múltiplas cotas em atraso em lote (Abordagem A).
    POST /api/financeiro/cotas/dar-baixa-atrasadas-lote/
    """
    permission_classes = [permissions.IsAuthenticated, CobrancaModulePermission]

    @extend_schema(
        summary="Dá baixa em várias cotas em atraso em lote",
        request=inline_serializer(
            name="BaixaCotasAtrasadasLotePayload",
            fields={
                "itens": serializers.ListField(
                    child=serializers.DictField(), required=False
                ),
                "cota_ids": serializers.ListField(
                    child=serializers.IntegerField(), required=False
                ),
                "data_pagamento": serializers.DateField(required=False),
                "observacao": serializers.CharField(required=False),
            },
        ),
        responses={
            200: inline_serializer(
                name="BaixaCotasAtrasadasLoteResponse",
                fields={
                    "message": serializers.CharField(),
                    "cotas_ids": serializers.ListField(
                        child=serializers.IntegerField()
                    ),
                },
            ),
            400: inline_serializer(
                name="BaixaCotasAtrasadasLoteBadRequest",
                fields={"error": serializers.CharField()},
            ),
            403: inline_serializer(
                name="BaixaCotasAtrasadasLoteForbidden",
                fields={"error": serializers.CharField()},
            ),
            404: inline_serializer(
                name="BaixaCotasAtrasadasLoteNotFound",
                fields={"error": serializers.CharField()},
            ),
            409: inline_serializer(
                name="BaixaCotasAtrasadasLoteConflict",
                fields={"error": serializers.CharField()},
            ),
        },
    )
    def post(self, request):
        itens_data = request.data.get("itens")
        cota_ids = request.data.get("cota_ids", [])
        data_pgto_str = request.data.get("data_pagamento")
        obs_geral = request.data.get("observacao", "")

        if data_pgto_str:
            try:
                data_pgto = date.fromisoformat(str(data_pgto_str)[:10])
            except ValueError:
                data_pgto = date.today()
        else:
            data_pgto = date.today()

        if not itens_data and not cota_ids:
            return Response({"error": "Nenhuma cota informada para baixa."}, status=status.HTTP_400_BAD_REQUEST)

        if itens_data:
            cota_ids = [it.get("cota_id") for it in itens_data if it.get("cota_id")]
            itens_map = {it.get("cota_id"): it for it in itens_data}
        else:
            itens_map = {}

        # Validar que todas as cotas pertencem a condomínios consistentes
        cotas = ReceitaCota.objects.filter(id__in=cota_ids).select_related("periodo", "unidade")
        if len(cotas) != len(set(cota_ids)):
            return Response({"error": "Uma ou mais cotas não existem ou não pertencem ao escopo autorizado."}, status=status.HTTP_404_NOT_FOUND)

        # Verificar condomínios distintos e validar permissão para cada um
        condominios_distintos = set()
        for c in cotas:
            cond_id = c.periodo.condominio_id if c.periodo_id else c.unidade.condominio_id
            condominios_distintos.add(cond_id)

        for cond_id in condominios_distintos:
            if not is_condominio_manager(request.user, request=request, condominio_id=cond_id):
                return Response({"error": "Acesso não autorizado para dar baixa em cotas."}, status=status.HTTP_403_FORBIDDEN)

        atualizadas = 0
        cotas_processadas = []

        try:
            with transaction.atomic():
                for cota in cotas:
                    if cota.isento:
                        continue

                    item_info = itens_map.get(cota.id, {})
                    cota_val = item_info.get("cota", cota.valor_titulo)
                    valor_pago = item_info.get("valor_pago")
                    juros_multa = item_info.get("juros_multa")
                    obs_item = item_info.get("observacao", obs_geral)

                    if valor_pago is None:
                        detalhes = calcular_encargos_cota(cota, data_corte=data_pgto)
                        valor_pago = detalhes["total"]
                        cota_val = detalhes["taxa"]
                        juros_multa = detalhes["multa"] + detalhes["juros"]

                    executar_baixa_cota_atrasada(
                        cota=cota,
                        data_pagamento=data_pgto,
                        valor_pago=valor_pago,
                        cota_val=cota_val,
                        juros_multa_val=juros_multa,
                        observacao=obs_item,
                        usuario=request.user,
                        request=request,
                    )

                    atualizadas += 1
                    cotas_processadas.append(cota.id)

        except ConflitoEstadoFinanceiroError:
            return Response({"error": "Uma ou mais cotas já foram baixadas ou não estão mais elegíveis."}, status=status.HTTP_409_CONFLICT)

        return Response({
            "message": f"{atualizadas} cotas baixadas com sucesso.",
            "cotas_ids": cotas_processadas
        }, status=status.HTTP_200_OK)


class PrepararLinksWhatsAppBoletosView(APIView):
    """
    Salva temporariamente (validade padrão: 15 dias) os PDFs dos boletos enviados pelo síndico
    e retorna os links públicos curtos assinados (sem necessidade de login) para disparo via WhatsApp,
    além dos links públicos assinados de Aviso de Débito para as unidades inadimplentes.
    POST /api/financeiro/boletos/preparar-links-whatsapp/
    """
    permission_classes = [permissions.IsAuthenticated, CobrancaModulePermission]

    @extend_schema(
        summary="Prepara links públicos de boletos e avisos para WhatsApp",
        request=inline_serializer(
            name="PrepararLinksWhatsAppBoletosPayload",
            fields={
                "payload": serializers.JSONField(required=False),
                "condominio": serializers.IntegerField(required=False),
                "condominio_id": serializers.IntegerField(required=False),
                "periodo_id": serializers.IntegerField(required=False),
                "mes_referencia": serializers.CharField(required=False),
                "data_vencimento": serializers.CharField(required=False),
                "dias_validade": serializers.IntegerField(required=False),
                "unidades_inadimplentes_ids": serializers.ListField(
                    child=serializers.IntegerField(), required=False
                ),
            },
        ),
        responses={
            200: inline_serializer(
                name="PrepararLinksWhatsAppBoletosResponse",
                fields={
                    "sucesso": serializers.BooleanField(),
                    "dias_validade": serializers.IntegerField(),
                    "total_boletos_salvos": serializers.IntegerField(),
                    "boletos_por_unidade": serializers.DictField(),
                    "avisos_por_unidade": serializers.DictField(),
                },
            ),
            400: inline_serializer(
                name="PrepararLinksWhatsAppBoletosBadRequest",
                fields={"detail": serializers.JSONField()},
            ),
            403: inline_serializer(
                name="PrepararLinksWhatsAppBoletosForbidden",
                fields={"detail": serializers.CharField()},
            ),
        },
    )
    def post(self, request):
        limpar_boletos_publicos_expirados()

        raw_payload = request.data.get("payload")
        if isinstance(raw_payload, str):
            try:
                dados = json.loads(raw_payload)
            except ValueError:
                return Response({"detail": "Formato de payload JSON inválido."}, status=status.HTTP_400_BAD_REQUEST)
        elif isinstance(raw_payload, dict):
            dados = raw_payload
        else:
            dados = request.data

        condominio = resolve_request_condominio(request, condominio_id=dados.get("condominio") or dados.get("condominio_id"), allow_body=True)
        if not condominio:
            return Response({"detail": "Condomínio não informado ou sem permissão."}, status=status.HTTP_403_FORBIDDEN)

        if not is_condominio_manager(request.user, request=request, condominio_id=condominio.id):
            return Response(
                {"detail": "Apenas o síndico, subsíndico ou gestores podem gerar links públicos de boletos."},
                status=status.HTTP_403_FORBIDDEN,
            )

        periodo = None
        periodo_id = dados.get("periodo_id")
        if periodo_id and str(periodo_id).isdigit():
            periodo = PeriodoPrestacao.objects.filter(condominio=condominio, id=int(periodo_id)).first()

        mes_referencia = str(dados.get("mes_referencia") or (periodo.mes_referencia_rotulo if periodo else "")).strip()
        data_vencimento = str(dados.get("data_vencimento") or "").strip()
        dias_validade = int(dados.get("dias_validade") or VALIDADE_PADRAO_DIAS)

        links_por_unidade = {}
        avisos_por_unidade = {}

        if hasattr(request, "FILES") and request.FILES:
            unidades_cache = {
                u.id: u for u in Unidade.objects.filter(condominio=condominio)
            }
            for chave in request.FILES.keys():
                if chave.startswith("boleto_unidade_"):
                    for f in request.FILES.getlist(chave):
                        try:
                            validate_pdf_uploaded_file(f)
                        except DjangoValidationError as exc:
                            return Response({"detail": exc.messages}, status=status.HTTP_400_BAD_REQUEST)
            for chave in request.FILES.keys():
                if chave.startswith("boleto_unidade_"):
                    uid_str = chave.replace("boleto_unidade_", "").strip()
                    if uid_str.isdigit():
                        uid = int(uid_str)
                        unidade = unidades_cache.get(uid)
                        if not unidade:
                            continue
                        links_por_unidade.setdefault(str(uid), [])
                        for f in request.FILES.getlist(chave):
                            conteudo = f.read()
                            if not conteudo:
                                continue
                            reg = criar_ou_atualizar_boleto_temporario(
                                condominio=condominio,
                                unidade=unidade,
                                nome_arquivo=f.name,
                                conteudo_bytes=conteudo,
                                periodo=periodo,
                                mes_referencia=mes_referencia,
                                data_vencimento=data_vencimento,
                                usuario=request.user,
                                dias_validade=dias_validade,
                            )
                            links_por_unidade[str(uid)].append(
                                {
                                    "token": reg.token,
                                    "nome_arquivo": reg.nome_arquivo_original,
                                    "url": montar_url_publica_boleto(reg.token, request=request),
                                    "expira_em": reg.expira_em.isoformat(),
                                }
                            )

        # Também retorna tokens assinados de Aviso de Débito para unidades solicitadas ou todas inadimplentes
        unidades_inad_ids = dados.get("unidades_inadimplentes_ids")
        if isinstance(unidades_inad_ids, list):
            qs_unid = Unidade.objects.filter(condominio=condominio, id__in=unidades_inad_ids)
        else:
            qs_unid = Unidade.objects.filter(condominio=condominio)

        for u in qs_unid:
            ext = obter_extrato_inadimplencia_unidade(u)
            if not ext["esta_em_dia"]:
                tk_aviso = gerar_token_aviso_debito(unidade_id=u.id, condominio_id=condominio.id)
                avisos_por_unidade[str(u.id)] = {
                    "token": tk_aviso,
                    "url": montar_url_publica_aviso_debito(tk_aviso, request=request),
                }

        total_arquivos = sum(len(arr) for arr in links_por_unidade.values())
        return Response(
            {
                "sucesso": True,
                "dias_validade": dias_validade,
                "total_boletos_salvos": total_arquivos,
                "boletos_por_unidade": links_por_unidade,
                "avisos_por_unidade": avisos_por_unidade,
            },
            status=status.HTTP_200_OK,
        )


class PublicoDownloadBoletoPdfView(APIView):
    """
    Endpoint público (sem login) para download/visualização do PDF do boleto via token temporário único.
    GET /api/publico/boleto/<str:token>/
    """
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        summary="Download público do PDF do boleto por token",
        responses={
            200: OpenApiResponse(
                response=OpenApiTypes.BINARY,
                description="PDF do boleto.",
            ),
            404: OpenApiResponse(
                response=OpenApiTypes.STR,
                description="Link inválido/expirado ou arquivo ausente (HTML ou texto).",
            ),
            410: OpenApiResponse(
                response=OpenApiTypes.STR,
                description="Link expirado (HTML).",
            ),
        },
    )
    def get(self, request, token):
        registro = BoletoTemporarioPublico.objects.select_related("unidade", "condominio").filter(token=token).first()
        if not registro:
            return HttpResponse(
                "<html><body style='font-family:sans-serif;text-align:center;padding:40px;color:#334155;'>"
                "<h2>Link inválido ou expirado</h2>"
                "<p>Este boleto não está mais disponível para download. Solicite um novo link à administração do condomínio.</p>"
                "</body></html>",
                content_type="text/html; charset=utf-8",
                status=404,
            )

        if registro.expira_em < timezone.now():
            if registro.arquivo_pdf:
                try:
                    registro.arquivo_pdf.delete(save=False)
                except OSError:
                    logger.warning(
                        "Falha ao remover PDF de boleto expirado %s",
                        registro.id,
                        exc_info=True,
                    )
            registro.delete()
            return HttpResponse(
                "<html><body style='font-family:sans-serif;text-align:center;padding:40px;color:#334155;'>"
                "<h2>Link expirado</h2>"
                "<p>O prazo de validade deste link de boleto encerrou. Solicite a segunda via atualizada à administração.</p>"
                "</body></html>",
                content_type="text/html; charset=utf-8",
                status=410,
            )

        pdf_bytes = None
        if registro.conteudo_pdf:
            pdf_bytes = bytes(registro.conteudo_pdf)
        elif registro.arquivo_pdf:
            try:
                with registro.arquivo_pdf.open("rb") as f:
                    pdf_bytes = f.read()
            except Exception:
                pdf_bytes = None

        if not pdf_bytes:
            return HttpResponse(
                "Arquivo do boleto não encontrado no servidor.",
                content_type="text/plain; charset=utf-8",
                status=404,
            )

        BoletoTemporarioPublico.objects.filter(id=registro.id).update(acessos=F("acessos") + 1)

        filename = _gerar_nome_publico_boleto(registro.unidade, registro.mes_referencia)
        filename = re.sub(r'[^A-Za-z0-9_.-]', "_", filename).replace('"', "_")
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = f'inline; filename="{filename}"'
        response["Cache-Control"] = "private, max-age=3600"
        response["X-Content-Type-Options"] = "nosniff"
        return response


class PublicoDownloadAvisoDebitoPdfView(APIView):
    """
    Endpoint público (sem login) para download/visualização do PDF de Aviso de Débito via token assinado.
    GET /api/publico/aviso-debito/<str:token>/
    """
    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        summary="Download público do PDF do aviso de débito por token assinado",
        responses={
            200: OpenApiResponse(
                response=OpenApiTypes.BINARY,
                description="PDF do aviso de débito.",
            ),
            400: OpenApiResponse(
                response=OpenApiTypes.STR,
                description="Token inválido ou corrompido (HTML).",
            ),
            404: OpenApiResponse(
                response=OpenApiTypes.STR,
                description="Unidade não encontrada (texto).",
            ),
            410: OpenApiResponse(
                response=OpenApiTypes.STR,
                description="Link expirado (HTML).",
            ),
        },
    )
    def get(self, request, token):
        try:
            payload = validar_token_aviso_debito(token)
        except signing.SignatureExpired:
            return HttpResponse(
                "<html><body style='font-family:sans-serif;text-align:center;padding:40px;color:#334155;'>"
                "<h2>Link expirado</h2>"
                "<p>O prazo de validade deste demonstrativo de débitos encerrou. Solicite um link atualizado à administração.</p>"
                "</body></html>",
                content_type="text/html; charset=utf-8",
                status=410,
            )
        except signing.BadSignature:
            return HttpResponse(
                "<html><body style='font-family:sans-serif;text-align:center;padding:40px;color:#334155;'>"
                "<h2>Link inválido</h2>"
                "<p>O link informado é inválido ou foi corrompido.</p>"
                "</body></html>",
                content_type="text/html; charset=utf-8",
                status=400,
            )

        unidade_id = payload.get("u")
        condominio_id = payload.get("c")
        unidade = Unidade.objects.select_related("condominio").filter(id=unidade_id, condominio_id=condominio_id).first()
        if not unidade:
            return HttpResponse("Unidade não encontrada.", content_type="text/plain; charset=utf-8", status=404)

        extrato = obter_extrato_inadimplencia_unidade(unidade)
        pdf_bytes = gerar_pdf_aviso_debito(extrato)
        filename = f"aviso_debito_{unidade.identificador.replace(' ', '_').lower()}.pdf"
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = f'inline; filename="{filename}"'
        response["Cache-Control"] = "no-store"
        return response


