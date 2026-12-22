from django.conf import settings
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .db_admin_views import (
    DatabaseConnectionStatusView,
    DatabaseTestConnectionView,
    DatabaseMigrateTursoView,
    DatabaseSyncDataView,
)
from .views import (
    CurrentUserView,
    RegisterCondominoView,
    PasswordResetRequestView,
    PasswordResetConfirmView,
    LogoutView,
    DashboardStatsView,
    CondominioViewSet,
    UnidadeViewSet,
    PessoaViewSet,
    VinculoPessoaUnidadeViewSet,
    FuncionarioViewSet,
    CargoCondominialViewSet,
    PerfilViewSet,
    UsuarioViewSet,
    UsuarioCondominioViewSet,
    ConfiguracaoSMTPViewSet,
    EspacoComumViewSet,
    ReservaEspacoViewSet,
    BloqueioEspacoViewSet,
)

router = DefaultRouter()
router.register(r"condominios", CondominioViewSet, basename="condominio")
router.register(r"unidades", UnidadeViewSet, basename="unidade")
router.register(r"pessoas", PessoaViewSet, basename="pessoa")
router.register(r"vinculos-unidade", VinculoPessoaUnidadeViewSet, basename="vinculo-unidade")
router.register(r"funcionarios", FuncionarioViewSet, basename="funcionario")
router.register(r"cargos-condominiais", CargoCondominialViewSet, basename="cargo-condominial")
router.register(r"perfis", PerfilViewSet, basename="perfil")
router.register(r"usuarios", UsuarioViewSet, basename="usuario")
router.register(r"usuarios-condominios", UsuarioCondominioViewSet, basename="usuario-condominio")
router.register(r"configuracoes-smtp", ConfiguracaoSMTPViewSet, basename="configuracao-smtp")
router.register(r"espacos-comuns", EspacoComumViewSet, basename="espaco-comum")
router.register(r"reservas-espacos", ReservaEspacoViewSet, basename="reserva-espaco")
router.register(r"bloqueios-espacos", BloqueioEspacoViewSet, basename="bloqueio-espaco")

urlpatterns = [
    path("auth/me/", CurrentUserView.as_view(), name="auth-me"),
    path("auth/register-condomino/", RegisterCondominoView.as_view(), name="auth-register-condomino"),
    path("auth/password-reset/", PasswordResetRequestView.as_view(), name="auth-password-reset"),
    path("auth/password-reset-confirm/", PasswordResetConfirmView.as_view(), name="auth-password-reset-confirm"),
    path("auth/logout/", LogoutView.as_view(), name="auth-logout"),
    path("dashboard/stats/", DashboardStatsView.as_view(), name="dashboard-stats"),
    path("", include(router.urls)),
]

if getattr(settings, "ENABLE_LOCAL_DB_SWITCHER", False):
    urlpatterns += [
        path("system/database/", DatabaseConnectionStatusView.as_view(), name="system-database-status"),
        path("system/database/test/", DatabaseTestConnectionView.as_view(), name="system-database-test"),
        path("system/database/migrate-turso/", DatabaseMigrateTursoView.as_view(), name="system-database-migrate-turso"),
        path("system/database/sync/", DatabaseSyncDataView.as_view(), name="system-database-sync"),
    ]
