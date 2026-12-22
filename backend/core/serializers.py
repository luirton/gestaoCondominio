from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied
from typing import Any, Optional
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction

from .models import (
    Condominio,
    Unidade,
    Pessoa,
    VinculoPessoaUnidade,
    Funcionario,
    CargoCondominial,
    Perfil,
    UsuarioCondominio,
    ConfiguracaoSMTP,
    EspacoComum,
    ReservaEspaco,
    BloqueioEspaco,
)
from .permissions import (get_user_profiles, subsindico_has_full_access,
                          get_request_condominios, has_sindico_full_access,
                          is_condominio_manager)
from .email_utils import validate_smtp_target

Usuario = get_user_model()

# Alias importável usado por SPECTACULAR_SETTINGS["ENUM_NAME_OVERRIDES"].
PERFIL_CODIGO_ENUM_OVERRIDE = Perfil.CodigoPerfil.choices


# ---------------------------------------------------------------------------
# Serializer de Autenticação JWT Customizado
# ---------------------------------------------------------------------------
class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["username"] = user.username
        token["email"] = user.email
        token["is_superuser"] = user.is_superuser
        
        # Pega os perfis ativos do usuário
        vinculos = user.condominios.filter(ativo=True).select_related("perfil", "condominio")
        perfis = list(set([v.perfil.codigo for v in vinculos]))
        token["perfis"] = perfis
        
        # Define perfil prioritário para o token
        prioridade = ["SINDICO", "SUBSINDICO", "CONSELHEIRO", "CONDOMINO", "INQUILINO", "FUNCIONARIO"]
        perfil_principal = "CONDOMINO"
        for p in prioridade:
            if p in perfis:
                perfil_principal = p
                break
        if user.is_superuser:
            perfil_principal = "SINDICO"
            
        token["perfil_principal"] = perfil_principal
        return token

    def validate(self, attrs):
        login_input = (attrs.get(self.username_field) or "").strip()
        if login_input and not Usuario.objects.filter(**{self.username_field: login_input}).exists():
            apenas_digitos = "".join(filter(str.isdigit, login_input))
            # Se o usuário digitou um CPF (com ou sem máscara), localiza o usuário pelo CPF ou pela Pessoa vinculada
            if len(apenas_digitos) == 11 and all(c.isdigit() or c in ".- " for c in login_input):
                cpf_fmt = f"{apenas_digitos[:3]}.{apenas_digitos[3:6]}.{apenas_digitos[6:9]}-{apenas_digitos[9:]}"
                candidato = (
                    Usuario.objects.filter(username=apenas_digitos).first()
                    or Usuario.objects.filter(username=cpf_fmt).first()
                    or Usuario.objects.filter(pessoa__cpf=cpf_fmt).first()
                    or Usuario.objects.filter(pessoa__cpf=apenas_digitos).first()
                )
                if not candidato:
                    for u_cand in Usuario.objects.filter(pessoa__isnull=False).select_related("pessoa"):
                        if "".join(filter(str.isdigit, u_cand.pessoa.cpf or "")) == apenas_digitos:
                            candidato = u_cand
                            break
                if candidato:
                    attrs = dict(attrs)
                    attrs[self.username_field] = getattr(candidato, self.username_field)

        data = super().validate(attrs)
        user = self.user

        vinculos_qs = user.condominios.filter(ativo=True).select_related("condominio", "perfil")
        cargos_acesso_total_condos = set()
        if hasattr(user, "pessoa") and user.pessoa:
            cargos_acesso_total_condos = set(
                user.pessoa.cargos_gestao.filter(
                    ativo=True,
                    cargo="SUBSINDICO",
                    acesso_total_sindico=True,
                ).values_list("condominio_id", flat=True)
            )

        vinculos_data = [
            {
                "condominio_id": v.condominio.id,
                "condominio_nome": v.condominio.nome,
                "perfil_codigo": v.perfil.codigo,
                "perfil_nome": v.perfil.nome,
                "acesso_total_sindico": bool(
                    v.perfil.codigo == "SINDICO"
                    or v.acesso_total_sindico
                    or (v.perfil.codigo == "SUBSINDICO" and v.condominio_id in cargos_acesso_total_condos)
                ),
            }
            for v in vinculos_qs
        ]

        condos_adicionados = set([v["condominio_id"] for v in vinculos_data])
        if hasattr(user, "pessoa") and user.pessoa:
            for cg in user.pessoa.cargos_gestao.filter(ativo=True).select_related("condominio"):
                if cg.condominio_id not in condos_adicionados:
                    codigo_cargo = "CONSELHEIRO" if cg.cargo in ["CONSELHEIRO_FISCAL", "CONSELHEIRO_CONSULTIVO"] else cg.cargo
                    vinculos_data.append({
                        "condominio_id": cg.condominio.id,
                        "condominio_nome": cg.condominio.nome,
                        "perfil_codigo": codigo_cargo,
                        "perfil_nome": cg.get_cargo_display(),
                        "acesso_total_sindico": bool(codigo_cargo == "SINDICO" or (codigo_cargo == "SUBSINDICO" and cg.acesso_total_sindico)),
                    })
                    condos_adicionados.add(cg.condominio_id)
            for vu in user.pessoa.vinculos_unidade.filter(data_fim__isnull=True).select_related("unidade__condominio"):
                if vu.unidade.condominio_id not in condos_adicionados:
                    is_inq = vu.tipo == VinculoPessoaUnidade.TipoVinculo.INQUILINO
                    vinculos_data.append({
                        "condominio_id": vu.unidade.condominio.id,
                        "condominio_nome": vu.unidade.condominio.nome,
                        "perfil_codigo": "INQUILINO" if is_inq else "CONDOMINO",
                        "perfil_nome": "Inquilino" if is_inq else "Condômino",
                        "acesso_total_sindico": False,
                    })
                    condos_adicionados.add(vu.unidade.condominio_id)
            for fn in user.pessoa.dados_funcionario.filter(ativo=True).select_related("condominio"):
                if fn.condominio_id not in condos_adicionados:
                    vinculos_data.append({
                        "condominio_id": fn.condominio.id,
                        "condominio_nome": fn.condominio.nome,
                        "perfil_codigo": "FUNCIONARIO",
                        "perfil_nome": "Funcionário",
                        "acesso_total_sindico": False,
                    })
                    condos_adicionados.add(fn.condominio_id)

        perfis = list(set([v["perfil_codigo"] for v in vinculos_data]))
        prioridade = ["SINDICO", "SUBSINDICO", "CONSELHEIRO", "CONDOMINO", "INQUILINO", "FUNCIONARIO"]
        perfil_principal = "CONDOMINO"
        for p in prioridade:
            if p in perfis:
                perfil_principal = p
                break
        if user.is_superuser:
            perfil_principal = "SINDICO"
            if not perfis:
                perfis = ["SINDICO"]

        data["user"] = {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "is_superuser": user.is_superuser,
            "pessoa_id": user.pessoa_id if hasattr(user, "pessoa") and user.pessoa else None,
            "pessoa_nome": user.pessoa.nome if hasattr(user, "pessoa") and user.pessoa else None,
            "perfis": perfis,
            "perfil_principal": perfil_principal,
            "subsindico_acesso_total": subsindico_has_full_access(user),
            "vinculos_condominios": vinculos_data,
        }
        return data


