from django.apps import AppConfig


class FinanceiroConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'financeiro'

    def ready(self):
        from core.integrations import register_financeiro_hooks
        from financeiro.hooks import (
            obter_resumo_ultima_prestacao_adapter,
            unidade_possui_inadimplencia_adapter,
        )

        register_financeiro_hooks(
            resumo_ultima_prestacao_fn=obter_resumo_ultima_prestacao_adapter,
            unidade_inadimplente_fn=unidade_possui_inadimplencia_adapter,
        )
