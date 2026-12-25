from rest_framework import serializers
from decimal import Decimal
from typing import Any, Optional
from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError as DjangoValidationError
from core.validators import validate_comprovante_file
from .models import (
    ContaBancaria,
    PeriodoPrestacao,
    PeriodoSaldoConta,
    ReceitaCota,
    ReceitaExtra,
    Despesa,
    SaldoPeriodo,
    AuditLog,
    ParametroCobranca,
    AcordoDescontoCota,
    CertidaoNadaConsta,
    HistoricoNotificacaoCobranca,
)
from .services import (
    calcular_totais_periodo,
    formatar_endereco_condominio,
    formatar_cidade_uf_condominio,
)


def parse_decimal_safe(val, default=Decimal("0.00")):
    if val is None or val == "" or val == "null":
        return default
    if isinstance(val, (int, float)):
        return Decimal(f"{val:.2f}")
    if isinstance(val, Decimal):
        return val
    if isinstance(val, str):
        clean_str = val.replace("R$", "").strip()
        if not clean_str:
            return default
        if "," in clean_str and "." in clean_str:
            clean_str = clean_str.replace(".", "").replace(",", ".")
        elif "," in clean_str:
            clean_str = clean_str.replace(",", ".")
        try:
            return Decimal(clean_str).quantize(Decimal("0.01"))
        except Exception:
            return default
    return default


class ContaBancariaSerializer(serializers.ModelSerializer):
    tipo_display = serializers.CharField(source="get_tipo_conta_display", read_only=True)
    condominio_nome = serializers.CharField(source="condominio.nome", read_only=True)

    class Meta:
        model = ContaBancaria
        fields = [
            "id",
            "condominio",
            "condominio_nome",
            "banco_nome",
            "tipo_conta",
            "tipo_display",
            "descricao",
            "agencia",
            "conta",
            "ativo",
            "ordem",
            "created_at",
            "updated_at",
        ]


class PeriodoSaldoContaSerializer(serializers.ModelSerializer):
    periodo = serializers.PrimaryKeyRelatedField(read_only=True)
    saldo_anterior = serializers.DecimalField(
        max_digits=18, decimal_places=2, required=False, default=Decimal("0.00"), allow_null=True
    )
    saldo_final = serializers.DecimalField(
        max_digits=18, decimal_places=2, required=False, default=Decimal("0.00"), allow_null=True
    )
    conta_descricao = serializers.CharField(source="conta.descricao", read_only=True)
    conta_banco = serializers.CharField(source="conta.banco_nome", read_only=True)
    conta_tipo = serializers.CharField(source="conta.tipo_conta", read_only=True)
    conta_tipo_display = serializers.CharField(source="conta.get_tipo_conta_display", read_only=True)
    conta_agencia = serializers.CharField(source="conta.agencia", read_only=True)
    conta_numero = serializers.CharField(source="conta.conta", read_only=True)

    class Meta:
        model = PeriodoSaldoConta
        fields = [
            "id",
            "periodo",
            "conta",
            "conta_descricao",
            "conta_banco",
            "conta_tipo",
            "conta_tipo_display",
            "conta_agencia",
            "conta_numero",
            "saldo_anterior",
            "saldo_final",
        ]

    def to_internal_value(self, data):
        data_copy = data.copy() if hasattr(data, "copy") else dict(data)
        for field in ["saldo_anterior", "saldo_final"]:
            if field in data_copy:
                data_copy[field] = parse_decimal_safe(data_copy.get(field), Decimal("0.00"))
        return super().to_internal_value(data_copy)


