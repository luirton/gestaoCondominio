from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import (
    Condominio,
    Unidade,
    Pessoa,
    VinculoPessoaUnidade,
    Funcionario,
    CargoCondominial,
    Perfil,
    Usuario,
    UsuarioCondominio,
    ConfiguracaoSMTP,
    EspacoComum,
    ReservaEspaco,
    BloqueioEspaco,
)


@admin.register(Condominio)
class CondominioAdmin(admin.ModelAdmin):
    list_display = ["nome", "cnpj", "cidade", "uf", "ativo", "created_at"]
    search_fields = ["nome", "cnpj", "cidade"]
    list_filter = ["ativo", "uf"]


@admin.register(Unidade)
class UnidadeAdmin(admin.ModelAdmin):
    list_display = ["identificador", "bloco_torre", "condominio", "fracao_ideal", "area_privativa"]
    search_fields = ["identificador", "bloco_torre", "condominio__nome"]
    list_filter = ["condominio"]


@admin.register(Pessoa)
class PessoaAdmin(admin.ModelAdmin):
    list_display = ["nome", "cpf", "telefone", "email", "created_at"]
    search_fields = ["nome", "cpf", "email"]


@admin.register(VinculoPessoaUnidade)
class VinculoPessoaUnidadeAdmin(admin.ModelAdmin):
    list_display = ["pessoa", "unidade", "tipo", "data_inicio", "data_fim", "responsavel"]
    search_fields = ["pessoa__nome", "unidade__identificador", "unidade__condominio__nome"]
    list_filter = ["tipo", "responsavel"]


@admin.register(Funcionario)
class FuncionarioAdmin(admin.ModelAdmin):
    list_display = ["pessoa", "condominio", "cargo", "data_admissao", "ativo"]
    search_fields = ["pessoa__nome", "condominio__nome", "cargo"]
    list_filter = ["cargo", "ativo", "condominio"]


@admin.register(CargoCondominial)
class CargoCondominialAdmin(admin.ModelAdmin):
    list_display = ["pessoa", "condominio", "cargo", "acesso_total_sindico", "isento_condominio", "data_inicio", "data_fim", "ativo"]
    search_fields = ["pessoa__nome", "condominio__nome"]
    list_filter = ["cargo", "acesso_total_sindico", "ativo", "condominio"]


@admin.register(Perfil)
class PerfilAdmin(admin.ModelAdmin):
    list_display = ["codigo", "nome", "descricao"]


class UsuarioCondominioInline(admin.TabularInline):
    model = UsuarioCondominio
    extra = 1


@admin.register(Usuario)
class CustomUserAdmin(UserAdmin):
    list_display = ["username", "email", "pessoa", "is_staff", "is_superuser", "is_active"]
    search_fields = ["username", "email", "pessoa__nome"]
    fieldsets = UserAdmin.fieldsets + (
        ("Vínculo Condominial", {"fields": ("pessoa",)}),
    )
    inlines = [UsuarioCondominioInline]


@admin.register(UsuarioCondominio)
class UsuarioCondominioAdmin(admin.ModelAdmin):
    list_display = ["usuario", "condominio", "perfil", "acesso_total_sindico", "ativo"]
    search_fields = ["usuario__username", "condominio__nome", "perfil__nome"]
    list_filter = ["perfil", "acesso_total_sindico", "ativo", "condominio"]


@admin.register(ConfiguracaoSMTP)
class ConfiguracaoSMTPAdmin(admin.ModelAdmin):
    list_display = ["condominio", "host", "porta", "usuario_smtp", "usar_tls", "usar_ssl", "ativo", "updated_at"]
    search_fields = ["condominio__nome", "host", "usuario_smtp", "email_remetente"]
    list_filter = ["ativo", "usar_tls", "usar_ssl"]


@admin.register(EspacoComum)
class EspacoComumAdmin(admin.ModelAdmin):
    list_display = [
        "nome",
        "condominio",
        "capacidade_pessoas",
        "taxa_reserva",
        "exigir_aprovacao",
        "bloquear_inadimplentes",
        "ativo",
    ]
    search_fields = ["nome", "condominio__nome"]
    list_filter = ["ativo", "exigir_aprovacao", "bloquear_inadimplentes", "condominio"]


@admin.register(ReservaEspaco)
class ReservaEspacoAdmin(admin.ModelAdmin):
    list_display = [
        "espaco",
        "data_reserva",
        "turno",
        "unidade",
        "pessoa_responsavel",
        "status",
        "total_reagendamentos",
        "created_at",
    ]
    search_fields = ["unidade__identificador", "pessoa_responsavel__nome", "espaco__nome"]
    list_filter = ["status", "turno", "condominio", "espaco"]


@admin.register(BloqueioEspaco)
class BloqueioEspacoAdmin(admin.ModelAdmin):
    list_display = ["espaco", "data_bloqueio", "turno", "motivo", "condominio", "criado_por"]
    search_fields = ["motivo", "espaco__nome", "condominio__nome"]
    list_filter = ["turno", "condominio", "espaco"]


