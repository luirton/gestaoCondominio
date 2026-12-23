from decimal import Decimal

from django.db import migrations


def backfill_periodo_saldo_conta(apps, schema_editor):
    PeriodoPrestacao = apps.get_model("financeiro", "PeriodoPrestacao")
    ContaBancaria = apps.get_model("financeiro", "ContaBancaria")
    PeriodoSaldoConta = apps.get_model("financeiro", "PeriodoSaldoConta")
    alias = schema_editor.connection.alias

    contas_por_campo = (
        ("saldo_anterior_cc", "CORRENTE", "Conta Corrente (Migrada)"),
        ("saldo_anterior_aplicacao", "APLICACAO", "Aplicação / CDB (Migrada)"),
        ("saldo_anterior_porquinho", "RESERVA", "Reserva / Férias e 13º (Migrada)"),
    )
    zero = Decimal("0.00")
    periodos = PeriodoPrestacao.objects.using(alias).all().iterator()
    for periodo in periodos:
        if PeriodoSaldoConta.objects.using(alias).filter(periodo_id=periodo.pk).exists():
            continue
        valores = [(campo, tipo, descricao, getattr(periodo, campo)) for campo, tipo, descricao in contas_por_campo]
        if not any(valor != zero for _, _, _, valor in valores):
            continue
        for campo, tipo, descricao, valor in valores:
            if valor == zero:
                continue
            conta, _ = ContaBancaria.objects.using(alias).get_or_create(
                condominio_id=periodo.condominio_id,
                tipo_conta=tipo,
                descricao=descricao,
                defaults={"banco_nome": "Migrado"},
            )
            PeriodoSaldoConta.objects.using(alias).get_or_create(
                periodo_id=periodo.pk,
                conta_id=conta.pk,
                defaults={"saldo_anterior": valor, "saldo_final": zero},
            )


class Migration(migrations.Migration):

    dependencies = [
        ("financeiro", "0014_saldoperiodo_saldos_contas_snapshot"),
    ]

    operations = [
        migrations.RunPython(backfill_periodo_saldo_conta, migrations.RunPython.noop),
    ]
