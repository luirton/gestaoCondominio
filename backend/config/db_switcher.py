"""
Gerenciamento dinâmico de conexão entre Banco Local (SQLite) e Turso (libSQL HTTP)
para o Super Painel Administrativo Global.

Permite:
- Configurar e salvar credenciais locais do Turso em `backend/.turso_local.json` (ignorado pelo git)
  ou usar as variáveis de ambiente `TURSO_DATABASE_URL` / `TURSO_AUTH_TOKEN`.
- Alternar o banco ativo globalmente no desenvolvimento ou por requisição via header `X-Database-Target: local | turso`.
"""

from __future__ import annotations

import contextvars
import json
import logging
import os
import sys
import threading
from pathlib import Path
from typing import Any

from django.conf import settings
from django.db import connections

logger = logging.getLogger(__name__)
_active_db_var: contextvars.ContextVar[str | None] = contextvars.ContextVar("active_db_alias", default=None)
_DB_SWITCH_LOCK = threading.RLock()


def _build_turso_config(url: str, token: str) -> dict[str, Any]:
    return {
        "ENGINE": "django_libsql",
        "NAME": url,
        "AUTH_TOKEN": token,
        "ATOMIC_REQUESTS": False,
        "AUTOCOMMIT": True,
        "CONN_MAX_AGE": 0,
        "CONN_HEALTH_CHECKS": False,
        "OPTIONS": {"timeout": int(os.getenv("TURSO_TIMEOUT", "30"))},
        "TIME_ZONE": getattr(settings, "TIME_ZONE", None),
        "TEST": {},
    }

def _testing() -> bool:
    return bool(getattr(settings, "IS_TESTING", False) or "test" in sys.argv or os.getenv("PYTEST_CURRENT_TEST") or os.getenv("DJANGO_TESTING") == "1")

def _block_turso_in_tests() -> None:
    if _testing():
        raise RuntimeError("Acesso ao banco remoto Turso bloqueado durante execução de testes.")

CONFIG_FILENAME = ".turso_local.json"


def _config_file_path() -> Path:
    return Path(settings.BASE_DIR) / CONFIG_FILENAME


def load_local_db_config() -> dict[str, Any]:
    """Lê a configuração local salva pelo Super Painel (se existir). Nunca usada no Vercel."""
    if os.getenv("VERCEL"):
        return {}
    path = _config_file_path()
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_local_db_config(data: dict[str, Any]) -> dict[str, Any]:
    """Persiste a configuração local do Turso e o modo padrão em `backend/.turso_local.json`."""
    current = load_local_db_config()
    current.update(data)
    path = _config_file_path()
    path.write_text(json.dumps(current, indent=2, ensure_ascii=False), encoding="utf-8")
    return current


def get_effective_turso_credentials() -> tuple[str, str, str]:
    """
    Retorna `(url, auth_token, source)`:
    1. Credenciais salvas no painel local (`.turso_local.json`), se preenchidas.
    2. Caso contrário, variáveis de ambiente (`TURSO_DATABASE_URL` / `TURSO_DB_URL` e `TURSO_AUTH_TOKEN`).
    """
    _block_turso_in_tests()
    env_url = (os.getenv("TURSO_DATABASE_URL") or os.getenv("TURSO_DB_URL") or "").strip()
    env_token = (os.getenv("TURSO_AUTH_TOKEN") or "").strip()
    if os.getenv("VERCEL") or not getattr(settings, "ENABLE_LOCAL_DB_SWITCHER", False):
        return (env_url, env_token, "env") if env_url else ("", "", "none")

    cfg = load_local_db_config()
    file_url = (cfg.get("turso_url") or "").strip()
    file_token = (cfg.get("turso_auth_token") or "").strip()

    if file_url:
        return file_url, (file_token or env_token), "painel_local"
    if env_url:
        return env_url, (env_token or file_token), "env"
    return "", "", "none"


def normalize_turso_url(url: str) -> str:
    """Normaliza URLs `libsql://` ou `https://` removendo espaços extras."""
    return (url or "").strip()


def mask_turso_url(url: str) -> str:
    if not url:
        return ""
    clean = url.strip()
    # Remove query params caso haja token embutido
    if "?" in clean:
        base, _ = clean.split("?", 1)
        return f"{base}?***"
    return clean


def is_turso_configured() -> bool:
    url, _, _ = get_effective_turso_credentials()
    return bool(url)


def sync_turso_connection_settings() -> bool:
    """
    Atualiza `settings.DATABASES['turso']` em tempo de execução caso as credenciais
    tenham sido salvas ou alteradas pelo Super Painel sem exigir reinício do servidor.
    Retorna True se o alias `turso` está pronto para uso.
    """
    _block_turso_in_tests()
    if os.getenv("VERCEL") or not getattr(settings, "ENABLE_LOCAL_DB_SWITCHER", False):
        return bool(get_effective_turso_credentials()[0])
    url, token, _ = get_effective_turso_credentials()
    if not url:
        return False

    desired = _build_turso_config(url, token)
    with _DB_SWITCH_LOCK:
        existing = settings.DATABASES.get("turso")
        changed = (
            not existing
            or existing.get("NAME") != url
            or existing.get("AUTH_TOKEN") != token
            or existing.get("ENGINE") != "django_libsql"
        )

        if changed:
            try:
                if hasattr(connections._connections, "turso"):
                    try:
                        connections["turso"].close()
                    except Exception:
                        logger.debug("Erro ao fechar conexão turso", exc_info=True)
                    del connections["turso"]
            except Exception:
                logger.debug("Erro ao limpar alias turso", exc_info=True)
            settings.DATABASES["turso"] = desired
            try:
                configured = connections.configure_settings(
                    {"default": settings.DATABASES["default"], "turso": desired}
                )
                connections.settings["turso"] = configured["turso"]
            except Exception:
                logger.warning("Falha ao sincronizar settings do Turso", exc_info=True)

    return True


