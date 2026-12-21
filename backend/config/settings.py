"""
Django settings for config project.
"""

from pathlib import Path
from datetime import timedelta
import os
from dotenv import load_dotenv
from corsheaders.defaults import default_headers

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Carrega variáveis do arquivo .env caso exista
load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.getenv(
    "SECRET_KEY", 
    "django-insecure-condominio-dev-secret-key-change-in-production-12345678"
)

DEBUG = os.getenv("DEBUG", "True").lower() in ("true", "1", "yes")

ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "*").split(",")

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
    "rest_framework_simplejwt",
    "corsheaders",
    "django_filters",
    # Local apps
    "core.apps.CoreConfig",
    "financeiro.apps.FinanceiroConfig",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",  # Deve ficar no topo
    "config.db_switcher.DatabaseSwitchMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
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
if not os.getenv("VERCEL") and _LOCAL_TURSO_CFG_FILE.exists():
    try:
        import json as _json

        _saved_cfg = _json.loads(_LOCAL_TURSO_CFG_FILE.read_text(encoding="utf-8"))
        if isinstance(_saved_cfg, dict):
            _LOCAL_TURSO_URL = (_saved_cfg.get("turso_url") or "").strip()
            _LOCAL_TURSO_TOKEN = (_saved_cfg.get("turso_auth_token") or "").strip()
    except Exception:
        pass

_EFFECTIVE_TURSO_URL = _LOCAL_TURSO_URL or TURSO_DATABASE_URL
_EFFECTIVE_TURSO_TOKEN = _LOCAL_TURSO_TOKEN or TURSO_AUTH_TOKEN

_SQLITE_LOCAL_DB = {
    "ENGINE": "django.db.backends.sqlite3",
    "NAME": BASE_DIR / "db.sqlite3",
}

if TURSO_DATABASE_URL or DB_ENGINE in ("turso", "libsql"):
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

if _EFFECTIVE_TURSO_URL:
    DATABASES["turso"] = {
        "ENGINE": "django_libsql",
        "NAME": _EFFECTIVE_TURSO_URL,
        "AUTH_TOKEN": _EFFECTIVE_TURSO_TOKEN,
        "OPTIONS": {
            "timeout": int(os.getenv("TURSO_TIMEOUT", "30")),
        },
    }

DATABASE_ROUTERS = ["config.db_switcher.DynamicDatabaseRouter"]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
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
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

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
    "DEFAULT_FILTER_BACKENDS": (
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ),
    "DEFAULT_PAGINATION_CLASS": "core.pagination.StandardFlexiblePagination",
    "PAGE_SIZE": 500,
}

# Email Settings (Configuração SMTP dinâmica via variáveis de ambiente)
EMAIL_BACKEND = os.getenv("EMAIL_BACKEND", "django.core.mail.backends.smtp.EmailBackend")
EMAIL_HOST = os.getenv("EMAIL_HOST", "smtp.gmail.com")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))
EMAIL_USE_TLS = os.getenv("EMAIL_USE_TLS", "True").lower() in ("true", "1", "yes")
EMAIL_USE_SSL = os.getenv("EMAIL_USE_SSL", "False").lower() in ("true", "1", "yes")
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "condominiohortenciasiii@gmail.com")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", f"Condomínio Hortências III <{os.getenv('EMAIL_HOST_USER', 'condominiohortenciasiii@gmail.com')}>")
EMAIL_TIMEOUT = int(os.getenv("EMAIL_TIMEOUT", "15"))

# URL Pública do Frontend e Path de Recuperação de Senha (fácil alteração para Produção via .env)
# Em produção, defina FRONTEND_BASE_URL=https://seudominio.com.br no arquivo .env
FRONTEND_BASE_URL = os.getenv("FRONTEND_BASE_URL", "http://localhost:5173").rstrip("/")
PASSWORD_RESET_PATH = "/" + os.getenv("PASSWORD_RESET_PATH", "/redefinir-senha").strip("/")
PASSWORD_RESET_TIMEOUT = int(os.getenv("PASSWORD_RESET_TIMEOUT", "3600"))  # Validade do link em segundos (padrão: 1 hora)

# SimpleJWT Settings
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=int(os.getenv("JWT_ACCESS_MINUTES", "120"))),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=int(os.getenv("JWT_REFRESH_DAYS", "7"))),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": False,
    "AUTH_HEADER_TYPES": ("Bearer",),
    "TOKEN_OBTAIN_SERIALIZER": "core.serializers.CustomTokenObtainPairSerializer",
}

# CORS Configuration
CORS_ALLOW_ALL_ORIGINS = True  # Para desenvolvimento flexível com Vue Vite
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_HEADERS = list(default_headers) + [
    "x-condominio-id",
    "x-active-role",
    "x-database-target",
]
CORS_EXPOSE_HEADERS = [
    "X-Active-Database",
]
