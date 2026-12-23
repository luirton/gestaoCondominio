from django.contrib import admin
from django.conf import settings
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from core.views import ThrottledTokenObtainPairView, ThrottledTokenRefreshView
from core.health_views import HealthCheckView
from financeiro.cobranca_views import (
    PublicoDownloadBoletoPdfView,
    PublicoDownloadAvisoDebitoPdfView,
)

urlpatterns = [
    # Endpoints Públicos Assinados (Download de PDFs via link WhatsApp sem login)
    path("api/publico/boleto/<str:token>/", PublicoDownloadBoletoPdfView.as_view(), name="publico-boleto-pdf"),
    path("api/publico/aviso-debito/<str:token>/", PublicoDownloadAvisoDebitoPdfView.as_view(), name="publico-aviso-debito-pdf"),
    # JWT Authentication Endpoints
    path("api/token/", ThrottledTokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/token/refresh/", ThrottledTokenRefreshView.as_view(), name="token_refresh"),
    # Health Check
    path("api/health/", HealthCheckView.as_view(), name="api-health"),
    # Documentação da API (OpenAPI 3)
    path("api/schema/", SpectacularAPIView.as_view(), name="api-schema"),
    # Core API Endpoints
    path("api/", include("core.urls")),
    # Financeiro / Prestação de Contas API Endpoints
    path("api/financeiro/", include("financeiro.urls")),
]

if getattr(settings, "ENABLE_DJANGO_ADMIN", False):
    urlpatterns.insert(0, path("admin/", admin.site.urls))

if getattr(settings, "ENABLE_API_DOCS", False):
    urlpatterns.append(
        path("api/docs/", SpectacularSwaggerView.as_view(url_name="api-schema"), name="api-docs")
    )
