from django.db import models
from .crypto import encrypt_secret, is_encrypted_secret, decrypt_secret
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator


# ---------------------------------------------------------------------------
# Validators reutilizáveis
# ---------------------------------------------------------------------------
cpf_validator = RegexValidator(
    regex=r"^\d{3}\.\d{3}\.\d{3}-\d{2}$",
    message="CPF deve estar no formato 000.000.000-00.",
)
cnpj_validator = RegexValidator(
    regex=r"^\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}$",
    message="CNPJ deve estar no formato 00.000.000/0000-00.",
)
cep_validator = RegexValidator(
    regex=r"^\d{5}-\d{3}$",
    message="CEP deve estar no formato 00000-000.",
)


# ---------------------------------------------------------------------------
# Mixin de auditoria
# ---------------------------------------------------------------------------
class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")

    class Meta:
        abstract = True


# ---------------------------------------------------------------------------
# Condomínio
# ---------------------------------------------------------------------------
class Condominio(TimeStampedModel):
    nome = models.CharField(max_length=150, verbose_name="Nome do Condomínio")
    cnpj = models.CharField(
        max_length=18,
        blank=True,
        null=True,
        unique=True,
        validators=[cnpj_validator],
        verbose_name="CNPJ",
    )
    endereco = models.CharField(max_length=255, verbose_name="Endereço / Logradouro")
    numero = models.CharField(max_length=20, blank=True, verbose_name="Número")
    complemento = models.CharField(max_length=50, blank=True, verbose_name="Complemento")
    bairro = models.CharField(max_length=100, blank=True, verbose_name="Bairro")
    cidade = models.CharField(max_length=100, default="São Paulo", verbose_name="Cidade")
    uf = models.CharField(max_length=2, default="SP", verbose_name="UF")
    cep = models.CharField(
        max_length=9, blank=True, validators=[cep_validator], verbose_name="CEP"
    )
    ativo = models.BooleanField(default=True, verbose_name="Ativo")

    class Meta:
        verbose_name = "Condomínio"
        verbose_name_plural = "Condomínios"
        ordering = ["nome"]

    def __str__(self):
        return self.nome

    def save(self, *args, **kwargs):
        # Normaliza string vazia para None (evita conflito em campos unique)
        if not self.cnpj:
            self.cnpj = None
        super().save(*args, **kwargs)


# ---------------------------------------------------------------------------
# Unidade
# ---------------------------------------------------------------------------
class Unidade(TimeStampedModel):
    condominio = models.ForeignKey(
        Condominio,
        on_delete=models.CASCADE,
        related_name="unidades",
        verbose_name="Condomínio",
    )
    bloco_torre = models.CharField(max_length=30, blank=True, verbose_name="Bloco / Torre")
    identificador = models.CharField(
        max_length=50, verbose_name="Identificador (ex: Apto 101, Casa 04)"
    )
    fracao_ideal = models.DecimalField(
        max_digits=8,
        decimal_places=6,
        null=True,
        blank=True,
        verbose_name="Fração Ideal",
        help_text="Obrigatório para rateio financeiro. Deixe em branco se ainda não definido.",
    )
    area_privativa = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Área Privativa (m²)",
    )
    observacoes = models.TextField(blank=True, verbose_name="Observações")

    class Meta:
        verbose_name = "Unidade"
        verbose_name_plural = "Unidades"
        constraints = [
            models.UniqueConstraint(
                fields=["condominio", "bloco_torre", "identificador"],
                name="unique_unidade_por_condominio",
            )
        ]
        ordering = ["bloco_torre", "identificador"]

    def __str__(self):
        bloco = f" - Bloco {self.bloco_torre}" if self.bloco_torre else ""
        return f"{self.identificador}{bloco} ({self.condominio.nome})"

    def clean(self):
        # Normaliza identificador e bloco para evitar duplicidade por caixa/espaço
        if self.identificador:
            self.identificador = " ".join(self.identificador.upper().split())
        if self.bloco_torre:
            self.bloco_torre = " ".join(self.bloco_torre.upper().split())

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


