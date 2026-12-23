"""ViewSets de configura??o de cobran?a: par?metros, acordos e hist?rico."""

from datetime import date
from decimal import Decimal

from django.db.models import Q
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from core.audit import registrar_auditoria
from core.permissions import (
    CobrancaModulePermission,
    can_read_financeiro_gestao,
    get_request_condominios,
    is_condominio_manager,
    resolve_request_condominio,
)
from financeiro.models import (
    AcordoDescontoCota,
    HistoricoNotificacaoCobranca,
    ParametroCobranca,
)
from financeiro.serializers import (
    AcordoDescontoCotaSerializer,
    HistoricoNotificacaoCobrancaSerializer,
    ParametroCobrancaSerializer,
)
from ._shared import _snapshot_acordo, _snapshot_parametro_cobranca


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
