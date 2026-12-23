"""
Endpoints administrativos exclusivos para o Super Painel Global (desenvolvimento local / Superuser)
para configurar, testar, alternar, aplicar migrações e clonar dados entre o Banco Local (SQLite) e o Turso.
"""

from __future__ import annotations

import logging
import os
import time
from io import StringIO

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import DatabaseError, OperationalError, connections
from rest_framework import permissions, serializers, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer

from config.db_switcher import (
    get_active_target_name,
    get_effective_turso_credentials,
    get_global_default_target,
    is_turso_configured,
    load_local_db_config,
    mask_turso_url,
    normalize_turso_url,
    reset_active_db_alias,
    resolve_alias_for_target,
    save_local_db_config,
    set_active_db_alias,
    sync_turso_connection_settings,
    _DB_SWITCH_LOCK,
)

Usuario = get_user_model()
logger = logging.getLogger(__name__)


def _is_local_request(request) -> bool:
    if os.getenv("VERCEL") or not getattr(settings, "ENABLE_LOCAL_DB_SWITCHER", False):
        return False
    remote = (request.META.get("REMOTE_ADDR") or "").strip()
    forwarded = (request.META.get("HTTP_X_FORWARDED_FOR") or "").split(",", 1)[0].strip()
    loopback = {"127.0.0.1", "::1"}
    return remote in loopback and (not forwarded or forwarded in loopback)


def _authenticate_against_any_db(request):
    """
    Como o Super Admin pode alternar para um banco Turso recém-criado (ainda sem o usuário `admin`,
    ou com ID diferente do JWT obtido no banco local), validamos o JWT também contra o banco `local`
    caso a autenticação padrão falhe no banco atualmente selecionado.
    """
    user = getattr(request, "user", None)
    if user and user.is_authenticated and user.is_superuser:
        return user

    auth_header = (request.headers.get("Authorization") or "").strip()
    if not auth_header.lower().startswith("bearer "):
        return None

    raw_token = auth_header.split(" ", 1)[1].strip()
    if not raw_token:
        return None

    try:
        from rest_framework_simplejwt.authentication import JWTAuthentication

        jwt_auth = JWTAuthentication()
        validated = jwt_auth.get_validated_token(raw_token)
        user_id = validated.get("user_id")
        username = validated.get("username")

        for alias in ("local", "default", "turso"):
            if alias not in settings.DATABASES:
                continue
            try:
                qs = Usuario.objects.using(alias).filter(is_active=True, is_superuser=True)
                found = None
                if user_id is not None:
                    found = qs.filter(pk=user_id).first()
                if not found and username:
                    found = qs.filter(username=username).first()
                if found:
                    return found
            except (DatabaseError, OperationalError):
                logger.warning(
                    "Falha ao consultar superusuário no banco %s",
                    alias,
                    exc_info=True,
                )
                continue
    except Exception:
        return None

    return None


def _ensure_local_superuser_or_status_read(request, require_superuser: bool = True):
    if not _is_local_request(request):
        raise PermissionDenied("O gerenciamento dinâmico de banco Local/Turso só está disponível no ambiente local.")
    if require_superuser:
        su = _authenticate_against_any_db(request)
        if not su:
            raise PermissionDenied("Apenas Superusuários podem gerenciar a conexão Local / Turso.")
        return su
    return None