# ---------------------------------------------------------------------------
# Pessoa
# ---------------------------------------------------------------------------
class Pessoa(TimeStampedModel):
    nome = models.CharField(max_length=150, verbose_name="Nome Completo")
    cpf = models.CharField(
        max_length=14,
        unique=True,
        blank=True,
        null=True,
        validators=[cpf_validator],
        verbose_name="CPF",
    )
    telefone = models.CharField(max_length=20, blank=True, verbose_name="Telefone")
    email = models.EmailField(blank=True, null=True, verbose_name="E-mail")
    data_nascimento = models.DateField(
        blank=True, null=True, verbose_name="Data de Nascimento"
    )

    class Meta:
        verbose_name = "Pessoa"
        verbose_name_plural = "Pessoas"
        ordering = ["nome"]

    def __str__(self):
        return f"{self.nome} ({self.cpf or 'Sem CPF'})"

    def save(self, *args, **kwargs):
        if not self.cpf:
            self.cpf = None
        super().save(*args, **kwargs)


# ---------------------------------------------------------------------------
# Vínculo Pessoa-Unidade
# ---------------------------------------------------------------------------
class VinculoPessoaUnidade(TimeStampedModel):
    class TipoVinculo(models.TextChoices):
        PROPRIETARIO = "PROPRIETARIO", "Proprietário"
        INQUILINO = "INQUILINO", "Inquilino"
        MORADOR = "MORADOR", "Morador / Dependente"
        OUTRO = "OUTRO", "Outro"

    pessoa = models.ForeignKey(
        Pessoa,
        on_delete=models.CASCADE,
        related_name="vinculos_unidade",
        verbose_name="Pessoa",
    )
    unidade = models.ForeignKey(
        Unidade,
        on_delete=models.CASCADE,
        related_name="vinculos",
        verbose_name="Unidade",
    )
    tipo = models.CharField(
        max_length=20,
        choices=TipoVinculo.choices,
        default=TipoVinculo.MORADOR,
        verbose_name="Tipo de Vínculo",
    )
    data_inicio = models.DateField(verbose_name="Data Início")
    data_fim = models.DateField(
        null=True, blank=True, verbose_name="Data Fim (em branco se ativo)"
    )
    responsavel = models.BooleanField(
        default=False,
        verbose_name="Responsável pela Unidade (financeiro/legal)",
    )
    descricao_outro = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Descrição (quando tipo = Outro)",
    )

    class Meta:
        verbose_name = "Vínculo Pessoa-Unidade"
        verbose_name_plural = "Vínculos Pessoa-Unidade"
        ordering = ["-data_inicio"]
        constraints = [
            # Um único responsável ativo por unidade
            models.UniqueConstraint(
                fields=["unidade"],
                condition=models.Q(responsavel=True, data_fim__isnull=True),
                name="unique_responsavel_ativo_por_unidade",
            ),
            # Evita vínculo ativo duplicado da mesma pessoa/tipo na mesma unidade
            models.UniqueConstraint(
                fields=["pessoa", "unidade", "tipo"],
                condition=models.Q(data_fim__isnull=True),
                name="unique_vinculo_ativo_pessoa_unidade_tipo",
            ),
        ]
        indexes = [
            models.Index(fields=["unidade", "data_fim", "responsavel"], name="idx_vinc_unid_fim_resp"),
            models.Index(fields=["pessoa", "data_fim"], name="idx_vinc_pess_fim"),
        ]

    def __str__(self):
        status = "Ativo" if not self.data_fim else f"Até {self.data_fim}"
        return f"{self.pessoa.nome} - {self.unidade} ({self.get_tipo_display()} - {status})"

    def clean(self):
        if self.tipo == self.TipoVinculo.OUTRO and not self.descricao_outro:
            raise ValidationError(
                {"descricao_outro": "Descreva o tipo de vínculo quando selecionar 'Outro'."}
            )


