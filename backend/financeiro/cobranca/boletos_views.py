"""Views de boletos, links p?blicos assinados e envio em lote."""

import json
import logging
import re
import uuid

from django.core import signing
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import F
from django.http import HttpResponse
from django.utils import timezone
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

from core.models import Unidade
from core.permissions import (
    CobrancaModulePermission,
    can_read_financeiro_gestao,
    is_condominio_manager,
    resolve_request_condominio,
)
from core.validators import validate_pdf_uploaded_file
from financeiro.boleto_services import (
    enviar_boletos_lote,
    obter_destinatarios_boletos,
)
from financeiro.cobranca_services import obter_extrato_inadimplencia_unidade
from financeiro.models import BoletoTemporarioPublico, PeriodoPrestacao
from financeiro.pdf_services import gerar_pdf_aviso_debito
from financeiro.whatsapp_services import (
    VALIDADE_PADRAO_DIAS,
    _gerar_nome_publico_boleto,
    criar_ou_atualizar_boleto_temporario,
    gerar_token_aviso_debito,
    limpar_boletos_publicos_expirados,
    montar_url_publica_aviso_debito,
    montar_url_publica_boleto,
    validar_token_aviso_debito,
)
from ._shared import _CONDOMINIO_PARAMETROS

logger = logging.getLogger(__name__)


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