def _probe_database(alias: str) -> dict:
    """Testa conectividade, latência e resumo básico de registros de um alias em `settings.DATABASES`."""
    if alias not in settings.DATABASES:
        return {
            "available": False,
            "connected": False,
            "error": f"Alias '{alias}' não configurado.",
        }

    t0 = time.perf_counter()
    try:
        conn = connections[alias]
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
            tables = [r[0] for r in cursor.fetchall()]

        latency_ms = round((time.perf_counter() - t0) * 1000, 1)

        counts = {}
        has_core_schema = "core_condominio" in tables and "core_usuario" in tables
        if has_core_schema:
            from core.models import Condominio, Pessoa, Unidade

            counts = {
                "condominios": Condominio.objects.using(alias).count(),
                "unidades": Unidade.objects.using(alias).count(),
                "pessoas": Pessoa.objects.using(alias).count(),
                "usuarios": Usuario.objects.using(alias).count(),
            }

        return {
            "available": True,
            "connected": True,
            "latency_ms": latency_ms,
            "tables_count": len(tables),
            "has_schema": has_core_schema,
            "counts": counts,
            "error": None,
        }
    except Exception as exc:
        latency_ms = round((time.perf_counter() - t0) * 1000, 1)
        return {
            "available": True,
            "connected": False,
            "latency_ms": latency_ms,
            "tables_count": 0,
            "has_schema": False,
            "counts": {},
            "error": str(exc),
        }


class DatabaseConnectionStatusView(APIView):
    """
    GET /api/system/database/
      - Sem login: retorna informações básicas (se é ambiente local, qual banco ativo e se o Turso já está configurado)
        para o seletor da tela de login do Super Painel funcionar antes mesmo de autenticar.
      - Autenticado como superuser: retorna diagnóstico completo, URL mascarada, origem das credenciais e contagens.

    POST /api/system/database/
      - Salva URL + Auth Token do Turso localmente (`backend/.turso_local.json`) e/ou altera o banco padrão global (`local` ou `turso`).
    """

    permission_classes = [permissions.AllowAny]

    @extend_schema(
        summary="Status da conexão com os bancos Local e Turso",
        parameters=[
            OpenApiParameter(
                name="probe",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
                required=False,
                description="Se '1', 'true' ou 'yes', inclui o diagnóstico de conexão (apenas superuser).",
            ),
        ],
        responses={
            200: OpenApiTypes.OBJECT,
            404: inline_serializer(
                name="DatabaseConnectionStatusNotFound",
                fields={"detail": serializers.CharField()},
            ),
        },
    )
    def get(self, request):
        if not _is_local_request(request):
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)

        sync_turso_connection_settings()
        url, token, source = get_effective_turso_credentials()
        su = _authenticate_against_any_db(request)
        include_probe = request.query_params.get("probe") in ("1", "true", "yes")

        payload = {
            "switching_enabled": True,
            "active_target": get_active_target_name(),
            "global_default_target": get_global_default_target(),
            "turso_configured": bool(url),
            "turso_url_masked": mask_turso_url(url),
            "has_auth_token": bool(token),
            "credentials_source": source,
            "sqlite_path": str(Path_str := settings.DATABASES.get("local", settings.DATABASES["default"]).get("NAME")),
        }

        if su:
            payload["turso_url"] = url
            if include_probe:
                local_alias = "local" if "local" in settings.DATABASES else "default"
                payload["local_probe"] = _probe_database(local_alias)
                payload["turso_probe"] = (
                    _probe_database("turso")
                    if "turso" in settings.DATABASES
                    else {"available": False, "connected": False, "error": "Credenciais do Turso ainda não informadas."}
                )

        return Response(payload)

    @extend_schema(
        summary="Salva credenciais do Turso e/ou define o banco padrão",
        request=inline_serializer(
            name="DatabaseConnectionStatusPayload",
            fields={
                "action": serializers.CharField(
                    required=False,
                    help_text="'save' (padrão) ou 'clear_turso'.",
                ),
                "turso_url": serializers.CharField(required=False),
                "turso_auth_token": serializers.CharField(required=False),
                "clear_token": serializers.BooleanField(required=False),
                "default_target": serializers.CharField(
                    required=False,
                    help_text="'local' ou 'turso'.",
                ),
            },
        ),
        responses={
            200: OpenApiTypes.OBJECT,
            400: OpenApiTypes.OBJECT,
            403: inline_serializer(
                name="DatabaseConnectionStatusForbidden",
                fields={"detail": serializers.CharField()},
            ),
        },
    )
    def post(self, request):
        _ensure_local_superuser_or_status_read(request, require_superuser=True)

        data = request.data or {}
        action_type = (data.get("action") or "save").strip().lower()

        if action_type == "clear_turso":
            save_local_db_config(
                {
                    "turso_url": "",
                    "turso_auth_token": "",
                    "default_target": "local",
                }
            )
            if "turso" in settings.DATABASES and not (os.getenv("TURSO_DATABASE_URL") or os.getenv("TURSO_DB_URL")):
                try:
                    if hasattr(connections._connections, "turso"):
                        connections["turso"].close()
                        del connections["turso"]
                except Exception:
                    logger.debug("Erro ao fechar conexão turso", exc_info=True)
                settings.DATABASES.pop("turso", None)
                connections.settings.pop("turso", None)

            return Response(
                {
                    "success": True,
                    "message": "Credenciais locais do Turso removidas. Usando Banco Local (SQLite).",
                    "global_default_target": get_global_default_target(),
                    "turso_configured": is_turso_configured(),
                }
            )

        updates = {}
        current_cfg = load_local_db_config()

        if "turso_url" in data:
            raw_url = normalize_turso_url(data.get("turso_url") or "")
            if raw_url and not raw_url.startswith(("libsql://", "https://", "http://")):
                raise ValidationError(
                    {"turso_url": "A URL do Turso deve começar com libsql:// ou https:// (ex: libsql://meu-banco-org.turso.io)."}
                )
            updates["turso_url"] = raw_url

        if "turso_auth_token" in data:
            new_token = (data.get("turso_auth_token") or "").strip()
            # Se vier vazio mas já existe token salvo e não pediu explicitamente para limpar, preserva o anterior
            if new_token:
                updates["turso_auth_token"] = new_token
            elif data.get("clear_token"):
                updates["turso_auth_token"] = ""
            elif "turso_auth_token" not in current_cfg:
                updates["turso_auth_token"] = ""

        if "default_target" in data:
            target = (data.get("default_target") or "local").strip().lower()
            if target not in ("local", "turso"):
                raise ValidationError({"default_target": "O alvo padrão deve ser 'local' ou 'turso'."})
            updates["default_target"] = target

        save_local_db_config(updates)
        turso_ready = sync_turso_connection_settings()

        if updates.get("default_target") == "turso" and not turso_ready:
            save_local_db_config({"default_target": "local"})
            raise ValidationError(
                {"detail": "Informe a URL e o Auth Token do Turso antes de defini-lo como banco padrão."}
            )

        probe_result = _probe_database("turso") if turso_ready else None

        return Response(
            {
                "success": True,
                "message": "Configuração de banco de dados atualizada com sucesso!",
                "turso_configured": turso_ready,
                "global_default_target": get_global_default_target(),
                "turso_probe": probe_result,
            }
        )