# ---------------------------------------------------------------------------
# Funcionário
# ---------------------------------------------------------------------------
class Funcionario(TimeStampedModel):
    class CargoFuncionario(models.TextChoices):
        ZELADOR = "ZELADOR", "Zelador(a)"
        PORTEIRO = "PORTEIRO", "Porteiro(a)"
        SERVICOS_GERAIS = "SERVICOS_GERAIS", "Serviços Gerais / Limpeza"
        MANUTENCAO = "MANUTENCAO", "Manutenção"
        ADMINISTRATIVO = "ADMINISTRATIVO", "Administrativo"
        OUTRO = "OUTRO", "Outro"

    pessoa = models.ForeignKey(
        Pessoa,
        on_delete=models.CASCADE,
        related_name="dados_funcionario",
        verbose_name="Pessoa",
    )
    condominio = models.ForeignKey(
        Condominio,
        on_delete=models.CASCADE,
        related_name="funcionarios",
        verbose_name="Condomínio",
    )
    cargo = models.CharField(
        max_length=30, choices=CargoFuncionario.choices, verbose_name="Cargo"
    )
    endereco_proprio = models.TextField(verbose_name="Endereço Residencial do Funcionário")
    data_admissao = models.DateField(verbose_name="Data de Admissão")
    data_demissao = models.DateField(
        null=True, blank=True, verbose_name="Data de Demissão"
    )
    ativo = models.BooleanField(default=True, verbose_name="Ativo")

    class Meta:
        verbose_name = "Funcionário"
        verbose_name_plural = "Funcionários"
        ordering = ["-ativo", "pessoa__nome"]
        constraints = [
            # Evita funcionário ativo duplicado no mesmo cargo/condomínio
            models.UniqueConstraint(
                fields=["pessoa", "condominio", "cargo"],
                condition=models.Q(ativo=True),
                name="unique_funcionario_ativo_por_cargo",
            ),
        ]
        indexes = [
            models.Index(fields=["condominio", "ativo"], name="idx_func_cond_at"),
        ]

    def __str__(self):
        return f"{self.pessoa.nome} - {self.get_cargo_display()} ({self.condominio.nome})"


# ---------------------------------------------------------------------------
# Cargo Condominial / Mandato
# ---------------------------------------------------------------------------
class CargoCondominial(TimeStampedModel):
    class TipoCargo(models.TextChoices):
        SINDICO = "SINDICO", "Síndico(a)"
        SUBSINDICO = "SUBSINDICO", "Subsíndico(a)"
        CONSELHEIRO_FISCAL = "CONSELHEIRO_FISCAL", "Conselheiro(a) Fiscal"
        CONSELHEIRO_CONSULTIVO = "CONSELHEIRO_CONSULTIVO", "Conselheiro(a) Consultivo"
        OUTRO = "OUTRO", "Outro"

    condominio = models.ForeignKey(
        Condominio,
        on_delete=models.CASCADE,
        related_name="mandatos",
        verbose_name="Condomínio",
    )
    pessoa = models.ForeignKey(
        Pessoa,
        on_delete=models.CASCADE,
        related_name="cargos_gestao",
        verbose_name="Pessoa",
    )
    cargo = models.CharField(
        max_length=30, choices=TipoCargo.choices, verbose_name="Cargo de Gestão"
    )
    data_inicio = models.DateField(verbose_name="Início do Mandato")
    data_fim = models.DateField(null=True, blank=True, verbose_name="Fim do Mandato")
    ativo = models.BooleanField(default=True, verbose_name="Mandato Ativo")
    isento_condominio = models.BooleanField(
        default=False,
        verbose_name="Isento de Condomínio",
        help_text="Se marcado, o titular deste cargo tem isenção da taxa de cota condominial da sua unidade.",
    )
    acesso_total_sindico = models.BooleanField(
        default=False,
        verbose_name="Acesso Total de Síndico",
        help_text="Se marcado para um Subsíndico(a), concede exatamente as mesmas permissões do Síndico mantendo o cargo/nome de Subsíndico.",
    )

    class Meta:
        verbose_name = "Cargo Condominial / Mandato"
        verbose_name_plural = "Cargos Condominiais / Mandatos"
        ordering = ["-data_inicio"]
        constraints = [
            # Evita duplicar o mesmo cargo ativo para a mesma pessoa no mesmo condomínio,
            # permitindo múltiplos Síndicos, Subsíndicos ou Conselheiros ativos simultaneamente.
            models.UniqueConstraint(
                fields=["condominio", "pessoa", "cargo"],
                condition=models.Q(ativo=True, data_fim__isnull=True),
                name="unique_pessoa_cargo_ativo_por_condominio",
            ),
        ]
        indexes = [
            models.Index(fields=["condominio", "ativo", "cargo"], name="idx_cargo_cond_at_cargo"),
            models.Index(fields=["pessoa", "ativo"], name="idx_cargo_pess_at"),
        ]

    def __str__(self):
        return f"{self.pessoa.nome} - {self.get_cargo_display()} em {self.condominio.nome}"


