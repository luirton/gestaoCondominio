"""Views de gestao de acesso, perfis, cargos e usuarios."""

from django.contrib.auth import get_user_model
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import permissions, status, viewsets
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.response import Response

from ..audit import registrar_auditoria
from ..models import CargoCondominial, Perfil, UsuarioCondominio
from ..permissions import (
    CondominioModulePermission,
    UserManagementPermission,
    clear_request_perm_cache,
    get_request_condominios,
    get_user_profiles,
    has_sindico_full_access,
    resolve_request_condominio,
)
from ..serializers import (
    CargoCondominialSerializer,
    PerfilSerializer,
    UsuarioCondominioSerializer,
    UsuarioSerializer,
    ensure_default_perfis,
    get_or_create_perfil_by_codigo,
)

Usuario = get_user_model()


# ---------------------------------------------------------------------------
# Helpers de auditoria dos ViewSets administrativos
# ---------------------------------------------------------------------------
def _snapshot_usuario(usuario):
    return {
        "username": usuario.username,
        "email": usuario.email,
        "is_active": usuario.is_active,
        "is_staff": usuario.is_staff,
        "is_superuser": usuario.is_superuser,
    }


def _snapshot_usuario_condominio(vinculo):
    return {
        "usuario_id": vinculo.usuario_id,
        "condominio_id": vinculo.condominio_id,
        "perfil": vinculo.perfil_id,
        "acesso_total_sindico": vinculo.acesso_total_sindico,
        "ativo": vinculo.ativo,
    }


def _snapshot_cargo_condominial(mandato):
    return {
        "pessoa_id": mandato.pessoa_id,
        "cargo": mandato.cargo,
        "ativo": mandato.ativo,
        "isento_condominio": mandato.isento_condominio,
        "acesso_total_sindico": mandato.acesso_total_sindico,
    }


def _condominio_do_request_para_auditoria(request):
    """Resolve o condomínio do request para auditoria, sem interferir na operação."""
    try:
        return resolve_request_condominio(request)
    except (PermissionDenied, ValidationError, Http404):
        return None


# ---------------------------------------------------------------------------
# ViewSet: Cargo Condominial (Mandato) (Scoped)
# ---------------------------------------------------------------------------
class CargoCondominialViewSet(viewsets.ModelViewSet):
    serializer_class = CargoCondominialSerializer
    permission_classes = [CondominioModulePermission]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["condominio", "cargo", "ativo"]
    search_fields = ["pessoa__nome", "condominio__nome", "cargo"]
    ordering_fields = ["data_inicio", "cargo"]

    def get_queryset(self):
        condos = get_request_condominios(self.request)
        qs = CargoCondominial.objects.select_related("pessoa", "condominio")
        if condos is not None:
            qs = qs.filter(condominio_id__in=condos)
        return qs

    def perform_create(self, serializer):
        condominio = serializer.validated_data.get("condominio")
        condos = get_request_condominios(self.request)
        if condos is not None and condominio.id not in condos:
            raise PermissionDenied("Você não tem permissão para cadastrar mandatos neste condomínio.")
        if serializer.validated_data.get("acesso_total_sindico") and not has_sindico_full_access(
            self.request.user, request=self.request, condominio_id=condominio.id
        ):
            raise PermissionDenied("Apenas o Síndico pode conceder acesso total de Síndico a um Subsíndico.")
        mandato = serializer.save()
        registrar_auditoria(
            entidade="CargoCondominial",
            registro_id=mandato.pk,
            acao="CREATE",
            request=self.request,
            condominio=mandato.condominio,
            dados_novos=_snapshot_cargo_condominial(mandato),
            detalhes=f"Mandato {mandato.cargo} criado para a pessoa {mandato.pessoa_id}.",
        )
        clear_request_perm_cache(self.request)

    def perform_update(self, serializer):
        instance = serializer.instance
        old_condominio_id = instance.condominio_id
        novo_condominio_id = serializer.validated_data.get("condominio", instance.condominio).id
        allowed = get_request_condominios(self.request)
        if allowed is not None and (old_condominio_id not in allowed or novo_condominio_id not in allowed):
            raise PermissionDenied("Sem permissão para alterar mandatos fora do escopo autorizado.")

        novo_acesso_total = serializer.validated_data.get("acesso_total_sindico", instance.acesso_total_sindico)
        if novo_acesso_total != instance.acesso_total_sindico and not has_sindico_full_access(
            self.request.user, request=self.request, condominio_id=old_condominio_id
        ):
            raise PermissionDenied("Apenas o Síndico pode conceder ou revogar o acesso total de Síndico de um Subsíndico.")
        dados_anteriores = _snapshot_cargo_condominial(instance)
        mandato = serializer.save()
        registrar_auditoria(
            entidade="CargoCondominial",
            registro_id=mandato.pk,
            acao="UPDATE",
            request=self.request,
            condominio=mandato.condominio,
            dados_anteriores=dados_anteriores,
            dados_novos=_snapshot_cargo_condominial(mandato),
            detalhes=f"Mandato {mandato.cargo} atualizado.",
        )
        clear_request_perm_cache(self.request)

    def perform_destroy(self, instance):
        registro_id = instance.pk
        condominio = instance.condominio
        dados_anteriores = _snapshot_cargo_condominial(instance)
        detalhes = f"Mandato de {instance.cargo} excluído."
        instance.delete()
        registrar_auditoria(
            entidade="CargoCondominial",
            registro_id=registro_id,
            acao="DELETE",
            request=self.request,
            condominio=condominio,
            dados_anteriores=dados_anteriores,
            detalhes=detalhes,
        )
        clear_request_perm_cache(self.request)


