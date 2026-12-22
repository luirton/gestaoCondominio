from django.core.management.base import BaseCommand
from django.utils import timezone

from financeiro.models import BoletoTemporarioPublico
from financeiro.whatsapp_services import limpar_boletos_publicos_expirados


class Command(BaseCommand):
    help = "Remove boletos temporarios publicos expirados."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Conta os registros expirados sem remove-los.",
        )

    def handle(self, *args, **options):
        if options["dry_run"]:
            total = BoletoTemporarioPublico.objects.filter(
                expira_em__lt=timezone.now()
            ).count()
            self.stdout.write(
                f"{total} boletos tempor\u00e1rios expirados seriam removidos."
            )
            return

        removidos = limpar_boletos_publicos_expirados()
        self.stdout.write(
            f"Removidos {removidos} boletos tempor\u00e1rios expirados."
        )