# ---------------------------------------------------------------------------
# Perfil
# ---------------------------------------------------------------------------
class Perfil(models.Model):
    class CodigoPerfil(models.TextChoices):
        SINDICO = "SINDICO", "Síndico"
        SUBSINDICO = "SUBSINDICO", "Subsíndico"
        CONSELHEIRO = "CONSELHEIRO", "Conselheiro"
        CONDOMINO = "CONDOMINO", "Condômino"
        INQUILINO = "INQUILINO", "Inquilino"
        FUNCIONARIO = "FUNCIONARIO", "Funcionário"

    codigo = models.CharField(
        max_length=20,
        choices=CodigoPerfil.choices,
        unique=True,
        primary_key=True,
        verbose_name="Código do Perfil",
    )
    nome = models.CharField(max_length=50, verbose_name="Nome de Exibição")
    descricao = models.TextField(blank=True, verbose_name="Descrição do Nível de Acesso")

    class Meta:
        verbose_name = "Perfil de Acesso"
        verbose_name_plural = "Perfis de Acesso"

    def __str__(self):
        return self.nome


# ---------------------------------------------------------------------------
# Usuário
# ---------------------------------------------------------------------------
class Usuario(AbstractUser, TimeStampedModel):
    pessoa = models.OneToOneField(
        Pessoa,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="usuario",
        verbose_name="Pessoa Vinculada",
    )

    class Meta:
        verbose_name = "Usuário"
        verbose_name_plural = "Usuários"

    def __str__(self):
        return self.username


# ---------------------------------------------------------------------------
# Vínculo Usuário-Condomínio (multi-condomínio)
# ---------------------------------------------------------------------------
class UsuarioCondominio(TimeStampedModel):
    usuario = models.ForeignKey(
        Usuario,
        on_delete=models.CASCADE,
        related_name="condominios",
        verbose_name="Usuário",
    )
    condominio = models.ForeignKey(
        Condominio,
        on_delete=models.CASCADE,
        related_name="usuarios",
        verbose_name="Condomínio",
    )
    perfil = models.ForeignKey(
        Perfil,
        on_delete=models.PROTECT,
        related_name="vinculos",
        verbose_name="Perfil de Acesso",
    )
    acesso_total_sindico = models.BooleanField(
        default=False,
        verbose_name="Mesmo Acesso do Síndico",
        help_text="Quando ativo para o perfil Subsíndico, concede todas as permissões de Síndico mantendo o nome de Subsíndico.",
    )
    ativo = models.BooleanField(default=True, verbose_name="Ativo")

    class Meta:
        verbose_name = "Vínculo Usuário-Condomínio"
        verbose_name_plural = "Vínculos Usuário-Condomínio"
        constraints = [
            models.UniqueConstraint(
                fields=["usuario", "condominio"],
                name="unique_usuario_condominio",
            )
        ]
        ordering = ["usuario__username", "condominio__nome"]
        indexes = [
            models.Index(fields=["usuario", "ativo", "condominio"], name="idx_ucond_usr_at_cond"),
        ]

    def __str__(self):
        return f"{self.usuario.username} - {self.condominio.nome} ({self.perfil.nome})"


