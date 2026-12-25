"""Autenticacao, cadastro publico e recuperacao de senha."""

import logging
import sys

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import EmailMessage
from django.db.models import Q
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from ..models import (
    Condominio,
    Perfil,
    Pessoa,
    UsuarioCondominio,
    VinculoPessoaUnidade,
)
from ..permissions import subsindico_has_full_access

logger = logging.getLogger(__name__)
Usuario = get_user_model()


def _obter_conexao_email_condominio(condominio):
    views_pkg = sys.modules.get("core.views")
    fn = getattr(views_pkg, "obter_conexao_email_condominio", None)
    if fn is None:
        from core.email_utils import obter_conexao_email_condominio as fn
    return fn(condominio)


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
        setattr(getattr(request, "_request", request), "_skip_sliding_session", True)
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
            connection, remetente, reply_to, _origem = _obter_conexao_email_condominio(condo_principal)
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
            connection, remetente, reply_to, _origem = _obter_conexao_email_condominio(condo_principal)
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
