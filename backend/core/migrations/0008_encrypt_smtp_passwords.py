# Widen ConfiguracaoSMTP.senha_smtp to TextField (room for encrypted values)
# and encrypt any plaintext SMTP passwords already stored.

from django.db import migrations, models


def encrypt_existing_smtp_passwords(apps, schema_editor):
    from core.crypto import encrypt_secret, is_encrypted_secret

    ConfiguracaoSMTP = apps.get_model("core", "ConfiguracaoSMTP")
    db_alias = schema_editor.connection.alias
    registros = (
        ConfiguracaoSMTP.objects.using(db_alias)
        .exclude(senha_smtp__isnull=True)
        .exclude(senha_smtp="")
    )
    for cfg in registros:
        if not is_encrypted_secret(cfg.senha_smtp):
            cfg.senha_smtp = encrypt_secret(cfg.senha_smtp)
            cfg.save(using=db_alias, update_fields=["senha_smtp"])


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0007_add_perfil_inquilino"),
    ]

    operations = [
        migrations.AlterField(
            model_name="configuracaosmtp",
            name="nome_exibicao_remetente",
            field=models.CharField(
                blank=True,
                help_text="Ex: Administra\u00e7\u00e3o do Condom\u00ednio",
                max_length=150,
                verbose_name="Nome de Exibição do Remetente",
            ),
        ),
        migrations.AlterField(
            model_name="configuracaosmtp",
            name="senha_smtp",
            field=models.TextField(
                blank=True,
                help_text="Senha ou App Password da conta SMTP (armazenada criptografada).",
                verbose_name="Senha / App Password SMTP",
            ),
        ),
        migrations.RunPython(encrypt_existing_smtp_passwords, migrations.RunPython.noop),
    ]