# ---------------------------------------------------------------------------
# Configuração de Servidor de E-mail (SMTP) por Condomínio
# ---------------------------------------------------------------------------
class ConfiguracaoSMTP(TimeStampedModel):
    condominio = models.OneToOneField(
        Condominio,
        on_delete=models.CASCADE,
        related_name="configuracao_smtp",
        verbose_name="Condomínio",
    )
    nome_exibicao_remetente = models.CharField(
        max_length=150,
        blank=True,
        verbose_name="Nome de Exibição do Remetente",
        help_text="Ex: Administra\u00e7\u00e3o do Condom\u00ednio",
    )
    email_remetente = models.EmailField(
        blank=True,
        verbose_name="E-mail do Remetente (From)",
        help_text="Se em branco, utiliza o próprio Usuário SMTP.",
    )
    email_resposta = models.EmailField(
        blank=True,
        verbose_name="E-mail de Resposta (Reply-To)",
    )
    host = models.CharField(
        max_length=255,
        default="smtp.gmail.com",
        verbose_name="Servidor SMTP (Host)",
    )
    porta = models.PositiveIntegerField(
        default=587,
        verbose_name="Porta SMTP",
    )
    usuario_smtp = models.CharField(
        max_length=255,
        verbose_name="Usuário / Login SMTP",
    )
    senha_smtp = models.TextField(
        blank=True,
        verbose_name="Senha / App Password SMTP",
        help_text="Senha ou App Password da conta SMTP (armazenada criptografada).",
    )
    usar_tls = models.BooleanField(
        default=True,
        verbose_name="Usar STARTTLS (TLS)",
    )
    usar_ssl = models.BooleanField(
        default=False,
        verbose_name="Usar SSL/TLS Direto (SSL)",
    )
    timeout = models.PositiveIntegerField(
        default=15,
        verbose_name="Timeout (segundos)",
    )
    ativo = models.BooleanField(
        default=True,
        verbose_name="Configuração Ativa",
    )

    class Meta:
        verbose_name = "Configuração SMTP"
        verbose_name_plural = "Configurações SMTP"
        ordering = ["condominio__nome"]

    def __str__(self):
        return f"SMTP {self.condominio.nome} ({self.host}:{self.porta})"

    def set_senha_smtp(self, raw_password: str) -> None:
        self.senha_smtp = encrypt_secret(raw_password)

    def get_senha_smtp_plain(self) -> str:
        return decrypt_secret(self.senha_smtp)

    def save(self, *args, **kwargs):
        if self.senha_smtp and not is_encrypted_secret(self.senha_smtp):
            self.senha_smtp = encrypt_secret(self.senha_smtp)
        return super().save(*args, **kwargs)

    def clean(self):
        if self.usar_tls and self.usar_ssl:
            raise ValidationError(
                "Não é permitido ativar TLS (STARTTLS) e SSL simultaneamente. Escolha apenas um protocolo de criptografia."
            )


