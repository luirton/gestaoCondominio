from rest_framework.exceptions import ValidationError
from django.shortcuts import get_object_or_404
from rest_framework import permissions
from rest_framework.exceptions import PermissionDenied

ALL_ROLE_CODES = ("SINDICO", "SUBSINDICO", "CONSELHEIRO", "CONDOMINO", "INQUILINO", "FUNCIONARIO")
MANAGER_WRITE_ROLES = ("SINDICO", "SUBSINDICO")
FINANCIAL_READ_ROLES = (*MANAGER_WRITE_ROLES, "CONSELHEIRO")


def _get_perm_cache(request):
    if request is None:
        return None
    base_req = getattr(request, "_request", request)
    if not hasattr(base_req, "_perm_cache"):
        base_req._perm_cache = {}
    return base_req._perm_cache


def clear_request_perm_cache(request):
    if request is None:
        return
    base_req = getattr(request, "_request", request)
    cache = getattr(base_req, "_perm_cache", None)
    if cache is not None:
        cache.clear()


def _get_user_condominio_rows(user, request=None):
    """Carrega uma única vez por request os vínculos ativos do usuário com condomínios."""
    if not user or not user.is_authenticated:
        return []
    cache = _get_perm_cache(request)
    key = ("ucond_rows", user.pk)
    if cache is not None and key in cache:
        return cache[key]
    from core.models import UsuarioCondominio

    rows = list(
        UsuarioCondominio.objects.filter(usuario=user, ativo=True).values_list(
            "condominio_id", "perfil__codigo", "acesso_total_sindico"
        )
    )
    if cache is not None:
        cache[key] = rows
    return rows


def _extract_raw_condominio_param(request, condominio_id=None, allow_body=True):
    raw = condominio_id
    if raw is None and request is not None:
        raw = request.headers.get("X-Condominio-Id") or getattr(request, "query_params", {}).get("condominio")
        if raw is None and allow_body:
            data = getattr(request, "data", None)
            if hasattr(data, "get"):
                raw = data.get("condominio") or data.get("condominio_id")
    if raw in (None, ""):
        return None
    try:
        result = int(raw)
        if result <= 0:
            raise ValueError
        return result
    except (ValueError, TypeError):
        raise ValidationError({"condominio": "Informe um ID de condomínio válido."})


def _resolve_request_condominio_id(request, condominio_id=None):
    return _extract_raw_condominio_param(request, condominio_id)


def get_user_condominio_ids(user, request=None):
    if not user or not user.is_authenticated:
        return []
    cache = _get_perm_cache(request)
    key = ("condo_ids", user.pk, bool(user.is_superuser))
    if cache is not None and key in cache:
        val = cache[key]
        return list(val) if val is not None else None
    if user.is_superuser:
        if cache is not None:
            cache[key] = None
        return None
    ids = {condominio_id for condominio_id, _, _ in _get_user_condominio_rows(user, request=request)}
    pessoa = getattr(user, "pessoa", None)
    if pessoa:
        ids.update(pessoa.vinculos_unidade.filter(data_fim__isnull=True).values_list("unidade__condominio_id", flat=True))
        ids.update(pessoa.cargos_gestao.filter(ativo=True).values_list("condominio_id", flat=True))
        ids.update(pessoa.dados_funcionario.filter(ativo=True).values_list("condominio_id", flat=True))
    result = sorted(ids)
    if cache is not None:
        cache[key] = result
    return list(result)


def get_request_condominios(request):
    allowed = get_user_condominio_ids(getattr(request, "user", None), request=request)
    requested = _extract_raw_condominio_param(request, allow_body=False)
    if requested is not None:
        if allowed is not None and requested not in allowed:
            raise PermissionDenied("Você não tem acesso ao condomínio informado.")
        return [requested]
    return allowed


