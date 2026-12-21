"""
Utilitários centralizados para envio de e-mail utilizando a configuração SMTP
específica de cada condomínio (ConfiguracaoSMTP), com fallback transparente
para as configurações globais do Django (settings.py).
"""

import smtplib
from django.conf import settings
from django.core.mail import EmailMultiAlternatives, get_connection

from .models import ConfiguracaoSMTP


def _normalizar_senha_smtp(host, senha):
    """
    Para servidores Gmail/Google Workspace, caso o usuário cole a Senha de App
    com os espaços exibidos pelo Google (ex: 'abcd efgh ijkl mnop'), remove os espaços.
    """
    senha = senha or ""
    host_lower = (host or "").lower()
    if ("gmail.com" in host_lower or "googlemail.com" in host_lower) and " " in senha:
        sem_espacos = senha.replace(" ", "").strip()
        if len(sem_espacos) == 16:
            return sem_espacos
    return senha


def obter_conexao_email_condominio(condominio=None):
    """
    Retorna uma tupla (connection, from_email, reply_to_list, origem) para o condomínio informado.
    - Se o condomínio possuir ConfiguracaoSMTP ativa e com host preenchido, cria uma conexão
      dedicada com as credenciais do condomínio.
    - Caso contrário, utiliza a conexão padrão global do Django (settings.py).
    """
    cfg = None
    if condominio is not None:
        try:
            candidata = getattr(condominio, "configuracao_smtp", None)
            if candidata is None:
                candidata = ConfiguracaoSMTP.objects.filter(condominio=condominio).first()
            if candidata and candidata.ativo and candidata.host:
                cfg = candidata
        except ConfiguracaoSMTP.DoesNotExist:
            cfg = None

    if cfg:
        usar_tls = bool(cfg.usar_tls)
        usar_ssl = bool(cfg.usar_ssl) and not usar_tls
        connection = get_connection(
            host=cfg.host.strip(),
            port=int(cfg.porta or 587),
            username=(cfg.usuario_smtp or "").strip(),
            password=_normalizar_senha_smtp(cfg.host, cfg.senha_smtp),
            use_tls=usar_tls,
            use_ssl=usar_ssl,
            timeout=int(cfg.timeout or 15),
        )
        endereco_from = (cfg.email_remetente or cfg.usuario_smtp or "").strip()
        nome_from = (cfg.nome_exibicao_remetente or condominio.nome or "").strip()
        if nome_from and endereco_from:
            from_email = f"{nome_from} <{endereco_from}>"
        elif endereco_from:
            from_email = endereco_from
        else:
            from_email = getattr(settings, "DEFAULT_FROM_EMAIL", None) or f"{condominio.nome} <noreply@condogestao.com.br>"

        reply_to = [cfg.email_resposta.strip()] if cfg.email_resposta and cfg.email_resposta.strip() else None
        return connection, from_email, reply_to, "CONDOMINIO"

    # Fallback global (settings.py)
    connection = get_connection()
    nome_condo = condominio.nome if condominio else "CondoGestão"
    from_email = getattr(settings, "DEFAULT_FROM_EMAIL", None) or f"{nome_condo} <noreply@condogestao.com.br>"
    return connection, from_email, None, "GLOBAL"


