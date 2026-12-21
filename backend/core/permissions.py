from rest_framework import permissions


def _resolve_request_condominio_id(request, condominio_id=None):
    if condominio_id:
        try:
            return int(condominio_id)
        except (ValueError, TypeError):
            pass
    if request:
        raw = request.headers.get("X-Condominio-Id") or getattr(request, "query_params", {}).get("condominio")
        if not raw and hasattr(request, "data") and isinstance(request.data, dict):
            raw = request.data.get("condominio") or request.data.get("condominio_id")
        if raw:
            try:
                return int(raw)
            except (ValueError, TypeError):
                pass
    return None


def subsindico_has_full_access(user, condominio_id=None):
    """
    Verifica se o usuário possui perfil/cargo de Subsíndico com delegação de
    acesso total do Síndico (`acesso_total_sindico=True`), seja via vínculo de
    usuário (`UsuarioCondominio`) ou via mandato ativo (`CargoCondominial`).
    """
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True

    vinculos_qs = user.condominios.filter(
        ativo=True,
        perfil__codigo="SUBSINDICO",
        acesso_total_sindico=True,
    )
    if condominio_id:
        vinculos_qs = vinculos_qs.filter(condominio_id=condominio_id)
    if vinculos_qs.exists():
        return True

    if hasattr(user, "pessoa") and user.pessoa:
        cargos_qs = user.pessoa.cargos_gestao.filter(
            ativo=True,
            cargo="SUBSINDICO",
            acesso_total_sindico=True,
        )
        if condominio_id:
            cargos_qs = cargos_qs.filter(condominio_id=condominio_id)
        if cargos_qs.exists():
            return True

    return False


def has_sindico_full_access(user, request=None, condominio_id=None):
    """
    Retorna True se o usuário tem poder equivalente ao Síndico:
    - Superusuário;
    - Perfil/visão ativa `SINDICO` (validado contra os perfis reais do usuário);
    - Perfil/visão ativa `SUBSINDICO` quando `acesso_total_sindico=True` foi concedido pelo Síndico.
    Respeita o cabeçalho `X-Active-Role` quando o usuário alterna para uma visão restrita (ex.: CONDOMINO).
    """
    if not user or not user.is_authenticated:
        return False

    cid = _resolve_request_condominio_id(request, condominio_id=condominio_id)
    active_role = None
    if request:
        active_role = request.headers.get("X-Active-Role") or getattr(request, "query_params", {}).get("active_role")

    if user.is_superuser:
        if active_role and active_role not in ["SINDICO", "SUBSINDICO"]:
            return False
        if active_role == "SUBSINDICO":
            # Superuser simulando visão de Subsíndico respeita se tem ou não flag, por padrão superuser tem acesso total em SINDICO
            return subsindico_has_full_access(user, condominio_id=cid) and not user.is_superuser
        return True

    real_profiles = get_user_profiles(user, request=None, condominio_id=cid)

    if active_role:
        if active_role == "SINDICO" and "SINDICO" in real_profiles:
            return True
        if active_role == "SUBSINDICO" and "SUBSINDICO" in real_profiles:
            return subsindico_has_full_access(user, condominio_id=cid)
        return False

    if "SINDICO" in real_profiles:
        return True
    if "SUBSINDICO" in real_profiles and subsindico_has_full_access(user, condominio_id=cid):
        return True
    return False


def get_user_profiles(user, request=None, condominio_id=None):
    """
    Retorna uma lista dos códigos de perfil que o usuário possui.
    Se request for passado com o cabeçalho X-Active-Role, prioriza o papel ativo selecionado
    (desde que o usuário realmente possua aquele perfil ou seja superuser).
    Se condominio_id for passado, filtra pelos vínculos com aquele condomínio.
    """
    if not user or not user.is_authenticated:
        return []

    cid = _resolve_request_condominio_id(request, condominio_id=condominio_id)

    if user.is_superuser:
        all_roles = ["SINDICO", "SUBSINDICO", "CONSELHEIRO", "CONDOMINO", "INQUILINO", "FUNCIONARIO"]
        if request:
            active_role = request.headers.get("X-Active-Role") or getattr(request, "query_params", {}).get("active_role")
            if active_role in all_roles:
                return [active_role]
        return all_roles

    vinculos_qs = user.condominios.filter(ativo=True)
    if cid:
        vinculos_qs = vinculos_qs.filter(condominio_id=cid)
    explicit_profiles = set(vinculos_qs.values_list("perfil__codigo", flat=True))
    profiles = set(explicit_profiles)

    if hasattr(user, "pessoa") and user.pessoa:
        cargos = user.pessoa.cargos_gestao.filter(ativo=True)
        if cid:
            cargos = cargos.filter(condominio_id=cid)
        for c in cargos.values_list("cargo", flat=True):
            if c in ["CONSELHEIRO_FISCAL", "CONSELHEIRO_CONSULTIVO"]:
                profiles.add("CONSELHEIRO")
            else:
                profiles.add(c)
        vinculos = user.pessoa.vinculos_unidade.filter(data_fim__isnull=True)
        if cid:
            vinculos = vinculos.filter(unidade__condominio_id=cid)
        if vinculos.exists() and "INQUILINO" not in explicit_profiles:
            tipos_vinculo = set(vinculos.values_list("tipo", flat=True))
            if tipos_vinculo == {"INQUILINO"} and "CONDOMINO" not in explicit_profiles:
                profiles.add("INQUILINO")
            else:
                profiles.add("CONDOMINO")
        funcs = user.pessoa.dados_funcionario.filter(ativo=True)
        if cid:
            funcs = funcs.filter(condominio_id=cid)
        if funcs.exists():
            profiles.add("FUNCIONARIO")

    if request:
        active_role = request.headers.get("X-Active-Role") or getattr(request, "query_params", {}).get("active_role")
        if active_role and active_role in profiles:
            return [active_role]

    return list(profiles)