def resolve_request_condominio(request, condominio_id=None, *, allow_body=True):
    from core.models import Condominio
    requested = _extract_raw_condominio_param(request, condominio_id, allow_body)
    allowed = get_user_condominio_ids(getattr(request, "user", None), request=request)
    if requested is not None:
        if allowed is not None and requested not in allowed:
            raise PermissionDenied("Você não tem acesso ao condomínio informado.")
        return get_object_or_404(Condominio, id=requested)
    if allowed is None or len(allowed) > 1:
        raise ValidationError({"condominio": "Informe o condomínio no cabeçalho X-Condominio-Id ou parâmetro condominio."})
    if not allowed:
        raise PermissionDenied("Nenhum condomínio vinculado ao seu usuário.")
    return get_object_or_404(Condominio, id=allowed[0])


def get_real_user_profiles(user, condominio_id=None, request=None):
    if not user or not user.is_authenticated or user.is_superuser:
        return set()
    cache = _get_perm_cache(request)
    key = ("real_profiles", user.pk, bool(user.is_superuser), condominio_id)
    if cache is not None and key in cache:
        return set(cache[key])
    explicit = {
        perfil_codigo
        for vinculo_condominio_id, perfil_codigo, _ in _get_user_condominio_rows(user, request=request)
        if condominio_id is None or vinculo_condominio_id == condominio_id
    }
    profiles = set(explicit)
    pessoa = getattr(user, "pessoa", None)
    if pessoa:
        cargos = pessoa.cargos_gestao.filter(ativo=True)
        vinculos = pessoa.vinculos_unidade.filter(data_fim__isnull=True)
        funcs = pessoa.dados_funcionario.filter(ativo=True)
        if condominio_id is not None:
            cargos = cargos.filter(condominio_id=condominio_id)
            vinculos = vinculos.filter(unidade__condominio_id=condominio_id)
            funcs = funcs.filter(condominio_id=condominio_id)
        for cargo in cargos.values_list("cargo", flat=True):
            profiles.add("CONSELHEIRO" if cargo in ("CONSELHEIRO_FISCAL", "CONSELHEIRO_CONSULTIVO") else cargo)
        tipos = set(vinculos.values_list("tipo", flat=True))
        if tipos and "INQUILINO" not in explicit:
            profiles.add("INQUILINO" if tipos == {"INQUILINO"} and "CONDOMINO" not in explicit else "CONDOMINO")
        if funcs.exists():
            profiles.add("FUNCIONARIO")
    if cache is not None:
        cache[key] = set(profiles)
    return profiles


def get_user_profiles(user, request=None, condominio_id=None):
    if not user or not user.is_authenticated:
        return []
    cid = condominio_id if condominio_id is not None else _extract_raw_condominio_param(request, allow_body=False) if request else None
    active = ""
    if request:
        active = (request.headers.get("X-Active-Role") or getattr(request, "query_params", {}).get("active_role") or "").strip().upper()
    if user.is_superuser:
        return [active] if active in ALL_ROLE_CODES else list(ALL_ROLE_CODES)
    profiles = get_real_user_profiles(user, cid, request=request)
    if active and active not in profiles:
        return list(profiles)
    return [active] if active else list(profiles)


def subsindico_has_full_access(user, condominio_id=None, request=None):
    if not user or not user.is_authenticated:
        return False
    cache = _get_perm_cache(request)
    key = ("sub_full", user.pk, bool(user.is_superuser), condominio_id)
    if cache is not None and key in cache:
        return cache[key]
    if user.is_superuser:
        if cache is not None:
            cache[key] = True
        return True
    if any(
        perfil_codigo == "SUBSINDICO" and acesso_total
        for vinculo_condominio_id, perfil_codigo, acesso_total in _get_user_condominio_rows(user, request=request)
        if condominio_id is None or vinculo_condominio_id == condominio_id
    ):
        if cache is not None:
            cache[key] = True
        return True
    pessoa = getattr(user, "pessoa", None)
    if pessoa:
        qs = pessoa.cargos_gestao.filter(ativo=True, cargo="SUBSINDICO", acesso_total_sindico=True)
        if condominio_id is not None:
            qs = qs.filter(condominio_id=condominio_id)
        result = qs.exists()
        if cache is not None:
            cache[key] = result
        return result
    if cache is not None:
        cache[key] = False
    return False


