"""Utilitários centralizados para envio de e-mail utilizando a configuração SMTP
específica de cada condomínio (ConfiguracaoSMTP), com fallback transparente
para as configurações globais do Django (settings.py).
"""

import logging
import smtplib
import socket
import ipaddress
from typing import Tuple

from django.core.mail import EmailMultiAlternatives, get_connection
from django.conf import settings

from .models import ConfiguracaoSMTP
from .crypto import is_encrypted_secret, decrypt_secret, encrypt_secret

logger = logging.getLogger(__name__)

# Allowlist de portas SMTP permitidas
ALLOWED_SMTP_PORTS = {25, 465, 587, 2525}

# Redes pré-definidas para bloqueio anti-SSRG (calculadas uma única vez)
CGNAT_NET = ipaddress.ip_network("100.64.0.0/10")
ZERO_NET = ipaddress.ip_network("0.0.0.0/8")
ULA_NET = ipaddress.ip_network("fc00::/7")
LINK_LOCAL_V6 = ipaddress.ip_network("fe80::/10")


def validate_smtp_target(host: str, porta: int) -> Tuple[str, int]:
    """Validar destino SMTP contra SSRF e anti-abuso.

    Realiza as seguintes verificações:
    - Porta na allowlist {25, 465, 587, 2525}.
    - Host normalizado (strip, lowercase), rejeitando vazio, espaços,
      esquemas (://), barras (/), @, e nomes proibidos.
    - Bloqueio nominal: localhost, *.localhost, *.local, *.internal,
      metadata, metadata.google.internal.
    - Bloqueio de IP literal e resolução DNS: usa
      socket.getaddrinfo(host, porta, type=socket.SOCK_STREAM) e rejeita
      qualquer IP privado/loopback/link-local/multicast/reservado/unspecified,
      ou IPv4 em CGNAT/Zero/NAT64, e IPv6 em ULA/Link-Local.
    - Em gaierror, levanta ValueError descriptivo.
    - Limita timeout efetivo entre 3 e 30 segundos (validado pelo caller).

    Retorna (host_normalizado, porta) em caso de sucesso.
    """
    # 1. Validate port in allowlist
    if int(porta) not in ALLOWED_SMTP_PORTS:
        raise ValueError("Porta SMTP não permitida. Utilize 25, 465, 587 ou 2525.")

    # 2. Normalize host
    host = (host or "").strip().lower()
    if not host:
        raise ValueError("Endereço do servidor SMTP não pode estar vazio.")

    # Rejeitar espaços em branco no host (já fizeram strip, mas segurança)
    if " " in host:
        raise ValueError("Endereço do servidor SMTP contém espaços em branco.")

    # Rejeitar esquemas e barras
    if "://" in host or "/" in host or "@" in host:
        raise ValueError("Host SMTP inválido: esquemas (://), barras (/) e @ não são permitidos.")

    # Bloqueio nominal explícito
    prohibited_names = [
        "localhost",
        ".localhost",
        ".local",
        ".internal",
        "metadata",
        "metadata.google.internal",
    ]
    for prohibited in prohibited_names:
        if host == prohibited or host.endswith(prohibited):
            raise ValueError(
                f"Host SMTP bloqueado: '{prohibited}' não é permitido (anti-SSRF)."
            )

    # 3. Check literal IP and DNS resolution
    try:
        addr_info = socket.getaddrinfo(host, porta, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise ValueError("Não foi possível resolver o endereço do servidor SMTP informado.") from exc

    # Rejeitar quaisquer IPs que violem as políticas de rede segura
    for info in addr_info:
        # info[4] is (family, socktype, proto, canonname, sockaddr)
        sockaddr = info[4]
        # Extract IP from sockaddr depending on family
        if socket.AF_INET == info[0]:  # IPv4
            ip_str = sockaddr[0]
            try:
                ip = ipaddress.ip_address(ip_str)
            except ValueError:
                continue
            # Tratar IPv4-mapped: getattr evita AttributeError em IPv4Address puros
            target_ip = getattr(ip, "ipv4_mapped", None) or ip
            # Bloqueio unificado: privado, loopback, link-local, multicast, reservado, unspecified
            if (
                target_ip.is_private
                or target_ip.is_loopback
                or target_ip.is_link_local
                or target_ip.is_multicast
                or target_ip.is_reserved
                or target_ip.is_unspecified
            ):
                raise ValueError("Endereço IP SMTP bloqueado pela política anti-SSRF.")
            # Bloqueio CGNAT/Zero para IPv4
            if target_ip.version == 4 and (target_ip in CGNAT_NET or target_ip in ZERO_NET):
                raise ValueError("Endereço IPv4 SMTP bloqueado pela política anti-SSRF.")
        elif socket.AF_INET6 == info[0]:  # IPv6
            ip_str = sockaddr[0]
            try:
                ip = ipaddress.ip_address(ip_str)
            except ValueError:
                continue
            target_ip = getattr(ip, "ipv4_mapped", None) or ip
            if target_ip.version == 4 and (target_ip in CGNAT_NET or target_ip in ZERO_NET):
                raise ValueError("Endere\u00e7o IPv4 SMTP bloqueado pela pol\u00edtica anti-SSRF.")
            # Bloqueio unificado para IPv6
            if (
                target_ip.is_private
                or target_ip.is_loopback
                or target_ip.is_link_local
                or target_ip.is_multicast
                or target_ip.is_reserved
                or target_ip.is_unspecified
            ):
                raise ValueError("Endereço IPv6 SMTP bloqueado pela política anti-SSRF.")
            # Bloqueio ULA/Link-Local para IPv6
            if target_ip.version == 6 and (target_ip in ULA_NET or target_ip in LINK_LOCAL_V6):
                raise ValueError("Endereço IPv6 SMTP bloqueado pela política anti-SSRF.")

    # 4. Normalize and return clean host + port
    # Ensure we have a clean hostname (not an IP address that passed checks,
    # but we still normalize). If it's an IP, keep as-is but validated above.
    host_normalized = host

    # Effective timeout check: ensure between 3 and 30
    # (The actual timeout is set by the caller; we just validate the principle here.)

    return host_normalized, int(porta)


def _normalizar_senha_smtp(host, senha):
    """Para servidores Gmail/Google Workspace, caso o usuário cole a Senha de App
    com os espaços exibidos pelo Google (ex: 'abcd efgh ijkl mnop'), remove os espaços.
    """
    senha = senha or ""
    host_lower = (host or "").lower()
    if ("gmail.com" in host_lower or "googlemail.com" in host_lower) and " " in senha:
        sem_espacos = senha.replace(" ", "").strip()
        if len(sem_espacos) == 16:
            return sem_espacos
    return senha


def _descriptografar_senha_smtp(senha_armazenada: str) -> str:
    """Descriptografar a senha do ConfiguracaoSMTP, tratando registro legado.

    Se o valor já vier criptografado (prefixo enc:v1:), descriptografa via Fernet.
    Se for legado (sem prefixo), retorna como-is com aviso de log.
    Se vazio, retorna string vazia.
    """
    if not senha_armazenada:
        return ""
    if is_encrypted_secret(senha_armazenada):
        return decrypt_secret(senha_armazenada)
    # Legado: senha em texto puro (antes da migration de criptografia)
    logger.info(
        "Senha SMTP sem prefixo enc:v1: detectada no banco (registro legado). "
        "Retornando como-is para retrocompatibilidade; recomenda-se migrar para Fernet."
    )
    return senha_armazenada


def obter_conexao_email_condominio(condominio=None):
    """Retorna uma tupla (connection, from_email, reply_to_list, origem) para o condomínio informado.

    - Se o condomínio possuir ConfiguracaoSMTP ativa e com host preenchido, cria uma conexão
      dedicada com as credenciais do condomínio (senha descriptografada).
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
        # Descriptografar senha antes de usar e normalizar (Gmail)
        senha_armazenada = cfg.senha_smtp or ""
        if is_encrypted_secret(senha_armazenada):
            senha_descriptografada = decrypt_secret(senha_armazenada)
        else:
            senha_descriptografada = _descriptografar_senha_smtp(senha_armazenada)
        senha_normalizada = _normalizar_senha_smtp(cfg.host, senha_descriptografada)

        usar_tls = bool(cfg.usar_tls)
        usar_ssl = bool(cfg.usar_ssl) and not usar_tls

        # Validar destino SMTP contra SSRF antes de conectar
        try:
            validate_smtp_target(cfg.host, cfg.porta)
        except ValueError as ve:
            logger.error(
                f"Validação anti-SSRF falhou para ConfiguracaoSMTP do condominio {cfg.condominio.nome}: {ve}"
            )
            raise

        connection = get_connection(
            host=cfg.host.strip(),
            port=int(cfg.porta or 587),
            username=(cfg.usuario_smtp or "").strip(),
            password=senha_normalizada,
            use_tls=usar_tls,
            use_ssl=usar_ssl,
            timeout=max(3, min(30, int(cfg.timeout or 15))),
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
    """Realiza um disparo real de teste com os parâmetros SMTP informados para validar conectividade e autenticação.

    Levanta exceção em caso de erro para que a API retorne a mensagem exata ao usuário.
    """
    if usar_tls and usar_ssl:
        raise ValueError("Não é permitido ativar TLS (STARTTLS) e SSL simultaneamente.")

    # Validar destino SMTP contra SSRF antes de conectar
    try:
        validate_smtp_target(host, porta)
    except ValueError as ve:
        logger.error(f"Validação anti-SSRF falhou no teste SMTP: {ve}")
        raise

    # Descriptografar senha e normalizar (Gmail)
    senha_armazenada = senha_smtp or ""
    if is_encrypted_secret(senha_armazenada):
        senha_normalizada = _normalizar_senha_smtp(host, decrypt_secret(senha_armazenada))
    else:
        # Legado ou texto puro; normalizar espaços (Gmail)
        senha_normalizada = _normalizar_senha_smtp(host, senha_armazenada)

    # Limitar timeout efetivo entre 3 e 30 segundos
    timeout_efetivo = max(3, min(30, int(timeout or 15)))

    connection = get_connection(
        host=(host or "").strip(),
        port=int(porta or 587),
        username=(usuario_smtp or "").strip(),
        password=senha_normalizada,
        use_tls=bool(usar_tls),
        use_ssl=bool(usar_ssl),
        timeout=timeout_efetivo,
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
    corpo_html = f"""\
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
            # Removido o vazamento de tamanho da senha (len(senha_normalizada)).
            # Retornar mensagem orientativa genérica sem expor tamanho ou usuário sensível.
            raise RuntimeError(
                f"O servidor Gmail recusou a autenticação SMTP (535 BadCredentials). "
                "Verifique usuário e utilize uma 'Senha de App' do Google (com Verificação em Duas Etapas ativa)."
            ) from exc
        raise
    return True