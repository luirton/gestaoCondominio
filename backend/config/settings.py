"""
Django settings for config project.
"""

from pathlib import Path
from datetime import timedelta
import json
import logging
import os
import sys
import tempfile
from dotenv import load_dotenv
from corsheaders.defaults import default_headers

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent
IS_TESTING = ("test" in sys.argv or bool(os.getenv("PYTEST_CURRENT_TEST")) or os.getenv("DJANGO_TESTING") == "1")

# Carrega variáveis do arquivo .env caso exista
load_dotenv(BASE_DIR / ".env")
IS_VERCEL = bool(os.getenv("VERCEL"))
DJANGO_ENV = os.getenv("DJANGO_ENV", "production" if IS_VERCEL else "development").strip().lower()
IS_PRODUCTION = IS_VERCEL or DJANGO_ENV == "production"

from django.core.exceptions import ImproperlyConfigured

_secret_key = os.getenv("SECRET_KEY", "").strip()
DEBUG = False if IS_PRODUCTION else os.getenv("DEBUG", "False").lower() in ("true", "1", "yes")
if (not DEBUG or IS_PRODUCTION) and not IS_TESTING and (not _secret_key or _secret_key.startswith("django-insecure-")):
    raise ImproperlyConfigured("SECRET_KEY obrigatória em produção.")
SECRET_KEY = _secret_key or "django-insecure-local-dev-only"

_hosts = [h.strip() for h in os.getenv("ALLOWED_HOSTS", "").split(",") if h.strip()]
if (not DEBUG or IS_PRODUCTION) and not IS_TESTING and (not _hosts or "*" in _hosts):
    raise ImproperlyConfigured("ALLOWED_HOSTS deve conter hosts explícitos em produção.")
ALLOWED_HOSTS = _hosts or ["127.0.0.1", "localhost", "testserver"]
ENABLE_LOCAL_DB_SWITCHER = (not IS_PRODUCTION) and DEBUG and not IS_TESTING and os.getenv("ENABLE_LOCAL_DB_SWITCHER", "True").lower() in ("true", "1", "yes")
ENABLE_DJANGO_ADMIN = (not IS_PRODUCTION) or os.getenv("ENABLE_DJANGO_ADMIN", "False").lower() in ("true", "1", "yes")

# Application definition
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third party apps
    "rest_framework",
    "drf_spectacular",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",
    "django_filters",
    # Local apps
    "core.apps.CoreConfig",
    "financeiro.apps.FinanceiroConfig",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",  # Deve ficar no topo
    *(["config.db_switcher.DatabaseSwitchMiddleware"] if ENABLE_LOCAL_DB_SWITCHER else []),
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "core.middleware.SlidingSessionMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# Custom User Model
AUTH_USER_MODEL = "core.Usuario"

# Database: Suporte simultâneo a SQLite Local e Turso (libSQL HTTP), permitindo
# alternar facilmente pelo Super Painel Administrativo Local sem reiniciar o servidor.
DB_ENGINE = os.getenv("DB_ENGINE", "sqlite3")
TURSO_DATABASE_URL = (os.getenv("TURSO_DATABASE_URL") or os.getenv("TURSO_DB_URL") or "").strip()
TURSO_AUTH_TOKEN = (os.getenv("TURSO_AUTH_TOKEN") or "").strip()

# Carrega eventual configuração local do Turso salva pelo Super Painel (`backend/.turso_local.json`)
# Em produção/Vercel (`VERCEL` definido), usa exclusivamente as variáveis de ambiente.
_LOCAL_TURSO_CFG_FILE = BASE_DIR / ".turso_local.json"
_LOCAL_TURSO_URL = ""
_LOCAL_TURSO_TOKEN = ""
if not IS_TESTING and not os.getenv("VERCEL") and _LOCAL_TURSO_CFG_FILE.exists():
    try:
        _saved_cfg = json.loads(_LOCAL_TURSO_CFG_FILE.read_text(encoding="utf-8"))
        if isinstance(_saved_cfg, dict):
            _LOCAL_TURSO_URL = (_saved_cfg.get("turso_url") or "").strip()
            _LOCAL_TURSO_TOKEN = (_saved_cfg.get("turso_auth_token") or "").strip()
    except (OSError, json.JSONDecodeError) as exc:
        logging.getLogger("config").warning(
            "Falha ao carregar configuração local do Turso: %s", exc
        )

_EFFECTIVE_TURSO_URL = _LOCAL_TURSO_URL or TURSO_DATABASE_URL
_EFFECTIVE_TURSO_TOKEN = _LOCAL_TURSO_TOKEN or TURSO_AUTH_TOKEN

_SQLITE_LOCAL_DB = {
    "ENGINE": "django.db.backends.sqlite3",
    "NAME": BASE_DIR / "db.sqlite3",
}