class IsSuperUser(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_superuser)


class CondominioGlobalPermission(permissions.BasePermission):
    """
    Condomínios só podem ser criados, editados ou excluídos pelo Superusuário (Super Painel).
    Usuários comuns (Síndico, etc.) só podem visualizar (SAFE_METHODS).
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return bool(request.user.is_superuser)


class IsSindico(permissions.BasePermission):
    """
    Permissão para Síndicos (ou Subsíndico com acesso total delegado, ou superusuário).
    Acesso total a todas as operações, inclusive exclusão e configurações críticas.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        return has_sindico_full_access(request.user, request=request)


class IsSindicoOrSubSindico(permissions.BasePermission):
    """
    Síndico e Subsíndico têm acesso de leitura, criação e edição.
    Exclusão (DELETE) é permitida ao Síndico, superuser ou Subsíndico com acesso total delegado.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True

        if has_sindico_full_access(request.user, request=request):
            return True

        profiles = get_user_profiles(request.user, request=request)
        if "SUBSINDICO" in profiles:
            if request.method == "DELETE":
                return False
            return True
        return False


class CondominioModulePermission(permissions.BasePermission):
    """
    Regra geral para os módulos do condomínio:
    - SAFE_METHODS (GET, HEAD, OPTIONS):
      - Síndico, Subsíndico, Conselheiro e Funcionário podem visualizar.
      - Condômino pode visualizar unidades/pessoas de forma restrita (suas próprias).
    - Métodos de Escrita (POST, PUT, PATCH):
      - Síndico e Subsíndico têm permissão.
    - Método DELETE:
      - Síndico, superusuário ou Subsíndico com acesso total delegado.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True

        profiles = get_user_profiles(request.user, request=request)

        # Se for método de leitura
        if request.method in permissions.SAFE_METHODS:
            return len(profiles) > 0

        if has_sindico_full_access(request.user, request=request):
            return True

        # Subsíndico sem acesso total delegado pode criar e atualizar, mas não deletar
        if request.method == "DELETE":
            return False

        return "SUBSINDICO" in profiles


class UserManagementPermission(permissions.BasePermission):
    """
    Gerenciamento de Usuários e Perfis:
    - Leitura (GET): Síndico e Subsíndico.
    - Criação, Edição e Exclusão de contas de usuário: Síndico, superusuário ou Subsíndico com acesso total delegado.
    - O próprio usuário pode ler seus dados (/api/auth/me/).
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True

        if has_sindico_full_access(request.user, request=request):
            return True

        profiles = get_user_profiles(request.user, request=request)
        if request.method in permissions.SAFE_METHODS:
            return ("SINDICO" in profiles) or ("SUBSINDICO" in profiles)

        return False


class ContaBancariaPermission(permissions.BasePermission):
    """
    Contas Bancárias do Condomínio:
    - Leitura (GET): Síndico, Subsíndico, Conselheiro e demais gestores.
    - Criação, Edição e Exclusão (POST, PUT, PATCH, DELETE): Síndico, superusuário ou Subsíndico com acesso total delegado.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True

        if has_sindico_full_access(request.user, request=request):
            return True

        profiles = get_user_profiles(request.user, request=request)
        if request.method in permissions.SAFE_METHODS:
            return any(p in profiles for p in ["SINDICO", "SUBSINDICO", "CONSELHEIRO"])

        return False
