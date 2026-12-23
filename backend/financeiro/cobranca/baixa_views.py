"""Views de baixa de cotas em atraso (individual e em lote)."""

from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import CobrancaModulePermission, is_condominio_manager
from core.validators import validate_comprovante_file
from financeiro.cobranca_services import (
    calcular_encargos_cota,
    executar_baixa_cota_atrasada,
)
from financeiro.exceptions import ConflitoEstadoFinanceiroError
from financeiro.models import ReceitaCota
from financeiro.serializers import ReceitaCotaSerializer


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
