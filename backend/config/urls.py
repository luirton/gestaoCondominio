from django.contrib import admin
from django.conf import settings
from django.urls import path, include
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
from financeiro.cobranca_views import (
    PublicoDownloadBoletoPdfView,
    PublicoDownloadAvisoDebitoPdfView,
)

urlpatterns = [
    # Endpoints Públicos Assinados (Download de PDFs via link WhatsApp sem login)
    path("api/publico/boleto/<str:token>/", PublicoDownloadBoletoPdfView.as_view(), name="publico-boleto-pdf"),
    path("api/publico/aviso-debito/<str:token>/", PublicoDownloadAvisoDebitoPdfView.as_view(), name="publico-aviso-debito-pdf"),
    # JWT Authentication Endpoints
    path("api/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    # Core API Endpoints
    path("api/", include("core.urls")),
    # Financeiro / Prestação de Contas API Endpoints
    path("api/financeiro/", include("financeiro.urls")),
]

if getattr(settings, "ENABLE_DJANGO_ADMIN", False):
    urlpatterns.insert(0, path("admin/", admin.site.urls))