def is_condominio_manager(user, request=None, condominio_id=None):
    if not user or not user.is_authenticated:
        return False
    profiles = get_user_profiles(user, request, condominio_id)
    active_role = ""
    if request:
        active_role = (
            request.headers.get("X-Active-Role")
            or getattr(request, "query_params", {}).get("active_role")
            or ""
        ).strip().upper()
    return (user.is_superuser and (not active_role or "SINDICO" in profiles)) or bool(set(profiles) & set(MANAGER_WRITE_ROLES))


def can_read_financeiro_gestao(user, request=None, condominio_id=None):
    return is_condominio_manager(user, request, condominio_id) or "CONSELHEIRO" in get_user_profiles(user, request, condominio_id)


def has_sindico_full_access(user, request=None, condominio_id=None):
    if not user or not user.is_authenticated:
        return False
    profiles = get_user_profiles(user, request, condominio_id)
    if user.is_superuser:
        active = (request.headers.get("X-Active-Role") or getattr(request, "query_params", {}).get("active_role") or "").strip().upper() if request else ""
        return active in ("", "SINDICO")
    if "SINDICO" in profiles:
        return True
    return "SUBSINDICO" in profiles and subsindico_has_full_access(user, condominio_id or _resolve_request_condominio_id(request), request=request)


def extract_object_condominio_id(obj):
    from core.models import Condominio
    if isinstance(obj, Condominio):
        return obj.pk
    for value in (getattr(obj, "condominio_id", None), getattr(getattr(obj, "periodo", None), "condominio_id", None), getattr(getattr(obj, "unidade", None), "condominio_id", None), getattr(getattr(getattr(obj, "cota", None), "unidade", None), "condominio_id", None), getattr(getattr(obj, "espaco", None), "condominio_id", None)):
        if value is not None:
            return value
    return None


class TenantScopedMixin:
    tenant_field = "condominio_id"
    def filter_queryset_by_tenant(self, qs):
        allowed = get_request_condominios(self.request)
        return qs if allowed is None else qs.filter(**{f"{self.tenant_field}__in": allowed})
    def assert_condominio_allowed(self, condominio_id, *, require_manager_write=False):
        allowed = get_request_condominios(self.request)
        if allowed is not None and condominio_id not in allowed:
            raise PermissionDenied("Você não tem acesso ao condomínio informado.")
        if require_manager_write and not is_condominio_manager(self.request.user, self.request, condominio_id):
            raise PermissionDenied()


class IsSuperUser(permissions.BasePermission):
    def has_permission(self, request, view): return bool(request.user and request.user.is_authenticated and request.user.is_superuser)

class CondominioGlobalPermission(permissions.BasePermission):
    def has_permission(self, request, view): return bool(request.user and request.user.is_authenticated and (request.method in permissions.SAFE_METHODS or request.user.is_superuser))


def _object_allowed(request, obj, checker):
    cid = extract_object_condominio_id(obj)
    if cid is not None and not request.user.is_superuser:
        allowed = get_request_condominios(request)
        if allowed is not None and cid not in allowed:
            return False
    return checker(request, cid)


class IsSindico(permissions.BasePermission):
    def has_permission(self, request, view): return has_sindico_full_access(request.user, request)
    def has_object_permission(self, request, view, obj): return _object_allowed(request, obj, lambda r,c: has_sindico_full_access(r.user,request=r,condominio_id=c))

