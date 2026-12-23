"""Views de emiss?o e download de Certid?o de Nada Consta."""

import calendar
import uuid
from datetime import date

from django.db.models import Q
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

from core.audit import registrar_auditoria
from core.models import Unidade, VinculoPessoaUnidade
from core.permissions import (
    can_read_financeiro_gestao,
    get_request_condominios,
    is_condominio_manager,
)
from financeiro.cobranca_services import (
    obter_extrato_inadimplencia_unidade,
    obter_responsaveis_unidade,
    obter_sindico_ativo,
    obter_ultima_cota_paga,
)
from financeiro.models import CertidaoNadaConsta
from financeiro.pdf_services import (
    gerar_pdf_nada_consta,
    gerar_pdf_nada_consta_lista,
)
from financeiro.serializers import CertidaoNadaConstaSerializer
from ._shared import _CONDOMINIO_PARAMETROS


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