# ---------------------------------------------------------------------------
# ViewSet: Perfil
# ---------------------------------------------------------------------------
class PerfilViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Perfil.objects.all()
    serializer_class = PerfilSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        ensure_default_perfis()
        return Perfil.objects.all()


# ---------------------------------------------------------------------------
# ViewSet: Usuário (Scoped)
# ---------------------------------------------------------------------------
class UsuarioViewSet(viewsets.ModelViewSet):
    serializer_class = UsuarioSerializer
    permission_classes = [UserManagementPermission]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["is_active", "is_staff", "is_superuser"]
    search_fields = ["username", "email", "first_name", "last_name", "pessoa__nome", "pessoa__cpf"]
    ordering_fields = ["username", "created_at"]
    ordering = ["username"]

    def perform_create(self, serializer):
        usuario = serializer.save()
        registrar_auditoria(
            entidade="Usuario",
            registro_id=usuario.pk,
            acao="CREATE",
            request=self.request,
            condominio=_condominio_do_request_para_auditoria(self.request),
            dados_novos=_snapshot_usuario(usuario),
            detalhes=f"Usuário {usuario.username} criado.",
        )
        clear_request_perm_cache(self.request)

    def perform_update(self, serializer):
        instance = serializer.instance
        actor = self.request.user
        if instance.is_superuser and not actor.is_superuser:
            raise PermissionDenied("Apenas Superusuários podem alterar ou excluir contas de Superusuário.")
        dados_anteriores = _snapshot_usuario(instance)
        usuario = serializer.save()
        registrar_auditoria(
            entidade="Usuario",
            registro_id=usuario.pk,
            acao="UPDATE",
            request=self.request,
            condominio=_condominio_do_request_para_auditoria(self.request),
            dados_anteriores=dados_anteriores,
            dados_novos=_snapshot_usuario(usuario),
            detalhes=f"Usuário {usuario.username} atualizado.",
        )
        clear_request_perm_cache(self.request)

    def perform_destroy(self, instance):
        actor = self.request.user
        if instance.is_superuser and not actor.is_superuser:
            raise PermissionDenied("Apenas Superusuários podem alterar ou excluir contas de Superusuário.")
        if instance.id == actor.id:
            raise ValidationError({"detail": "Não é permitido excluir a própria conta."})
        allowed = get_request_condominios(self.request)
        if not actor.is_superuser and allowed is not None and instance.condominios.filter(ativo=True).exclude(condominio_id__in=allowed).exists():
            raise PermissionDenied("Este usuário possui vínculos em outros condomínios; remova apenas o vínculo deste condomínio.")
        registro_id = instance.pk
        dados_anteriores = _snapshot_usuario(instance)
        detalhes = f"Usuário {instance.username} excluído."
        condominio = _condominio_do_request_para_auditoria(self.request)
        instance.delete()
        registrar_auditoria(
            entidade="Usuario",
            registro_id=registro_id,
            acao="DELETE",
            request=self.request,
            condominio=condominio,
            dados_anteriores=dados_anteriores,
            detalhes=detalhes,
        )
        clear_request_perm_cache(self.request)

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        # Só filtra a exibição dos chips de condomínio para usuários não-superuser;
        # superusuário visualiza todos os vínculos da conta filtrada.
        if self.request.user and self.request.user.is_superuser:
            cond_param = self.request.headers.get("X-Condominio-Id") or self.request.query_params.get("condominio")
            if cond_param:
                try:
                    ctx["allowed_condos"] = [int(cond_param)]
                except (ValueError, TypeError):
                    ctx["allowed_condos"] = None
            else:
                ctx["allowed_condos"] = None
        else:
            ctx["allowed_condos"] = get_request_condominios(self.request)
        return ctx

    def get_queryset(self):
        condos = get_request_condominios(self.request)
        qs = Usuario.objects.select_related("pessoa").prefetch_related(
            "condominios__condominio",
            "condominios__perfil",
            "pessoa__vinculos_unidade__unidade__condominio",
            "pessoa__cargos_gestao__condominio",
            "pessoa__dados_funcionario__condominio",
        )
        if condos is not None:
            qs = qs.filter(
                Q(condominios__condominio_id__in=condos)
                | Q(pessoa__vinculos_unidade__unidade__condominio_id__in=condos)
                | Q(pessoa__cargos_gestao__condominio_id__in=condos)
                | Q(pessoa__dados_funcionario__condominio_id__in=condos)
                | Q(id=self.request.user.id)
            ).distinct()
        return qs


