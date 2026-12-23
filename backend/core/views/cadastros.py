"""Views de cadastros: condominios, unidades, pessoas, vinculos e funcionarios."""

from django.db.models import Count, Prefetch, Q
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.filters import OrderingFilter, SearchFilter

from ..models import (
    Condominio,
    Funcionario,
    Pessoa,
    Unidade,
    VinculoPessoaUnidade,
)
from ..permissions import (
    CondominioGlobalPermission,
    CondominioModulePermission,
    get_request_condominios,
    get_user_profiles,
    is_condominio_manager,
)
from ..serializers import (
    CondominioSerializer,
    FuncionarioSerializer,
    PessoaSerializer,
    UnidadeSerializer,
    VinculoPessoaUnidadeSerializer,
)


# ---------------------------------------------------------------------------
# ViewSet: Condomínio (Scoped)
# ---------------------------------------------------------------------------
class CondominioViewSet(viewsets.ModelViewSet):
    serializer_class = CondominioSerializer
    permission_classes = [CondominioGlobalPermission]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["ativo", "cidade", "uf"]
    search_fields = ["nome", "cnpj", "endereco", "cidade"]
    ordering_fields = ["nome", "created_at"]

    def get_queryset(self):
        condos = get_request_condominios(self.request)
        if condos is None:
            return Condominio.objects.all().annotate(
                total_unidades_ann=Count("unidades", distinct=True),
                total_funcionarios_ann=Count("funcionarios", filter=Q(funcionarios__ativo=True), distinct=True),
            )
        return Condominio.objects.filter(id__in=condos).annotate(
            total_unidades_ann=Count("unidades", distinct=True),
            total_funcionarios_ann=Count("funcionarios", filter=Q(funcionarios__ativo=True), distinct=True),
        )


# ---------------------------------------------------------------------------
# ViewSet: Unidade (Scoped)
# ---------------------------------------------------------------------------
class UnidadeViewSet(viewsets.ModelViewSet):
    serializer_class = UnidadeSerializer
    permission_classes = [CondominioModulePermission]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["condominio", "bloco_torre"]
    search_fields = ["identificador", "bloco_torre", "condominio__nome"]
    ordering_fields = ["bloco_torre", "identificador"]

    def get_queryset(self):
        condos = get_request_condominios(self.request)
        qs = Unidade.objects.select_related("condominio").prefetch_related(
            Prefetch(
                "vinculos",
                queryset=VinculoPessoaUnidade.objects.filter(data_fim__isnull=True).select_related("pessoa"),
                to_attr="vinculos_ativos_prefetched",
            )
        )
        if condos is not None:
            qs = qs.filter(condominio_id__in=condos)
        return qs

    def perform_create(self, serializer):
        condominio = serializer.validated_data.get("condominio")
        condos = get_request_condominios(self.request)
        if condos is not None and condominio.id not in condos:
            raise PermissionDenied("Você não tem permissão para cadastrar unidades neste condomínio.")
        serializer.save()

    def perform_update(self, serializer):
        c = serializer.validated_data.get('condominio', serializer.instance.condominio)
        allowed = get_request_condominios(self.request)
        if allowed is not None and (serializer.instance.condominio_id not in allowed or c.id not in allowed): raise PermissionDenied()
        serializer.save()


# ---------------------------------------------------------------------------
# ViewSet: Pessoa (Scoped ao condomínio do usuário)
# ---------------------------------------------------------------------------
class PessoaSearchFilter(SearchFilter):
    def get_search_fields(self, view, request):
        return view.get_search_fields(request)


