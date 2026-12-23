"""Views de inadimpl?ncia, avisos de d?bito e cobran?a por e-mail/PDF."""

import json
import logging
from datetime import date

from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
    inline_serializer,
)
from rest_framework import permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from core.models import Unidade, VinculoPessoaUnidade
from core.permissions import (
    CobrancaModulePermission,
    can_read_financeiro_gestao,
    get_request_condominios,
    is_condominio_manager,
    resolve_request_condominio,
)
from core.validators import validate_pdf_uploaded_file
from financeiro.cobranca_services import (
    obter_extrato_consolidado_unidades,
    obter_extrato_inadimplencia_unidade,
    obter_relatorio_geral_inadimplencia,
)
from financeiro.email_services import (
    enviar_email_cobranca,
    enviar_emails_cobranca_lote,
)
from financeiro.pdf_services import (
    gerar_pdf_aviso_debito,
    gerar_pdf_avisos_debito_lote,
)
from financeiro.whatsapp_services import (
    gerar_token_aviso_debito,
    montar_url_publica_aviso_debito,
)
from ._shared import _CONDOMINIO_PARAMETROS, _DATA_CORTE_PARAMETRO

logger = logging.getLogger(__name__)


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