if IS_TESTING:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
elif TURSO_DATABASE_URL or DB_ENGINE in ("turso", "libsql"):
    DATABASES = {
        "default": {
            "ENGINE": "django_libsql",
            "NAME": TURSO_DATABASE_URL or str(BASE_DIR / "db.sqlite3"),
            "AUTH_TOKEN": TURSO_AUTH_TOKEN,
            "OPTIONS": {
                "timeout": int(os.getenv("TURSO_TIMEOUT", "30")),
            },
        },
        "local": _SQLITE_LOCAL_DB,
    }
elif DB_ENGINE == "postgresql":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.getenv("DB_NAME", "condominio_db"),
            "USER": os.getenv("DB_USER", "postgres"),
            "PASSWORD": os.getenv("DB_PASSWORD", "postgres"),
            "HOST": os.getenv("DB_HOST", "localhost"),
            "PORT": os.getenv("DB_PORT", "5432"),
        },
        "local": _SQLITE_LOCAL_DB,
    }
else:
    DATABASES = {
        "default": _SQLITE_LOCAL_DB,
        "local": _SQLITE_LOCAL_DB,
    }

if IS_PRODUCTION:
    DATABASES.pop("local", None)

if _EFFECTIVE_TURSO_URL and not IS_TESTING and not IS_PRODUCTION:
    DATABASES["turso"] = {
        "ENGINE": "django_libsql",
        "NAME": _EFFECTIVE_TURSO_URL,
        "AUTH_TOKEN": _EFFECTIVE_TURSO_TOKEN,
        "OPTIONS": {"timeout": int(os.getenv("TURSO_TIMEOUT", "30"))},
    }

DATABASE_ROUTERS = ["config.db_switcher.DynamicDatabaseRouter"] if ENABLE_LOCAL_DB_SWITCHER else []

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 8},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Sao_Paulo"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "media/"
MEDIA_ROOT = Path(tempfile.gettempdir()) / "condogestao-test-media" if IS_TESTING else BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
    },
}

# Limite ampliado para upload em lote de PDFs de boletos (50 MB)
DATA_UPLOAD_MAX_MEMORY_SIZE = 52428800
FILE_UPLOAD_MAX_MEMORY_SIZE = 52428800

# Django REST Framework
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "core.authentication.SwitchableDBJWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_FILTER_BACKENDS": (
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ),
    "DEFAULT_PAGINATION_CLASS": "core.pagination.StandardFlexiblePagination",
    "PAGE_SIZE": 50,
    "DEFAULT_THROTTLE_CLASSES": (
        "core.throttles.ConditionalAnonRateThrottle",
        "core.throttles.ConditionalUserRateThrottle",
        "core.throttles.ConditionalScopedRateThrottle",
    ),
    "DEFAULT_THROTTLE_RATES": {
        "anon": os.getenv("THROTTLE_RATE_ANON", "60/min"),
        "user": os.getenv("THROTTLE_RATE_USER", "300/min"),
        "auth_login": os.getenv("THROTTLE_RATE_AUTH_LOGIN", "10/min"),
        "auth_refresh": os.getenv("THROTTLE_RATE_AUTH_REFRESH", "30/min"),
        "auth_password_reset": os.getenv("THROTTLE_RATE_AUTH_RESET", "5/hour"),
        "auth_register": os.getenv("THROTTLE_RATE_AUTH_REGISTER", "5/hour"),
    },
}

# Documentação da API (OpenAPI 3 + Swagger UI)
ENABLE_API_DOCS = (not IS_PRODUCTION) or os.getenv("ENABLE_API_DOCS", "False").lower() in ("true", "1", "yes")
SPECTACULAR_SETTINGS = {
    "TITLE": "CondoGestão API",
    "DESCRIPTION": "API multi-tenant de gestão condominial, prestação de contas, cobrança e reservas.",
    "VERSION": "2.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "SERVE_PERMISSIONS": ["core.permissions.IsSuperUser"],
    "SCHEMA_PATH_PREFIX": r"/api/",
    "ENUM_NAME_OVERRIDES": {
        "PerfilCodigoEnum": "core.serializers.PERFIL_CODIGO_ENUM_OVERRIDE",
    },
}

# Email Settings (Configuração SMTP dinâmica via variáveis de ambiente)
EMAIL_BACKEND = os.getenv("EMAIL_BACKEND", "django.core.mail.backends.smtp.EmailBackend")
EMAIL_HOST = os.getenv("EMAIL_HOST", "smtp.gmail.com")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))
EMAIL_USE_TLS = os.getenv("EMAIL_USE_TLS", "True").lower() in ("true", "1", "yes")
EMAIL_USE_SSL = os.getenv("EMAIL_USE_SSL", "False").lower() in ("true", "1", "yes")
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "CondoGestão <noreply@condogestao.local>")
EMAIL_TIMEOUT = int(os.getenv("EMAIL_TIMEOUT", "15"))

# URL Pública do Frontend e Path de Recuperação de Senha (fácil alteração para Produção via .env)
# Em produção, defina FRONTEND_BASE_URL=https://seudominio.com.br no arquivo .env
FRONTEND_BASE_URL = os.getenv("FRONTEND_BASE_URL", "http://localhost:5173").rstrip("/")
PASSWORD_RESET_PATH = "/" + os.getenv("PASSWORD_RESET_PATH", "/redefinir-senha").strip("/")
PASSWORD_RESET_TIMEOUT = int(os.getenv("PASSWORD_RESET_TIMEOUT", "3600"))  # Validade do link em segundos (padrão: 1 hora)