# ---------------------------------------------------------------------------
# 10. Espaços Comuns Reserváveis (Deck, Churrasqueira, Salão de Festas, etc.)
# ---------------------------------------------------------------------------
class EspacoComum(TimeStampedModel):
    condominio = models.ForeignKey(
        Condominio,
        on_delete=models.CASCADE,
        related_name="espacos_comuns",
        verbose_name="Condomínio",
    )
    nome = models.CharField(
        max_length=120,
        default="Deck",
        verbose_name="Nome do Espaço",
    )
    descricao = models.TextField(
        blank=True,
        verbose_name="Descrição / Orientações",
    )
    capacidade_pessoas = models.PositiveIntegerField(
        default=40,
        verbose_name="Capacidade Máxima (Pessoas)",
    )
    taxa_reserva = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name="Taxa de Reserva / Limpeza (R$)",
    )
    antecedencia_minima_dias = models.PositiveIntegerField(
        default=1,
        verbose_name="Antecedência Mínima para Reservar (Dias)",
    )
    antecedencia_maxima_dias = models.PositiveIntegerField(
        default=90,
        verbose_name="Antecedência Máxima para Reservar (Dias)",
    )
    prazo_cancelamento_dias = models.PositiveIntegerField(
        default=2,
        verbose_name="Prazo Mínimo para Reagendar/Cancelar pelo Morador (Dias)",
    )
    limite_reservas_mes_unidade = models.PositiveIntegerField(
        default=2,
        verbose_name="Limite de Reservas por Unidade no Mês (0 = ilimitado)",
    )
    exigir_aprovacao = models.BooleanField(
        default=False,
        verbose_name="Exigir Aprovação do Síndico/Subsíndico",
    )
    bloquear_inadimplentes = models.BooleanField(
        default=True,
        verbose_name="Bloquear Unidades com Cota Vencida",
    )
    permite_turnos = models.BooleanField(
        default=False,
        verbose_name="Permitir Reserva por Turno (Diurno/Noturno)",
    )
    termo_uso = models.TextField(
        blank=True,
        default=(
            "1. O morador responsável responde pela conservação, limpeza e eventuais danos causados ao Deck e equipamentos.\n"
            "2. Respeitar rigorosamente o horário de silêncio e as normas de convivência do Regimento Interno.\n"
            "3. Entregar as dependências organizadas após a utilização."
        ),
        verbose_name="Termo de Uso / Regimento do Espaço",
    )
    ativo = models.BooleanField(
        default=True,
        verbose_name="Espaço Ativo",
    )

    class Meta:
        verbose_name = "Espaço Comum"
        verbose_name_plural = "Espaços Comuns"
        ordering = ["condominio__nome", "nome"]
        constraints = [
            models.UniqueConstraint(
                fields=["condominio", "nome"],
                name="unique_espaco_comum_por_condominio",
            )
        ]

    def __str__(self):
        return f"{self.nome} - {self.condominio.nome}"