# ---------------------------------------------------------------------------
# ViewSet: Vínculo Usuário-Condomínio (Scoped)
# ---------------------------------------------------------------------------
class UsuarioCondominioViewSet(viewsets.ModelViewSet):
    serializer_class = UsuarioCondominioSerializer
    permission_classes = [UserManagementPermission]
    filter_backends = [DjangoFilterBackend, SearchFilter]
    filterset_fields = ["usuario", "condominio", "perfil", "ativo"]
    search_fields = ["usuario__username", "condominio__nome", "perfil__nome"]

    def get_queryset(self):
        condos = get_request_condominios(self.request)
        qs = UsuarioCondominio.objects.select_related("usuario", "condominio", "perfil")
        if condos is not None:
            qs = qs.filter(condominio_id__in=condos)
        return qs

    def perform_create(self, serializer):
        vinculo = serializer.save()
        registrar_auditoria(
            entidade="UsuarioCondominio",
            registro_id=vinculo.pk,
            acao="CREATE",
            request=self.request,
            condominio=vinculo.condominio,
            dados_novos=_snapshot_usuario_condominio(vinculo),
            detalhes=f"Vínculo do usuário {vinculo.usuario_id} com o condomínio {vinculo.condominio_id} criado.",
        )
        clear_request_perm_cache(self.request)

    def perform_update(self, serializer):
        instance=serializer.instance; actor=self.request.user
        if instance.usuario.is_superuser and not actor.is_superuser: raise PermissionDenied("Apenas Superusuários podem alterar vínculos de Superusuário.")
        allowed=get_request_condominios(self.request); new=serializer.validated_data.get("condominio",instance.condominio).id
        if not actor.is_superuser and (allowed is None or instance.condominio_id not in allowed or new not in allowed or not has_sindico_full_access(actor,request=self.request,condominio_id=instance.condominio_id) or not has_sindico_full_access(actor,request=self.request,condominio_id=new)): raise PermissionDenied()
        dados_anteriores = _snapshot_usuario_condominio(instance)
        vinculo = serializer.save()
        registrar_auditoria(
            entidade="UsuarioCondominio",
            registro_id=vinculo.pk,
            acao="UPDATE",
            request=self.request,
            condominio=vinculo.condominio,
            dados_anteriores=dados_anteriores,
            dados_novos=_snapshot_usuario_condominio(vinculo),
            detalhes=f"Vínculo do usuário {vinculo.usuario_id} com o condomínio {vinculo.condominio_id} atualizado.",
        )
        clear_request_perm_cache(self.request)

    def perform_destroy(self, instance):
        actor=self.request.user; allowed=get_request_condominios(self.request)
        if instance.usuario.is_superuser and not actor.is_superuser: raise PermissionDenied("Apenas Superusuários podem excluir vínculos de Superusuário.")
        if not actor.is_superuser and (allowed is None or instance.condominio_id not in allowed or not has_sindico_full_access(actor,request=self.request,condominio_id=instance.condominio_id)): raise PermissionDenied()
        registro_id = instance.pk
        condominio = instance.condominio
        dados_anteriores = _snapshot_usuario_condominio(instance)
        detalhes = f"Vínculo do usuário {instance.usuario_id} com o condomínio {instance.condominio_id} excluído."
        instance.delete()
        registrar_auditoria(
            entidade="UsuarioCondominio",
            registro_id=registro_id,
            acao="DELETE",
            request=self.request,
            condominio=condominio,
            dados_anteriores=dados_anteriores,
            detalhes=detalhes,
        )
        clear_request_perm_cache(self.request)

    def create(self, request, *args, **kwargs):
        usuario_id = request.data.get("usuario")
        condominio_id = request.data.get("condominio")
        perfil_codigo = request.data.get("perfil")
        ativo = request.data.get("ativo", True)
        acesso_total_enviado = "acesso_total_sindico" in request.data
        acesso_total_sindico = bool(request.data.get("acesso_total_sindico", False))

        if usuario_id and condominio_id:
            target = get_object_or_404(Usuario, pk=usuario_id)
            try:
                cid = int(condominio_id)
            except (ValueError, TypeError):
                raise ValidationError({"condominio": "ID de condom\u00ednio inv\u00e1lido."})
            allowed = get_request_condominios(request)
            if not request.user.is_superuser:
                if allowed is None or cid not in allowed or not has_sindico_full_access(request.user, request=request, condominio_id=cid):
                    raise PermissionDenied("Você não tem permissão para gerenciar vínculos neste condomínio.")
                if target.is_superuser:
                    raise PermissionDenied("Apenas Superusuários podem alterar vínculos de Superusuário.")
                if target.condominios.filter(ativo=True).exclude(condominio_id__in=allowed).exists() and not target.condominios.filter(ativo=True, condominio_id__in=allowed).exists():
                    raise PermissionDenied("Este usuário possui vínculos exclusivos em outros condomínios.")
            if perfil_codigo in ["SINDICO", "SUBSINDICO", "CONSELHEIRO", "CONDOMINO", "INQUILINO", "FUNCIONARIO"]:
                get_or_create_perfil_by_codigo(perfil_codigo)
            vinculo = UsuarioCondominio.objects.filter(usuario_id=usuario_id, condominio_id=condominio_id).first()
            if vinculo:
                dados_anteriores = _snapshot_usuario_condominio(vinculo)
                if perfil_codigo:
                    try:
                        vinculo.perfil = get_or_create_perfil_by_codigo(perfil_codigo)
                    except Perfil.DoesNotExist:
                        return Response({"perfil": ["Perfil informado não existe."]}, status=status.HTTP_400_BAD_REQUEST)
                if vinculo.perfil.codigo != "SUBSINDICO":
                    vinculo.acesso_total_sindico = False
                elif acesso_total_enviado:
                    vinculo.acesso_total_sindico = acesso_total_sindico
                vinculo.ativo = ativo
                vinculo.save()
                registrar_auditoria(
                    entidade="UsuarioCondominio",
                    registro_id=vinculo.pk,
                    acao="UPDATE",
                    request=request,
                    condominio=vinculo.condominio,
                    dados_anteriores=dados_anteriores,
                    dados_novos=_snapshot_usuario_condominio(vinculo),
                    detalhes=f"Vínculo do usuário {vinculo.usuario_id} com o condomínio {vinculo.condominio_id} atualizado.",
                )
                if vinculo.usuario.pessoa_id and vinculo.perfil.codigo == "SUBSINDICO":
                    CargoCondominial.objects.filter(
                        pessoa_id=vinculo.usuario.pessoa_id,
                        condominio_id=condominio_id,
                        cargo=CargoCondominial.TipoCargo.SUBSINDICO,
                        ativo=True,
                    ).update(acesso_total_sindico=vinculo.acesso_total_sindico)
                serializer = self.get_serializer(vinculo)
                return Response(serializer.data, status=status.HTTP_200_OK)

        return super().create(request, *args, **kwargs)