def enviar_email_teste_smtp(
    *,
    host,
    porta,
    usuario_smtp,
    senha_smtp,
    usar_tls=True,
    usar_ssl=False,
    timeout=15,
    nome_exibicao_remetente="",
    email_remetente="",
    email_resposta="",
    destinatario_teste="",
    condominio_nome="CondoGestão",
):
    """
    Realiza um disparo real de teste com os parâmetros SMTP informados para validar conectividade e autenticação.
    Levanta exceção em caso de erro para que a API retorne a mensagem exata ao usuário.
    """
    if usar_tls and usar_ssl:
        raise ValueError("Não é permitido ativar TLS (STARTTLS) e SSL simultaneamente.")

    senha_normalizada = _normalizar_senha_smtp(host, senha_smtp)

    connection = get_connection(
        host=(host or "").strip(),
        port=int(porta or 587),
        username=(usuario_smtp or "").strip(),
        password=senha_normalizada,
        use_tls=bool(usar_tls),
        use_ssl=bool(usar_ssl),
        timeout=int(timeout or 15),
    )

    endereco_from = (email_remetente or usuario_smtp or "").strip()
    nome_from = (nome_exibicao_remetente or condominio_nome or "CondoGestão").strip()
    from_email = f"{nome_from} <{endereco_from}>" if (nome_from and endereco_from) else endereco_from
    reply_to = [email_resposta.strip()] if email_resposta and email_resposta.strip() else None

    assunto = f"[{condominio_nome}] Teste de Configuração SMTP - CondoGestão"
    corpo_texto = (
        f"Olá!\n\n"
        f"Este é um e-mail automático de teste disparado pelo sistema CondoGestão "
        f"para validar as configurações SMTP do condomínio '{condominio_nome}'.\n\n"
        f"Servidor: {host}:{porta}\n"
        f"Usuário SMTP: {usuario_smtp}\n"
        f"Criptografia: {'STARTTLS (TLS)' if usar_tls else ('SSL/TLS Direto' if usar_ssl else 'Sem criptografia')}\n\n"
        f"Se você recebeu esta mensagem, o envio de e-mails está funcionando perfeitamente!"
    )
    corpo_html = f"""
    <html>
    <body style="font-family: Arial, sans-serif; color: #1e293b; line-height: 1.6;">
        <div style="max-width: 600px; margin: 0 auto; padding: 24px; border: 1px solid #e2e8f0; border-radius: 12px;">
            <h3 style="color: #2563eb; margin-top: 0;">Teste de Configuração SMTP</h3>
            <p>Este é um e-mail automático de verificação enviado pelo <strong>CondoGestão</strong> para o condomínio <strong>{condominio_nome}</strong>.</p>
            <div style="background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 14px; font-size: 13px;">
                <strong>Servidor:</strong> {host}:{porta}<br/>
                <strong>Usuário SMTP:</strong> {usuario_smtp}<br/>
                <strong>Remetente:</strong> {from_email}<br/>
                <strong>Segurança:</strong> {'STARTTLS (TLS)' if usar_tls else ('SSL/TLS' if usar_ssl else 'Nenhuma')}
            </div>
            <p style="margin-bottom: 0; color: #059669; font-weight: bold; margin-top: 16px;">
                ✓ Conexão autenticada e envio concluído com sucesso!
            </p>
        </div>
    </body>
    </html>
    """

    msg = EmailMultiAlternatives(
        subject=assunto,
        body=corpo_texto,
        from_email=from_email,
        to=[destinatario_teste.strip()],
        reply_to=reply_to,
        connection=connection,
    )
    msg.attach_alternative(corpo_html, "text/html")
    try:
        msg.send(fail_silently=False)
    except (smtplib.SMTPAuthenticationError, smtplib.SMTPServerDisconnected) as exc:
        host_lower = (host or "").lower()
        if "gmail.com" in host_lower or "googlemail.com" in host_lower:
            detalhe_tamanho = (
                f" (a senha cadastrada possui {len(senha_normalizada)} caracteres; uma Senha de App do Google possui 16 letras)"
                if len(senha_normalizada) != 16
                else ""
            )
            raise RuntimeError(
                f"O Gmail recusou o usuário ou a senha (535 BadCredentials){detalhe_tamanho}. "
                f"O Google não aceita a senha comum da conta via SMTP: gere uma 'Senha de App' de 16 caracteres "
                f"em https://myaccount.google.com/apppasswords (com a Verificação em Duas Etapas ativada na conta {usuario_smtp})."
            ) from exc
        raise
    return True
