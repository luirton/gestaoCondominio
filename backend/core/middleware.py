"""Middleware da sessão deslizante JWT (renovação stateless do access token)."""

from __future__ import annotations

from django.utils.cache import patch_cache_control
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import AccessToken

SLIDING_SESSION_HEADER = "X-Session-Access-Token"
SLIDING_EXCLUDED_PATHS = (
    "/api/auth/logout/",
    "/api/auth/register-condomino/",
    "/api/auth/password-reset/",
    "/api/auth/password-reset-confirm/",
    "/api/token/",
    "/api/token/refresh/",
)
PRESERVED_CLAIMS = ("username", "email", "is_superuser", "perfis", "perfil_principal")


class SlidingSessionMiddleware:
    """Renova o access token a cada requisição autenticada bem-sucedida, sem consultar o banco."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        validated_token = getattr(request, "_sliding_jwt_token", None)
        if validated_token is None or validated_token.get("token_type") != "access":
            return response
        user = getattr(request, "_sliding_jwt_user", None)
        if user is not None and not getattr(user, "is_active", False):
            return response
        if getattr(request, "_skip_sliding_session", False):
            return response
        if any(request.path.startswith(prefix) for prefix in SLIDING_EXCLUDED_PATHS):
            return response
        if not (200 <= response.status_code < 400):
            return response

        new_token = AccessToken()
        user_id_claim = api_settings.USER_ID_CLAIM
        if user_id_claim in validated_token:
            new_token[user_id_claim] = validated_token[user_id_claim]
        for claim in PRESERVED_CLAIMS:
            if claim in validated_token:
                new_token[claim] = validated_token[claim]

        response[SLIDING_SESSION_HEADER] = str(new_token)
        patch_cache_control(response, private=True, no_store=True)
        return response