# SimpleJWT Settings — sessão deslizante com janela de inatividade de 30 minutos
SESSION_IDLE_MINUTES = max(1, int(os.getenv("SESSION_IDLE_MINUTES", "30")))
JWT_ACCESS_MINUTES = max(1, int(os.getenv("JWT_ACCESS_MINUTES", str(SESSION_IDLE_MINUTES))))
JWT_REFRESH_MINUTES = max(1, int(os.getenv("JWT_REFRESH_MINUTES", str(SESSION_IDLE_MINUTES))))

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=JWT_ACCESS_MINUTES),
    "REFRESH_TOKEN_LIFETIME": timedelta(minutes=JWT_REFRESH_MINUTES),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
    "TOKEN_OBTAIN_SERIALIZER": "core.serializers.CustomTokenObtainPairSerializer",
}

# CORS Configuration
CORS_ALLOWED_ORIGINS = [origin.strip().rstrip("/") for origin in os.getenv("CORS_ALLOWED_ORIGINS", "").split(",") if origin.strip()]
if FRONTEND_BASE_URL.startswith(("http://", "https://")):
    CORS_ALLOWED_ORIGINS.append(FRONTEND_BASE_URL)
if DEBUG and not IS_PRODUCTION:
    CORS_ALLOWED_ORIGINS.extend([
        "http://localhost:5173", "http://127.0.0.1:5173",
        "http://localhost:5500", "http://127.0.0.1:5500",
        "http://localhost:8080", "http://127.0.0.1:8080",
    ])
CORS_ALLOWED_ORIGINS = list(dict.fromkeys(CORS_ALLOWED_ORIGINS))
CORS_ALLOW_CREDENTIALS = True
if not DEBUG and not IS_TESTING:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    CSRF_COOKIE_SAMESITE = "Lax"
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = "DENY"
    SECURE_SSL_REDIRECT = os.getenv("SECURE_SSL_REDIRECT", "True").lower() in ("true", "1", "yes")
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_HSTS_SECONDS = int(os.getenv("SECURE_HSTS_SECONDS", "31536000"))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
CORS_ALLOW_HEADERS = list(default_headers) + [
    "x-condominio-id",
    "x-active-role",
    "x-database-target",
]
CORS_EXPOSE_HEADERS = [
    "X-Active-Database",
    "X-Session-Access-Token",
]

# Observabilidade: logging estruturado em stdout com redação de dados sensíveis
LOG_LEVEL = (os.getenv("LOG_LEVEL") or ("WARNING" if IS_TESTING else "INFO")).upper()
_DEFAULT_LOG_FORMATTER = (
    "console"
    if DEBUG and os.getenv("LOG_FORMAT", "console").lower() == "console"
    else "json"
)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "sensitive_data": {
            "()": "config.logging_utils.SensitiveDataFilter",
        },
    },
    "formatters": {
        "json": {
            "()": "config.logging_utils.JsonLogFormatter",
        },
        "console": {
            "format": "%(asctime)s %(levelname)s %(name)s %(module)s:%(lineno)d %(message)s",
        },
    },
    "handlers": {
        "stdout": {
            "class": "logging.StreamHandler",
            "stream": "ext://sys.stdout",
            "filters": ["sensitive_data"],
            "formatter": _DEFAULT_LOG_FORMATTER,
        },
    },
    "loggers": {
        "django": {
            "handlers": ["stdout"],
            "level": LOG_LEVEL,
            "propagate": False,
        },
        "django.request": {
            "handlers": ["stdout"],
            "level": LOG_LEVEL,
            "propagate": False,
        },
        "core": {
            "handlers": ["stdout"],
            "level": LOG_LEVEL,
            "propagate": False,
        },
        "financeiro": {
            "handlers": ["stdout"],
            "level": LOG_LEVEL,
            "propagate": False,
        },
        "config": {
            "handlers": ["stdout"],
            "level": LOG_LEVEL,
            "propagate": False,
        },
    },
}

# Gancho opcional do Sentry (nunca inicializado em testes)
_SENTRY_DSN = os.getenv("SENTRY_DSN", "").strip()
if _SENTRY_DSN and not IS_TESTING:
    try:
        import sentry_sdk
        from sentry_sdk.integrations.django import DjangoIntegration
    except ImportError:
        logging.getLogger("config").warning(
            "Sentry SDK não instalado; monitoramento Sentry desativado."
        )
    else:
        sentry_sdk.init(
            dsn=_SENTRY_DSN,
            integrations=[DjangoIntegration()],
            send_default_pii=False,
            environment=DJANGO_ENV,
            traces_sample_rate=float(os.getenv("SENTRY_TRACES_SAMPLE_RATE", "0.1")),
        )