class IsSindicoOrSubSindico(permissions.BasePermission):
    def has_permission(self, request, view):
        ps = get_user_profiles(request.user, request=request)
        return is_condominio_manager(request.user, request) and (request.method != "DELETE" or has_sindico_full_access(request.user, request))
    def has_object_permission(self, request, view, obj):
        return _object_allowed(request,obj,lambda r,c: is_condominio_manager(r.user,request=r,condominio_id=c) and (r.method != "DELETE" or has_sindico_full_access(r.user,request=r,condominio_id=c)))

class CondominioModulePermission(permissions.BasePermission):
    def has_permission(self, request, view):
        ps=get_user_profiles(request.user,request=request)
        return bool(ps) if request.method in permissions.SAFE_METHODS else is_condominio_manager(request.user,request) and (request.method!="DELETE" or has_sindico_full_access(request.user,request))
    def has_object_permission(self, request, view, obj): return _object_allowed(request,obj,lambda r,c: bool(get_user_profiles(r.user,request=r,condominio_id=c)) if r.method in permissions.SAFE_METHODS else is_condominio_manager(r.user,request=r,condominio_id=c) and (r.method!="DELETE" or has_sindico_full_access(r.user,request=r,condominio_id=c)))

class UserManagementPermission(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method not in permissions.SAFE_METHODS:
            return has_sindico_full_access(request.user, request)
        return bool(set(get_user_profiles(request.user, request=request)) & set(MANAGER_WRITE_ROLES))

    def has_object_permission(self, request, view, obj):
        return _object_allowed(request, obj, lambda r, cid: has_sindico_full_access(r.user, r, cid) if r.method not in permissions.SAFE_METHODS else bool(set(get_user_profiles(r.user, r, cid)) & set(MANAGER_WRITE_ROLES)))

class ContaBancariaPermission(permissions.BasePermission):
    def has_permission(self, request, view): return can_read_financeiro_gestao(request.user,request) if request.method in permissions.SAFE_METHODS else has_sindico_full_access(request.user,request)
    def has_object_permission(self, request, view, obj): return _object_allowed(request,obj,lambda r,c: can_read_financeiro_gestao(r.user,request=r,condominio_id=c) if r.method in permissions.SAFE_METHODS else has_sindico_full_access(r.user,request=r,condominio_id=c))

class FinanceiroModulePermission(permissions.BasePermission):
    message = "Inquilinos não podem acessar a prestação de contas."
    def has_permission(self, request, view):
        ps=get_user_profiles(request.user,request=request)
        if not ps or ps == ["INQUILINO"]: return False
        return True if request.method in permissions.SAFE_METHODS else is_condominio_manager(request.user,request) if request.method!="DELETE" else has_sindico_full_access(request.user,request)
    def has_object_permission(self, request, view, obj):
        return _object_allowed(request,obj,lambda r,c: (lambda ps: bool(ps) and ps != ["INQUILINO"] and (True if r.method in permissions.SAFE_METHODS else is_condominio_manager(r.user,request=r,condominio_id=c) if r.method!="DELETE" else has_sindico_full_access(r.user,request=r,condominio_id=c)))(get_user_profiles(r.user,request=r,condominio_id=c)))

class CobrancaModulePermission(permissions.BasePermission):
    def has_permission(self, request, view): return can_read_financeiro_gestao(request.user,request) if request.method in permissions.SAFE_METHODS else is_condominio_manager(request.user,request) if request.method!="DELETE" else has_sindico_full_access(request.user,request)
    def has_object_permission(self, request, view, obj): return _object_allowed(request,obj,lambda r,c: can_read_financeiro_gestao(r.user,request=r,condominio_id=c) if r.method in permissions.SAFE_METHODS else is_condominio_manager(r.user,request=r,condominio_id=c) if r.method!="DELETE" else has_sindico_full_access(r.user,request=r,condominio_id=c))

class SemAcessoInquilinoPrestacaoPermission(FinanceiroModulePermission):
    pass