def get_global_default_target() -> str:
    """
    Retorna qual alvo (`local` ou `turso`) é o padrão atual quando nenhum header é enviado:
    - Em produção/Vercel (`VERCEL` definido), usa sempre `default` (que já aponta para Turso).
    - Localmente, respeita `default_target` salvo em `.turso_local.json` (se `turso` e configurado),
      ou o que foi definido no `.env`.
    """
    if os.getenv("VERCEL"):
        return "turso"

    cfg = load_local_db_config()
    pref = (cfg.get("default_target") or "").strip().lower()
    if pref == "turso" and is_turso_configured():
        return "turso"
    if pref == "local":
        return "local"

    # Se não há preferência salva, verifica se o default do settings já é Turso
    default_db = settings.DATABASES.get("default", {})
    if default_db.get("ENGINE") == "django_libsql" and str(default_db.get("NAME", "")).startswith(
        ("libsql://", "https://", "http://")
    ):
        return "turso"
    return "local"


def resolve_alias_for_target(target: str | None) -> str:
    """
    Traduz o alvo lógico (`local` ou `turso`) para o alias real em `settings.DATABASES`.
    """
    if os.getenv("VERCEL"):
        return "default"

    t = (target or "").strip().lower()
    if t == "turso":
        _block_turso_in_tests()
        if sync_turso_connection_settings():
            return "turso"
        # Caso o próprio `default` já seja Turso
        default_db = settings.DATABASES.get("default", {})
        if default_db.get("ENGINE") == "django_libsql":
            return "default"
        return "default"

    if t == "local":
        if "local" in settings.DATABASES:
            return "local"
        return "default"

    # Sem target explícito -> usa padrão global
    global_target = get_global_default_target()
    if global_target == "turso" and sync_turso_connection_settings():
        return "turso"
    if global_target == "local" and "local" in settings.DATABASES:
        return "local"
    return "default"


def get_active_db_alias() -> str:
    # Durante execução da suíte de testes do Django (que cria o banco de teste em `default`),
    # usa `default` caso nenhum alias específico tenha sido forçado no contexto.
    alias = _active_db_var.get()
    if alias and alias in settings.DATABASES:
        return alias
    default_name = str(settings.DATABASES.get("default", {}).get("NAME", ""))
    if "memorydb" in default_name or default_name.startswith("file:memorydb") or default_name == ":memory:" or "test_" in default_name:
        return "default"
    return resolve_alias_for_target(None)


def get_active_target_name() -> str:
    alias = get_active_db_alias()
    db_cfg = settings.DATABASES.get(alias, {})
    name = str(db_cfg.get("NAME", ""))
    if alias == "turso" or (
        db_cfg.get("ENGINE") == "django_libsql" and name.startswith(("libsql://", "https://", "http://"))
    ):
        return "turso"
    return "local"


def set_active_db_alias(alias: str | None):
    return _active_db_var.set(alias)


def reset_active_db_alias(token) -> None:
    _active_db_var.reset(token)


class DynamicDatabaseRouter:
    """
    Roteia todas as leituras e escritas do ORM para o banco selecionado
    no contexto da requisição (`local` SQLite ou `turso` remoto).
    """

    def db_for_read(self, model, **hints):
        return get_active_db_alias()

    def db_for_write(self, model, **hints):
        return get_active_db_alias()

    def allow_relation(self, obj1, obj2, **hints):
        return True

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        return True


class DatabaseSwitchMiddleware:
    """
    Permite alternar dinamicamente entre o banco Local e o Turso no desenvolvimento/Super Admin.

    Segurança:
    - A alternância via header `X-Database-Target` (`local` ou `turso`) só é habilitada
      localmente (`DEBUG=True` ou requisições vindas de `127.0.0.1` / `localhost`) e
      NUNCA interfere no ambiente serverless de produção (`VERCEL`).
    - Expõe o header `X-Active-Database` na resposta para feedback visual imediato no painel.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    @staticmethod
    def _is_local_dev_request(request) -> bool:
        if os.getenv("VERCEL") or not getattr(settings, "ENABLE_LOCAL_DB_SWITCHER", False):
            return False
        remote_addr = (request.META.get("REMOTE_ADDR") or "").strip()
        forwarded = (request.META.get("HTTP_X_FORWARDED_FOR") or "").split(",", 1)[0].strip()
        loopback = {"127.0.0.1", "::1"}
        return remote_addr in loopback and (not forwarded or forwarded in loopback)

    def __call__(self, request):
        requested_target = None
        if self._is_local_dev_request(request):
            header_target = (request.headers.get("X-Database-Target") or "").strip().lower()
            if header_target in ("local", "turso"):
                requested_target = header_target

        alias = resolve_alias_for_target(requested_target)
        default_name = str(settings.DATABASES.get("default", {}).get("NAME", ""))
        if not requested_target and ("memorydb" in default_name or default_name == ":memory:" or "test_" in default_name):
            alias = "default"
        token = set_active_db_alias(alias)
        try:
            response = self.get_response(request)
            active_target = "turso" if alias == "turso" else get_active_target_name()
            response["X-Active-Database"] = active_target
            return response
        finally:
            reset_active_db_alias(token)