class PessoaViewSet(viewsets.ModelViewSet):
    serializer_class = PessoaSerializer
    permission_classes = [CondominioModulePermission]
    filter_backends = [DjangoFilterBackend, PessoaSearchFilter, OrderingFilter]
    search_fields = ["nome", "cpf", "email", "telefone"]
    ordering_fields = ["nome", "created_at"]

    def get_queryset(self):
        condos = get_request_condominios(self.request)
        base_qs = Pessoa.objects.select_related("usuario").prefetch_related(
            Prefetch(
                "vinculos_unidade",
                queryset=VinculoPessoaUnidade.objects.filter(data_fim__isnull=True).select_related("unidade__condominio"),
                to_attr="vinculos_ativos_prefetched",
            ),
            Prefetch(
                "dados_funcionario",
                queryset=Funcionario.objects.filter(ativo=True).select_related("condominio"),
                to_attr="funcionarios_ativos_prefetched",
            ),
        )
        if self.request.user.is_superuser or condos is None:
            return base_qs

        user = self.request.user
        is_manager = any(
            is_condominio_manager(user, request=self.request, condominio_id=condo_id)
            for condo_id in condos
        )
        profiles = set()
        for condo_id in condos:
            profiles.update(get_user_profiles(user, self.request, condo_id))
        if not is_manager and not profiles.intersection({"CONSELHEIRO", "FUNCIONARIO"}):
            pessoa_id = getattr(user, "pessoa_id", None)
            return base_qs.filter(id=pessoa_id) if pessoa_id else base_qs.none()

        # Retorna pessoas com vínculos, cargos, funcionários ou usuários naquele condomínio
        # ou a própria pessoa do usuário
        return base_qs.filter(
            Q(vinculos_unidade__unidade__condominio_id__in=condos)
            | Q(dados_funcionario__condominio_id__in=condos)
            | Q(cargos_gestao__condominio_id__in=condos)
            | Q(usuario__condominios__condominio_id__in=condos)
            | Q(id=getattr(user, "pessoa_id", None))
        ).distinct()

    def get_search_fields(self, request):
        user = request.user
        if user.is_superuser:
            return self.search_fields
        condos = get_request_condominios(request)
        if condos is None or any(
            is_condominio_manager(user, request=request, condominio_id=condo_id)
            for condo_id in condos
        ):
            return self.search_fields
        return ["nome"]

    def perform_create(self, serializer):
        condos = get_request_condominios(self.request)
        unidade_id = serializer.validated_data.get("unidade_id")
        if unidade_id and condos is not None:
            # Garante que a unidade pertence ao condomínio do usuário
            if not Unidade.objects.filter(id=unidade_id, condominio_id__in=condos).exists():
                raise PermissionDenied("A unidade selecionada não pertence ao seu condomínio.")
        serializer.save()


# ---------------------------------------------------------------------------
# ViewSet: Vínculo Pessoa-Unidade (Scoped)
# ---------------------------------------------------------------------------
class VinculoPessoaUnidadeViewSet(viewsets.ModelViewSet):
    serializer_class = VinculoPessoaUnidadeSerializer
    permission_classes = [CondominioModulePermission]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["unidade", "pessoa", "tipo", "responsavel"]
    search_fields = ["pessoa__nome", "unidade__identificador", "unidade__condominio__nome"]
    ordering_fields = ["data_inicio", "created_at"]

    def get_queryset(self):
        condos = get_request_condominios(self.request)
        qs = VinculoPessoaUnidade.objects.select_related("pessoa", "unidade", "unidade__condominio")
        if condos is not None:
            qs = qs.filter(unidade__condominio_id__in=condos)

        apenas_ativos = self.request.query_params.get("ativos")
        if apenas_ativos in ["true", "1"]:
            qs = qs.filter(data_fim__isnull=True)
        return qs

    def perform_create(self, serializer):
        unidade = serializer.validated_data.get("unidade")
        condos = get_request_condominios(self.request)
        if condos is not None and unidade.condominio_id not in condos:
            raise PermissionDenied("Você não tem permissão para vincular pessoas a unidades de outro condomínio.")
        serializer.save()

    def perform_update(self, serializer):
        u=serializer.validated_data.get('unidade',serializer.instance.unidade); allowed=get_request_condominios(self.request)
        if allowed is not None and (serializer.instance.unidade.condominio_id not in allowed or u.condominio_id not in allowed): raise PermissionDenied()
        serializer.save()


# ---------------------------------------------------------------------------
# ViewSet: Funcionário (Scoped)
# ---------------------------------------------------------------------------
class FuncionarioViewSet(viewsets.ModelViewSet):
    serializer_class = FuncionarioSerializer
    permission_classes = [CondominioModulePermission]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["condominio", "cargo", "ativo"]
    search_fields = ["pessoa__nome", "pessoa__cpf", "condominio__nome", "cargo"]
    ordering_fields = ["pessoa__nome", "data_admissao"]

    def get_queryset(self):
        condos = get_request_condominios(self.request)
        qs = Funcionario.objects.select_related("pessoa", "condominio")
        if condos is not None:
            qs = qs.filter(condominio_id__in=condos)
        return qs

    def perform_create(self, serializer):
        condominio = serializer.validated_data.get("condominio")
        condos = get_request_condominios(self.request)
        if condos is not None and condominio.id not in condos:
            raise PermissionDenied("Você não tem permissão para cadastrar funcionários neste condomínio.")
        serializer.save()

    def perform_update(self, serializer):
        c=serializer.validated_data.get('condominio',serializer.instance.condominio); allowed=get_request_condominios(self.request)
        if allowed is not None and (serializer.instance.condominio_id not in allowed or c.id not in allowed): raise PermissionDenied()
        serializer.save()