class ReceitaCotaSerializer(serializers.ModelSerializer):
    unidade_identificador = serializers.CharField(source="unidade.identificador", read_only=True)
    unidade_bloco = serializers.CharField(source="unidade.bloco_torre", read_only=True)
    tipo_lancamento_display = serializers.CharField(source="get_tipo_lancamento_display", read_only=True)
    rotulo_referencia = serializers.CharField(read_only=True)

    def validate_comprovante(self, value):
        try:
            validate_comprovante_file(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc
        return value

    class Meta:
        model = ReceitaCota
        fields = [
            "id",
            "periodo",
            "unidade",
            "unidade_identificador",
            "unidade_bloco",
            "tipo_lancamento",
            "tipo_lancamento_display",
            "descricao",
            "rotulo_referencia",
            "numero_ordem",
            "isento",
            "mes_referencia",
            "data_vencimento",
            "valor_titulo",
            "data_pagamento",
            "cota",
            "valor_pago",
            "juros_multa",
            "status",
            "observacao",
            "comprovante",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        valor_titulo = attrs.get("valor_titulo", getattr(self.instance, "valor_titulo", None))
        valor_pago = attrs.get("valor_pago", getattr(self.instance, "valor_pago", None))
        data_pagamento = attrs.get("data_pagamento", getattr(self.instance, "data_pagamento", None))

        if valor_titulo is not None and valor_titulo < Decimal("0.00"):
            raise serializers.ValidationError({"valor_titulo": "O valor do título não pode ser negativo."})

        if valor_pago is not None and valor_pago < Decimal("0.00"):
            raise serializers.ValidationError({"valor_pago": "O valor pago não pode ser negativo."})

        # Validação de data de pagamento não ser futura
        if data_pagamento and data_pagamento > timezone.now().date():
            raise serializers.ValidationError({"data_pagamento": "A data de pagamento não pode ser no futuro."})

        # Cálculo automático de juros/multa se pago a maior
        cota_base = attrs.get("cota", getattr(self.instance, "cota", None))
        if valor_pago is not None and cota_base is not None:
            if valor_pago > cota_base and ("juros_multa" not in attrs or attrs.get("juros_multa") == Decimal("0.00")):
                attrs["juros_multa"] = valor_pago - cota_base

        return attrs


class ReceitaExtraSerializer(serializers.ModelSerializer):
    unidade_identificador = serializers.CharField(source="unidade.identificador", read_only=True)
    tipo_display = serializers.CharField(source="get_tipo_display", read_only=True)

    class Meta:
        model = ReceitaExtra
        fields = [
            "id",
            "periodo",
            "tipo",
            "tipo_display",
            "descricao",
            "unidade",
            "unidade_identificador",
            "valor",
            "data",
            "observacao",
            "created_at",
            "updated_at",
        ]

    def validate_valor(self, value):
        if value < Decimal("0.00"):
            raise serializers.ValidationError("O valor não pode ser negativo.")
        return value

    def validate(self, attrs):
        tipo = attrs.get("tipo", getattr(self.instance, "tipo", None))
        unidade = attrs.get("unidade", getattr(self.instance, "unidade", None))
        periodo = attrs.get("periodo", getattr(self.instance, "periodo", None))
        valor = attrs.get("valor", getattr(self.instance, "valor", None))

        if tipo in ReceitaExtra.TIPOS_ANTECIPACAO:
            if unidade is None:
                raise serializers.ValidationError(
                    {"unidade": "Selecione a unidade relacionada para lançamentos antecipados."}
                )
            if valor is not None and valor <= Decimal("0.00"):
                raise serializers.ValidationError(
                    {"valor": "Informe um valor maior que zero para lançamentos antecipados."}
                )

        if (
            unidade is not None
            and periodo is not None
            and unidade.condominio_id != periodo.condominio_id
        ):
            raise serializers.ValidationError(
                {"unidade": "A unidade selecionada não pertence ao condomínio deste período."}
            )

        return attrs


class DespesaSerializer(serializers.ModelSerializer):
    tipo_display = serializers.CharField(source="get_tipo_display", read_only=True)
    categoria_display = serializers.CharField(source="get_categoria_display", read_only=True)
    valor = serializers.DecimalField(max_digits=18, decimal_places=2, required=True)

    def validate_comprovante(self, value):
        try:
            validate_comprovante_file(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc
        return value

    class Meta:
        model = Despesa
        fields = [
            "id",
            "periodo",
            "tipo",
            "tipo_display",
            "categoria",
            "categoria_display",
            "descricao",
            "fornecedor",
            "numero_documento",
            "valor",
            "data_pagamento",
            "comprovante",
            "observacoes",
            "created_at",
            "updated_at",
        ]

    def to_internal_value(self, data):
        data_copy = data.copy() if hasattr(data, "copy") else dict(data)
        if "valor" in data_copy:
            data_copy["valor"] = parse_decimal_safe(data_copy["valor"], Decimal("0.00"))
        return super().to_internal_value(data_copy)

    def validate_valor(self, value):
        if value < Decimal("0.00"):
            raise serializers.ValidationError("O valor da despesa não pode ser negativo.")
        return value


class SaldoPeriodoSerializer(serializers.ModelSerializer):
    fechado_por_nome = serializers.CharField(source="fechado_por.get_full_name", read_only=True)

    class Meta:
        model = SaldoPeriodo
        fields = [
            "id",
            "periodo",
            "saldo_anterior_cc",
            "saldo_anterior_aplicacao",
            "saldo_anterior_porquinho",
            "saldo_anterior_total",
            "total_cotas_regulares",
            "total_receitas_extras",
            "total_receitas",
            "subtotal",
            "total_despesas_fixas",
            "total_despesas_variaveis",
            "total_despesas",
            "saldo_mes",
            "total_saldo_bancario",
            "diferenca_saldo",
            "diferenca_em_cotas",
            "observacao_diferenca",
            "saldos_contas_snapshot",
            "fechado_em",
            "fechado_por",
            "fechado_por_nome",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class PeriodoPrestacaoSerializer(serializers.ModelSerializer):
    condominio_nome = serializers.CharField(source="condominio.nome", read_only=True)
    condominio_cnpj = serializers.CharField(source="condominio.cnpj", read_only=True)
    condominio_endereco = serializers.SerializerMethodField()
    condominio_cidade_uf = serializers.SerializerMethodField()
    totais = serializers.SerializerMethodField()
    snapshot = SaldoPeriodoSerializer(source="snapshot_saldo", read_only=True)
    qtd_cotas_total = serializers.SerializerMethodField()
    qtd_cotas_unidades = serializers.SerializerMethodField()
    qtd_cotas_pagas = serializers.SerializerMethodField()
    qtd_cotas_pendentes = serializers.SerializerMethodField()
    qtd_cotas_isentas = serializers.SerializerMethodField()
    saldos_contas = PeriodoSaldoContaSerializer(many=True, required=False)
    total_saldo_bancario = serializers.DecimalField(
        max_digits=18, decimal_places=2, required=False, allow_null=True
    )
    valor_cota_total = serializers.DecimalField(
        max_digits=18, decimal_places=2, read_only=True
    )

    class Meta:
        model = PeriodoPrestacao
        fields = [
            "id",
            "condominio",
            "condominio_nome",
            "condominio_cnpj",
            "condominio_endereco",
            "condominio_cidade_uf",
            "mes_referencia",
            "mes_referencia_rotulo",
            "data_vencimento",
            "mes_prox_vencimento",
            "data_prox_vencimento",
            "data_inicio_prestacao",
            "data_fim_prestacao",
            "valor_cota_padrao",
            "cota_extra",
            "valor_cota_total",
            "saldo_anterior_cc",
            "saldo_anterior_aplicacao",
            "saldo_anterior_porquinho",
            "total_saldo_bancario",
            "data_saldo_bancario",
            "observacao_diferenca",
            "status",
            "sindico_nome",
            "sindico_cpf",
            "data_assinatura",
            "fechado_em",
            "fechado_por",
            "publicado_em",
            "totais",
            "snapshot",
            "saldos_contas",
            "qtd_cotas_total",
            "qtd_cotas_unidades",
            "qtd_cotas_pagas",
            "qtd_cotas_pendentes",
            "qtd_cotas_isentas",
            "created_at",
            "updated_at",
        ]

    def get_condominio_endereco(self, obj) -> str:
        return formatar_endereco_condominio(obj.condominio)

    def get_condominio_cidade_uf(self, obj) -> str:
        return formatar_cidade_uf_condominio(obj.condominio)

    def get_totais(self, obj) -> Optional[dict[str, Any]]:
        try:
            totais_map = self.context.get("totais_por_periodo")
            if totais_map and obj.pk in totais_map:
                return totais_map[obj.pk]
            return calcular_totais_periodo(obj)
        except Exception:
            return None

    def get_qtd_cotas_total(self, obj) -> int:
        # Total de cotas a pagar (exclui isentos)
        valor = getattr(obj, "qtd_cotas_total_ann", None)
        return valor if valor is not None else obj.cotas.filter(isento=False).count()

    def get_qtd_cotas_unidades(self, obj) -> int:
        # Total geral de unidades cadastradas no período
        valor = getattr(obj, "qtd_cotas_unidades_ann", None)
        return valor if valor is not None else obj.cotas.count()

    def get_qtd_cotas_pagas(self, obj) -> int:
        # Cotas quitadas (exclui isentos)
        valor = getattr(obj, "qtd_cotas_pagas_ann", None)
        return valor if valor is not None else obj.cotas.filter(data_pagamento__isnull=False, isento=False).count()

    def get_qtd_cotas_pendentes(self, obj) -> int:
        # Cotas regulares pendentes (exclui isentos)
        valor = getattr(obj, "qtd_cotas_pendentes_ann", None)
        return valor if valor is not None else obj.cotas.filter(data_pagamento__isnull=True, isento=False).count()

    def get_qtd_cotas_isentas(self, obj) -> int:
        # Cotas com isenção ativa por mandato
        valor = getattr(obj, "qtd_cotas_isentas_ann", None)
        return valor if valor is not None else obj.cotas.filter(isento=True).count()

    def to_internal_value(self, data):
        data_copy = data.copy() if hasattr(data, "copy") else dict(data)
        decimal_fields = [
            "total_saldo_bancario",
            "saldo_anterior_cc",
            "saldo_anterior_aplicacao",
            "saldo_anterior_porquinho",
            "valor_cota_padrao",
        ]
        for f in decimal_fields:
            if f in data_copy:
                data_copy[f] = parse_decimal_safe(data_copy[f], Decimal("0.00"))

        if "cota_extra" in data_copy:
            val = data_copy["cota_extra"]
            if val is None or val == "" or val == "null":
                data_copy["cota_extra"] = None
            else:
                data_copy["cota_extra"] = parse_decimal_safe(val, None)

        return super().to_internal_value(data_copy)

    def validate(self, attrs):
        dt_ini = attrs.get("data_inicio_prestacao", getattr(self.instance, "data_inicio_prestacao", None))
        dt_fim = attrs.get("data_fim_prestacao", getattr(self.instance, "data_fim_prestacao", None))
        dt_venc = attrs.get("data_vencimento", getattr(self.instance, "data_vencimento", None))

        if dt_ini and dt_fim and dt_fim < dt_ini:
            raise serializers.ValidationError({"data_fim_prestacao": "A data fim não pode ser menor que a data de início."})

        saldos_data = self._get_saldos_data(attrs)
        if saldos_data is not None:
            condominio = attrs.get("condominio") or getattr(self.instance, "condominio", None)
            condominio_id = getattr(condominio, "id", condominio)
            self._validar_saldos_contas(saldos_data, condominio_id)

        return attrs

    def _get_saldos_data(self, validated_data):
        saldos_data = validated_data.get("saldos_contas")
        if saldos_data is None and "saldos_contas" in self.initial_data:
            saldos_data = self.initial_data.get("saldos_contas")
        return saldos_data

    def _validar_saldos_contas(self, saldos_data, condominio_id):
        """Garante que saldos_contas é uma lista de dicts com contas do condomínio do período."""
        if isinstance(saldos_data, (str, bytes, dict)) or not hasattr(saldos_data, "__iter__"):
            raise serializers.ValidationError({"saldos_contas": "saldos_contas deve ser uma lista."})

        conta_ids = []
        for item in saldos_data:
            if not hasattr(item, "get"):
                raise serializers.ValidationError({"saldos_contas": "Conta bancária inválida."})
            conta_val = item.get("conta") or item.get("conta_id")
            conta_id = getattr(conta_val, "id", conta_val)
            try:
                conta_ids.append(int(conta_id))
            except (TypeError, ValueError):
                raise serializers.ValidationError({"saldos_contas": "Conta bancária inválida."})

        if condominio_id is not None and conta_ids:
            existentes = ContaBancaria.objects.filter(
                id__in=conta_ids, condominio_id=condominio_id
            ).count()
            if existentes != len(set(conta_ids)):
                raise serializers.ValidationError(
                    {"saldos_contas": "Todas as contas bancárias devem pertencer ao condomínio do período."}
                )

    @transaction.atomic
    def create(self, validated_data):
        saldos_data = validated_data.pop("saldos_contas", None)
        if saldos_data is None and "saldos_contas" in self.initial_data:
            saldos_data = self.initial_data.get("saldos_contas", [])
        periodo = super().create(validated_data)
        self._sync_saldos_contas(periodo, saldos_data)
        return periodo

    @transaction.atomic
    def update(self, instance, validated_data):
        saldos_data = validated_data.pop("saldos_contas", None)
        if saldos_data is None and "saldos_contas" in self.initial_data:
            saldos_data = self.initial_data.get("saldos_contas")
        periodo = super().update(instance, validated_data)
        if saldos_data is not None:
            self._sync_saldos_contas(periodo, saldos_data)
        return periodo

    def _sync_saldos_contas(self, periodo, saldos_data):
        if saldos_data is None:
            return

        self._validar_saldos_contas(saldos_data, periodo.condominio_id)

        # Invalida o cache de prefetch para que a serialização pós-save reflita a sincronização.
        prefetch_cache = getattr(periodo, "_prefetched_objects_cache", None)
        if prefetch_cache is not None:
            prefetch_cache.pop("saldos_contas", None)

        conta_ids_mantidas = []
        for item in saldos_data:
            conta_val = item.get("conta") or item.get("conta_id")
            conta_id = int(getattr(conta_val, "id", conta_val))
            saldo_ant = Decimal(str(item.get("saldo_anterior") if item.get("saldo_anterior") not in [None, ""] else 0))
            saldo_fin = Decimal(str(item.get("saldo_final") if item.get("saldo_final") not in [None, ""] else 0))
            PeriodoSaldoConta.objects.update_or_create(
                periodo=periodo, conta_id=conta_id,
                defaults={"saldo_anterior": saldo_ant, "saldo_final": saldo_fin},
            )
            conta_ids_mantidas.append(conta_id)

        # Remove contas que saíram do payload.
        deleted_count, _ = periodo.saldos_contas.exclude(conta_id__in=conta_ids_mantidas).delete()

        saldos = list(periodo.saldos_contas.select_related("conta").all())
        if not saldos:
            if deleted_count > 0:
                # Todas as contas existentes foram removidas: zera os agregados legados.
                PeriodoPrestacao.objects.filter(pk=periodo.pk).update(
                    saldo_anterior_cc=Decimal("0.00"),
                    saldo_anterior_aplicacao=Decimal("0.00"),
                    saldo_anterior_porquinho=Decimal("0.00"),
                    total_saldo_bancario=Decimal("0.00"),
                )
                periodo.saldo_anterior_cc = Decimal("0.00")
                periodo.saldo_anterior_aplicacao = Decimal("0.00")
                periodo.saldo_anterior_porquinho = Decimal("0.00")
                periodo.total_saldo_bancario = Decimal("0.00")
            return

        saldo_anterior_cc = sum((Decimal(str(s.saldo_anterior)) for s in saldos if s.conta.tipo_conta == "CORRENTE"), Decimal("0.00"))
        saldo_anterior_aplicacao = sum((Decimal(str(s.saldo_anterior)) for s in saldos if s.conta.tipo_conta == "APLICACAO"), Decimal("0.00"))
        saldo_anterior_porquinho = sum((Decimal(str(s.saldo_anterior)) for s in saldos if s.conta.tipo_conta in ["RESERVA", "POUPANCA"]), Decimal("0.00"))
        total_saldo_bancario = sum((Decimal(str(s.saldo_final)) for s in saldos), Decimal("0.00"))
        PeriodoPrestacao.objects.filter(pk=periodo.pk).update(
            saldo_anterior_cc=saldo_anterior_cc,
            saldo_anterior_aplicacao=saldo_anterior_aplicacao,
            saldo_anterior_porquinho=saldo_anterior_porquinho,
            total_saldo_bancario=total_saldo_bancario,
        )
        periodo.saldo_anterior_cc = saldo_anterior_cc
        periodo.saldo_anterior_aplicacao = saldo_anterior_aplicacao
        periodo.saldo_anterior_porquinho = saldo_anterior_porquinho
        periodo.total_saldo_bancario = total_saldo_bancario


class AuditLogSerializer(serializers.ModelSerializer):
    usuario_nome = serializers.CharField(source="usuario.username", read_only=True)

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "usuario",
            "usuario_nome",
            "condominio",
            "entidade",
            "registro_id",
            "acao",
            "dados_anteriores",
            "dados_novos",
            "detalhes",
            "ip_address",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class ParametroCobrancaSerializer(serializers.ModelSerializer):
    tipo_multa_display = serializers.CharField(source="get_tipo_multa_display", read_only=True)

    class Meta:
        model = ParametroCobranca
        fields = [
            "id",
            "condominio",
            "data_inicio",
            "data_fim",
            "tipo_multa",
            "tipo_multa_display",
            "valor_multa",
            "percentual_juros_dia",
            "prazo_negociacao_info",
            "aviso_protesto_info",
            "aviso_ajuizamento_info",
            "qtd_parcelas_ajuizamento",
            "email_cobranca",
            "telefone_cobranca",
            "mensagem_email_padrao",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]


class AcordoDescontoCotaSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    unidade_identificador = serializers.CharField(source="cota.unidade.identificador", read_only=True)
    periodo_rotulo = serializers.CharField(source="cota.periodo.mes_referencia_rotulo", read_only=True)

    class Meta:
        model = AcordoDescontoCota
        fields = [
            "id",
            "cota",
            "sindico_autorizador",
            "valor_acordado",
            "desconto_juros_multa",
            "data_limite_pagamento",
            "data_pagamento",
            "status",
            "status_display",
            "justificativa_observacao",
            "unidade_identificador",
            "periodo_rotulo",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["sindico_autorizador", "created_at", "updated_at"]


class CertidaoNadaConstaSerializer(serializers.ModelSerializer):
    unidade_identificador = serializers.CharField(source="unidade.identificador", read_only=True)
    condominio_nome = serializers.CharField(source="condominio.nome", read_only=True)

    class Meta:
        model = CertidaoNadaConsta
        fields = [
            "id",
            "condominio",
            "condominio_nome",
            "unidade",
            "unidade_identificador",
            "solicitante",
            "codigo_autenticacao",
            "data_emissao",
            "data_validade",
            "proprietario_nome",
            "proprietario_cpf",
            "sindico_nome",
            "sindico_cpf",
            "sindico_endereco",
            "ultima_cota_referencia",
            "ultima_cota_vencimento",
            "arquivo_pdf",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class HistoricoNotificacaoCobrancaSerializer(serializers.ModelSerializer):
    unidade_identificador = serializers.CharField(source="unidade.identificador", read_only=True)
    enviado_por_nome = serializers.CharField(source="enviado_por.username", read_only=True)

    class Meta:
        model = HistoricoNotificacaoCobranca
        fields = [
            "id",
            "condominio",
            "unidade",
            "unidade_identificador",
            "enviado_por",
            "enviado_por_nome",
            "destinatario_nome",
            "destinatario_email",
            "assunto",
            "mensagem_enviada",
            "valor_total_devedor",
            "qtd_titulos",
            "status_envio",
            "erro_detalhe",
            "arquivo_pdf",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