DEFAULT_PERFIS = {
    Perfil.CodigoPerfil.SINDICO: (
        "Síndico",
        "Acesso total ao sistema, relatórios, cadastros e parametrizações.",
    ),
    Perfil.CodigoPerfil.SUBSINDICO: (
        "Subsíndico",
        "Acesso operacional de gestão, podendo receber acesso total equivalente ao Síndico quando autorizado.",
    ),
    Perfil.CodigoPerfil.CONSELHEIRO: (
        "Conselheiro",
        "Visualiza relatórios e prestação de contas, sem permissão de edição.",
    ),
    Perfil.CodigoPerfil.CONDOMINO: (
        "Condômino",
        "Vê apenas seus dados, suas unidades, seus boletos e comunicados.",
    ),
    Perfil.CodigoPerfil.INQUILINO: (
        "Inquilino",
        "Acesso ao Meu Espaço e à Reserva de Deck da unidade vinculada, sem acesso à prestação de contas.",
    ),
    Perfil.CodigoPerfil.FUNCIONARIO: (
        "Funcionário",
        "Acesso operacional restrito, sem acesso ao módulo financeiro.",
    ),
}


def ensure_default_perfis(using=None):
    """
    Garante que todos os 5 perfis padrão existam no banco ativo (ou no alias `using` informado).
    Evita o erro 'Perfil informado não existe' em bancos novos (como Turso recém-migrado).
    """
    mgr = Perfil.objects.using(using) if using else Perfil.objects
    existentes = set(mgr.values_list("codigo", flat=True))
    for codigo, (nome, descricao) in DEFAULT_PERFIS.items():
        if codigo not in existentes:
            mgr.get_or_create(
                codigo=codigo,
                defaults={"nome": nome, "descricao": descricao},
            )


def get_or_create_perfil_by_codigo(perfil_codigo: str):
    if perfil_codigo in DEFAULT_PERFIS:
        nome, descricao = DEFAULT_PERFIS[perfil_codigo]
        obj, _ = Perfil.objects.get_or_create(
            codigo=perfil_codigo,
            defaults={"nome": nome, "descricao": descricao},
        )
        return obj
    return Perfil.objects.get(codigo=perfil_codigo)


# ---------------------------------------------------------------------------
# Perfil Serializer
# ---------------------------------------------------------------------------
class PerfilSerializer(serializers.ModelSerializer):
    class Meta:
        model = Perfil
        fields = ["codigo", "nome", "descricao"]


# ---------------------------------------------------------------------------
# Condomínio Serializer
# ---------------------------------------------------------------------------
class CondominioSerializer(serializers.ModelSerializer):
    total_unidades = serializers.SerializerMethodField()
    total_funcionarios = serializers.SerializerMethodField()

    class Meta:
        model = Condominio
        fields = [
            "id",
            "nome",
            "cnpj",
            "endereco",
            "numero",
            "complemento",
            "bairro",
            "cidade",
            "uf",
            "cep",
            "ativo",
            "total_unidades",
            "total_funcionarios",
            "created_at",
            "updated_at",
        ]

    def get_total_unidades(self, obj) -> int:
        annotated = getattr(obj, "total_unidades_ann", None)
        return annotated if annotated is not None else obj.unidades.count()

    def get_total_funcionarios(self, obj) -> int:
        annotated = getattr(obj, "total_funcionarios_ann", None)
        return annotated if annotated is not None else obj.funcionarios.filter(ativo=True).count()