class DatabaseTestConnectionView(APIView):
    """
    POST /api/system/database/test/
    Testa uma conexão Turso (com as credenciais enviadas no formulário ou com as já salvas).
    """

    permission_classes = [permissions.AllowAny]

    @extend_schema(
        summary="Testa uma conexão Turso",
        request=inline_serializer(
            name="DatabaseTestConnectionPayload",
            fields={
                "turso_url": serializers.CharField(
                    required=False,
                    help_text="URL do Turso; se omitida, usa a credencial salva.",
                ),
                "turso_auth_token": serializers.CharField(
                    required=False,
                    help_text="Auth token; se omitido, usa a credencial salva.",
                ),
            },
        ),
        responses={
            200: OpenApiTypes.OBJECT,
            400: OpenApiTypes.OBJECT,
            403: inline_serializer(
                name="DatabaseTestConnectionForbidden",
                fields={"detail": serializers.CharField()},
            ),
        },
    )
    def post(self, request):
        _ensure_local_superuser_or_status_read(request, require_superuser=True)

        temp_url = normalize_turso_url(request.data.get("turso_url") or "")
        temp_token = (request.data.get("turso_auth_token") or "").strip()

        saved_url, saved_token, _ = get_effective_turso_credentials()
        url = temp_url or saved_url
        token = temp_token or saved_token

        if not url:
            raise ValidationError({"detail": "Informe a URL do banco Turso (ex: libsql://seu-banco.turso.io)."})
        if not url.startswith(("libsql://", "https://", "http://")):
            raise ValidationError({"detail": "A URL do Turso deve começar com libsql:// ou https://."})

        # Testa diretamente via django_libsql usando um alias temporário isolado
        test_alias = "_turso_test_probe"
        test_cfg = {
            "ENGINE": "django_libsql",
            "NAME": url,
            "AUTH_TOKEN": token,
            "ATOMIC_REQUESTS": False,
            "AUTOCOMMIT": True,
            "CONN_MAX_AGE": 0,
            "CONN_HEALTH_CHECKS": False,
            "OPTIONS": {"timeout": 15},
            "TIME_ZONE": getattr(settings, "TIME_ZONE", None),
            "TEST": {},
        }

        with _DB_SWITCH_LOCK:
            try:
                settings.DATABASES[test_alias] = test_cfg
                configured = connections.configure_settings(
                    {"default": settings.DATABASES["default"], test_alias: test_cfg}
                )
                connections.settings[test_alias] = configured[test_alias]
                result = _probe_database(test_alias)
            finally:
                try:
                    if hasattr(connections._connections, test_alias):
                        connections[test_alias].close()
                        del connections[test_alias]
                except Exception:
                    logger.debug("Erro ao fechar alias temporário de teste", exc_info=True)
                settings.DATABASES.pop(test_alias, None)
                connections.settings.pop(test_alias, None)

        if not result.get("connected"):
            return Response(
                {
                    "success": False,
                    "detail": f"Falha ao conectar no Turso: {result.get('error')}",
                    "probe": result,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "success": True,
                "message": (
                    f"Conexão com Turso estabelecida em {result['latency_ms']} ms! "
                    f"({result['tables_count']} tabelas encontradas)"
                ),
                "probe": result,
            }
        )


