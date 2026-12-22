import logging

from rest_framework import serializers, viewsets, permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from django.contrib.auth import get_user_model
from django.db.models import Count, Q, Prefetch
from django.core.mail import EmailMessage
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import Http404
from django.contrib.auth.password_validation import validate_password
from django.shortcuts import get_object_or_404
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError

from .models import (
    Condominio,
    Unidade,
    Pessoa,
    VinculoPessoaUnidade,
    Funcionario,
    CargoCondominial,
    Perfil,
    UsuarioCondominio,
    ConfiguracaoSMTP,
    EspacoComum,
    ReservaEspaco,
    BloqueioEspaco,
)
from .email_utils import obter_conexao_email_condominio, enviar_email_teste_smtp
from .audit import registrar_auditoria
from .permissions import can_read_financeiro_gestao
logger = logging.getLogger(__name__)

from .serializers import (
    CondominioSerializer,
    UnidadeSerializer,
    PessoaSerializer,
    VinculoPessoaUnidadeSerializer,
    FuncionarioSerializer,
    CargoCondominialSerializer,
    PerfilSerializer,
    UsuarioSerializer,
    UsuarioCondominioSerializer,
    ConfiguracaoSMTPSerializer,
    EspacoComumSerializer,
    ReservaEspacoSerializer,
    BloqueioEspacoSerializer,
    ensure_default_perfis,
    get_or_create_perfil_by_codigo,
)
from .permissions import (
    IsSindico,
    IsSindicoOrSubSindico,
    CondominioModulePermission,
    CondominioGlobalPermission,
    UserManagementPermission,
    clear_request_perm_cache,
    get_user_profiles,
    has_sindico_full_access,
    subsindico_has_full_access,
    get_request_condominios,
    resolve_request_condominio,
    is_condominio_manager,
)

Usuario = get_user_model()

GENERIC_RESET_RESPONSE = {
    "success": True,
    "detail": "Se o CPF informado estiver vinculado a uma conta ativa com e-mail cadastrado, você receberá as instruções de recuperação em instantes.",
}


class ThrottledTokenObtainPairView(TokenObtainPairView):
    throttle_scope = "auth_login"


class ThrottledTokenRefreshView(TokenRefreshView):
    throttle_scope = "auth_refresh"