# ---------------------------------------------------------------------------
# 11. Reservas de Espaço Comum (Deck)
# ---------------------------------------------------------------------------
class ReservaEspaco(TimeStampedModel):
    class TurnoReserva(models.TextChoices):
        DIA_INTEIRO = "DIA_INTEIRO", "Dia Inteiro"
        DIURNO = "DIURNO", "Diurno (Manhã / Tarde)"
        NOTURNO = "NOTURNO", "Noturno"

    class StatusReserva(models.TextChoices):
        PENDENTE = "PENDENTE", "Pendente de Aprovação"
        CONFIRMADA = "CONFIRMADA", "Confirmada"
        CANCELADA = "CANCELADA", "Cancelada"
        RECUSADA = "RECUSADA", "Recusada"

    condominio = models.ForeignKey(
        Condominio,
        on_delete=models.CASCADE,
        related_name="reservas_espacos",
        verbose_name="Condomínio",
    )
    espaco = models.ForeignKey(
        EspacoComum,
        on_delete=models.CASCADE,
        related_name="reservas",
        verbose_name="Espaço Reservado",
    )
    unidade = models.ForeignKey(
        Unidade,
        on_delete=models.CASCADE,
        related_name="reservas_espacos",
        verbose_name="Unidade",
    )
    solicitante = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reservas_solicitadas",
        verbose_name="Usuário Solicitante",
    )
    pessoa_responsavel = models.ForeignKey(
        Pessoa,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reservas_responsavel",
        verbose_name="Morador Responsável",
    )
    data_reserva = models.DateField(verbose_name="Data da Reserva")
    turno = models.CharField(
        max_length=20,
        choices=TurnoReserva.choices,
        default=TurnoReserva.DIA_INTEIRO,
        verbose_name="Turno",
    )
    status = models.CharField(
        max_length=20,
        choices=StatusReserva.choices,
        default=StatusReserva.CONFIRMADA,
        verbose_name="Status",
    )
    titulo_evento = models.CharField(
        max_length=120,
        blank=True,
        verbose_name="Ocasião / Descrição Breve",
    )
    quantidade_convidados = models.PositiveIntegerField(
        default=0,
        verbose_name="Estimativa de Convidados",
    )
    observacoes = models.TextField(
        blank=True,
        verbose_name="Observações do Morador",
    )
    valor_taxa = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name="Valor da Taxa (R$)",
    )
    aceitou_termo = models.BooleanField(
        default=True,
        verbose_name="Aceitou o Termo de Uso",
    )
    # Rastreabilidade de reagendamentos e ações administrativas
    data_anterior = models.DateField(
        null=True,
        blank=True,
        verbose_name="Data Anterior ( Último Reagendamento )",
    )
    turno_anterior = models.CharField(
        max_length=20,
        blank=True,
        verbose_name="Turno Anterior",
    )
    total_reagendamentos = models.PositiveIntegerField(
        default=0,
        verbose_name="Total de Reagendamentos",
    )
    motivo_cancelamento = models.TextField(
        blank=True,
        verbose_name="Motivo de Cancelamento / Recusa / Observação da Gestão",
    )
    atualizado_por = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reservas_atualizadas",
        verbose_name="Última Ação Por",
    )
    cancelado_em = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Cancelado em",
    )

    class Meta:
        verbose_name = "Reserva de Espaço"
        verbose_name_plural = "Reservas de Espaços"
        ordering = ["data_reserva", "turno", "-created_at"]
        indexes = [
            models.Index(fields=["condominio", "data_reserva", "status"]),
            models.Index(fields=["espaco", "data_reserva", "status"]),
            models.Index(fields=["unidade", "data_reserva"]),
        ]

    def __str__(self):
        return f"{self.espaco.nome} em {self.data_reserva} - {self.unidade.identificador} ({self.status})"


# ---------------------------------------------------------------------------
# 12. Bloqueio Administrativo de Datas (Manutenção, Limpeza, Evento Geral)
# ---------------------------------------------------------------------------
class BloqueioEspaco(TimeStampedModel):
    condominio = models.ForeignKey(
        Condominio,
        on_delete=models.CASCADE,
        related_name="bloqueios_espacos",
        verbose_name="Condomínio",
    )
    espaco = models.ForeignKey(
        EspacoComum,
        on_delete=models.CASCADE,
        related_name="bloqueios",
        verbose_name="Espaço",
    )
    data_bloqueio = models.DateField(verbose_name="Data Bloqueada")
    turno = models.CharField(
        max_length=20,
        choices=ReservaEspaco.TurnoReserva.choices,
        default=ReservaEspaco.TurnoReserva.DIA_INTEIRO,
        verbose_name="Turno Bloqueado",
    )
    motivo = models.CharField(
        max_length=180,
        default="Manutenção / Limpeza",
        verbose_name="Motivo do Bloqueio",
    )
    criado_por = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="bloqueios_criados",
        verbose_name="Bloqueado Por",
    )

    class Meta:
        verbose_name = "Bloqueio de Espaço"
        verbose_name_plural = "Bloqueios de Espaços"
        ordering = ["data_bloqueio", "turno"]

    def __str__(self):
        return f"Bloqueio {self.espaco.nome} - {self.data_bloqueio} ({self.motivo})"