# ---------------------------------------------------------------------------
# Pessoa Serializer
# ---------------------------------------------------------------------------
class PessoaSerializer(serializers.ModelSerializer):
    tem_usuario = serializers.SerializerMethodField()
    usuario_id = serializers.SerializerMethodField()
    condominio_id = serializers.SerializerMethodField()
    condominio_nome = serializers.SerializerMethodField()
    unidade_identificador = serializers.SerializerMethodField()
    unidades_vinculadas = serializers.SerializerMethodField()

    # Campos de escrita para vincular pessoa a condomínio/unidade
    unidade_id = serializers.IntegerField(write_only=True, required=False, allow_null=True)
    tipo_vinculo = serializers.CharField(write_only=True, required=False, default="MORADOR")
    responsavel = serializers.BooleanField(write_only=True, required=False, default=False)
    data_inicio_vinculo = serializers.DateField(write_only=True, required=False, allow_null=True)

    @staticmethod
    def mask_email(email: str) -> str:
        if not email:
            return ""
        local, separator, domain = email.partition("@")
        if not separator:
            return "***"
        return f"{local[:1]}***@{domain}" if local else f"***@{domain}"

    @staticmethod
    def mask_cpf(cpf: str) -> str:
        return "***.***.***-**" if cpf else ""

    def _pode_ver_pii(self, request, instance):
        if request is None:
            return True
        user = request.user
        if user.is_superuser or instance.id == getattr(user, "pessoa_id", None):
            return True
        condominio_id = self.get_condominio_id(instance)
        return bool(condominio_id and is_condominio_manager(
            user, request=request, condominio_id=condominio_id
        ))

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get("request")
        if not self._pode_ver_pii(request, instance):
            data["cpf"] = self.mask_cpf(data.get("cpf") or "")
            data["telefone"] = None
            data["email"] = self.mask_email(data.get("email") or "")
            data["data_nascimento"] = None
        return data

    class Meta:
        model = Pessoa
        fields = [
            "id",
            "nome",
            "cpf",
            "telefone",
            "email",
            "data_nascimento",
            "tem_usuario",
            "usuario_id",
            "condominio_id",
            "condominio_nome",
            "unidade_identificador",
            "unidades_vinculadas",
            "unidade_id",
            "tipo_vinculo",
            "responsavel",
            "data_inicio_vinculo",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        user = self.context.get("request").user if self.context.get("request") else None
        is_superuser = user and user.is_superuser

        unidade_id = attrs.get("unidade_id")
        responsavel = attrs.get("responsavel", False)

        # Na criação, unidade_id é obrigatório para usuários comuns
        if not self.instance and not is_superuser and not unidade_id:
            raise serializers.ValidationError({
                "unidade_id": "O vínculo com a unidade do condomínio é obrigatório no cadastro da pessoa."
            })

        # Se for informado que é responsável, valida duplicidade de responsável ativo
        if unidade_id and responsavel:
            qs = VinculoPessoaUnidade.objects.filter(
                unidade_id=unidade_id, responsavel=True, data_fim__isnull=True
            )
            if self.instance:
                qs = qs.exclude(pessoa=self.instance)
            if qs.exists():
                raise serializers.ValidationError({
                    "responsavel": "Esta unidade já possui um responsável ativo cadastrado. Desmarque ou altere o anterior."
                })

        return attrs

    def _get_vinculos_ativos(self, obj):
        prefetched = getattr(obj, "vinculos_ativos_prefetched", None)
        return prefetched if prefetched is not None else obj.vinculos_unidade.filter(data_fim__isnull=True).select_related("unidade__condominio")

    def _get_funcionarios_ativos(self, obj):
        prefetched = getattr(obj, "funcionarios_ativos_prefetched", None)
        return prefetched if prefetched is not None else obj.dados_funcionario.filter(ativo=True).select_related("condominio")

    def _get_primeiro_vinculo_ativo(self, obj):
        prefetched = getattr(obj, "vinculos_ativos_prefetched", None)
        if prefetched is not None:
            return prefetched[0] if prefetched else None
        return obj.vinculos_unidade.filter(data_fim__isnull=True).select_related("unidade__condominio").first()

    def _get_primeiro_funcionario_ativo(self, obj):
        prefetched = getattr(obj, "funcionarios_ativos_prefetched", None)
        if prefetched is not None:
            return prefetched[0] if prefetched else None
        return obj.dados_funcionario.filter(ativo=True).select_related("condominio").first()

    def get_tem_usuario(self, obj) -> bool:
        try:
            u = obj.usuario
        except Usuario.DoesNotExist:
            u = None
        return u is not None

    def get_usuario_id(self, obj) -> Optional[int]:
        try:
            u = obj.usuario
        except Usuario.DoesNotExist:
            u = None
        return u.id if u is not None else None

    def get_condominio_id(self, obj) -> Optional[int]:
        v = self._get_primeiro_vinculo_ativo(obj)
        if v and v.unidade and v.unidade.condominio:
            return v.unidade.condominio.id
        f = self._get_primeiro_funcionario_ativo(obj)
        return f.condominio_id if f else None

    def get_condominio_nome(self, obj) -> Optional[str]:
        v = self._get_primeiro_vinculo_ativo(obj)
        if v and v.unidade and v.unidade.condominio:
            return v.unidade.condominio.nome
        f = self._get_primeiro_funcionario_ativo(obj)
        return f.condominio.nome if f and f.condominio else None

    def get_unidade_identificador(self, obj) -> Optional[str]:
        v = self._get_primeiro_vinculo_ativo(obj)
        return v.unidade.identificador if v and v.unidade else None

    def get_unidades_vinculadas(self, obj) -> list[dict[str, Any]]:
        return [
            {"vinculo_id": v.id, "unidade_id": v.unidade.id,
             "unidade_identificador": v.unidade.identificador,
             "condominio_id": v.unidade.condominio.id,
             "condominio_nome": v.unidade.condominio.nome,
             "tipo": v.tipo, "responsavel": v.responsavel}
            for v in self._get_vinculos_ativos(obj)
        ]

    def create(self, validated_data):
        unidade_id = validated_data.pop("unidade_id", None)
        tipo_vinculo = validated_data.pop("tipo_vinculo", "MORADOR")
        responsavel = validated_data.pop("responsavel", False)
        data_inicio = validated_data.pop("data_inicio_vinculo", None)

        pessoa = super().create(validated_data)

        # Se unidade_id foi informada, cria automaticamente o vínculo da pessoa com a unidade
        if unidade_id:
            from datetime import date
            VinculoPessoaUnidade.objects.create(
                pessoa=pessoa,
                unidade_id=unidade_id,
                tipo=tipo_vinculo,
                responsavel=responsavel,
                data_inicio=data_inicio or date.today()
            )

        return pessoa

    def update(self, instance, validated_data):
        unidade_id = validated_data.pop("unidade_id", None)
        tipo_vinculo = validated_data.pop("tipo_vinculo", None)
        responsavel = validated_data.pop("responsavel", None)
        data_inicio = validated_data.pop("data_inicio_vinculo", None)

        pessoa = super().update(instance, validated_data)

        if unidade_id:
            from datetime import date
            # Procura vínculo ativo
            vinculo = VinculoPessoaUnidade.objects.filter(pessoa=pessoa, data_fim__isnull=True).first()
            if vinculo:
                vinculo.unidade_id = unidade_id
                if tipo_vinculo:
                    vinculo.tipo = tipo_vinculo
                if responsavel is not None:
                    vinculo.responsavel = responsavel
                vinculo.save()
            else:
                VinculoPessoaUnidade.objects.create(
                    pessoa=pessoa,
                    unidade_id=unidade_id,
                    tipo=tipo_vinculo or "MORADOR",
                    responsavel=responsavel if responsavel is not None else False,
                    data_inicio=data_inicio or date.today()
                )

        return pessoa


# ---------------------------------------------------------------------------
# Vínculo Pessoa-Unidade Serializer
# ---------------------------------------------------------------------------
class VinculoPessoaUnidadeSerializer(serializers.ModelSerializer):
    pessoa_nome = serializers.CharField(source="pessoa.nome", read_only=True)
    pessoa_cpf = serializers.CharField(source="pessoa.cpf", read_only=True)
    unidade_identificador = serializers.CharField(source="unidade.identificador", read_only=True)
    unidade_bloco = serializers.CharField(source="unidade.bloco_torre", read_only=True)
    condominio_id = serializers.IntegerField(source="unidade.condominio.id", read_only=True)
    condominio_nome = serializers.CharField(source="unidade.condominio.nome", read_only=True)
    tipo_display = serializers.CharField(source="get_tipo_display", read_only=True)

    class Meta:
        model = VinculoPessoaUnidade
        fields = [
            "id",
            "pessoa",
            "pessoa_nome",
            "pessoa_cpf",
            "unidade",
            "unidade_identificador",
            "unidade_bloco",
            "condominio_id",
            "condominio_nome",
            "tipo",
            "tipo_display",
            "data_inicio",
            "data_fim",
            "responsavel",
            "descricao_outro",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        tipo = attrs.get("tipo", getattr(self.instance, "tipo", None))
        descricao_outro = attrs.get("descricao_outro", getattr(self.instance, "descricao_outro", ""))
        if tipo == VinculoPessoaUnidade.TipoVinculo.OUTRO and not descricao_outro:
            raise serializers.ValidationError(
                {"descricao_outro": "Descreva o tipo de vínculo quando selecionar 'Outro'."}
            )

        # Checar se já existe responsável ativo para a unidade
        responsavel = attrs.get("responsavel", getattr(self.instance, "responsavel", False))
        data_fim = attrs.get("data_fim", getattr(self.instance, "data_fim", None))
        unidade = attrs.get("unidade", getattr(self.instance, "unidade", None))

        if responsavel and not data_fim and unidade:
            qs = VinculoPessoaUnidade.objects.filter(
                unidade=unidade, responsavel=True, data_fim__isnull=True
            )
            if self.instance:
                qs = qs.exclude(id=self.instance.id)
            if qs.exists():
                raise serializers.ValidationError(
                    {"responsavel": f"A unidade já possui um responsável ativo ({qs.first().pessoa.nome}). Desative o anterior primeiro."}
                )

        return attrs


# ---------------------------------------------------------------------------
# Unidade Serializer
# ---------------------------------------------------------------------------
class UnidadeSerializer(serializers.ModelSerializer):
    condominio_nome = serializers.CharField(source="condominio.nome", read_only=True)
    moradores_ativos = serializers.SerializerMethodField()

    class Meta:
        model = Unidade
        fields = [
            "id",
            "condominio",
            "condominio_nome",
            "bloco_torre",
            "identificador",
            "fracao_ideal",
            "area_privativa",
            "observacoes",
            "moradores_ativos",
            "created_at",
            "updated_at",
        ]

    def get_moradores_ativos(self, obj) -> list[dict[str, Any]]:
        vinculos = getattr(obj, "vinculos_ativos_prefetched", None)
        if vinculos is None:
            vinculos = obj.vinculos.filter(data_fim__isnull=True).select_related("pessoa")
        return [
            {
                "id": v.id,
                "pessoa_id": v.pessoa.id,
                "pessoa_nome": v.pessoa.nome,
                "tipo": v.get_tipo_display(),
                "responsavel": v.responsavel,
            }
            for v in vinculos
        ]


# ---------------------------------------------------------------------------
# Funcionário Serializer
# ---------------------------------------------------------------------------
class FuncionarioSerializer(serializers.ModelSerializer):
    pessoa_nome = serializers.CharField(source="pessoa.nome", read_only=True)
    pessoa_cpf = serializers.CharField(source="pessoa.cpf", read_only=True)
    condominio_nome = serializers.CharField(source="condominio.nome", read_only=True)
    cargo_display = serializers.CharField(source="get_cargo_display", read_only=True)

    class Meta:
        model = Funcionario
        fields = [
            "id",
            "pessoa",
            "pessoa_nome",
            "pessoa_cpf",
            "condominio",
            "condominio_nome",
            "cargo",
            "cargo_display",
            "endereco_proprio",
            "data_admissao",
            "data_demissao",
            "ativo",
            "created_at",
            "updated_at",
        ]


# ---------------------------------------------------------------------------
# Cargo Condominial (Mandato) Serializer
# ---------------------------------------------------------------------------
class CargoCondominialSerializer(serializers.ModelSerializer):
    pessoa_nome = serializers.CharField(source="pessoa.nome", read_only=True)
    pessoa_cpf = serializers.CharField(source="pessoa.cpf", read_only=True)
    condominio_nome = serializers.CharField(source="condominio.nome", read_only=True)
    cargo_display = serializers.CharField(source="get_cargo_display", read_only=True)

    class Meta:
        model = CargoCondominial
        fields = [
            "id",
            "condominio",
            "condominio_nome",
            "pessoa",
            "pessoa_nome",
            "pessoa_cpf",
            "cargo",
            "cargo_display",
            "data_inicio",
            "data_fim",
            "ativo",
            "isento_condominio",
            "acesso_total_sindico",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        condominio = attrs.get("condominio", getattr(self.instance, "condominio", None))
        pessoa = attrs.get("pessoa", getattr(self.instance, "pessoa", None))
        cargo = attrs.get("cargo", getattr(self.instance, "cargo", None))
        ativo = attrs.get("ativo", getattr(self.instance, "ativo", True))
        data_fim = attrs.get("data_fim", getattr(self.instance, "data_fim", None))

        if cargo != CargoCondominial.TipoCargo.SUBSINDICO:
            attrs["acesso_total_sindico"] = False

        if condominio and pessoa and cargo and ativo and data_fim is None:
            qs = CargoCondominial.objects.filter(
                condominio=condominio,
                pessoa=pessoa,
                cargo=cargo,
                ativo=True,
                data_fim__isnull=True,
            )
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    {"cargo": "Esta pessoa já possui um mandato vigente sem data de término para este cargo neste condomínio."}
                )
        return attrs

    def _sincronizar_vinculo_usuario(self, instance):
        """
        Se a pessoa do mandato possuir conta de usuário e vínculo com o condomínio
        como SUBSINDICO, sincroniza `acesso_total_sindico` para manter consistência.
        """
        if instance.cargo == CargoCondominial.TipoCargo.SUBSINDICO and hasattr(instance.pessoa, "usuario") and instance.pessoa.usuario:
            UsuarioCondominio.objects.filter(
                usuario=instance.pessoa.usuario,
                condominio=instance.condominio,
                perfil__codigo="SUBSINDICO",
            ).update(acesso_total_sindico=bool(instance.ativo and instance.acesso_total_sindico))

    def create(self, validated_data):
        instance = super().create(validated_data)
        self._sincronizar_vinculo_usuario(instance)
        return instance

    def update(self, instance, validated_data):
        instance = super().update(instance, validated_data)
        self._sincronizar_vinculo_usuario(instance)
        return instance


# ---------------------------------------------------------------------------
# Vínculo Usuário-Condomínio Serializer
# ---------------------------------------------------------------------------
class UsuarioCondominioSerializer(serializers.ModelSerializer):
    usuario_username = serializers.CharField(source="usuario.username", read_only=True)
    condominio_nome = serializers.CharField(source="condominio.nome", read_only=True)
    perfil_nome = serializers.CharField(source="perfil.nome", read_only=True)

    class Meta:
        model = UsuarioCondominio
        fields = [
            "id",
            "usuario",
            "usuario_username",
            "condominio",
            "condominio_nome",
            "perfil",
            "perfil_nome",
            "acesso_total_sindico",
            "ativo",
            "created_at",
            "updated_at",
        ]


# ---------------------------------------------------------------------------
# Usuário Serializer (Cadastro / Edição / Listagem)
# ---------------------------------------------------------------------------
class UsuarioSerializer(serializers.ModelSerializer):
    pessoa_nome = serializers.CharField(source="pessoa.nome", read_only=True)
    pessoa_cpf = serializers.CharField(source="pessoa.cpf", read_only=True)
    password = serializers.CharField(write_only=True, required=False)
    vinculos_condominios = serializers.SerializerMethodField()
    condominio_id = serializers.IntegerField(write_only=True, required=False, allow_null=True)
    perfil = serializers.CharField(write_only=True, required=False, allow_null=True)
    acesso_total_sindico = serializers.BooleanField(write_only=True, required=False, default=False)

    class Meta:
        model = Usuario
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "pessoa",
            "pessoa_nome",
            "pessoa_cpf",
            "is_active",
            "is_staff",
            "is_superuser",
            "password",
            "vinculos_condominios",
            "condominio_id",
            "perfil",
            "acesso_total_sindico",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]

    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")
        if not (request and request.user and request.user.is_superuser):
            for key in ("is_staff", "is_superuser"):
                if key in fields:
                    fields[key].read_only = True
        return fields

    def validate_password(self, value):
        if value:
            try:
                validate_password(value, user=self.instance)
            except DjangoValidationError as exc:
                raise serializers.ValidationError(list(exc.messages)) from exc
        return value

    def validate(self, attrs):
        request = self.context.get("request")
        actor = getattr(request, "user", None)
        if actor and actor.is_superuser:
            return attrs
        for key in ("is_staff", "is_superuser"):
            if key in getattr(self, "initial_data", {}):
                incoming = bool(self.initial_data.get(key))
                current = bool(getattr(self.instance, key, False))
                if incoming or incoming != current:
                    raise PermissionDenied("Apenas Superusuários podem alterar privilégios globais (is_staff/is_superuser).")
            attrs.pop(key, None)
        condominio_id = attrs.get("condominio_id")
        if condominio_id is not None:
            allowed = get_request_condominios(request)
            if (allowed is not None and condominio_id not in allowed) or not has_sindico_full_access(actor, request=request, condominio_id=condominio_id):
                raise PermissionDenied("Você não tem permissão para gerenciar usuários neste condomínio.")
        pessoa = attrs.get("pessoa")
        if pessoa is not None:
            allowed = get_request_condominios(request)
            if allowed is not None:
                ids = set(pessoa.vinculos_unidade.filter(data_fim__isnull=True).values_list("unidade__condominio_id", flat=True))
                ids.update(pessoa.cargos_gestao.filter(ativo=True).values_list("condominio_id", flat=True))
                ids.update(pessoa.dados_funcionario.filter(ativo=True).values_list("condominio_id", flat=True))
                if ids and not ids.intersection(allowed):
                    raise PermissionDenied("A pessoa informada não pertence a um condomínio autorizado.")
        if attrs.get("acesso_total_sindico"):
            if condominio_id is None or not has_sindico_full_access(actor, request=request, condominio_id=condominio_id):
                raise PermissionDenied("Você não pode conceder acesso total de síndico.")
        return attrs

    def get_vinculos_condominios(self, obj) -> list[dict[str, Any]]:
        allowed_condos = self.context.get("allowed_condos")
        items = []
        condos_explicitos = set()

        for uc in obj.condominios.all():
            if allowed_condos is not None and uc.condominio_id not in allowed_condos:
                continue
            condos_explicitos.add(uc.condominio_id)
            items.append({
                "id": uc.id,
                "usuario": obj.id,
                "usuario_username": obj.username,
                "condominio": uc.condominio_id,
                "condominio_nome": uc.condominio.nome if uc.condominio else "",
                "perfil": uc.perfil.codigo if uc.perfil else "",
                "perfil_nome": uc.perfil.nome if uc.perfil else "",
                "acesso_total_sindico": uc.acesso_total_sindico,
                "ativo": uc.ativo,
                "inferido": False,
            })

        pessoa = getattr(obj, "pessoa", None)
        if pessoa:
            for cg in pessoa.cargos_gestao.all():
                if not cg.ativo or cg.condominio_id in condos_explicitos:
                    continue
                if allowed_condos is not None and cg.condominio_id not in allowed_condos:
                    continue
                codigo_cargo = "CONSELHEIRO" if cg.cargo in ["CONSELHEIRO_FISCAL", "CONSELHEIRO_CONSULTIVO"] else cg.cargo
                condos_explicitos.add(cg.condominio_id)
                items.append({
                    "id": f"cargo_{cg.id}",
                    "usuario": obj.id,
                    "usuario_username": obj.username,
                    "condominio": cg.condominio_id,
                    "condominio_nome": cg.condominio.nome if cg.condominio else "",
                    "perfil": codigo_cargo,
                    "perfil_nome": cg.get_cargo_display(),
                    "acesso_total_sindico": bool(codigo_cargo == "SINDICO" or (codigo_cargo == "SUBSINDICO" and cg.acesso_total_sindico)),
                    "ativo": True,
                    "inferido": True,
                })

            for vu in pessoa.vinculos_unidade.all():
                if vu.data_fim is not None:
                    continue
                cid = vu.unidade.condominio_id if vu.unidade else None
                if not cid or cid in condos_explicitos:
                    continue
                if allowed_condos is not None and cid not in allowed_condos:
                    continue
                is_inq = vu.tipo == VinculoPessoaUnidade.TipoVinculo.INQUILINO
                condos_explicitos.add(cid)
                items.append({
                    "id": f"unidade_{vu.id}",
                    "usuario": obj.id,
                    "usuario_username": obj.username,
                    "condominio": cid,
                    "condominio_nome": vu.unidade.condominio.nome if vu.unidade and vu.unidade.condominio else "",
                    "perfil": "INQUILINO" if is_inq else "CONDOMINO",
                    "perfil_nome": "Inquilino" if is_inq else "Condômino",
                    "acesso_total_sindico": False,
                    "ativo": True,
                    "inferido": True,
                })

            for fn in pessoa.dados_funcionario.all():
                if not fn.ativo or fn.condominio_id in condos_explicitos:
                    continue
                if allowed_condos is not None and fn.condominio_id not in allowed_condos:
                    continue
                condos_explicitos.add(fn.condominio_id)
                items.append({
                    "id": f"func_{fn.id}",
                    "usuario": obj.id,
                    "usuario_username": obj.username,
                    "condominio": fn.condominio_id,
                    "condominio_nome": fn.condominio.nome if fn.condominio else "",
                    "perfil": "FUNCIONARIO",
                    "perfil_nome": f"Funcionário ({fn.get_cargo_display()})",
                    "acesso_total_sindico": False,
                    "ativo": True,
                    "inferido": True,
                })

        return items

    def _sincronizar_mandato_subsindico(self, user, condominio_id, perfil_codigo, acesso_total):
        if user.pessoa_id and condominio_id and perfil_codigo == "SUBSINDICO":
            CargoCondominial.objects.filter(
                pessoa_id=user.pessoa_id,
                condominio_id=condominio_id,
                cargo=CargoCondominial.TipoCargo.SUBSINDICO,
                ativo=True,
            ).update(acesso_total_sindico=bool(acesso_total))

    def create(self, validated_data):
        password = validated_data.pop("password", None)
        condominio_id = validated_data.pop("condominio_id", None)
        perfil_codigo = validated_data.pop("perfil", None)
        acesso_total_sindico = bool(validated_data.pop("acesso_total_sindico", False))
        with transaction.atomic():
            user = Usuario(**validated_data)
            if password:
                user.set_password(password)
            else:
                user.set_unusable_password()
            user.save()

            if condominio_id and perfil_codigo:
                try:
                    perfil_obj = get_or_create_perfil_by_codigo(perfil_codigo)
                    acesso_efetivo = acesso_total_sindico if perfil_codigo == "SUBSINDICO" else False
                    UsuarioCondominio.objects.update_or_create(
                        usuario=user,
                        condominio_id=condominio_id,
                        defaults={
                            "perfil": perfil_obj,
                            "acesso_total_sindico": acesso_efetivo,
                            "ativo": True,
                        },
                    )
                    self._sincronizar_mandato_subsindico(user, condominio_id, perfil_codigo, acesso_efetivo)
                except Perfil.DoesNotExist as exc:
                    raise serializers.ValidationError(
                        {"perfil": "Perfil informado não encontrado."}
                    ) from exc

        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        condominio_id = validated_data.pop("condominio_id", None)
        perfil_codigo = validated_data.pop("perfil", None)
        acesso_total_enviado = "acesso_total_sindico" in validated_data
        acesso_total_sindico = bool(validated_data.pop("acesso_total_sindico", False))
        # Bloqueia alteração da pessoa física vinculada na edição de usuário existente
        validated_data.pop("pessoa", None)

        with transaction.atomic():
            for attr, value in validated_data.items():
                setattr(instance, attr, value)
            if password:
                instance.set_password(password)
            instance.save()

            if condominio_id and perfil_codigo:
                try:
                    perfil_obj = get_or_create_perfil_by_codigo(perfil_codigo)
                    defaults = {"perfil": perfil_obj, "ativo": True}
                    if perfil_codigo != "SUBSINDICO":
                        defaults["acesso_total_sindico"] = False
                    elif acesso_total_enviado:
                        defaults["acesso_total_sindico"] = acesso_total_sindico
                    vinculo, _ = UsuarioCondominio.objects.update_or_create(
                        usuario=instance,
                        condominio_id=condominio_id,
                        defaults=defaults,
                    )
                    self._sincronizar_mandato_subsindico(instance, condominio_id, perfil_codigo, vinculo.acesso_total_sindico)
                except Perfil.DoesNotExist as exc:
                    raise serializers.ValidationError(
                        {"perfil": "Perfil informado não encontrado."}
                    ) from exc

        return instance


# ---------------------------------------------------------------------------
# Configuração SMTP Serializer
# ---------------------------------------------------------------------------
class ConfiguracaoSMTPSerializer(serializers.ModelSerializer):
    condominio_nome = serializers.CharField(source="condominio.nome", read_only=True)
    senha_smtp = serializers.CharField(write_only=True, required=False, allow_blank=True)
    limpar_senha = serializers.BooleanField(write_only=True, required=False, default=False)
    possui_senha = serializers.SerializerMethodField()
    criptografia_display = serializers.SerializerMethodField()

    class Meta:
        model = ConfiguracaoSMTP
        fields = [
            "id",
            "condominio",
            "condominio_nome",
            "nome_exibicao_remetente",
            "email_remetente",
            "email_resposta",
            "host",
            "porta",
            "usuario_smtp",
            "senha_smtp",
            "limpar_senha",
            "possui_senha",
            "usar_tls",
            "usar_ssl",
            "criptografia_display",
            "timeout",
            "ativo",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]

    def get_possui_senha(self, obj) -> bool:
        return bool(obj.senha_smtp)

    def get_criptografia_display(self, obj) -> str:
        if obj.usar_tls:
            return "STARTTLS (TLS)"
        if obj.usar_ssl:
            return "SSL/TLS Direto"
        return "Sem criptografia"

    def validate(self, attrs):
        usar_tls = attrs.get("usar_tls", getattr(self.instance, "usar_tls", True))
        usar_ssl = attrs.get("usar_ssl", getattr(self.instance, "usar_ssl", False))
        if usar_tls and usar_ssl:
            raise serializers.ValidationError(
                {"usar_ssl": "Não é permitido ativar TLS (STARTTLS) e SSL simultaneamente. Escolha apenas um."}
            )
        porta = attrs.get("porta", getattr(self.instance, "porta", 587))
        if porta is not None and (porta < 1 or porta > 65535):
            raise serializers.ValidationError({"porta": "Informe uma porta TCP válida (1 a 65535)."})
        host = attrs.get("host", getattr(self.instance, "host", ""))
        if host:
            try:
                host, porta = validate_smtp_target(host, porta)
                attrs["host"], attrs["porta"] = host, porta
            except ValueError as exc:
                key = "porta" if "porta" in str(exc).lower() else "host"
                raise serializers.ValidationError({key: str(exc)})
        timeout = attrs.get("timeout", getattr(self.instance, "timeout", 10))
        if timeout is not None and not 3 <= timeout <= 30:
            raise serializers.ValidationError({"timeout": "O timeout deve ficar entre 3 e 30 segundos."})
        return attrs

    def create(self, validated_data):
        validated_data.pop("limpar_senha", False)
        senha = validated_data.pop("senha_smtp", None)
        instance = super().create(validated_data)
        if senha:
            instance.set_senha_smtp(senha)
            instance.save(update_fields=["senha_smtp"])
        return instance

    def update(self, instance, validated_data):
        limpar_senha = validated_data.pop("limpar_senha", False)
        senha = validated_data.pop("senha_smtp", None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        if limpar_senha:
            instance.senha_smtp = ""
        elif senha:
            instance.set_senha_smtp(senha)

        instance.save()
        return instance


# ---------------------------------------------------------------------------
# Espaço Comum (Deck / Áreas Reserváveis) Serializer
# ---------------------------------------------------------------------------
class EspacoComumSerializer(serializers.ModelSerializer):
    condominio_nome = serializers.CharField(source="condominio.nome", read_only=True)

    class Meta:
        model = EspacoComum
        fields = [
            "id",
            "condominio",
            "condominio_nome",
            "nome",
            "descricao",
            "capacidade_pessoas",
            "taxa_reserva",
            "antecedencia_minima_dias",
            "antecedencia_maxima_dias",
            "prazo_cancelamento_dias",
            "limite_reservas_mes_unidade",
            "exigir_aprovacao",
            "bloquear_inadimplentes",
            "permite_turnos",
            "termo_uso",
            "ativo",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]


# ---------------------------------------------------------------------------
# Bloqueio de Espaço Serializer
# ---------------------------------------------------------------------------
class BloqueioEspacoSerializer(serializers.ModelSerializer):
    condominio_nome = serializers.CharField(source="condominio.nome", read_only=True)
    espaco_nome = serializers.CharField(source="espaco.nome", read_only=True)
    turno_display = serializers.CharField(source="get_turno_display", read_only=True)
    criado_por_nome = serializers.SerializerMethodField()

    class Meta:
        model = BloqueioEspaco
        fields = [
            "id",
            "condominio",
            "condominio_nome",
            "espaco",
            "espaco_nome",
            "data_bloqueio",
            "turno",
            "turno_display",
            "motivo",
            "criado_por",
            "criado_por_nome",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["condominio", "criado_por", "created_at", "updated_at"]

    def get_criado_por_nome(self, obj) -> str:
        if not obj.criado_por:
            return "Administração"
        if getattr(obj.criado_por, "pessoa", None):
            return obj.criado_por.pessoa.nome
        return obj.criado_por.get_full_name() or obj.criado_por.username


# ---------------------------------------------------------------------------
# Reserva de Espaço (Deck) Serializer com Controle de Privacidade por Perfil
# ---------------------------------------------------------------------------
class ReservaEspacoSerializer(serializers.ModelSerializer):
    condominio_nome = serializers.CharField(source="condominio.nome", read_only=True)
    espaco_nome = serializers.CharField(source="espaco.nome", read_only=True)
    unidade_identificador = serializers.CharField(source="unidade.identificador", read_only=True)
    unidade_bloco = serializers.CharField(source="unidade.bloco_torre", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    turno_display = serializers.CharField(source="get_turno_display", read_only=True)
    minha_reserva = serializers.SerializerMethodField()
    pode_gerenciar = serializers.SerializerMethodField()
    responsavel_nome = serializers.SerializerMethodField()
    responsavel_telefone = serializers.SerializerMethodField()
    responsavel_email = serializers.SerializerMethodField()
    atualizado_por_nome = serializers.SerializerMethodField()

    class Meta:
        model = ReservaEspaco
        fields = [
            "id",
            "condominio",
            "condominio_nome",
            "espaco",
            "espaco_nome",
            "unidade",
            "unidade_identificador",
            "unidade_bloco",
            "solicitante",
            "pessoa_responsavel",
            "responsavel_nome",
            "responsavel_telefone",
            "responsavel_email",
            "data_reserva",
            "turno",
            "turno_display",
            "status",
            "status_display",
            "titulo_evento",
            "quantidade_convidados",
            "observacoes",
            "valor_taxa",
            "aceitou_termo",
            "data_anterior",
            "turno_anterior",
            "total_reagendamentos",
            "motivo_cancelamento",
            "atualizado_por",
            "atualizado_por_nome",
            "cancelado_em",
            "minha_reserva",
            "pode_gerenciar",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "condominio",
            "solicitante",
            "valor_taxa",
            "data_anterior",
            "turno_anterior",
            "total_reagendamentos",
            "atualizado_por",
            "cancelado_em",
            "created_at",
            "updated_at",
        ]

    def _context_access(self, obj):
        request = self.context.get("request")
        if not request or not request.user or not request.user.is_authenticated:
            return False, False, False
        user = request.user
        profiles = get_user_profiles(user, request=request, condominio_id=obj.condominio_id)
        is_gestor = user.is_superuser or any(p in profiles for p in ["SINDICO", "SUBSINDICO"])
        is_equipe_leitura = is_gestor or any(p in profiles for p in ["CONSELHEIRO", "FUNCIONARIO"])

        user_unidades = self.context.get("user_unidades_ids")
        if user_unidades is None:
            from .permissions import _get_perm_cache
            cache = _get_perm_cache(request)
            key = ("user_unidades_ids", user.pk)
            if cache is not None and key in cache:
                user_unidades = cache[key]
            else:
                user_unidades = set(user.pessoa.vinculos_unidade.filter(data_fim__isnull=True).values_list("unidade_id", flat=True)) if getattr(user, "pessoa", None) else set()
                if cache is not None:
                    cache[key] = user_unidades

        is_owner = (obj.solicitante_id == user.id) or (obj.unidade_id in user_unidades)
        return is_gestor, is_equipe_leitura, is_owner

    def get_minha_reserva(self, obj) -> bool:
        _is_gestor, _is_equipe, is_owner = self._context_access(obj)
        return bool(is_owner)

    def get_pode_gerenciar(self, obj) -> bool:
        is_gestor, _is_equipe, is_owner = self._context_access(obj)
        return bool(is_gestor or is_owner)

    def get_responsavel_nome(self, obj) -> str:
        is_gestor, is_equipe, is_owner = self._context_access(obj)
        if not (is_gestor or is_equipe or is_owner):
            return ""
        if obj.pessoa_responsavel:
            return obj.pessoa_responsavel.nome
        if obj.solicitante:
            return obj.solicitante.get_full_name() or obj.solicitante.username
        return ""

    def get_responsavel_telefone(self, obj) -> str:
        is_gestor, _is_equipe, is_owner = self._context_access(obj)
        if not (is_gestor or is_owner):
            return ""
        if obj.pessoa_responsavel:
            return obj.pessoa_responsavel.telefone or ""
        return ""

    def get_responsavel_email(self, obj) -> str:
        is_gestor, _is_equipe, is_owner = self._context_access(obj)
        if not (is_gestor or is_owner):
            return ""
        if obj.pessoa_responsavel and obj.pessoa_responsavel.email:
            return obj.pessoa_responsavel.email
        if obj.solicitante and obj.solicitante.email:
            return obj.solicitante.email
        return ""

    def get_atualizado_por_nome(self, obj) -> str:
        is_gestor, _is_equipe, is_owner = self._context_access(obj)
        if not (is_gestor or is_owner) or not obj.atualizado_por:
            return ""
        if getattr(obj.atualizado_por, "pessoa", None):
            return obj.atualizado_por.pessoa.nome
        return obj.atualizado_por.get_full_name() or obj.atualizado_por.username

    def to_representation(self, instance):
        data = super().to_representation(instance)
        is_gestor, _is_equipe, is_owner = self._context_access(instance)
        if not (is_gestor or is_owner):
            # Oculta detalhes privados de vizinhos no calendário compartilhado
            data["titulo_evento"] = ""
            data["observacoes"] = ""
            data["motivo_cancelamento"] = ""
            data["solicitante"] = None
            data["pessoa_responsavel"] = None
        return data