class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary="Encerra a sessão invalidando o refresh token",
        request=inline_serializer(
            name="LogoutPayload",
            fields={
                "refresh": serializers.CharField(
                    help_text="Refresh token JWT a ser invalidado."
                ),
            },
        ),
        responses={
            204: None,
            400: inline_serializer(
                name="LogoutBadRequestResponse",
                fields={"detail": serializers.CharField()},
            ),
            403: inline_serializer(
                name="LogoutForbiddenResponse",
                fields={"detail": serializers.CharField()},
            ),
        },
    )
    def post(self, request):
        refresh_str = request.data.get("refresh")
        if not refresh_str:
            return Response(
                {"detail": "Refresh token é obrigatório."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            token = RefreshToken(refresh_str)
            if str(token.get("user_id")) != str(request.user.id):
                return Response({"detail": "Token não pertence ao usuário autenticado."}, status=status.HTTP_403_FORBIDDEN)
            token.blacklist()
        except TokenError:
            return Response(status=status.HTTP_204_NO_CONTENT)
        return Response(status=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------------
# Endpoint: /api/auth/register-condomino/ (Cadastro público pelo morador)
# ---------------------------------------------------------------------------
class RegisterCondominoView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_scope = "auth_register"

    @extend_schema(
        summary="Cadastro de primeiro acesso do morador via CPF",
        request=inline_serializer(
            name="RegisterCondominoPayload",
            fields={
                "cpf": serializers.CharField(
                    help_text="CPF do morador (com ou sem pontuação)."
                ),
                "password": serializers.CharField(
                    write_only=True,
                    help_text="Senha desejada para o primeiro acesso.",
                ),
                "email": serializers.CharField(
                    required=False,
                    allow_blank=True,
                    help_text="E-mail para confirmação de cadastro (opcional se já cadastrado na pessoa).",
                ),
            },
        ),
        responses={
            201: inline_serializer(
                name="RegisterCondominoResponse",
                fields={
                    "success": serializers.BooleanField(),
                    "detail": serializers.CharField(),
                    "message": serializers.CharField(),
                    "username": serializers.CharField(),
                    "cpf": serializers.CharField(),
                    "email": serializers.CharField(),
                },
            ),
            400: inline_serializer(
                name="RegisterCondominoBadRequestResponse",
                fields={
                    "detail": serializers.CharField(),
                    "errors": serializers.ListField(
                        child=serializers.CharField(), required=False
                    ),
                },
            ),
            403: inline_serializer(
                name="RegisterCondominoForbiddenResponse",
                fields={"detail": serializers.CharField()},
            ),
            404: inline_serializer(
                name="RegisterCondominoNotFoundResponse",
                fields={"detail": serializers.CharField()},
            ),
        },
    )
    def post(self, request):
        from django.conf import settings

        if not getattr(settings, "ALLOW_FIRST_ACCESS_REGISTRATION", False):
            return Response(
                {
                    "detail": "O auto-cadastro de primeiro acesso está desabilitado. Solicite suas credenciais de acesso ao Síndico ou à administração do condomínio."
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        cpf = (request.data.get("cpf") or "").strip()
        password = (request.data.get("password") or "").strip()
        email = (request.data.get("email") or "").strip()

        if not cpf:
            return Response(
                {"detail": "Informe o seu CPF para validação."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Remove caracteres especiais do CPF para busca flexível
        cpf_clean = "".join(filter(str.isdigit, cpf))
        if len(cpf_clean) != 11:
            return Response(
                {"detail": "Informe um CPF válido com 11 dígitos."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        cpf_formatado = f"{cpf_clean[:3]}.{cpf_clean[3:6]}.{cpf_clean[6:9]}-{cpf_clean[9:]}"

        # Busca a pessoa pelo CPF exato ou apenas números
        pessoa = (
            Pessoa.objects.filter(cpf=cpf_formatado).first()
            or Pessoa.objects.filter(cpf=cpf).first()
            or Pessoa.objects.filter(cpf=cpf_clean).first()
        )

        if not pessoa:
            # Tenta encontrar correspondente por números
            all_pessoas = Pessoa.objects.exclude(cpf__isnull=True).exclude(cpf="")
            for p in all_pessoas:
                if "".join(filter(str.isdigit, p.cpf or "")) == cpf_clean:
                    pessoa = p
                    break

        if not pessoa:
            return Response(
                {
                    "detail": "CPF não localizado no cadastro de moradores/condôminos. Entre em contato com a administração do seu condomínio."
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        if hasattr(pessoa, "usuario") and pessoa.usuario:
            return Response(
                {
                    "detail": f"Já existe um acesso cadastrado para este CPF (login: {pessoa.usuario.username}). Faça login ou entre em contato com a administração."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not password:
            return Response(
                {"detail": "Preencha a senha desejada para o seu acesso."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            validate_password(password)
        except DjangoValidationError as exc:
            errors = list(exc.messages)
            return Response({"detail": " ".join(errors), "errors": errors}, status=status.HTTP_400_BAD_REQUEST)

        # O login do morador passa a ser o próprio CPF (apenas dígitos, aceitando login com ou sem pontuação)
        username = cpf_clean
        if Usuario.objects.filter(Q(username=cpf_clean) | Q(username=cpf_formatado)).exists():
            return Response(
                {"detail": "Já existe um usuário registrado com este CPF. Faça login com seu CPF e senha."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user_email = email or pessoa.email
        if not user_email:
            return Response(
                {"detail": "É obrigatório fornecer um e-mail para receber a confirmação de cadastro."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Cria o Usuário vinculado à Pessoa utilizando o CPF como login
        user = Usuario.objects.create_user(
            username=username,
            email=user_email,
            password=password,
            first_name=pessoa.nome.split()[0] if pessoa.nome else "",
            last_name=" ".join(pessoa.nome.split()[1:]) if pessoa.nome and len(pessoa.nome.split()) > 1 else "",
            pessoa=pessoa,
            is_active=True,
        )

        # Atualiza o e-mail da pessoa se não tinha
        if not pessoa.email:
            pessoa.email = user_email
            pessoa.save(update_fields=["email"])

        # Identifica os condomínios da pessoa através dos vínculos de unidade
        vinculos_unidade = pessoa.vinculos_unidade.filter(data_fim__isnull=True).select_related("unidade__condominio")
        condominios_ids = set([v.unidade.condominio_id for v in vinculos_unidade])

        # Se não tiver vínculo ativo de unidade, verifica se tem em qualquer outro módulo
        if not condominios_ids:
            condominios_ids = set(pessoa.vinculos_unidade.values_list("unidade__condominio_id", flat=True))

        perfil_condomino, _ = Perfil.objects.get_or_create(
            codigo=Perfil.CodigoPerfil.CONDOMINO,
            defaults={"nome": "Condômino", "descricao": "Perfil padrão morador"},
        )

        for c_id in condominios_ids:
            UsuarioCondominio.objects.get_or_create(
                usuario=user,
                condominio_id=c_id,
                defaults={"perfil": perfil_condomino, "ativo": True},
            )

        # Envia e-mail de confirmação de cadastro usando o SMTP do condomínio (ou fallback global)
        condo_principal = Condominio.objects.filter(id__in=condominios_ids).first() if condominios_ids else None
        assunto = "Confirmação de Cadastro - CondoGestão"
        mensagem = (
            f"Olá {pessoa.nome},\n\n"
            f"Seu acesso ao CondoGestão foi criado com sucesso!\n\n"
            f"Dados de Acesso:\n"
            f"Login (CPF): {cpf_formatado}\n"
            f"E-mail: {user.email}\n\n"
            f"Agora você pode acessar o portal utilizando o seu CPF e a senha cadastrada.\n\n"
            f"Atenciosamente,\nAdministração do Condomínio"
        )
        try:
            connection, remetente, reply_to, _origem = obter_conexao_email_condominio(condo_principal)
            EmailMessage(
                subject=assunto,
                body=mensagem,
                from_email=remetente,
                to=[user_email],
                reply_to=reply_to,
                connection=connection,
            ).send(fail_silently=True)
        except Exception as mail_err:
            print("Aviso: Falha ao enviar e-mail de confirmação:", mail_err)

        return Response(
            {
                "success": True,
                "detail": f"Acesso cadastrado com sucesso! Utilize seu CPF ({cpf_formatado}) para entrar no sistema. Enviamos a confirmação para {user_email}.",
                "message": f"Acesso cadastrado com sucesso! Utilize seu CPF ({cpf_formatado}) para entrar no sistema.",
                "username": user.username,
                "cpf": cpf_formatado,
                "email": user_email,
            },
            status=status.HTTP_201_CREATED,
        )


def _mascarar_email(email: str) -> str:
    if not email or "@" not in email:
        return ""
    local, dominio = email.split("@", 1)
    if len(local) <= 2:
        local_mask = local[0] + "***" if local else "***"
    else:
        local_mask = f"{local[:2]}***{local[-1]}"
    return f"{local_mask}@{dominio}"


def _obter_base_url_recuperacao(request) -> str:
    """
    Resolve a URL base do frontend para montar o link de recuperação de senha:
    1. Prioriza a variável de ambiente `FRONTEND_BASE_URL` ou um `settings.FRONTEND_BASE_URL` customizado (ideal para Produção).
    2. Em desenvolvimento (quando `FRONTEND_BASE_URL` está no default localhost), caso a requisição traga o header `Origin`
       do navegador (ex: porta diferente ou link de túnel), utiliza o `Origin`.
    3. Caso contrário, utiliza `settings.FRONTEND_BASE_URL`.
    """
    import os
    from django.conf import settings

    env_url = (os.getenv("FRONTEND_BASE_URL") or "").strip().rstrip("/")
    if env_url:
        return env_url

    configured_url = getattr(settings, "FRONTEND_BASE_URL", "http://localhost:5173").rstrip("/")
    if configured_url and configured_url != "http://localhost:5173":
        return configured_url

    origin = (request.headers.get("Origin") or "").strip().rstrip("/")
    if origin.startswith("http://") or origin.startswith("https://"):
        return origin

    return configured_url or "http://localhost:5173"


# ---------------------------------------------------------------------------
# Endpoint: /api/auth/password-reset/ (Solicitação de recuperação via CPF)
# ---------------------------------------------------------------------------
class PasswordResetRequestView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_scope = "auth_password_reset"

    @extend_schema(
        summary="Solicita recuperação de senha por CPF",
        request=inline_serializer(
            name="PasswordResetPayload",
            fields={
                "cpf": serializers.CharField(
                    help_text="CPF do morador (com ou sem pontuação)."
                ),
            },
        ),
        responses={
            200: inline_serializer(
                name="PasswordResetGenericResponse",
                fields={
                    "success": serializers.BooleanField(),
                    "detail": serializers.CharField(),
                },
            ),
            400: inline_serializer(
                name="PasswordResetRequestBadRequestResponse",
                fields={"detail": serializers.CharField()},
            ),
        },
    )
    def post(self, request):
        import html as html_lib
        from django.conf import settings
        from django.contrib.auth.tokens import default_token_generator
        from django.core.mail import EmailMultiAlternatives
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode

        cpf = (request.data.get("cpf") or "").strip()
        cpf_clean = "".join(filter(str.isdigit, cpf))
        if len(cpf_clean) != 11:
            return Response(
                {"detail": "Informe um CPF válido com 11 dígitos."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        cpf_formatado = f"{cpf_clean[:3]}.{cpf_clean[3:6]}.{cpf_clean[6:9]}-{cpf_clean[9:]}"

        # Localiza a Pessoa pelo CPF
        pessoa = (
            Pessoa.objects.filter(cpf=cpf_formatado).first()
            or Pessoa.objects.filter(cpf=cpf).first()
            or Pessoa.objects.filter(cpf=cpf_clean).first()
        )
        if not pessoa:
            for p in Pessoa.objects.exclude(cpf__isnull=True).exclude(cpf=""):
                if "".join(filter(str.isdigit, p.cpf or "")) == cpf_clean:
                    pessoa = p
                    break

        # Também verifica se há usuário com username = CPF mesmo sem pessoa vinculada
        user = None
        if pessoa and hasattr(pessoa, "usuario") and pessoa.usuario:
            user = pessoa.usuario
        else:
            user = (
                Usuario.objects.filter(username=cpf_clean).first()
                or Usuario.objects.filter(username=cpf_formatado).first()
            )

        if not user or not user.is_active:
            return Response(GENERIC_RESET_RESPONSE, status=status.HTTP_200_OK)

        email_destino = ((pessoa.email if pessoa else "") or user.email or "").strip()
        if not email_destino:
            return Response(GENERIC_RESET_RESPONSE, status=status.HTTP_200_OK)

        # Sincroniza o e-mail no usuário caso estivesse apenas na Pessoa
        if not user.email:
            user.email = email_destino
            user.save(update_fields=["email"])

        # Gera UID e Token seguros do Django (invalidados automaticamente assim que a senha é alterada)
        uidb64 = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)

        base_url = _obter_base_url_recuperacao(request)
        reset_path = getattr(settings, "PASSWORD_RESET_PATH", "/redefinir-senha")
        if not reset_path.startswith("/"):
            reset_path = f"/{reset_path}"
        reset_path = reset_path.rstrip("/")

        reset_link = f"{base_url}{reset_path}?uid={uidb64}&token={token}"

        # Identifica condomínio principal para usar o SMTP configurado do condomínio
        condo_principal = None
        vinculo_condo = user.condominios.filter(ativo=True).select_related("condominio").first()
        if vinculo_condo:
            condo_principal = vinculo_condo.condominio
        elif pessoa:
            v_unid = pessoa.vinculos_unidade.filter(data_fim__isnull=True).select_related("unidade__condominio").first()
            if v_unid:
                condo_principal = v_unid.unidade.condominio

        nome_morador = (pessoa.nome if pessoa else "") or user.get_full_name() or cpf_formatado
        nome_condo = condo_principal.nome if condo_principal else "CondoGestão"

        assunto = f"Recuperação de Senha - {nome_condo}"
        corpo_texto = (
            f"Olá, {nome_morador}!\n\n"
            f"Recebemos uma solicitação para redefinir a senha de acesso vinculada ao CPF {cpf_formatado}.\n\n"
            f"Para criar uma nova senha, acesse o link abaixo:\n"
            f"{reset_link}\n\n"
            f"Se você não solicitou esta alteração, ignore este e-mail — sua senha atual permanecerá a mesma.\n\n"
            f"Atenciosamente,\nAdministração - {nome_condo}"
        )
        corpo_html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; color: #1e293b; line-height: 1.6;">
            <div style="max-width: 600px; margin: 0 auto; padding: 24px; border: 1px solid #e2e8f0; border-radius: 12px;">
                <h3 style="color: #0f172a; margin-top: 0;">Recuperação de Senha • {html_lib.escape(nome_condo)}</h3>
                <p>Olá, <strong>{html_lib.escape(nome_morador)}</strong>!</p>
                <p>Recebemos uma solicitação para redefinir a senha de acesso vinculada ao CPF <strong>{html_lib.escape(cpf_formatado)}</strong>.</p>
                <div style="margin: 24px 0; text-align: center;">
                    <a href="{html_lib.escape(reset_link)}"
                       style="display: inline-block; background-color: #2563eb; color: #ffffff; font-weight: bold; text-decoration: none; padding: 12px 24px; border-radius: 8px; font-size: 14px;">
                        Redefinir Minha Senha
                    </a>
                </div>
                <p style="font-size: 12.5px; color: #475569;">
                    Ou copie e cole este link no seu navegador:<br/>
                    <a href="{html_lib.escape(reset_link)}" style="color: #2563eb; word-break: break-all;">{html_lib.escape(reset_link)}</a>
                </p>
                <p style="font-size: 12px; color: #64748b; border-top: 1px solid #e2e8f0; padding-top: 12px; margin-bottom: 0;">
                    Caso não tenha solicitado a recuperação de senha, basta desconsiderar esta mensagem.
                </p>
            </div>
        </body>
        </html>
        """

        try:
            connection, remetente, reply_to, _origem = obter_conexao_email_condominio(condo_principal)
            msg = EmailMultiAlternatives(
                subject=assunto,
                body=corpo_texto,
                from_email=remetente,
                to=[email_destino],
                reply_to=reply_to,
                connection=connection,
            )
            msg.attach_alternative(corpo_html, "text/html")
            msg.send(fail_silently=False)
        except Exception:
            logger.exception("Falha SMTP ao enviar recuperação de senha para user_id=%s", user.id)
            return Response(GENERIC_RESET_RESPONSE, status=status.HTTP_200_OK)

        return Response(GENERIC_RESET_RESPONSE, status=status.HTTP_200_OK)


# ---------------------------------------------------------------------------
# Endpoint: /api/auth/password-reset-confirm/ (Validação do token e nova senha)
# ---------------------------------------------------------------------------
class PasswordResetConfirmView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_scope = "auth_password_reset"

    def _resolver_usuario_e_validar_token(self, uidb64: str, token: str):
        from django.contrib.auth.tokens import default_token_generator
        from django.utils.encoding import force_str
        from django.utils.http import urlsafe_base64_decode

        if not uidb64 or not token:
            return None
        try:
            uid = force_str(urlsafe_base64_decode(uidb64))
            user = Usuario.objects.select_related("pessoa").get(pk=uid, is_active=True)
        except Exception:
            return None

        if not default_token_generator.check_token(user, token):
            return None
        return user

    @extend_schema(
        summary="Valida se o link de recuperação ainda é válido",
        parameters=[
            OpenApiParameter(
                name="uid",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                required=True,
                description="UID do usuário codificado em base64.",
            ),
            OpenApiParameter(
                name="token",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                required=True,
                description="Token de recuperação gerado pelo Django.",
            ),
        ],
        responses={
            200: inline_serializer(
                name="PasswordResetConfirmValidateResponse",
                fields={
                    "valid": serializers.BooleanField(),
                    "nome": serializers.CharField(),
                    "cpf": serializers.CharField(
                        help_text="CPF mascarado (apenas os dois últimos dígitos)."
                    ),
                },
            ),
            400: inline_serializer(
                name="PasswordResetConfirmInvalidLinkResponse",
                fields={
                    "valid": serializers.BooleanField(),
                    "detail": serializers.CharField(),
                },
            ),
        },
    )
    def get(self, request):
        """Valida se o link (uid + token) ainda é válido antes do morador digitar a nova senha."""
        uidb64 = (request.query_params.get("uid") or "").strip()
        token = (request.query_params.get("token") or "").strip()
        user = self._resolver_usuario_e_validar_token(uidb64, token)
        if not user:
            return Response(
                {"valid": False, "detail": "Este link de recuperação é inválido ou já expirou. Solicite um novo link."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        cpf_info = user.pessoa.cpf if (hasattr(user, "pessoa") and user.pessoa and user.pessoa.cpf) else user.username
        cpf_clean_info = "".join(filter(str.isdigit, cpf_info or ""))
        nome_info = (user.pessoa.nome if (hasattr(user, "pessoa") and user.pessoa) else user.get_full_name()) or user.username
        return Response(
            {
                "valid": True,
                "nome": nome_info,
                "cpf": f"***.***.***-{cpf_clean_info[-2:]}" if len(cpf_clean_info) == 11 else "",
            },
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        summary="Redefine a senha com uid, token e nova senha",
        request=inline_serializer(
            name="PasswordResetConfirmPayload",
            fields={
                "uid": serializers.CharField(),
                "token": serializers.CharField(),
                "password": serializers.CharField(write_only=True),
            },
        ),
        responses={
            200: inline_serializer(
                name="PasswordResetConfirmResponse",
                fields={
                    "success": serializers.BooleanField(),
                    "login": serializers.CharField(),
                    "detail": serializers.CharField(),
                },
            ),
            400: inline_serializer(
                name="PasswordResetConfirmBadRequestResponse",
                fields={
                    "detail": serializers.CharField(),
                    "errors": serializers.ListField(
                        child=serializers.CharField(), required=False
                    ),
                },
            ),
        },
    )
    def post(self, request):
        uidb64 = (request.data.get("uid") or "").strip()
        token = (request.data.get("token") or "").strip()
        password = (request.data.get("password") or "").strip()

        user = self._resolver_usuario_e_validar_token(uidb64, token)
        if not user:
            return Response(
                {"detail": "Este link de recuperação é inválido ou já expirou. Solicite um novo link na tela de login."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            validate_password(password, user=user)
        except DjangoValidationError as exc:
            errors = list(exc.messages)
            return Response(
                {"detail": " ".join(errors), "errors": errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.set_password(password)
        user.save(update_fields=["password"])

        cpf_login = user.pessoa.cpf if (hasattr(user, "pessoa") and user.pessoa and user.pessoa.cpf) else user.username
        return Response(
            {
                "success": True,
                "login": cpf_login,
                "detail": "Sua senha foi redefinida com sucesso! Você já pode entrar com seu CPF e a nova senha.",
            },
            status=status.HTTP_200_OK,
        )


# ---------------------------------------------------------------------------
# Endpoint: /api/auth/me/
# ---------------------------------------------------------------------------
class CurrentUserView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary="Retorna o usuário autenticado, perfis e vínculos",
        responses={
            200: inline_serializer(
                name="CurrentUserResponse",
                fields={
                    "id": serializers.IntegerField(),
                    "username": serializers.CharField(),
                    "email": serializers.CharField(),
                    "first_name": serializers.CharField(),
                    "last_name": serializers.CharField(),
                    "is_superuser": serializers.BooleanField(),
                    "pessoa_id": serializers.IntegerField(allow_null=True),
                    "pessoa_nome": serializers.CharField(allow_null=True),
                    "perfis": serializers.ListField(child=serializers.CharField()),
                    "perfil_principal": serializers.CharField(),
                    "subsindico_acesso_total": serializers.BooleanField(),
                    "vinculos_condominios": serializers.ListField(
                        child=serializers.DictField()
                    ),
                    "unidades_vinculadas": serializers.ListField(
                        child=serializers.DictField()
                    ),
                },
            ),
        },
    )
    def get(self, request):
        user = request.user
        vinculos_qs = user.condominios.filter(ativo=True).select_related("condominio", "perfil")
        cargos_acesso_total_condos = set()
        if hasattr(user, "pessoa") and user.pessoa:
            cargos_acesso_total_condos = set(
                user.pessoa.cargos_gestao.filter(
                    ativo=True,
                    cargo="SUBSINDICO",
                    acesso_total_sindico=True,
                ).values_list("condominio_id", flat=True)
            )

        vinculos_data = [
            {
                "id": v.id,
                "condominio_id": v.condominio.id,
                "condominio_nome": v.condominio.nome,
                "perfil_codigo": v.perfil.codigo,
                "perfil_nome": v.perfil.nome,
                "acesso_total_sindico": bool(
                    v.perfil.codigo == "SINDICO"
                    or v.acesso_total_sindico
                    or (v.perfil.codigo == "SUBSINDICO" and v.condominio_id in cargos_acesso_total_condos)
                ),
            }
            for v in vinculos_qs
        ]

        condos_adicionados = set([v["condominio_id"] for v in vinculos_data])
        if hasattr(user, "pessoa") and user.pessoa:
            for cg in user.pessoa.cargos_gestao.filter(ativo=True).select_related("condominio"):
                if cg.condominio_id not in condos_adicionados:
                    codigo_cargo = "CONSELHEIRO" if cg.cargo in ["CONSELHEIRO_FISCAL", "CONSELHEIRO_CONSULTIVO"] else cg.cargo
                    vinculos_data.append({
                        "id": f"cargo_{cg.id}",
                        "condominio_id": cg.condominio.id,
                        "condominio_nome": cg.condominio.nome,
                        "perfil_codigo": codigo_cargo,
                        "perfil_nome": cg.get_cargo_display(),
                        "acesso_total_sindico": bool(codigo_cargo == "SINDICO" or (codigo_cargo == "SUBSINDICO" and cg.acesso_total_sindico)),
                    })
                    condos_adicionados.add(cg.condominio_id)
            for vu in user.pessoa.vinculos_unidade.filter(data_fim__isnull=True).select_related("unidade__condominio"):
                if vu.unidade.condominio_id not in condos_adicionados:
                    is_inq = vu.tipo == VinculoPessoaUnidade.TipoVinculo.INQUILINO
                    vinculos_data.append({
                        "id": f"vinculo_{vu.id}",
                        "condominio_id": vu.unidade.condominio.id,
                        "condominio_nome": vu.unidade.condominio.nome,
                        "perfil_codigo": "INQUILINO" if is_inq else "CONDOMINO",
                        "perfil_nome": "Inquilino" if is_inq else "Condômino",
                        "acesso_total_sindico": False,
                    })
                    condos_adicionados.add(vu.unidade.condominio_id)
            for fn in user.pessoa.dados_funcionario.filter(ativo=True).select_related("condominio"):
                if fn.condominio_id not in condos_adicionados:
                    vinculos_data.append({
                        "id": f"func_{fn.id}",
                        "condominio_id": fn.condominio.id,
                        "condominio_nome": fn.condominio.nome,
                        "perfil_codigo": "FUNCIONARIO",
                        "perfil_nome": "Funcionário",
                        "acesso_total_sindico": False,
                    })
                    condos_adicionados.add(fn.condominio_id)

        perfis = list(set([v["perfil_codigo"] for v in vinculos_data]))
        if user.is_superuser:
            perfil_principal = "SINDICO"
            if not perfis:
                perfis = ["SINDICO"]
        else:
            prioridade = ["SINDICO", "SUBSINDICO", "CONSELHEIRO", "CONDOMINO", "INQUILINO", "FUNCIONARIO"]
            perfil_principal = "CONDOMINO"
            for p in prioridade:
                if p in perfis:
                    perfil_principal = p
                    break

        unidades_vinculadas = []
        if hasattr(user, "pessoa") and user.pessoa:
            for v in user.pessoa.vinculos_unidade.filter(data_fim__isnull=True).select_related("unidade__condominio"):
                unidades_vinculadas.append({
                    "vinculo_id": v.id,
                    "tipo": v.get_tipo_display(),
                    "responsavel": v.responsavel,
                    "unidade_id": v.unidade.id,
                    "identificador": v.unidade.identificador,
                    "bloco": v.unidade.bloco_torre,
                    "condominio_id": v.unidade.condominio.id,
                    "condominio_nome": v.unidade.condominio.nome,
                })

        return Response({
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "is_superuser": user.is_superuser,
            "pessoa_id": user.pessoa_id if hasattr(user, "pessoa") and user.pessoa else None,
            "pessoa_nome": user.pessoa.nome if hasattr(user, "pessoa") and user.pessoa else None,
            "perfis": perfis,
            "perfil_principal": perfil_principal,
            "subsindico_acesso_total": subsindico_has_full_access(user),
            "vinculos_condominios": vinculos_data,
            "unidades_vinculadas": unidades_vinculadas,
        })


# ---------------------------------------------------------------------------
# Endpoint: /api/dashboard/stats/
# ---------------------------------------------------------------------------
class DashboardStatsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary="Estatísticas do dashboard e informações da última prestação",
        responses={
            200: inline_serializer(
                name="DashboardStatsResponse",
                fields={
                    "is_sindico": serializers.BooleanField(),
                    "is_gestao": serializers.BooleanField(),
                    "condominio_atual": serializers.DictField(),
                    "equipe_gestao": serializers.DictField(),
                    "ultima_prestacao": serializers.DictField(allow_null=True),
                },
            ),
        },
    )
    def get(self, request):
        user = request.user
        condos = get_request_condominios(request)

        # Condomínio ativo
        condominios_qs = Condominio.objects.filter(ativo=True)
        if condos is not None:
            condominios_qs = condominios_qs.filter(id__in=condos)

        active_condo = condominios_qs.first()

        # Helper para buscar identificador da unidade da pessoa
        def get_unidade_str(pessoa, condo_id=None):
            if not pessoa:
                return None
            vu = pessoa.vinculos_unidade.filter(data_fim__isnull=True)
            if condo_id:
                vu = vu.filter(unidade__condominio_id=condo_id)
            v_obj = vu.select_related("unidade").first()
            if v_obj and v_obj.unidade:
                bloco = f" ({v_obj.unidade.bloco_torre})" if v_obj.unidade.bloco_torre else ""
                return f"{v_obj.unidade.identificador}{bloco}"
            return None

        # 1. Equipe & Gestão (Síndicos, Subsíndicos, Conselheiros)
        mandatos_qs = CargoCondominial.objects.filter(ativo=True).select_related("pessoa", "condominio")
        if condos is not None:
            mandatos_qs = mandatos_qs.filter(condominio_id__in=condos)

        sindicos = []
        subsindicos = []
        conselheiros = []

        for m in mandatos_qs.order_by("cargo", "pessoa__nome"):
            item = {
                "id": m.id,
                "nome": m.pessoa.nome,
                "cargo": m.cargo,
                "cargo_display": m.get_cargo_display(),
                "telefone": m.pessoa.telefone or "",
                "email": m.pessoa.email or "",
                "data_inicio": m.data_inicio,
                "data_fim": m.data_fim,
                "isento_condominio": m.isento_condominio,
                "acesso_total_sindico": m.acesso_total_sindico,
                "unidade": get_unidade_str(m.pessoa, m.condominio_id),
                "condominio_nome": m.condominio.nome,
            }
            if m.cargo == CargoCondominial.TipoCargo.SINDICO:
                sindicos.append(item)
            elif m.cargo == CargoCondominial.TipoCargo.SUBSINDICO:
                subsindicos.append(item)
            else:
                conselheiros.append(item)

        # 2. Funcionários
        funcs_qs = Funcionario.objects.filter(ativo=True).select_related("pessoa", "condominio")
        if condos is not None:
            funcs_qs = funcs_qs.filter(condominio_id__in=condos)

        funcionarios = []
        for f in funcs_qs.order_by("cargo", "pessoa__nome"):
            funcionarios.append({
                "id": f.id,
                "nome": f.pessoa.nome,
                "cargo": f.cargo,
                "cargo_display": f.get_cargo_display(),
                "data_admissao": f.data_admissao,
                "telefone": f.pessoa.telefone or "",
                "email": f.pessoa.email or "",
                "condominio_nome": f.condominio.nome,
            })

        active_condo_id = active_condo.id if active_condo else None
        is_sindico = has_sindico_full_access(user, request=request, condominio_id=active_condo_id)
        perfis_usuario = get_user_profiles(user, request=request, condominio_id=active_condo_id)
        if perfis_usuario == ["INQUILINO"] or (not perfis_usuario and not user.is_superuser):
            raise PermissionDenied("O perfil de Inquilino possui acesso exclusivo \u00e0 tela 'Meu Espa\u00e7o'.")
        is_gestao = can_read_financeiro_gestao(
            user, request=request, condominio_id=active_condo_id
        )

        # 3. Informações da Última Prestação de Contas
        ultima_prestacao = None
        try:
            from financeiro.models import PeriodoPrestacao
            from financeiro.services import calcular_totais_periodo
            periodos_qs = PeriodoPrestacao.objects.select_related("condominio").all()
            if condos is not None:
                periodos_qs = periodos_qs.filter(condominio_id__in=condos)

            # Gestores (Síndico e Subsíndico) visualizam períodos em qualquer status; demais apenas PUBLICADA
            pode_ver_nao_publicada = is_condominio_manager(user, request=request, condominio_id=active_condo_id)
            if not pode_ver_nao_publicada:
                periodos_qs = periodos_qs.filter(status=PeriodoPrestacao.StatusPeriodo.PUBLICADO)

            p = periodos_qs.order_by("-data_inicio_prestacao").first()
            if p:
                t = calcular_totais_periodo(p)
                ultima_prestacao = {
                    "id": p.id,
                    "condominio_id": p.condominio.id,
                    "condominio_nome": p.condominio.nome,
                    "mes_referencia_rotulo": p.mes_referencia_rotulo,
                    "status": p.status,
                    "data_inicio_prestacao": p.data_inicio_prestacao,
                    "data_fim_prestacao": p.data_fim_prestacao,
                    "data_vencimento": p.data_vencimento,
                    "data_assinatura": p.data_assinatura,
                    "sindico_nome": p.sindico_nome,
                    "valor_cota_padrao": float(p.valor_cota_padrao),
                    "cota_extra": float(p.cota_extra) if p.cota_extra else None,
                    "valor_cota_total": float(p.valor_cota_total),
                    "totais": {
                        "total_receitas": float(t["total_receitas"]),
                        "total_cotas_regulares": float(t["total_cotas_regulares"]),
                        "total_receitas_extras": float(t["total_receitas_extras"]),
                        "total_despesas": float(t["total_despesas"]),
                        "total_despesas_fixas": float(t["total_despesas_fixas"]),
                        "total_despesas_variaveis": float(t["total_despesas_variaveis"]),
                        "saldo_mes": float(t["saldo_mes"]),
                        "total_saldo_bancario": float(t["total_saldo_bancario"]),
                        "diferenca_saldo": float(t["diferenca_saldo"]),
                        "observacao_diferenca": t.get("observacao_diferenca", ""),
                    },
                    "cotas_pagas": p.cotas.filter(data_pagamento__isnull=False, isento=False).count() if pode_ver_nao_publicada else None,
                    "cotas_pendentes": p.cotas.filter(data_pagamento__isnull=True, isento=False).count() if pode_ver_nao_publicada else None,
                    "cotas_isentas": p.cotas.filter(isento=True).count() if pode_ver_nao_publicada else None,
                    "cotas_total": p.cotas.filter(isento=False).count() if pode_ver_nao_publicada else None,
                    "unidades_total": p.cotas.count() if pode_ver_nao_publicada else None,
                }
        except Exception:
            logger.exception("Falha ao montar ultima_prestacao no dashboard")

        return Response({
            "is_sindico": is_sindico,
            "is_gestao": is_gestao,
            "condominio_atual": {
                "id": active_condo.id if active_condo else None,
                "nome": active_condo.nome if active_condo else "Condomínio",
            },
            "equipe_gestao": {
                "sindicos": sindicos,
                "subsindicos": subsindicos,
                "conselheiros": conselheiros,
                "funcionarios": funcionarios,
                "total_mandatos": len(sindicos) + len(subsindicos) + len(conselheiros),
                "total_funcionarios": len(funcionarios),
            },
            "ultima_prestacao": ultima_prestacao,
        })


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


def _snapshot_configuracao_smtp(configuracao):
    return {
        "host": configuracao.host,
        "porta": configuracao.porta,
        "usuario_smtp": configuracao.usuario_smtp,
        "usar_tls": configuracao.usar_tls,
        "usar_ssl": configuracao.usar_ssl,
        "ativo": configuracao.ativo,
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


# ---------------------------------------------------------------------------
# ViewSet: Configuração SMTP por Condomínio (Síndico, Subsíndico e Superuser)
# ---------------------------------------------------------------------------
class ConfiguracaoSMTPViewSet(viewsets.ModelViewSet):
    serializer_class = ConfiguracaoSMTPSerializer
    permission_classes = [IsSindicoOrSubSindico]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["condominio", "ativo", "usar_tls", "usar_ssl"]
    search_fields = ["condominio__nome", "host", "usuario_smtp", "email_remetente", "nome_exibicao_remetente"]
    ordering_fields = ["condominio__nome", "updated_at"]

    def get_queryset(self):
        condos = get_request_condominios(self.request)
        qs = ConfiguracaoSMTP.objects.select_related("condominio")
        if condos is not None:
            qs = qs.filter(condominio_id__in=condos)
        return qs

    def _resolver_condominio_autorizado(self, request, condominio_id=None):
        return resolve_request_condominio(request, condominio_id=condominio_id)

    def create(self, request, *args, **kwargs):
        condominio_id = request.data.get("condominio")
        condominio = self._resolver_condominio_autorizado(request, condominio_id=condominio_id)

        existente = ConfiguracaoSMTP.objects.filter(condominio=condominio).first()
        payload = request.data.copy() if hasattr(request.data, "copy") else dict(request.data)
        payload["condominio"] = condominio.id

        if existente:
            dados_anteriores = _snapshot_configuracao_smtp(existente)
            serializer = self.get_serializer(existente, data=payload, partial=True)
            serializer.is_valid(raise_exception=True)
            configuracao = serializer.save()
            registrar_auditoria(
                entidade="ConfiguracaoSMTP",
                registro_id=configuracao.pk,
                acao="UPDATE",
                request=request,
                condominio=condominio,
                dados_anteriores=dados_anteriores,
                dados_novos=_snapshot_configuracao_smtp(configuracao),
                detalhes="Configuração SMTP do condomínio atualizada.",
            )
            return Response(serializer.data, status=status.HTTP_200_OK)

        serializer = self.get_serializer(data=payload)
        serializer.is_valid(raise_exception=True)
        configuracao = serializer.save()
        registrar_auditoria(
            entidade="ConfiguracaoSMTP",
            registro_id=configuracao.pk,
            acao="CREATE",
            request=request,
            condominio=condominio,
            dados_novos=_snapshot_configuracao_smtp(configuracao),
            detalhes="Configuração SMTP do condomínio criada.",
        )
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def perform_update(self, serializer):
        condos = get_request_condominios(self.request)
        novo_condo = serializer.validated_data.get("condominio", serializer.instance.condominio)
        if condos is not None and (
            serializer.instance.condominio_id not in condos or novo_condo.id not in condos
        ):
            raise PermissionDenied("Você não tem permissão para editar a configuração SMTP deste condomínio.")
        dados_anteriores = _snapshot_configuracao_smtp(serializer.instance)
        configuracao = serializer.save()
        registrar_auditoria(
            entidade="ConfiguracaoSMTP",
            registro_id=configuracao.pk,
            acao="UPDATE",
            request=self.request,
            condominio=configuracao.condominio,
            dados_anteriores=dados_anteriores,
            dados_novos=_snapshot_configuracao_smtp(configuracao),
            detalhes="Configuração SMTP do condomínio atualizada.",
        )

    def perform_destroy(self, instance):
        condos = get_request_condominios(self.request)
        if condos is not None and instance.condominio_id not in condos:
            raise PermissionDenied("Você não tem permissão para remover a configuração SMTP deste condomínio.")
        registro_id = instance.pk
        condominio = instance.condominio
        dados_anteriores = _snapshot_configuracao_smtp(instance)
        instance.delete()
        registrar_auditoria(
            entidade="ConfiguracaoSMTP",
            registro_id=registro_id,
            acao="DELETE",
            request=self.request,
            condominio=condominio,
            dados_anteriores=dados_anteriores,
            detalhes="Configuração SMTP do condomínio excluída.",
        )

    @action(detail=False, methods=["get", "post", "put", "patch"], url_path="atual")
    def atual(self, request):
        """
        Obtém ou salva a configuração SMTP do condomínio ativo selecionado pelo Síndico ou Subsíndico.
        """
        condominio = self._resolver_condominio_autorizado(request)
        existente = ConfiguracaoSMTP.objects.filter(condominio=condominio).first()

        if request.method == "GET":
            if existente:
                return Response({
                    "configurado": True,
                    "condominio": condominio.id,
                    "condominio_nome": condominio.nome,
                    "dados": self.get_serializer(existente).data,
                })
            return Response({
                "configurado": False,
                "condominio": condominio.id,
                "condominio_nome": condominio.nome,
                "dados": {
                    "id": None,
                    "condominio": condominio.id,
                    "condominio_nome": condominio.nome,
                    "nome_exibicao_remetente": condominio.nome,
                    "email_remetente": "",
                    "email_resposta": "",
                    "host": "smtp.gmail.com",
                    "porta": 587,
                    "usuario_smtp": "",
                    "possui_senha": False,
                    "usar_tls": True,
                    "usar_ssl": False,
                    "timeout": 15,
                    "ativo": True,
                },
            })

        payload = request.data.copy() if hasattr(request.data, "copy") else dict(request.data)
        payload["condominio"] = condominio.id

        if existente:
            dados_anteriores = _snapshot_configuracao_smtp(existente)
            serializer = self.get_serializer(existente, data=payload, partial=True)
            serializer.is_valid(raise_exception=True)
            configuracao = serializer.save()
            registrar_auditoria(
                entidade="ConfiguracaoSMTP",
                registro_id=configuracao.pk,
                acao="UPDATE",
                request=request,
                condominio=condominio,
                dados_anteriores=dados_anteriores,
                dados_novos=_snapshot_configuracao_smtp(configuracao),
                detalhes="Configuração SMTP do condomínio atualizada.",
            )
            status_code = status.HTTP_200_OK
        else:
            serializer = self.get_serializer(data=payload)
            serializer.is_valid(raise_exception=True)
            configuracao = serializer.save()
            registrar_auditoria(
                entidade="ConfiguracaoSMTP",
                registro_id=configuracao.pk,
                acao="CREATE",
                request=request,
                condominio=condominio,
                dados_novos=_snapshot_configuracao_smtp(configuracao),
                detalhes="Configuração SMTP do condomínio criada.",
            )
            status_code = status.HTTP_201_CREATED

        return Response(
            {
                "configurado": True,
                "condominio": condominio.id,
                "condominio_nome": condominio.nome,
                "dados": serializer.data,
            },
            status=status_code,
        )

    @action(detail=False, methods=["post"], url_path="testar")
    def testar(self, request):
        """
        Envia um e-mail de teste utilizando os dados informados no formulário (ou salvos no condomínio).
        """
        condominio = self._resolver_condominio_autorizado(request)
        existente = ConfiguracaoSMTP.objects.filter(condominio=condominio).first()

        destinatario = (request.data.get("destinatario_teste") or "").strip()
        if not destinatario:
            return Response(
                {"sucesso": False, "detail": "Informe um endereço de e-mail destinatário para o teste."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        host = request.data.get("host") if request.data.get("host") is not None else (existente.host if existente else "")
        porta = request.data.get("porta") if request.data.get("porta") is not None else (existente.porta if existente else 587)
        usuario_smtp = (
            request.data.get("usuario_smtp")
            if request.data.get("usuario_smtp") is not None
            else (existente.usuario_smtp if existente else "")
        )
        senha_informada = request.data.get("senha_smtp")
        if senha_informada:
            senha_smtp = senha_informada
        elif existente and existente.senha_smtp:
            senha_smtp = existente.get_senha_smtp_plain()
        else:
            senha_smtp = ""

        usar_tls = (
            bool(request.data.get("usar_tls"))
            if "usar_tls" in request.data
            else (existente.usar_tls if existente else True)
        )
        usar_ssl = (
            bool(request.data.get("usar_ssl"))
            if "usar_ssl" in request.data
            else (existente.usar_ssl if existente else False)
        )
        timeout = (
            int(request.data.get("timeout") or 15)
            if "timeout" in request.data
            else (existente.timeout if existente else 15)
        )
        nome_exibicao = (
            request.data.get("nome_exibicao_remetente")
            if "nome_exibicao_remetente" in request.data
            else (existente.nome_exibicao_remetente if existente else condominio.nome)
        )
        email_remetente = (
            request.data.get("email_remetente")
            if "email_remetente" in request.data
            else (existente.email_remetente if existente else "")
        )
        email_resposta = (
            request.data.get("email_resposta")
            if "email_resposta" in request.data
            else (existente.email_resposta if existente else "")
        )

        if not host or not usuario_smtp:
            return Response(
                {"sucesso": False, "detail": "Preencha ao menos o Servidor SMTP (Host) e o Usuário SMTP para testar."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            enviar_email_teste_smtp(
                host=host,
                porta=porta,
                usuario_smtp=usuario_smtp,
                senha_smtp=senha_smtp,
                usar_tls=usar_tls,
                usar_ssl=usar_ssl,
                timeout=timeout,
                nome_exibicao_remetente=nome_exibicao,
                email_remetente=email_remetente,
                email_resposta=email_resposta,
                destinatario_teste=destinatario,
                condominio_nome=condominio.nome,
            )
            return Response(
                {
                    "sucesso": True,
                    "message": f"E-mail de teste enviado com sucesso para {destinatario}!",
                },
                status=status.HTTP_200_OK,
            )
        except ValueError as err:
            return Response({"sucesso": False, "detail": str(err)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as err:
            logger.warning("Falha inesperada no teste SMTP da configura\u00e7\u00e3o %s (condom\u00ednio %s): %s", getattr(existente, "pk", None), condominio.pk, err, exc_info=True)
            return Response(
                {"sucesso": False, "detail": "Falha ao conectar ou autenticar no servidor SMTP. Verifique as configura\u00e7\u00f5es e tente novamente."},
                status=status.HTTP_400_BAD_REQUEST,
            )


# ---------------------------------------------------------------------------
# Helpers e ViewSets: Reserva de Espaços Comuns (Deck)
# ---------------------------------------------------------------------------
def _turnos_conflitantes(turno: str):
    """
    Retorna a lista de turnos que entram em conflito com o turno informado.
    - DIA_INTEIRO conflita com qualquer turno no mesmo dia.
    - DIURNO conflita com DIA_INTEIRO e DIURNO.
    - NOTURNO conflita com DIA_INTEIRO e NOTURNO.
    """
    if turno == ReservaEspaco.TurnoReserva.DIURNO:
        return [ReservaEspaco.TurnoReserva.DIA_INTEIRO, ReservaEspaco.TurnoReserva.DIURNO]
    if turno == ReservaEspaco.TurnoReserva.NOTURNO:
        return [ReservaEspaco.TurnoReserva.DIA_INTEIRO, ReservaEspaco.TurnoReserva.NOTURNO]
    return [
        ReservaEspaco.TurnoReserva.DIA_INTEIRO,
        ReservaEspaco.TurnoReserva.DIURNO,
        ReservaEspaco.TurnoReserva.NOTURNO,
    ]


def _usuario_eh_gestor(user, request, condominio_id=None) -> bool:
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    profiles = get_user_profiles(user, request=request, condominio_id=condominio_id)
    return any(p in profiles for p in ["SINDICO", "SUBSINDICO"])


def _unidades_ativas_usuario(user, condominio_id=None):
    if not user or not user.is_authenticated or not getattr(user, "pessoa", None):
        return Unidade.objects.none()
    qs = Unidade.objects.filter(
        vinculos__pessoa=user.pessoa,
        vinculos__data_fim__isnull=True,
    )
    if condominio_id:
        qs = qs.filter(condominio_id=condominio_id)
    return qs.distinct()


def _unidade_possui_inadimplencia(unidade) -> bool:
    from datetime import date as date_cls
    try:
        from financeiro.models import ReceitaCota
        hoje = date_cls.today()
        return ReceitaCota.objects.filter(
            unidade=unidade,
            isento=False,
            data_pagamento__isnull=True,
            data_vencimento__lt=hoje,
        ).exclude(
            status__in=[ReceitaCota.StatusCota.PAGO, ReceitaCota.StatusCota.ISENTO, ReceitaCota.StatusCota.ACORDO]
        ).exists()
    except Exception:
        return False


def _enviar_notificacao_reserva(reserva: ReservaEspaco, evento: str, detalhe_extra: str = ""):
    """
    Envia e-mail informativo ao morador responsável sobre confirmação,
    solicitação pendente, reagendamento, aprovação/recusa ou cancelamento.
    """
    destinatarios = []
    if reserva.pessoa_responsavel and reserva.pessoa_responsavel.email:
        destinatarios.append(reserva.pessoa_responsavel.email)
    if reserva.solicitante and reserva.solicitante.email and reserva.solicitante.email not in destinatarios:
        destinatarios.append(reserva.solicitante.email)

    if not destinatarios:
        return

    data_fmt = reserva.data_reserva.strftime("%d/%m/%Y") if reserva.data_reserva else ""
    turno_lbl = reserva.get_turno_display()
    espaco_nome = reserva.espaco.nome
    condo_nome = reserva.condominio.nome
    unidade_lbl = reserva.unidade.identificador
    if reserva.unidade.bloco_torre:
        unidade_lbl = f"{unidade_lbl} ({reserva.unidade.bloco_torre})"

    titulos = {
        "CRIADA": f"Reserva Confirmada: {espaco_nome} em {data_fmt}",
        "PENDENTE": f"Solicitação de Reserva Recebida: {espaco_nome} em {data_fmt}",
        "REAGENDADA": f"Reserva Reagendada: {espaco_nome} para {data_fmt}",
        "APROVADA": f"Reserva Aprovada: {espaco_nome} em {data_fmt}",
        "RECUSADA": f"Reserva Não Aprovada: {espaco_nome} em {data_fmt}",
        "CANCELADA": f"Reserva Cancelada: {espaco_nome} ({data_fmt})",
    }
    assunto = f"[{condo_nome}] {titulos.get(evento, f'Atualização de Reserva - {espaco_nome}')}"

    nome_morador = (
        reserva.pessoa_responsavel.nome
        if reserva.pessoa_responsavel
        else (reserva.solicitante.get_full_name() or reserva.solicitante.username if reserva.solicitante else "Morador(a)")
    )

    linhas = [
        f"Olá, {nome_morador}!",
        "",
        f"Informamos uma atualização referente à reserva do espaço '{espaco_nome}' no {condo_nome}:",
        "",
        f"• Espaço: {espaco_nome}",
        f"• Unidade: {unidade_lbl}",
        f"• Data: {data_fmt} ({turno_lbl})",
        f"• Status Atual: {reserva.get_status_display()}",
    ]
    if reserva.data_anterior and evento == "REAGENDADA":
        linhas.append(f"• Data Anterior Liberada: {reserva.data_anterior.strftime('%d/%m/%Y')}")
    if reserva.valor_taxa and reserva.valor_taxa > 0:
        linhas.append(f"• Taxa de Reserva: R$ {reserva.valor_taxa:.2f}")
    if detalhe_extra:
        linhas.extend(["", f"Observação / Motivo: {detalhe_extra}"])

    linhas.extend([
        "",
        "Você pode consultar o calendário atualizado a qualquer momento no portal CondoGestão.",
        "",
        f"Atenciosamente,\nAdministração - {condo_nome}",
    ])

    try:
        connection, remetente, reply_to, _origem = obter_conexao_email_condominio(reserva.condominio)
        EmailMessage(
            subject=assunto,
            body="\n".join(linhas),
            from_email=remetente,
            to=destinatarios,
            reply_to=reply_to,
            connection=connection,
        ).send(fail_silently=False)
    except Exception:
        logger.warning("Falha ao enviar e-mail da reserva %s", reserva.id, exc_info=True)


class EspacoComumPermission(permissions.BasePermission):
    """
    Qualquer usuário autenticado do condomínio visualiza os espaços (Deck, etc.).
    Criação e edição das regras do espaço: Síndico e Subsíndico.
    Exclusão: Síndico ou Superusuário.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        if request.user.is_superuser:
            return True
        profiles = get_user_profiles(request.user, request=request)
        if request.method == "DELETE":
            return has_sindico_full_access(request.user, request=request)
        return any(p in profiles for p in ["SINDICO", "SUBSINDICO"])


class EspacoComumViewSet(viewsets.ModelViewSet):
    serializer_class = EspacoComumSerializer
    permission_classes = [EspacoComumPermission]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["condominio", "ativo"]
    search_fields = ["nome", "descricao"]
    ordering_fields = ["nome", "created_at"]

    def _garantir_deck_padrao(self, condominios_ids):
        """
        Garante que cada condomínio ativo consultado já possua o 'Deck' criado
        automaticamente na primeira abertura da tela, facilitando a operação imediata.
        """
        if condominios_ids is None:
            condos = Condominio.objects.filter(ativo=True)
        elif condominios_ids:
            condos = Condominio.objects.filter(id__in=condominios_ids, ativo=True)
        else:
            return

        for condo in condos:
            if not EspacoComum.objects.filter(condominio=condo).exists():
                EspacoComum.objects.create(
                    condominio=condo,
                    nome="Deck & Churrasqueira",
                    descricao="Espaço gourmet de convivência para eventos e confraternizações dos moradores.",
                    capacidade_pessoas=40,
                )

    def get_queryset(self):
        allowed_condos = get_request_condominios(self.request)
        self._garantir_deck_padrao(allowed_condos)

        qs = EspacoComum.objects.select_related("condominio").all()
        if allowed_condos is not None:
            qs = qs.filter(condominio_id__in=allowed_condos)

        if not _usuario_eh_gestor(self.request.user, self.request):
            qs = qs.filter(ativo=True)
        return qs

    def perform_create(self, serializer):
        allowed_condos = get_request_condominios(self.request)
        condominio = serializer.validated_data.get("condominio")
        if allowed_condos is not None and condominio.id not in allowed_condos:
            raise PermissionDenied("Você não tem permissão para criar espaços neste condomínio.")
        serializer.save()


class BloqueioEspacoPermission(permissions.BasePermission):
    """
    Todos os usuários autenticados do condomínio visualizam os dias bloqueados no calendário.
    Criar, editar ou remover bloqueios (manutenção/limpeza/eventos): Síndico e Subsíndico.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return _usuario_eh_gestor(request.user, request)


class BloqueioEspacoViewSet(viewsets.ModelViewSet):
    serializer_class = BloqueioEspacoSerializer
    permission_classes = [BloqueioEspacoPermission]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["condominio", "espaco", "data_bloqueio", "turno"]
    search_fields = ["motivo", "espaco__nome"]
    ordering_fields = ["data_bloqueio", "created_at"]

    def get_queryset(self):
        qs = BloqueioEspaco.objects.select_related("condominio", "espaco", "criado_por", "criado_por__pessoa").all()
        allowed_condos = get_request_condominios(self.request)
        if allowed_condos is not None:
            qs = qs.filter(condominio_id__in=allowed_condos)

        mes = self.request.query_params.get("mes")  # Formato YYYY-MM
        if mes and "-" in mes:
            try:
                ano_str, mes_str = mes.split("-", 1)
                qs = qs.filter(data_bloqueio__year=int(ano_str), data_bloqueio__month=int(mes_str))
            except (ValueError, TypeError):
                logger.debug("Filtro mes inválido ignorado: %r", mes)
        return qs

    def perform_create(self, serializer):
        from django.db import transaction

        espaco = serializer.validated_data["espaco"]
        data_bloqueio = serializer.validated_data["data_bloqueio"]
        turno = serializer.validated_data.get("turno") or ReservaEspaco.TurnoReserva.DIA_INTEIRO
        allowed_condos = get_request_condominios(self.request)
        if allowed_condos is not None and espaco.condominio_id not in allowed_condos:
            raise PermissionDenied("Sem permissão para bloquear datas neste condomínio.")

        if not espaco.permite_turnos:
            turno = ReservaEspaco.TurnoReserva.DIA_INTEIRO

        with transaction.atomic():
            conflitos_turnos = _turnos_conflitantes(turno)
            if BloqueioEspaco.objects.filter(
                espaco=espaco,
                data_bloqueio=data_bloqueio,
                turno__in=conflitos_turnos,
            ).exists():
                raise ValidationError({"data_bloqueio": "Esta data/turno já possui um bloqueio ativo."})

            reserva_ativa = ReservaEspaco.objects.filter(
                espaco=espaco,
                data_reserva=data_bloqueio,
                turno__in=conflitos_turnos,
                status__in=[ReservaEspaco.StatusReserva.CONFIRMADA, ReservaEspaco.StatusReserva.PENDENTE],
            ).select_related("unidade").first()
            if reserva_ativa:
                raise ValidationError(
                    {
                        "data_bloqueio": (
                            f"Existe uma reserva ativa da unidade {reserva_ativa.unidade.identificador} nesta data. "
                            f"Reagende ou cancele a reserva antes de bloquear o dia."
                        )
                    }
                )

            serializer.save(
                condominio=espaco.condominio,
                turno=turno,
                criado_por=self.request.user,
            )


class ReservaEspacoViewSet(viewsets.ModelViewSet):
    """
    Calendário compartilhado e gestão completa de reservas do Deck / Áreas Comuns:
    - Todos os perfis do condomínio visualizam o calendário de ocupação (com privacidade para vizinhos).
    - Morador (CONDOMINO) e Inquilino (INQUILINO) podem reservar para sua unidade, reagendar e cancelar dentro das regras do espaço.
    - Síndico e Subsíndico têm controle geral: reservam para qualquer unidade, aprovam/recusam,
      reagendam ou cancelam a qualquer momento com justificativa.
    """
    serializer_class = ReservaEspacoSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["condominio", "espaco", "unidade", "status", "data_reserva", "turno"]
    search_fields = ["unidade__identificador", "pessoa_responsavel__nome", "titulo_evento"]
    ordering_fields = ["data_reserva", "created_at", "status"]

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        user = self.request.user
        if user and user.is_authenticated and getattr(user, "pessoa", None):
            ctx["user_unidades_ids"] = set(
                user.pessoa.vinculos_unidade.filter(data_fim__isnull=True).values_list("unidade_id", flat=True)
            )
        else:
            ctx["user_unidades_ids"] = set()
        return ctx

    def get_queryset(self):
        qs = ReservaEspaco.objects.select_related(
            "condominio",
            "espaco",
            "unidade",
            "solicitante",
            "pessoa_responsavel",
            "atualizado_por",
            "atualizado_por__pessoa",
        ).all()
        allowed_condos = get_request_condominios(self.request)
        if allowed_condos is not None:
            qs = qs.filter(condominio_id__in=allowed_condos)

        mes = self.request.query_params.get("mes")  # YYYY-MM
        if mes and "-" in mes:
            try:
                ano_str, mes_str = mes.split("-", 1)
                qs = qs.filter(data_reserva__year=int(ano_str), data_reserva__month=int(mes_str))
            except (ValueError, TypeError):
                logger.debug("Filtro mes inválido ignorado: %r", mes)

        apenas_ativas = self.request.query_params.get("ativas")
        if apenas_ativas in ("1", "true", "True"):
            qs = qs.filter(status__in=[ReservaEspaco.StatusReserva.CONFIRMADA, ReservaEspaco.StatusReserva.PENDENTE])

        minhas = self.request.query_params.get("minhas")
        if minhas in ("1", "true", "True"):
            minhas_unidades = _unidades_ativas_usuario(self.request.user)
            qs = qs.filter(Q(solicitante=self.request.user) | Q(unidade__in=minhas_unidades))

        return qs

    def _validar_disponibilidade_e_regras(
        self,
        *,
        espaco: EspacoComum,
        unidade: Unidade,
        data_reserva,
        turno: str,
        is_gestor: bool,
        ignorar_reserva_id=None,
        forcar_regras: bool = False,
    ):
        from datetime import date as date_cls

        hoje = date_cls.today()
        if not espaco.ativo and not is_gestor:
            raise ValidationError({"espaco": "Este espaço está temporariamente desativado para novas reservas."})

        if unidade.condominio_id != espaco.condominio_id:
            raise ValidationError({"unidade": "A unidade selecionada não pertence ao mesmo condomínio do espaço."})

        if data_reserva < hoje and not (is_gestor and forcar_regras):
            raise ValidationError({"data_reserva": "Não é permitido agendar reserva em data passada."})

        # Regras automáticas para moradores (ou gestores quando não estão forçando exceção administrativa)
        if not is_gestor:
            dias_antecedencia = (data_reserva - hoje).days
            if dias_antecedencia < espaco.antecedencia_minima_dias:
                raise ValidationError(
                    {
                        "data_reserva": (
                            f"A reserva exige antecedência mínima de {espaco.antecedencia_minima_dias} dia(s)."
                        )
                    }
                )
            if espaco.antecedencia_maxima_dias > 0 and dias_antecedencia > espaco.antecedencia_maxima_dias:
                raise ValidationError(
                    {
                        "data_reserva": (
                            f"A reserva pode ser feita com no máximo {espaco.antecedencia_maxima_dias} dias de antecedência."
                        )
                    }
                )

            if espaco.bloquear_inadimplentes and _unidade_possui_inadimplencia(unidade):
                raise ValidationError(
                    {
                        "unidade": (
                            "Constam cotas condominiais vencidas em aberto para esta unidade. "
                            "Regularize a situação financeira ou procure a administração para reservar o espaço."
                        )
                    }
                )

            if espaco.limite_reservas_mes_unidade > 0:
                qs_limite = ReservaEspaco.objects.filter(
                    espaco=espaco,
                    unidade=unidade,
                    data_reserva__year=data_reserva.year,
                    data_reserva__month=data_reserva.month,
                    status__in=[ReservaEspaco.StatusReserva.CONFIRMADA, ReservaEspaco.StatusReserva.PENDENTE],
                )
                if ignorar_reserva_id:
                    qs_limite = qs_limite.exclude(id=ignorar_reserva_id)
                if qs_limite.count() >= espaco.limite_reservas_mes_unidade:
                    raise ValidationError(
                        {
                            "data_reserva": (
                                f"Limite atingido: cada unidade pode ter até {espaco.limite_reservas_mes_unidade} "
                                f"reserva(s) ativa(s) neste espaço por mês."
                            )
                        }
                    )

        conflitos_turnos = _turnos_conflitantes(turno)

        # Verifica bloqueios de manutenção/eventos
        bloqueio = BloqueioEspaco.objects.filter(
            espaco=espaco,
            data_bloqueio=data_reserva,
            turno__in=conflitos_turnos,
        ).first()
        if bloqueio:
            raise ValidationError(
                {"data_reserva": f"Data indisponível para reserva ({bloqueio.motivo})."}
            )

        # Verifica colisão com outra reserva ativa
        qs_conflito = ReservaEspaco.objects.select_for_update().filter(
            espaco=espaco,
            data_reserva=data_reserva,
            turno__in=conflitos_turnos,
            status__in=[ReservaEspaco.StatusReserva.CONFIRMADA, ReservaEspaco.StatusReserva.PENDENTE],
        )
        if ignorar_reserva_id:
            qs_conflito = qs_conflito.exclude(id=ignorar_reserva_id)

        ocupada = qs_conflito.select_related("unidade").first()
        if ocupada:
            raise ValidationError(
                {
                    "data_reserva": (
                        f"Esta data/turno já está reservada para a unidade {ocupada.unidade.identificador}."
                    )
                }
            )

    def create(self, request, *args, **kwargs):
        from django.db import transaction

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        espaco = serializer.validated_data["espaco"]
        unidade = serializer.validated_data["unidade"]
        data_reserva = serializer.validated_data["data_reserva"]
        turno = serializer.validated_data.get("turno") or ReservaEspaco.TurnoReserva.DIA_INTEIRO
        if not espaco.permite_turnos:
            turno = ReservaEspaco.TurnoReserva.DIA_INTEIRO

        allowed_condos = get_request_condominios(request)
        if allowed_condos is not None and espaco.condominio_id not in allowed_condos:
            raise PermissionDenied("Você não tem acesso a este condomínio.")

        is_gestor = _usuario_eh_gestor(request.user, request, condominio_id=espaco.condominio_id)
        profiles = get_user_profiles(request.user, request=request, condominio_id=espaco.condominio_id)

        if not is_gestor:
            if not any(p in profiles for p in ["CONDOMINO", "INQUILINO"]):
                raise PermissionDenied("Apenas moradores/inquilinos vinculados ou a administração podem realizar reservas.")
            minhas_unidades_ids = set(
                _unidades_ativas_usuario(request.user, condominio_id=espaco.condominio_id).values_list("id", flat=True)
            )
            if unidade.id not in minhas_unidades_ids:
                raise PermissionDenied("Você só pode realizar reservas para uma unidade vinculada ao seu cadastro.")

        qtd_convidados = serializer.validated_data.get("quantidade_convidados") or 0
        if espaco.capacidade_pessoas and qtd_convidados > espaco.capacidade_pessoas and not is_gestor:
            raise ValidationError(
                {"quantidade_convidados": f"A capacidade máxima do {espaco.nome} é de {espaco.capacidade_pessoas} pessoas."}
            )

        if not serializer.validated_data.get("aceitou_termo", True):
            raise ValidationError({"aceitou_termo": "É necessário aceitar o Termo de Uso do espaço para concluir a reserva."})

        # Define pessoa responsável
        pessoa_resp = serializer.validated_data.get("pessoa_responsavel")
        if not pessoa_resp:
            if not is_gestor and getattr(request.user, "pessoa", None):
                pessoa_resp = request.user.pessoa
            else:
                vinculo_resp = (
                    unidade.vinculos.filter(data_fim__isnull=True)
                    .order_by("-responsavel", "id")
                    .select_related("pessoa")
                    .first()
                )
                pessoa_resp = vinculo_resp.pessoa if vinculo_resp else getattr(request.user, "pessoa", None)

        status_inicial = (
            ReservaEspaco.StatusReserva.CONFIRMADA
            if (is_gestor or not espaco.exigir_aprovacao)
            else ReservaEspaco.StatusReserva.PENDENTE
        )

        with transaction.atomic():
            self._validar_disponibilidade_e_regras(
                espaco=espaco,
                unidade=unidade,
                data_reserva=data_reserva,
                turno=turno,
                is_gestor=is_gestor,
                forcar_regras=bool(request.data.get("forcar_regras")) and is_gestor,
            )

            reserva = serializer.save(
                condominio=espaco.condominio,
                turno=turno,
                solicitante=request.user,
                pessoa_responsavel=pessoa_resp,
                status=status_inicial,
                valor_taxa=espaco.taxa_reserva,
                atualizado_por=request.user,
            )

        _enviar_notificacao_reserva(
            reserva,
            "CRIADA" if status_inicial == ReservaEspaco.StatusReserva.CONFIRMADA else "PENDENTE",
        )

        output = self.get_serializer(reserva)
        return Response(output.data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        reserva = self.get_object()
        if not _usuario_eh_gestor(request.user, request, condominio_id=reserva.condominio_id):
            raise PermissionDenied("Utilize as ações de Reagendar ou Cancelar para alterar sua reserva.")
        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        reserva = self.get_object()
        if not has_sindico_full_access(request.user, request=request, condominio_id=reserva.condominio_id):
            raise PermissionDenied("Apenas o Síndico (ou Subsíndico com acesso total) pode excluir permanentemente registros do histórico. Utilize Cancelar.")
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["post"], url_path="reagendar")
    def reagendar(self, request, pk=None):
        from datetime import date as date_cls
        from django.db import transaction

        reserva = self.get_object()
        is_gestor = _usuario_eh_gestor(request.user, request, condominio_id=reserva.condominio_id)
        minhas_unidades_ids = set(
            _unidades_ativas_usuario(request.user, condominio_id=reserva.condominio_id).values_list("id", flat=True)
        )
        is_owner = (reserva.solicitante_id == request.user.id) or (reserva.unidade_id in minhas_unidades_ids)

        if not (is_gestor or is_owner):
            raise PermissionDenied("Você não tem permissão para reagendar esta reserva.")

        if reserva.status not in [ReservaEspaco.StatusReserva.CONFIRMADA, ReservaEspaco.StatusReserva.PENDENTE]:
            raise ValidationError({"detail": "Apenas reservas ativas (Confirmadas ou Pendentes) podem ser reagendadas."})

        nova_data_raw = request.data.get("nova_data") or request.data.get("data_reserva")
        if not nova_data_raw:
            raise ValidationError({"nova_data": "Informe a nova data desejada para o reagendamento."})

        try:
            nova_data = date_cls.fromisoformat(str(nova_data_raw))
        except ValueError:
            raise ValidationError({"nova_data": "Formato de data inválido. Use AAAA-MM-DD."})

        novo_turno = request.data.get("turno") or reserva.turno
        if not reserva.espaco.permite_turnos:
            novo_turno = ReservaEspaco.TurnoReserva.DIA_INTEIRO

        if nova_data == reserva.data_reserva and novo_turno == reserva.turno:
            raise ValidationError({"nova_data": "Selecione uma data ou turno diferente da reserva atual."})

        hoje = date_cls.today()
        if not is_gestor:
            dias_ate_reserva_atual = (reserva.data_reserva - hoje).days
            if dias_ate_reserva_atual < reserva.espaco.prazo_cancelamento_dias:
                raise ValidationError(
                    {
                        "detail": (
                            f"O prazo para reagendamento pelo morador é de até "
                            f"{reserva.espaco.prazo_cancelamento_dias} dia(s) antes da data reservada. "
                            f"Em caso de urgência, solicite ao Síndico ou Subsíndico."
                        )
                    }
                )

        motivo = (request.data.get("motivo") or "").strip()

        with transaction.atomic():
            self._validar_disponibilidade_e_regras(
                espaco=reserva.espaco,
                unidade=reserva.unidade,
                data_reserva=nova_data,
                turno=novo_turno,
                is_gestor=is_gestor,
                ignorar_reserva_id=reserva.id,
                forcar_regras=bool(request.data.get("forcar_regras")) and is_gestor,
            )

            reserva.data_anterior = reserva.data_reserva
            reserva.turno_anterior = reserva.turno
            reserva.data_reserva = nova_data
            reserva.turno = novo_turno
            reserva.total_reagendamentos = (reserva.total_reagendamentos or 0) + 1
            reserva.atualizado_por = request.user
            if "titulo_evento" in request.data:
                reserva.titulo_evento = request.data.get("titulo_evento") or ""
            if "quantidade_convidados" in request.data:
                reserva.quantidade_convidados = int(request.data.get("quantidade_convidados") or 0)
            if "observacoes" in request.data:
                reserva.observacoes = request.data.get("observacoes") or ""
            if motivo:
                reserva.motivo_cancelamento = f"Reagendado: {motivo}"
            # Se o espaço exige aprovação e foi o morador que reagendou, volta para pendente; gestor mantém confirmada
            if not is_gestor and reserva.espaco.exigir_aprovacao:
                reserva.status = ReservaEspaco.StatusReserva.PENDENTE
            reserva.save()

        _enviar_notificacao_reserva(reserva, "REAGENDADA", detalhe_extra=motivo)
        return Response(self.get_serializer(reserva).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"], url_path="cancelar")
    def cancelar(self, request, pk=None):
        from datetime import date as date_cls
        from django.utils import timezone

        reserva = self.get_object()
        is_gestor = _usuario_eh_gestor(request.user, request, condominio_id=reserva.condominio_id)
        minhas_unidades_ids = set(
            _unidades_ativas_usuario(request.user, condominio_id=reserva.condominio_id).values_list("id", flat=True)
        )
        is_owner = (reserva.solicitante_id == request.user.id) or (reserva.unidade_id in minhas_unidades_ids)

        if not (is_gestor or is_owner):
            raise PermissionDenied("Você não tem permissão para cancelar esta reserva.")

        if reserva.status in [ReservaEspaco.StatusReserva.CANCELADA, ReservaEspaco.StatusReserva.RECUSADA]:
            raise ValidationError({"detail": "Esta reserva já se encontra cancelada/encerrada."})

        hoje = date_cls.today()
        if not is_gestor:
            dias_restantes = (reserva.data_reserva - hoje).days
            if dias_restantes < reserva.espaco.prazo_cancelamento_dias:
                raise ValidationError(
                    {
                        "detail": (
                            f"O cancelamento direto pelo portal deve ser feito com no mínimo "
                            f"{reserva.espaco.prazo_cancelamento_dias} dia(s) de antecedência. "
                            f"Entre em contato com o Síndico ou Subsíndico."
                        )
                    }
                )

        motivo = (request.data.get("motivo") or "").strip()
        if is_gestor and not is_owner and not motivo:
            motivo = "Cancelado pela administração do condomínio."

        reserva.status = ReservaEspaco.StatusReserva.CANCELADA
        reserva.motivo_cancelamento = motivo
        reserva.atualizado_por = request.user
        reserva.cancelado_em = timezone.now()
        reserva.save(update_fields=["status", "motivo_cancelamento", "atualizado_por", "cancelado_em", "updated_at"])

        _enviar_notificacao_reserva(reserva, "CANCELADA", detalhe_extra=motivo)
        return Response(self.get_serializer(reserva).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"], url_path="aprovar")
    def aprovar(self, request, pk=None):
        reserva = self.get_object()
        if not _usuario_eh_gestor(request.user, request, condominio_id=reserva.condominio_id):
            raise PermissionDenied("Apenas o Síndico ou Subsíndico pode aprovar reservas.")

        if reserva.status != ReservaEspaco.StatusReserva.PENDENTE:
            raise ValidationError({"detail": "Apenas reservas pendentes podem ser aprovadas."})

        reserva.status = ReservaEspaco.StatusReserva.CONFIRMADA
        reserva.atualizado_por = request.user
        reserva.save(update_fields=["status", "atualizado_por", "updated_at"])

        _enviar_notificacao_reserva(reserva, "APROVADA")
        return Response(self.get_serializer(reserva).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"], url_path="recusar")
    def recusar(self, request, pk=None):
        from django.utils import timezone

        reserva = self.get_object()
        if not _usuario_eh_gestor(request.user, request, condominio_id=reserva.condominio_id):
            raise PermissionDenied("Apenas o Síndico ou Subsíndico pode recusar reservas.")

        if reserva.status != ReservaEspaco.StatusReserva.PENDENTE:
            raise ValidationError({"detail": "Apenas reservas pendentes podem ser recusadas."})

        motivo = (request.data.get("motivo") or "Solicitação recusada pela administração.").strip()
        reserva.status = ReservaEspaco.StatusReserva.RECUSADA
        reserva.motivo_cancelamento = motivo
        reserva.atualizado_por = request.user
        reserva.cancelado_em = timezone.now()
        reserva.save(update_fields=["status", "motivo_cancelamento", "atualizado_por", "cancelado_em", "updated_at"])

        _enviar_notificacao_reserva(reserva, "RECUSADA", detalhe_extra=motivo)
        return Response(self.get_serializer(reserva).data, status=status.HTTP_200_OK)







