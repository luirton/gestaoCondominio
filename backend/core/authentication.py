"""
Autenticação JWT com suporte transparente à alternância de banco de dados (Local <-> Turso)
no ambiente de desenvolvimento para Superusuários.
"""

from __future__ import annotations

import logging
import os

from django.conf import settings
from django.db import DatabaseError, OperationalError
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed
from drf_spectacular.extensions import OpenApiAuthenticationExtension

logger = logging.getLogger(__name__)


class SwitchableDBJWTAuthentication(JWTAuthentication):
    """
    Autentica o usuário normalmente no banco ativo da requisição (`local` ou `turso`).
    Caso falhe por `user_not_found` durante o uso local (ex: alternou do Local para o Turso
    onde o ID do `admin` é diferente ou o banco ainda está vazio, mantendo o mesmo JWT da sessão):
    - Tenta localizar o mesmo `username` no banco ativo;
    - Se ainda não existir no banco ativo e o token pertencer a um `is_superuser=True` validado
      no banco `local`, permite que o Super Admin continue autenticado para operar/migrar/popular o banco!
    """

    def authenticate(self, request):
        result = super().authenticate(request)
        if result is not None:
            user, validated_token = result
            raw_request = getattr(request, "_request", request)
            raw_request._sliding_jwt_token = validated_token
            raw_request._sliding_jwt_user = user
        return result

    def get_user(self, validated_token):
        try:
            return super().get_user(validated_token)
        except AuthenticationFailed:
            if not getattr(settings, "ENABLE_LOCAL_DB_SWITCHER", False):
                raise

            username = validated_token.get("username")
            is_su_claim = bool(validated_token.get("is_superuser"))

            # 1. Tenta pelo mesmo username no banco atualmente ativo
            if username:
                try:
                    candidate = self.user_model.objects.filter(username=username, is_active=True).first()
                    if candidate:
                        return candidate
                except (DatabaseError, OperationalError):
                    logger.warning("Falha ao consultar usuário no banco ativo", exc_info=True)

            # 2. Se for Superuser no banco local, mantém a sessão ativa mesmo que o Turso esteja vazio/novo
            if is_su_claim:
                user_id = validated_token.get("user_id")
                for fallback_alias in ("local", "default"):
                    if fallback_alias not in settings.DATABASES:
                        continue
                    try:
                        qs = self.user_model.objects.using(fallback_alias).filter(is_active=True, is_superuser=True)
                        su = qs.filter(pk=user_id).first() if user_id is not None else None
                        if not su and username:
                            su = qs.filter(username=username).first()
                        if su:
                            return su
                    except (DatabaseError, OperationalError):
                        logger.warning(
                            "Falha no fallback de autenticação no alias %s",
                            fallback_alias,
                            exc_info=True,
                        )
                        continue

            raise


class SwitchableDBJWTAuthenticationScheme(OpenApiAuthenticationExtension):
    """Declara o esquema Bearer JWT usado pela autenticação alternável de banco."""

    target_class = "core.authentication.SwitchableDBJWTAuthentication"
    name = "jwtAuth"

    def get_security_definition(self, auto_schema):
        return {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
        }