class DatabaseMigrateTursoView(APIView):
    """
    POST /api/system/database/migrate-turso/
    Executa `manage.py migrate --database=turso` e garante que o superusuário atual exista no Turso
    para que o Super Painel possa autenticar e operar sem bloqueios caso o banco Turso seja novo/vazio.
    """

    permission_classes = [permissions.AllowAny]

    @extend_schema(
        summary="Aplica as migrações no banco Turso",
        request=None,
        responses={
            200: OpenApiTypes.OBJECT,
            400: OpenApiTypes.OBJECT,
            403: inline_serializer(
                name="DatabaseMigrateTursoForbidden",
                fields={"detail": serializers.CharField()},
            ),
        },
    )
    def post(self, request):
        su = _ensure_local_superuser_or_status_read(request, require_superuser=True)

        if not sync_turso_connection_settings():
            raise ValidationError({"detail": "Configure e salve a URL e o Auth Token do Turso primeiro."})

        out = StringIO()
        token_ctx = set_active_db_alias("turso")
        try:
            call_command("migrate", database="turso", interactive=False, verbosity=1, stdout=out, stderr=out)

            # Garante que todos os perfis padrão (SINDICO, SUBSINDICO, CONSELHEIRO, CONDOMINO, FUNCIONARIO) existam no Turso
            from core.serializers import ensure_default_perfis
            ensure_default_perfis(using="turso")

            # Se não houver nenhum superuser no Turso ainda, replica o superuser atual do banco local
            created_admin = False
            if not Usuario.objects.using("turso").filter(is_superuser=True).exists():
                Usuario.objects.using("turso").create(
                    username=su.username,
                    email=su.email or "admin@condogestao.local",
                    password=su.password,  # Copia o hash da senha já criptografada
                    is_staff=True,
                    is_superuser=True,
                    is_active=True,
                )
                created_admin = True
        except Exception as exc:
            return Response(
                {
                    "success": False,
                    "detail": f"Erro ao executar migrações no Turso: {exc}",
                    "log": out.getvalue(),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        finally:
            reset_active_db_alias(token_ctx)

        probe = _probe_database("turso")
        extra_msg = f" Superusuário '{su.username}' também foi provisionado no Turso." if created_admin else ""
        return Response(
            {
                "success": True,
                "message": f"Estrutura de tabelas (migrations) aplicada no Turso com sucesso!{extra_msg}",
                "created_superuser": created_admin,
                "log": out.getvalue(),
                "turso_probe": probe,
            }
        )


class DatabaseSyncDataView(APIView):
    """
    POST /api/system/database/sync/
    Copia dados entre Local e Turso (`direction`: `local_to_turso` ou `turso_to_local`)
    usando `dumpdata` + `loaddata` (preservando chaves primárias e relacionamentos).
    """

    permission_classes = [permissions.AllowAny]

    @extend_schema(
        summary="Sincroniza dados entre o banco Local e o Turso",
        request=inline_serializer(
            name="DatabaseSyncDataPayload",
            fields={
                "direction": serializers.CharField(
                    help_text="'local_to_turso' ou 'turso_to_local'."
                ),
            },
        ),
        responses={
            200: OpenApiTypes.OBJECT,
            400: OpenApiTypes.OBJECT,
            403: inline_serializer(
                name="DatabaseSyncDataForbidden",
                fields={"detail": serializers.CharField()},
            ),
        },
    )
    def post(self, request):
        _ensure_local_superuser_or_status_read(request, require_superuser=True)

        if not sync_turso_connection_settings():
            raise ValidationError({"detail": "Configure e salve a URL e o Auth Token do Turso primeiro."})

        direction = (request.data.get("direction") or "").strip().lower()
        if direction not in ("local_to_turso", "turso_to_local"):
            raise ValidationError({"direction": "Informe 'local_to_turso' ou 'turso_to_local'."})

        local_alias = resolve_alias_for_target("local")
        source_alias = local_alias if direction == "local_to_turso" else "turso"
        target_alias = "turso" if direction == "local_to_turso" else local_alias

        import tempfile
        from pathlib import Path

        log_out = StringIO()
        tmp_path = None
        try:
            # 1. Garante que o banco de destino está com as migrations aplicadas
            tok_mig = set_active_db_alias(target_alias)
            try:
                call_command("migrate", database=target_alias, interactive=False, verbosity=0, stdout=log_out)
            finally:
                reset_active_db_alias(tok_mig)

            # 2. Exporta apps `core` e `financeiro` do banco de origem
            with tempfile.NamedTemporaryFile(mode="w", suffix=".json", encoding="utf-8", delete=False) as tmp:
                tmp_path = Path(tmp.name)
                tok_src = set_active_db_alias(source_alias)
                try:
                    call_command(
                        "dumpdata",
                        "core",
                        "financeiro",
                        database=source_alias,
                        indent=2,
                        stdout=tmp,
                    )
                finally:
                    reset_active_db_alias(tok_src)

            # 3. Carrega no banco de destino
            tok_dst = set_active_db_alias(target_alias)
            try:
                call_command(
                    "loaddata",
                    str(tmp_path),
                    database=target_alias,
                    verbosity=1,
                    stdout=log_out,
                    stderr=log_out,
                )
            finally:
                reset_active_db_alias(tok_dst)

        except Exception as exc:
            return Response(
                {
                    "success": False,
                    "detail": f"Falha durante a sincronização ({direction}): {exc}",
                    "log": log_out.getvalue(),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        finally:
            if tmp_path and tmp_path.exists():
                try:
                    tmp_path.unlink()
                except OSError:
                    logger.warning(
                        "Falha ao remover arquivo temporário %s",
                        tmp_path,
                        exc_info=True,
                    )

        label = "Local → Turso" if direction == "local_to_turso" else "Turso → Local"
        return Response(
            {
                "success": True,
                "message": f"Sincronização ({label}) concluída com sucesso!",
                "log": log_out.getvalue(),
                "local_probe": _probe_database(local_alias),
                "turso_probe": _probe_database("turso"),
            }
        )
