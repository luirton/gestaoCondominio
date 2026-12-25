import logging

from rest_framework import serializers, viewsets, permissions, status
from rest_framework.views import APIView
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied, ValidationError
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from django.http import HttpResponse
from django.db import transaction
from django.db.models import F, Q, Count, Prefetch
from django.utils import timezone
import datetime
from decimal import Decimal

from financeiro.exceptions import ConflitoEstadoFinanceiroError

from core.models import CargoCondominial
from core.audit import registrar_auditoria
logger = logging.getLogger(__name__)
from core.permissions import (
    IsSindico,
    IsSindicoOrSubSindico,
    ContaBancariaPermission,
    FinanceiroModulePermission,
    get_user_profiles,
    has_sindico_full_access,
    get_request_condominios,
    resolve_request_condominio,
    is_condominio_manager,
    can_read_financeiro_gestao,
)
from .models import (
    ContaBancaria,
    PeriodoPrestacao,
    PeriodoSaldoConta,
    ReceitaCota,
    ReceitaExtra,
    Despesa,
    SaldoPeriodo,
    AuditLog,
)
from .serializers import (
    ContaBancariaSerializer,
    PeriodoSaldoContaSerializer,
    PeriodoPrestacaoSerializer,
    ReceitaCotaSerializer,
    ReceitaExtraSerializer,
    DespesaSerializer,
    SaldoPeriodoSerializer,
    AuditLogSerializer,
)
def _snapshot_conta(conta):
    return {
        "banco_nome": conta.banco_nome,
        "tipo_conta": conta.tipo_conta,
        "descricao": conta.descricao,
        "ativo": conta.ativo,
    }


def _condominio_da_cota(cota):
    if cota.periodo_id:
        return cota.periodo.condominio
    return cota.unidade.condominio


def _snapshot_cota(cota):
    return {
        "status": cota.status,
        "valor_titulo": cota.valor_titulo,
        "valor_pago": cota.valor_pago,
        "data_pagamento": cota.data_pagamento,
        "isento": cota.isento,
    }


def _snapshot_receita_extra(receita):
    return {
        "periodo_id": receita.periodo_id,
        "tipo": receita.tipo,
        "descricao": receita.descricao,
        "valor": receita.valor,
        "data": receita.data,
    }


def _snapshot_despesa(despesa):
    return {
        "periodo_id": despesa.periodo_id,
        "tipo": despesa.tipo,
        "categoria": despesa.categoria,
        "descricao": despesa.descricao,
        "valor": despesa.valor,
        "data_pagamento": despesa.data_pagamento,
    }


from .services import (
    calcular_totais_periodo,
    calcular_totais_periodos_em_lote,
    fechar_periodo_prestacao,
    gerar_cotas_iniciais,
    exportar_relatorio_pdf,
    exportar_relatorio_excel,
    extrair_mes_ano_prestacao,
    obter_destinatarios_condominos_prestacao,
    enviar_prestacao_email_condominos,
)


class ContaBancariaViewSet(viewsets.ModelViewSet):
    serializer_class = ContaBancariaSerializer
    permission_classes = [ContaBancariaPermission]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["condominio", "tipo_conta", "ativo"]
    search_fields = ["banco_nome", "descricao", "conta"]
    ordering_fields = ["ordem", "banco_nome", "id"]
    ordering = ["ordem", "banco_nome"]

    def get_queryset(self):
        conds = get_request_condominios(self.request)
        qs = ContaBancaria.objects.select_related("condominio").all()
        if conds is not None:
            qs = qs.filter(condominio_id__in=conds)
        return qs

    def _validar_escrita_condominio(self, condominio):
        conds = get_request_condominios(self.request)
        if (
            condominio is None
            or (conds is not None and condominio.id not in conds)
            or not has_sindico_full_access(
                self.request.user, request=self.request, condominio_id=condominio.id
            )
        ):
            raise PermissionDenied("Sem permissão para gerenciar contas deste condomínio.")

    def perform_create(self, serializer):
        condominio = serializer.validated_data.get("condominio")
        self._validar_escrita_condominio(condominio)
        conta = serializer.save()
        registrar_auditoria(
            entidade="ContaBancaria",
            registro_id=conta.pk,
            acao=AuditLog.AcaoAudit.CREATE,
            request=self.request,
            condominio=conta.condominio,
            dados_novos=_snapshot_conta(conta),
            detalhes=f"Conta bancária {conta.descricao} criada.",
        )

    def perform_update(self, serializer):
        condominio = serializer.validated_data.get("condominio", serializer.instance.condominio)
        self._validar_escrita_condominio(condominio)
        dados_anteriores = _snapshot_conta(serializer.instance)
        conta = serializer.save()
        registrar_auditoria(
            entidade="ContaBancaria",
            registro_id=conta.pk,
            acao=AuditLog.AcaoAudit.UPDATE,
            request=self.request,
            condominio=conta.condominio,
            dados_anteriores=dados_anteriores,
            dados_novos=_snapshot_conta(conta),
            detalhes=f"Conta bancária {conta.descricao} atualizada.",
        )

    def perform_destroy(self, instance):
        condominio = instance.condominio
        registro_id = instance.pk
        dados_anteriores = _snapshot_conta(instance)
        descricao = instance.descricao
        instance.delete()
        registrar_auditoria(
            entidade="ContaBancaria",
            registro_id=registro_id,
            acao=AuditLog.AcaoAudit.DELETE,
            request=self.request,
            condominio=condominio,
            dados_anteriores=dados_anteriores,
            detalhes=f"Conta bancária {descricao} excluída.",
        )


def _bloqueia_inquilino_prestacao(request):
    """
    O perfil INQUILINO possui acesso somente ao Meu Espaço (cotas da unidade vinculada),
    sem acesso aos relatórios, balancetes e prestações de contas do condomínio.
    """
    profiles = get_user_profiles(request.user, request=request)
    return profiles == ["INQUILINO"]


class SemAcessoInquilinoPrestacaoPermission(permissions.BasePermission):
    message = "O perfil de Inquilino não possui acesso ao módulo de Prestação de Contas."

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        return not _bloqueia_inquilino_prestacao(request)


class PeriodoPrestacaoViewSet(viewsets.ModelViewSet):
    serializer_class = PeriodoPrestacaoSerializer
    permission_classes = [FinanceiroModulePermission]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["condominio", "status"]
    search_fields = ["mes_referencia_rotulo", "sindico_nome"]
    ordering_fields = ["data_inicio_prestacao", "data_vencimento", "created_at"]
    ordering = ["-data_inicio_prestacao"]

    def get_queryset(self):
        conds = get_request_condominios(self.request)
        qs = PeriodoPrestacao.objects.select_related("condominio", "snapshot_saldo", "snapshot_saldo__fechado_por").prefetch_related(
            Prefetch("saldos_contas", queryset=PeriodoSaldoConta.objects.select_related("conta"))
        ).annotate(
            qtd_cotas_unidades_ann=Count("cotas"),
            qtd_cotas_total_ann=Count("cotas", filter=Q(cotas__isento=False)),
            qtd_cotas_pagas_ann=Count("cotas", filter=Q(cotas__data_pagamento__isnull=False, cotas__isento=False)),
            qtd_cotas_pendentes_ann=Count("cotas", filter=Q(cotas__data_pagamento__isnull=True, cotas__isento=False)),
            qtd_cotas_isentas_ann=Count("cotas", filter=Q(cotas__isento=True)),
        )
        if conds is not None:
            qs = qs.filter(condominio_id__in=conds)

        if not can_read_financeiro_gestao(self.request.user, request=self.request):
            qs = qs.filter(status=PeriodoPrestacao.StatusPeriodo.PUBLICADO)

        return qs

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        objs = list(page) if page is not None else list(queryset)
        totais_map = calcular_totais_periodos_em_lote(objs)
        context = {**self.get_serializer_context(), "totais_por_periodo": totais_map}
        serializer = self.get_serializer(objs, many=True, context=context)
        return self.get_paginated_response(serializer.data) if page is not None else Response(serializer.data)

    def perform_create(self, serializer):
        periodo_condominio = serializer.validated_data.get("condominio")
        conds = get_request_condominios(self.request)
        if periodo_condominio is None or (conds is not None and periodo_condominio.id not in conds) or not is_condominio_manager(
            self.request.user, request=self.request, condominio_id=periodo_condominio.id
        ):
            raise PermissionDenied("Apenas síndicos ou subsíndicos podem criar novos períodos de prestação.")
        periodo = serializer.save()
        registrar_auditoria(
            entidade="PeriodoPrestacao",
            registro_id=periodo.id,
            acao=AuditLog.AcaoAudit.CREATE,
            request=self.request,
            condominio=periodo.condominio,
            dados_novos=serializer.data,
            dados_anteriores=None,
            detalhes=f"Período {periodo.mes_referencia_rotulo} criado.",
        )

    def perform_update(self, serializer):
        instance = self.get_object()
        if not is_condominio_manager(self.request.user, request=self.request, condominio_id=instance.condominio_id):
            raise PermissionDenied("Sem permissão para editar este período.")
        condominio = serializer.validated_data.get("condominio", instance.condominio)
        if condominio.id != instance.condominio_id:
            raise PermissionDenied("Não é permitido transferir o período para outro condomínio.")
        if instance.status in [PeriodoPrestacao.StatusPeriodo.FECHADO, PeriodoPrestacao.StatusPeriodo.PUBLICADO]:
            if not self.request.user.is_superuser:
                raise ValidationError("Período fechado ou publicado não pode ser editado. Reabra-o primeiro.")
        dados_anteriores = self.get_serializer(instance).data
        periodo = serializer.save()
        registrar_auditoria(
            entidade="PeriodoPrestacao",
            registro_id=periodo.id,
            acao=AuditLog.AcaoAudit.UPDATE,
            request=self.request,
            condominio=periodo.condominio,
            dados_novos=serializer.data,
            dados_anteriores=dados_anteriores,
            detalhes=f"Período {periodo.mes_referencia_rotulo} atualizado.",
        )

    def perform_destroy(self, instance):
        if not has_sindico_full_access(self.request.user, request=self.request, condominio_id=instance.condominio_id):
            raise PermissionDenied("Apenas o Síndico (ou Subsíndico com acesso total) pode excluir um período de prestação.")
        if instance.status == PeriodoPrestacao.StatusPeriodo.PUBLICADO and not self.request.user.is_superuser:
            raise ValidationError("Período publicado não pode ser excluído diretamente. Reabra-o primeiro.")

        rotulo = instance.mes_referencia_rotulo
        condominio = instance.condominio
        periodo_id = str(instance.id)
        instance.delete()
        registrar_auditoria(
            entidade="PeriodoPrestacao",
            registro_id=periodo_id,
            acao=AuditLog.AcaoAudit.DELETE,
            request=self.request,
            condominio=condominio,
            detalhes=f"Período {rotulo} excluído com sucesso.",
        )

    @action(detail=True, methods=["post"], url_path="gerar-cotas")
    def gerar_cotas(self, request, pk=None):
        periodo = self.get_object()
        if not is_condominio_manager(request.user, request=request, condominio_id=periodo.condominio_id):
            raise PermissionDenied("Sem permissão para gerar cotas neste condomínio.")
        if periodo.status != PeriodoPrestacao.StatusPeriodo.ABERTO:
            return Response({"error": "Só é possível gerar cotas para períodos com status ABERTO."}, status=status.HTTP_400_BAD_REQUEST)
        criadas = gerar_cotas_iniciais(periodo)
        registrar_auditoria(
            entidade="PeriodoPrestacao",
            registro_id=periodo.id,
            acao=AuditLog.AcaoAudit.UPDATE,
            request=request,
            condominio=periodo.condominio,
            dados_novos={"periodo_id": periodo.id, "criadas": criadas, "status": periodo.status},
            detalhes=f"{criadas} cotas geradas para o período {periodo.mes_referencia_rotulo}.",
        )
        return Response({"message": f"{criadas} cotas geradas com sucesso para as unidades do condomínio.", "total_cotas": periodo.cotas.count()})

    @action(detail=True, methods=["post"], url_path="fechar")
    def fechar(self, request, pk=None):
        periodo = self.get_object()
        if not is_condominio_manager(request.user, request=request, condominio_id=periodo.condominio_id):
            raise PermissionDenied("Sem permissão para alterar este período.")
        try:
            totais = fechar_periodo_prestacao(periodo, request.user)
            return Response({"message": "Período fechado com sucesso e snapshot congelado.", "totais": totais})
        except ConflitoEstadoFinanceiroError:
            raise
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=["post"], url_path="publicar")
    def publicar(self, request, pk=None):
        periodo = self.get_object()
        if not is_condominio_manager(request.user, request=request, condominio_id=periodo.condominio_id):
            raise PermissionDenied("Sem permissão para alterar este período.")
        
        if periodo.status == PeriodoPrestacao.StatusPeriodo.ABERTO:
            fechar_periodo_prestacao(periodo, request.user)

        periodo.status = PeriodoPrestacao.StatusPeriodo.PUBLICADO
        periodo.publicado_em = timezone.now()
        periodo.save()

        registrar_auditoria(
            entidade="PeriodoPrestacao",
            registro_id=periodo.id,
            acao=AuditLog.AcaoAudit.PUBLICAR,
            request=request,
            condominio=periodo.condominio,
            detalhes=f"Período {periodo.mes_referencia_rotulo} publicado para os moradores.",
        )
        return Response({"message": "Período publicado com sucesso. Disponível para todos os moradores."})

    @action(detail=True, methods=["post"], url_path="reabrir")
    def reabrir(self, request, pk=None):
        periodo = self.get_object()
        if not is_condominio_manager(request.user, request=request, condominio_id=periodo.condominio_id):
            raise PermissionDenied("Sem permissão para alterar este período.")
        
        periodo.status = PeriodoPrestacao.StatusPeriodo.ABERTO
        periodo.save()

        registrar_auditoria(
            entidade="PeriodoPrestacao",
            registro_id=periodo.id,
            acao=AuditLog.AcaoAudit.REABRIR,
            request=request,
            condominio=periodo.condominio,
            detalhes=f"Período {periodo.mes_referencia_rotulo} foi reaberto para edição.",
        )
        return Response({"message": "Período reaberto com sucesso."})

    @action(detail=True, methods=["get"], url_path="totais")
    def totais(self, request, pk=None):
        periodo = self.get_object()
        totais = calcular_totais_periodo(periodo)
        return Response(totais)

    @action(detail=True, methods=["get"], url_path="exportar-pdf")
    def exportar_pdf(self, request, pk=None):
        periodo = self.get_object()
        pdf_buffer = exportar_relatorio_pdf(periodo)
        nome_arquivo = f"Prestacao_Contas_{periodo.mes_referencia_rotulo.replace('/', '_')}.pdf"
        response = HttpResponse(pdf_buffer.getvalue(), content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="{nome_arquivo}"'
        return response

    @action(detail=True, methods=["get"], url_path="exportar-excel")
    def exportar_excel(self, request, pk=None):
        periodo = self.get_object()
        excel_buffer = exportar_relatorio_excel(periodo)
        nome_arquivo = f"Prestacao_Contas_{periodo.mes_referencia_rotulo.replace('/', '_')}.xlsx"
        response = HttpResponse(
            excel_buffer.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        response["Content-Disposition"] = f'attachment; filename="{nome_arquivo}"'
        return response

    @action(detail=True, methods=["get", "post"], url_path="enviar-email-condominos")
    def enviar_email_condominos(self, request, pk=None):
        """
        GET: Retorna resumo dos condôminos destinatários com e-mail, nome do anexo PDF e modelo padrão.
        POST: Dispara a prestação de contas resumida em PDF para todos os condôminos do condomínio.
        """
        periodo = self.get_object()
        if request.method.lower() == "get":
            if not can_read_financeiro_gestao(request.user, condominio_id=periodo.condominio_id, request=request):
                raise PermissionDenied("Sem permissão para consultar o envio desta prestação.")
        elif not is_condominio_manager(request.user, condominio_id=periodo.condominio_id, request=request):
            raise PermissionDenied("Apenas gestores podem enviar a prestação de contas.")

        rotulo_barra, rotulo_espaco = extrair_mes_ano_prestacao(periodo)
        nome_arquivo = f"Prestacao_Contas_{rotulo_barra.replace('/', '_')}.pdf"

        if request.method.lower() == "get":
            destinatarios, sem_email = obter_destinatarios_condominos_prestacao(periodo.condominio)
            return Response({
                "periodo_id": periodo.id,
                "condominio_nome": periodo.condominio.nome,
                "mes_ano_barra": rotulo_barra,
                "mes_ano_espaco": rotulo_espaco,
                "nome_arquivo": nome_arquivo,
                "assunto_sugerido": f"PRESTAÇÃO DE CONTAS RESUMIDA - {rotulo_barra}",
                "mensagem_sugerida": (
                    "Boa noite , prezados condôminos.\n"
                    f"Estou encaminhando em anexo a prestação de contas resumida, referente ao mês de  {rotulo_espaco}.\n"
                    "Atenciosamente, Administração"
                ),
                "mensagem_html_sugerida": (
                    "<p>Boa noite , prezados condôminos.</p>"
                    f"<p>Estou encaminhando em anexo a prestação de contas resumida, referente ao mês de  <strong>{rotulo_espaco}</strong>.</p>"
                    "<p>Atenciosamente, Administração</p>"
                ),
                "total_destinatarios": len(destinatarios),
                "total_sem_email": len(sem_email),
                "destinatarios": destinatarios,
            })

        assunto = request.data.get("assunto") or ""
        mensagem = request.data.get("mensagem") or ""
        mensagem_html = request.data.get("mensagem_html") or ""
        resultado = enviar_prestacao_email_condominos(
            periodo,
            assunto=assunto,
            mensagem=mensagem,
            mensagem_html=mensagem_html,
            usuario=request.user,
        )
        if not resultado["sucesso"]:
            return Response(resultado, status=status.HTTP_400_BAD_REQUEST)
        return Response(resultado, status=status.HTTP_200_OK)

    @action(detail=False, methods=["get"], url_path="sindico-ativo")
    def sindico_ativo(self, request):
        """
        Retorna os dados do síndico ativo para o condomínio informado.
        """
        condominio = resolve_request_condominio(
            request,
            condominio_id=request.query_params.get("condominio_id") or request.query_params.get("condominio"),
            allow_body=False,
        )
        if not can_read_financeiro_gestao(request.user, request=request, condominio_id=condominio.id):
            raise PermissionDenied("Sem permissão para consultar este condomínio.")
        condominio_id = condominio.id
        pode_ver_cpf_gestor = is_condominio_manager(request.user, request=request, condominio_id=condominio_id)

        cargos_qs = CargoCondominial.objects.filter(
            condominio_id=condominio_id,
            cargo=CargoCondominial.TipoCargo.SINDICO,
            ativo=True,
        ).select_related("pessoa").order_by("data_inicio", "id")

        sindicos_lista = [
            {
                "id": c.id,
                "pessoa_id": c.pessoa_id,
                "nome": c.pessoa.nome,
                "cpf": (
                    c.pessoa.cpf or ""
                    if pode_ver_cpf_gestor
                    or c.pessoa_id == getattr(request.user, "pessoa_id", None)
                    else ""
                ),
                "cargo": c.get_cargo_display(),
            }
            for c in cargos_qs
            if c.pessoa
        ]

        # Se o usuário logado for um dos síndicos ativos, prioriza o próprio para assinatura padrão
        preferido = None
        if getattr(request.user, "pessoa_id", None):
            preferido = next((s for s in sindicos_lista if s["pessoa_id"] == request.user.pessoa_id), None)
        if not preferido and sindicos_lista:
            preferido = sindicos_lista[0]

        if preferido:
            return Response({
                "nome": preferido["nome"],
                "cpf": preferido["cpf"],
                "cargo": preferido["cargo"],
                "sindicos": sindicos_lista,
            })
        return Response({"nome": "", "cpf": "", "cargo": "", "sindicos": []})

    @action(detail=True, methods=["post"], url_path="gerar-despesas-fixas")
    def gerar_despesas_fixas(self, request, pk=None):
        periodo = self.get_object()
        if not is_condominio_manager(request.user, request=request, condominio_id=periodo.condominio_id):
            raise PermissionDenied("Sem permissão para gerar despesas neste condomínio.")
        if periodo.status != PeriodoPrestacao.StatusPeriodo.ABERTO:
            return Response(
                {"error": "Só é possível gerar despesas para períodos com status ABERTO."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        dt_ref = periodo.mes_referencia or periodo.data_inicio_prestacao
        mes_ref_str = dt_ref.strftime("%m/%Y")

        primeiro_dia_mes_ref = dt_ref.replace(day=1)
        ultimo_dia_mes_ant = primeiro_dia_mes_ref - datetime.timedelta(days=1)
        mes_ant_str = ultimo_dia_mes_ant.strftime("%m/%Y")

        ult_mes_ano_str = f"12/{dt_ref.year}"

        despesas_config = [
            ("PAGTO. SALÁRIO FUNCIONÁRIOS", f"REF. {mes_ant_str} - PAGTO. SALÁRIO FUNCIONÁRIOS", Despesa.CategoriaDespesa.SALARIO),
            ("PAGTO. ANTECIPAÇÃO DE SALÁRIO FUNCIONÁRIOS", f"REF. {mes_ref_str} - PAGTO. ANTECIPAÇÃO DE SALÁRIO FUNCIONÁRIOS", Despesa.CategoriaDespesa.ANTECIPACAO_SALARIO),
            ("PAGTO. SALÁRIO FUNCIONÁRIOS - FÉRIAS", f"REF. {mes_ref_str} - PAGTO. SALÁRIO FUNCIONÁRIOS - FÉRIAS", Despesa.CategoriaDespesa.FERIAS),
            ("PAGTO. ZELADOR DIARISTA", f"REF. {mes_ref_str} - PAGTO. ZELADOR DIARISTA", Despesa.CategoriaDespesa.ZELADOR_DIARISTA),
            ("TRANSPORTE FUNCIONÁRIOS", f"REF. {mes_ref_str} - TRANSPORTE FUNCIONÁRIOS", Despesa.CategoriaDespesa.TRANSPORTE),
            ("REFEIÇÕES FUNCIONÁRIOS", f"REF. {mes_ref_str} - REFEIÇÕES FUNCIONÁRIOS", Despesa.CategoriaDespesa.REFEICAO),
            ("PAGTO. PRIMEIRA PARC. DÉCIMO", f"REF. {ult_mes_ano_str} 13º - PAGTO. PRIMEIRA PARC. DÉCIMO", Despesa.CategoriaDespesa.DECIMO_TERCEIRO),
            ("PAGTO. SEGUNDA PARC. DÉCIMO", f"REF. {ult_mes_ano_str} 13º - PAGTO. SEGUNDA PARC. DÉCIMO", Despesa.CategoriaDespesa.DECIMO_TERCEIRO),
            ("SÍNDICO", f"REF. {mes_ant_str} - SÍNDICO", Despesa.CategoriaDespesa.SINDICO),
            ("GPS", f"REF. {mes_ant_str} - GPS", Despesa.CategoriaDespesa.GPS),
            ("GPS DÉCIMO", f"REF. {ult_mes_ano_str} 13º - GPS DÉCIMO", Despesa.CategoriaDespesa.GPS),
            ("FGTS", f"REF. {mes_ant_str} - FGTS", Despesa.CategoriaDespesa.FGTS),
            ("ENEL", f"REF. {mes_ref_str} - ENEL", Despesa.CategoriaDespesa.ENEL),
            ("CONTABILIDADE / CONTADOR", f"REF. {mes_ref_str} - CONTABILIDADE / CONTADOR", Despesa.CategoriaDespesa.CONTABILIDADE),
            ("SERVIÇO DE COLETA DE RESÍDUOS", f"REF. {mes_ref_str} - SERVIÇO DE COLETA DE RESÍDUOS", Despesa.CategoriaDespesa.COLETA_RESIDUOS),
            ("SERVIÇO DE DEDETIZAÇÃO", f"REF. {mes_ref_str} - SERVIÇO DE DEDETIZAÇÃO", Despesa.CategoriaDespesa.DEDETIZACAO),
        ]

        fornecedores_padrao = {
            "ENEL": "Energia Elétrica",
            
            "GPS": "Receita Federal",
            "GPS DÉCIMO": "Receita Federal",
            "FGTS": "Caixa Econômica Federal",
            "SÍNDICO": periodo.sindico_nome or "Síndico",
        }

        dt_pagto = periodo.data_inicio_prestacao or timezone.now().date()
        criadas = 0

        for chave, descricao_formatada, categoria in despesas_config:
            fornecedor = fornecedores_padrao.get(chave, "")
            obj, created = Despesa.objects.get_or_create(
                periodo=periodo,
                descricao=descricao_formatada,
                defaults={
                    "tipo": Despesa.TipoDespesa.FIXA,
                    "categoria": categoria,
                    "fornecedor": fornecedor,
                    "valor": Decimal("0.00"),
                    "data_pagamento": dt_pagto,
                },
            )
            if created:
                criadas += 1

        registrar_auditoria(
            entidade="PeriodoPrestacao",
            registro_id=periodo.id,
            acao=AuditLog.AcaoAudit.UPDATE,
            request=request,
            condominio=periodo.condominio,
            dados_novos={"periodo_id": periodo.id, "criadas": criadas, "status": periodo.status},
            detalhes=f"{criadas} despesas fixas geradas para o período {periodo.mes_referencia_rotulo}.",
        )
        return Response({
            "message": f"{criadas} despesas fixas geradas com sucesso para {periodo.mes_referencia_rotulo}.",
            "criadas": criadas,
            "total_fixas": periodo.despesas.filter(tipo=Despesa.TipoDespesa.FIXA).count(),
        })

    @action(detail=False, methods=["get"], url_path="saldos-periodo-anterior")
    def saldos_periodo_anterior(self, request):
        """
        Retorna os saldos finais da prestação anterior ao mês de referência informado para o condomínio.
        """
        condominio = resolve_request_condominio(
            request,
            condominio_id=request.query_params.get("condominio") or request.query_params.get("condominio_id"),
            allow_body=False,
        )
        if condominio is None or not can_read_financeiro_gestao(
            request.user, condominio_id=condominio.id, request=request
        ):
            raise PermissionDenied("Sem permissão para consultar os saldos deste condomínio.")
        data_ref_str = request.query_params.get("mes_referencia") or request.query_params.get("data_inicio")
        qs = PeriodoPrestacao.objects.filter(condominio_id=condominio.id)
        if data_ref_str:
            try:
                if len(data_ref_str) == 7:
                    ano, mes = map(int, data_ref_str.split("-"))
                    dt_limite = datetime.date(ano, mes, 1)
                else:
                    dt_limite = datetime.date.fromisoformat(data_ref_str)
                qs = qs.filter(data_inicio_prestacao__lt=dt_limite)
            except (ValueError, TypeError):
                logger.warning("data_ref inválida ignorada: %r", data_ref_str)

        periodo_ant = qs.order_by("-data_inicio_prestacao", "-id").first()
        if not periodo_ant:
            return Response({
                "encontrado": False,
                "mensagem": "Nenhuma prestação anterior encontrada.",
                "saldos_contas": [],
            })

        saldos_contas = []
        saldo_anterior_cc = periodo_ant.saldo_anterior_cc
        saldo_anterior_aplicacao = periodo_ant.saldo_anterior_aplicacao
        saldo_anterior_porquinho = periodo_ant.saldo_anterior_porquinho
        saldos_periodo = list(periodo_ant.saldos_contas.select_related("conta").all())
        for sc in saldos_periodo:
            saldos_contas.append({
                "conta": sc.conta_id,
                "conta_id": sc.conta_id,
                "banco_nome": sc.conta.banco_nome,
                "descricao": sc.conta.descricao,
                "tipo_display": sc.conta.get_tipo_conta_display(),
                "agencia": sc.conta.agencia,
                "conta_num": sc.conta.conta,
                "saldo_anterior": sc.saldo_anterior,
                "saldo_final": sc.saldo_final,
            })
        if saldos_periodo:
            saldo_anterior_cc = sum(
                (Decimal(str(sc.saldo_final)) for sc in saldos_periodo if sc.conta.tipo_conta == "CORRENTE"),
                Decimal("0.00"),
            ).quantize(Decimal("0.01"))
            saldo_anterior_aplicacao = sum(
                (Decimal(str(sc.saldo_final)) for sc in saldos_periodo if sc.conta.tipo_conta == "APLICACAO"),
                Decimal("0.00"),
            ).quantize(Decimal("0.01"))
            saldo_anterior_porquinho = sum(
                (Decimal(str(sc.saldo_final)) for sc in saldos_periodo if sc.conta.tipo_conta in ("RESERVA", "POUPANCA")),
                Decimal("0.00"),
            ).quantize(Decimal("0.01"))

        return Response({
            "encontrado": True,
            "periodo_anterior_id": periodo_ant.id,
            "periodo_anterior_rotulo": periodo_ant.mes_referencia_rotulo,
            "saldo_anterior_cc": saldo_anterior_cc,
            "saldo_anterior_aplicacao": saldo_anterior_aplicacao,
            "saldo_anterior_porquinho": saldo_anterior_porquinho,
            "total_saldo_bancario": periodo_ant.total_saldo_bancario,
            "saldos_contas": saldos_contas,
        })


class ReceitaCotaViewSet(viewsets.ModelViewSet):
    serializer_class = ReceitaCotaSerializer
    permission_classes = [FinanceiroModulePermission]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["periodo", "unidade", "status", "isento", "tipo_lancamento"]
    search_fields = ["unidade__identificador", "descricao", "observacao"]
    ordering_fields = ["numero_ordem", "data_vencimento", "data_pagamento", "valor_pago"]
    ordering = ["numero_ordem"]

    def get_queryset(self):
        conds = get_request_condominios(self.request)
        qs = ReceitaCota.objects.select_related("periodo", "unidade").all()
        if conds is not None:
            qs = qs.filter(Q(periodo__condominio_id__in=conds) | Q(unidade__condominio_id__in=conds))
        return qs

    def perform_create(self, serializer):
        unidade = serializer.validated_data.get("unidade")
        periodo = serializer.validated_data.get("periodo")
        conds = get_request_condominios(self.request)
        unidade_cid = unidade.condominio_id if unidade else None
        periodo_cid = periodo.condominio_id if periodo else None
        if not unidade_cid or (periodo_cid is not None and periodo_cid != unidade_cid):
            raise PermissionDenied("Unidade e período devem pertencer ao mesmo condomínio.")
        if (conds is not None and unidade_cid not in conds) or not is_condominio_manager(
            self.request.user, request=self.request, condominio_id=unidade_cid
        ):
            raise PermissionDenied("Sem permissão para lançar débitos neste condomínio.")
        cota = serializer.save()
        registrar_auditoria(
            entidade="ReceitaCota",
            registro_id=cota.pk,
            acao=AuditLog.AcaoAudit.CREATE,
            request=self.request,
            condominio=_condominio_da_cota(cota),
            dados_novos=_snapshot_cota(cota),
            detalhes="Cota criada.",
        )

    def perform_update(self, serializer):
        cota = self.get_object()
        cid = cota.periodo.condominio_id if cota.periodo_id else cota.unidade.condominio_id
        if not is_condominio_manager(self.request.user, request=self.request, condominio_id=cid):
            raise PermissionDenied("Sem permissão para editar esta cota.")
        if cota.periodo_id and cota.periodo.status in [PeriodoPrestacao.StatusPeriodo.FECHADO, PeriodoPrestacao.StatusPeriodo.PUBLICADO] and not self.request.user.is_superuser:
            raise ValidationError("Não é possível alterar cotas de um período fechado ou publicado.")
        dados_anteriores = _snapshot_cota(serializer.instance)
        cota = serializer.save()
        registrar_auditoria(
            entidade="ReceitaCota",
            registro_id=cota.pk,
            acao=AuditLog.AcaoAudit.UPDATE,
            request=self.request,
            condominio=_condominio_da_cota(cota),
            dados_anteriores=dados_anteriores,
            dados_novos=_snapshot_cota(cota),
            detalhes="Cota atualizada.",
        )

    def perform_destroy(self, instance):
        if instance.periodo_id:
            raise PermissionDenied("Apenas débitos avulsos/multas lançados manualmente podem ser excluídos diretamente.")
        if not is_condominio_manager(self.request.user, request=self.request, condominio_id=instance.unidade.condominio_id):
            raise PermissionDenied("Sem permissão para excluir débitos avulsos.")
        registro_id = instance.pk
        condominio = _condominio_da_cota(instance)
        dados_anteriores = _snapshot_cota(instance)
        instance.delete()
        registrar_auditoria(
            entidade="ReceitaCota",
            registro_id=registro_id,
            acao=AuditLog.AcaoAudit.DELETE,
            request=self.request,
            condominio=condominio,
            dados_anteriores=dados_anteriores,
            detalhes="Cota excluída.",
        )

    @action(detail=True, methods=["post"], url_path="dar-baixa")
    def dar_baixa(self, request, pk=None):
        """
        Dá baixa no pagamento de uma cota individual.
        """
        cota = self.get_object()
        cid = cota.periodo.condominio_id if cota.periodo_id else cota.unidade.condominio_id
        if not is_condominio_manager(request.user, request=request, condominio_id=cid):
            raise PermissionDenied("Sem permissão para baixar esta cota.")
        if cota.periodo_id and cota.periodo.status == PeriodoPrestacao.StatusPeriodo.FECHADO and not request.user.is_superuser:
            return Response({"error": "Período fechado não permite baixa."}, status=status.HTTP_400_BAD_REQUEST)
        if cota.isento:
            return Response({"error": "Cota isenta não permite baixa de pagamento."}, status=status.HTTP_400_BAD_REQUEST)

        data_pgto = request.data.get("data_pagamento") or timezone.now().date()
        cota_val = request.data.get("cota") if request.data.get("cota") is not None else cota.valor_titulo
        valor_pg = request.data.get("valor_pago") if request.data.get("valor_pago") is not None else cota_val

        dados_anteriores = _snapshot_cota(cota)
        cota_decimal = Decimal(str(cota_val))
        valor_decimal = Decimal(str(valor_pg))
        juros = valor_decimal - cota_decimal if valor_decimal > cota_decimal else Decimal("0.00")
        updates = {
            "data_pagamento": data_pgto,
            "cota": cota_decimal,
            "valor_pago": valor_decimal,
            "juros_multa": juros,
            "status": ReceitaCota.StatusCota.PAGO,
            "updated_at": timezone.now(),
        }
        if "observacao" in request.data:
            updates["observacao"] = request.data.get("observacao")
        with transaction.atomic():
            updated = ReceitaCota.objects.filter(pk=cota.pk, isento=False).exclude(
                status=ReceitaCota.StatusCota.PAGO
            ).update(**updates)
            if updated != 1:
                return Response({"detail": "Cota já foi baixada ou está isenta.", "error": "Cota já foi baixada ou está isenta."}, status=status.HTTP_409_CONFLICT)
        cota.refresh_from_db()
        registrar_auditoria(
            entidade="ReceitaCota",
            registro_id=cota.pk,
            acao=AuditLog.AcaoAudit.UPDATE,
            request=request,
            condominio=_condominio_da_cota(cota),
            dados_anteriores=dados_anteriores,
            dados_novos=_snapshot_cota(cota),
            detalhes="Baixa de pagamento registrada.",
        )
        return Response(self.get_serializer(cota).data)

    @action(detail=True, methods=["post"], url_path="remover-baixa")
    def remover_baixa(self, request, pk=None):
        """
        Remove / estorna a baixa de uma cota individual.
        """
        cota = self.get_object()
        cid = cota.periodo.condominio_id if cota.periodo_id else cota.unidade.condominio_id
        if not is_condominio_manager(request.user, request=request, condominio_id=cid):
            raise PermissionDenied("Sem permissão para estornar esta cota.")
        if cota.periodo_id and cota.periodo.status == PeriodoPrestacao.StatusPeriodo.FECHADO and not request.user.is_superuser:
            return Response({"error": "Período fechado não permite remoção de baixa."}, status=status.HTTP_400_BAD_REQUEST)

        dados_anteriores = _snapshot_cota(cota)
        novo_status = ReceitaCota.StatusCota.ISENTO if cota.isento else ReceitaCota.StatusCota.PENDENTE
        with transaction.atomic():
            updated = ReceitaCota.objects.filter(pk=cota.pk, status=ReceitaCota.StatusCota.PAGO).update(
                data_pagamento=None, cota=None, valor_pago=None, juros_multa=Decimal("0.00"),
                status=novo_status, updated_at=timezone.now(),
            )
            if updated != 1:
                return Response({"detail": "Cota não possui baixa ativa para estorno.", "error": "Cota não possui baixa ativa para estorno."}, status=status.HTTP_409_CONFLICT)

        cota.refresh_from_db()
        registrar_auditoria(
            entidade="ReceitaCota",
            registro_id=cota.pk,
            acao=AuditLog.AcaoAudit.UPDATE,
            request=request,
            condominio=_condominio_da_cota(cota),
            dados_anteriores=dados_anteriores,
            dados_novos=_snapshot_cota(cota),
            detalhes="Baixa de pagamento removida.",
        )
        return Response(self.get_serializer(cota).data)

    @action(detail=False, methods=["post"], url_path="marcar-em-massa")
    def marcar_em_massa(self, request):
        """Marca múltiplas cotas como pagas ou remove baixas de forma otimista."""
        cota_ids = request.data.get("cota_ids", [])
        acao = request.data.get("acao", "BAIXAR")
        data_pagamento = request.data.get("data_pagamento") or timezone.now().date()
        if not cota_ids:
            return Response({"error": "Nenhuma cota informada."}, status=status.HTTP_400_BAD_REQUEST)

        cotas = list(self.get_queryset().filter(id__in=cota_ids).select_related("periodo", "unidade"))
        if len(cotas) != len(set(cota_ids)):
            raise PermissionDenied("Uma ou mais cotas não pertencem ao escopo autorizado.")
        condominio_ids = {
            c.periodo.condominio_id if c.periodo_id else c.unidade.condominio_id for c in cotas
        }
        if any(not is_condominio_manager(request.user, request=request, condominio_id=cid) for cid in condominio_ids):
            raise PermissionDenied("Sem permissão para alterar cotas de um ou mais condomínios.")

        elegiveis = 0
        atualizadas = 0
        condominios_por_id = {}
        ids_por_condominio = {}
        atualizadas_por_condominio = {}
        for c in cotas:
            cond = _condominio_da_cota(c)
            condominios_por_id[cond.id] = cond
            ids_por_condominio.setdefault(cond.id, []).append(c.id)
            atualizadas_por_condominio.setdefault(cond.id, 0)
        with transaction.atomic():
            for c in cotas:
                if c.isento or (c.periodo_id and c.periodo.status in [PeriodoPrestacao.StatusPeriodo.FECHADO, PeriodoPrestacao.StatusPeriodo.PUBLICADO] and not request.user.is_superuser):
                    continue
                elegiveis += 1
                if acao == "REMOVER_BAIXA":
                    novos = {
                        "data_pagamento": None, "cota": None, "valor_pago": None,
                        "juros_multa": Decimal("0.00"),
                        "status": ReceitaCota.StatusCota.ISENTO if c.isento else ReceitaCota.StatusCota.PENDENTE,
                    }
                    qs = ReceitaCota.objects.filter(pk=c.pk, status=ReceitaCota.StatusCota.PAGO)
                else:
                    novos = {
                        "data_pagamento": data_pagamento, "cota": F("valor_titulo"),
                        "valor_pago": F("valor_titulo"), "juros_multa": Decimal("0.00"),
                        "status": ReceitaCota.StatusCota.PAGO,
                    }
                    qs = ReceitaCota.objects.filter(pk=c.pk, isento=False).exclude(status=ReceitaCota.StatusCota.PAGO)
                qtd = qs.update(**novos, updated_at=timezone.now())
                atualizadas += qtd
                cid_cota = c.periodo.condominio_id if c.periodo_id else c.unidade.condominio_id
                atualizadas_por_condominio[cid_cota] = atualizadas_por_condominio.get(cid_cota, 0) + qtd

        ignoradas_conflito = elegiveis - atualizadas
        if elegiveis and atualizadas == 0:
            return Response({"detail": "Conflito ao atualizar as cotas.", "error": "Conflito ao atualizar as cotas."}, status=status.HTTP_409_CONFLICT)
        for cond_id, cond in condominios_por_id.items():
            registrar_auditoria(
                entidade="ReceitaCota",
                registro_id=",".join(str(i) for i in ids_por_condominio.get(cond_id, [])),
                acao=AuditLog.AcaoAudit.UPDATE,
                request=request,
                condominio=cond,
                dados_novos={
                    "acao": acao,
                    "cota_ids": ids_por_condominio.get(cond_id, []),
                    "atualizadas": atualizadas_por_condominio.get(cond_id, 0),
                    "data_pagamento": data_pagamento,
                },
                detalhes=f"Ação em massa '{acao}' aplicada a {atualizadas_por_condominio.get(cond_id, 0)} cotas.",
            )
        msg = f"{atualizadas} cotas baixadas com sucesso." if acao != "REMOVER_BAIXA" else f"Baixa removida de {atualizadas} cotas."
        return Response({"message": msg, "atualizadas": atualizadas, "ignoradas_conflito": ignoradas_conflito})


class ReceitaExtraViewSet(viewsets.ModelViewSet):
    serializer_class = ReceitaExtraSerializer
    permission_classes = [FinanceiroModulePermission]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["periodo", "tipo"]
    search_fields = ["descricao", "observacao"]
    ordering_fields = ["data", "valor"]
    ordering = ["data"]

    def get_queryset(self):
        conds = get_request_condominios(self.request)
        qs = ReceitaExtra.objects.select_related("periodo", "unidade").all()
        if conds is not None:
            qs = qs.filter(periodo__condominio_id__in=conds)
        if not can_read_financeiro_gestao(self.request.user, request=self.request):
            qs = qs.filter(periodo__status=PeriodoPrestacao.StatusPeriodo.PUBLICADO)
        return qs

    def _validar_periodo_escrita(self, periodo, unidade=None):
        conds = get_request_condominios(self.request)
        cid = periodo.condominio_id
        if (conds is not None and cid not in conds) or not is_condominio_manager(self.request.user, request=self.request, condominio_id=cid):
            raise PermissionDenied("Sem permissão para este condomínio.")
        if unidade is not None and unidade.condominio_id != cid:
            raise PermissionDenied("A unidade deve pertencer ao mesmo condomínio do período.")
        if periodo.status != PeriodoPrestacao.StatusPeriodo.ABERTO and not self.request.user.is_superuser:
            raise ValidationError("Somente períodos abertos podem ser alterados.")

    def perform_create(self, serializer):
        periodo = serializer.validated_data["periodo"]
        self._validar_periodo_escrita(periodo, serializer.validated_data.get("unidade"))
        receita = serializer.save()
        registrar_auditoria(
            entidade="ReceitaExtra",
            registro_id=receita.pk,
            acao=AuditLog.AcaoAudit.CREATE,
            request=self.request,
            condominio=receita.periodo.condominio,
            dados_novos=_snapshot_receita_extra(receita),
            detalhes="Receita extra criada.",
        )

    def perform_update(self, serializer):
        periodo = serializer.validated_data.get("periodo", serializer.instance.periodo)
        self._validar_periodo_escrita(periodo, serializer.validated_data.get("unidade", serializer.instance.unidade))
        dados_anteriores = _snapshot_receita_extra(serializer.instance)
        receita = serializer.save()
        registrar_auditoria(
            entidade="ReceitaExtra",
            registro_id=receita.pk,
            acao=AuditLog.AcaoAudit.UPDATE,
            request=self.request,
            condominio=receita.periodo.condominio,
            dados_anteriores=dados_anteriores,
            dados_novos=_snapshot_receita_extra(receita),
            detalhes="Receita extra atualizada.",
        )

    def perform_destroy(self, instance):
        self._validar_periodo_escrita(instance.periodo, instance.unidade)
        registro_id = instance.pk
        condominio = instance.periodo.condominio
        dados_anteriores = _snapshot_receita_extra(instance)
        instance.delete()
        registrar_auditoria(
            entidade="ReceitaExtra",
            registro_id=registro_id,
            acao=AuditLog.AcaoAudit.DELETE,
            request=self.request,
            condominio=condominio,
            dados_anteriores=dados_anteriores,
            detalhes="Receita extra excluída.",
        )


class DespesaViewSet(viewsets.ModelViewSet):
    serializer_class = DespesaSerializer
    permission_classes = [FinanceiroModulePermission]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["periodo", "tipo", "categoria"]
    search_fields = ["descricao", "fornecedor", "numero_documento"]
    ordering_fields = ["data_pagamento", "valor", "tipo"]
    ordering = ["tipo", "data_pagamento"]

    def get_queryset(self):
        conds = get_request_condominios(self.request)
        qs = Despesa.objects.select_related("periodo").all()
        if conds is not None:
            qs = qs.filter(periodo__condominio_id__in=conds)

        # Gestão e conselho veem todos os períodos autorizados; demais perfis veem publicados.
        if conds is not None:
            readable_ids = [
                cid for cid in qs.values_list("periodo__condominio_id", flat=True).distinct()
                if can_read_financeiro_gestao(self.request.user, request=self.request, condominio_id=cid)
            ]
            qs = qs.filter(
                Q(periodo__condominio_id__in=readable_ids)
                | Q(periodo__status=PeriodoPrestacao.StatusPeriodo.PUBLICADO)
            )
        return qs

    def _validar_escrita(self, periodo):
        conds = get_request_condominios(self.request)
        cid = periodo.condominio_id
        if (conds is not None and cid not in conds) or not is_condominio_manager(
            self.request.user, request=self.request, condominio_id=cid
        ):
            raise PermissionDenied("Sem permissão para gerenciar despesas deste condomínio.")
        if periodo.status in (PeriodoPrestacao.StatusPeriodo.FECHADO, PeriodoPrestacao.StatusPeriodo.PUBLICADO):
            raise ConflitoEstadoFinanceiroError("Não é permitido alterar despesas de um período fechado ou publicado.")

    def perform_create(self, serializer):
        self._validar_escrita(serializer.validated_data["periodo"])
        despesa = serializer.save()
        registrar_auditoria(
            entidade="Despesa",
            registro_id=despesa.pk,
            acao=AuditLog.AcaoAudit.CREATE,
            request=self.request,
            condominio=despesa.periodo.condominio,
            dados_novos=_snapshot_despesa(despesa),
            detalhes="Despesa criada.",
        )

    def perform_update(self, serializer):
        periodo = serializer.validated_data.get("periodo", serializer.instance.periodo)
        self._validar_escrita(periodo)
        dados_anteriores = _snapshot_despesa(serializer.instance)
        despesa = serializer.save()
        registrar_auditoria(
            entidade="Despesa",
            registro_id=despesa.pk,
            acao=AuditLog.AcaoAudit.UPDATE,
            request=self.request,
            condominio=despesa.periodo.condominio,
            dados_anteriores=dados_anteriores,
            dados_novos=_snapshot_despesa(despesa),
            detalhes="Despesa atualizada.",
        )

    def perform_destroy(self, instance):
        self._validar_escrita(instance.periodo)
        registro_id = instance.pk
        condominio = instance.periodo.condominio
        dados_anteriores = _snapshot_despesa(instance)
        instance.delete()
        registrar_auditoria(
            entidade="Despesa",
            registro_id=registro_id,
            acao=AuditLog.AcaoAudit.DELETE,
            request=self.request,
            condominio=condominio,
            dados_anteriores=dados_anteriores,
            detalhes="Despesa excluída.",
        )


class DashboardFinanceiroView(APIView):
    permission_classes = [FinanceiroModulePermission]

    @extend_schema(
        summary="Dashboard financeiro consolidado dos condomínios acessíveis",
        responses={
            200: inline_serializer(
                name="DashboardFinanceiroResponse",
                fields={
                    "periodo_atual": serializers.DictField(allow_null=True),
                    "historico_grafico": serializers.ListField(
                        child=serializers.DictField()
                    ),
                    "total_periodos": serializers.IntegerField(),
                },
            ),
        },
    )
    def get(self, request):
        if not can_read_financeiro_gestao(request.user, request=request):
            raise PermissionDenied("Sem permissão para acessar o dashboard financeiro.")
        conds = get_request_condominios(request)
        periodos_qs = PeriodoPrestacao.objects.all()
        if conds is not None:
            periodos_qs = periodos_qs.filter(condominio_id__in=conds)

        periodos_qs = periodos_qs.prefetch_related(Prefetch("saldos_contas", queryset=PeriodoSaldoConta.objects.select_related("conta"))).annotate(
            qtd_cotas_unidades_ann=Count("cotas"), qtd_cotas_total_ann=Count("cotas", filter=Q(cotas__isento=False)),
            qtd_cotas_pagas_ann=Count("cotas", filter=Q(cotas__data_pagamento__isnull=False, cotas__isento=False)),
            qtd_cotas_pendentes_ann=Count("cotas", filter=Q(cotas__data_pagamento__isnull=True, cotas__isento=False)),
            qtd_cotas_isentas_ann=Count("cotas", filter=Q(cotas__isento=True)),
        )
        periodos_dashboard = list(periodos_qs.order_by("-data_inicio_prestacao"))
        totais_map = calcular_totais_periodos_em_lote(periodos_dashboard)
        ultimo_periodo = periodos_dashboard[0] if periodos_dashboard else None

        metricas_atual = None
        if ultimo_periodo:
            metricas_atual = {
                "periodo_id": ultimo_periodo.id,
                "rotulo": ultimo_periodo.mes_referencia_rotulo,
                "status": ultimo_periodo.status,
                "totais": totais_map[ultimo_periodo.id],
                "cotas_pendentes": ultimo_periodo.qtd_cotas_pendentes_ann,
                "cotas_pagas": ultimo_periodo.qtd_cotas_pagas_ann,
                "cotas_isentas": ultimo_periodo.qtd_cotas_isentas_ann,
                "cotas_total": ultimo_periodo.qtd_cotas_total_ann,
                "unidades_total": ultimo_periodo.qtd_cotas_unidades_ann,
                "despesas_sem_comprovante": ultimo_periodo.despesas.filter(comprovante="").count()
            }

        # Histórico dos últimos 6 períodos para gráficos
        historico = []
        for p in periodos_dashboard[:6]:
            t = totais_map[p.id]
            historico.append({
                "periodo_id": p.id,
                "rotulo": p.mes_referencia_rotulo,
                "receitas": float(t["total_receitas"]),
                "despesas": float(t["total_despesas"]),
                "saldo_mes": float(t["saldo_mes"]),
                "status": p.status,
            })
        historico.reverse()

        return Response({
            "periodo_atual": metricas_atual,
            "historico_grafico": historico,
            "total_periodos": periodos_qs.count()
        })


class AreaMoradorPrestacaoView(APIView):
    """
    Endpoint específico para condôminos:
    - Retorna prestações publicadas do condomínio do morador
    - Retorna histórico das cotas da(s) unidade(s) vinculada(s) ao morador logado
    """

    @extend_schema(
        summary="Prestações publicadas e cotas do morador autenticado",
        parameters=[
            OpenApiParameter(
                name="condominio",
                type=OpenApiTypes.INT,
                location=OpenApiParameter.QUERY,
                required=False,
                description="ID do condomínio para filtrar as prestações e cotas.",
            ),
            OpenApiParameter(
                name="X-Condominio-Id",
                type=OpenApiTypes.INT,
                location=OpenApiParameter.HEADER,
                required=False,
                description="ID do condomínio via cabeçalho (alternativa ao parâmetro de query).",
            ),
        ],
        responses={
            200: inline_serializer(
                name="AreaMoradorPrestacaoResponse",
                fields={
                    "prestacoes_publicadas": serializers.ListField(
                        child=serializers.DictField()
                    ),
                    "minhas_cotas": serializers.ListField(
                        child=serializers.DictField()
                    ),
                    "minhas_unidades": serializers.ListField(
                        child=serializers.DictField()
                    ),
                },
            ),
            401: inline_serializer(
                name="AreaMoradorUnauthorizedResponse",
                fields={"error": serializers.CharField()},
            ),
        },
    )
    def get(self, request):
        user = request.user
        if not user.is_authenticated:
            return Response({"error": "Não autenticado"}, status=status.HTTP_401_UNAUTHORIZED)

        conds = get_request_condominios(request)
        cond_param = request.headers.get("X-Condominio-Id") or request.query_params.get("condominio")
        if cond_param:
            try:
                cid_param = int(cond_param)
            except (ValueError, TypeError):
                raise ValidationError({"condominio": "Condomínio inválido."})
            if conds is not None and cid_param not in conds and not user.is_superuser:
                raise PermissionDenied("Condomínio fora do escopo autorizado.")
        is_inquilino_restrito = _bloqueia_inquilino_prestacao(request)

        # Encontra as unidades da pessoa logada no condomínio ativo
        unidades_ids = []
        if hasattr(user, "pessoa") and user.pessoa:
            v_qs = user.pessoa.vinculos_unidade.filter(data_fim__isnull=True)
            if cond_param:
                try:
                    cid = int(cond_param)
                    v_qs = v_qs.filter(unidade__condominio_id=cid)
                except (ValueError, TypeError):
                    logger.debug("cond_param inválido ignorado: %r", cond_param)
            unidades_ids = list(v_qs.values_list("unidade_id", flat=True))

        lista_prestas = []
        if not is_inquilino_restrito:
            periodos_publicados = PeriodoPrestacao.objects.filter(
                status=PeriodoPrestacao.StatusPeriodo.PUBLICADO
            ).select_related("condominio").prefetch_related(
                Prefetch("saldos_contas", queryset=PeriodoSaldoConta.objects.select_related("conta"))
            ).annotate(
                qtd_cotas_unidades_ann=Count("cotas"), qtd_cotas_total_ann=Count("cotas", filter=Q(cotas__isento=False)),
                qtd_cotas_pagas_ann=Count("cotas", filter=Q(cotas__data_pagamento__isnull=False, cotas__isento=False)),
                qtd_cotas_pendentes_ann=Count("cotas", filter=Q(cotas__data_pagamento__isnull=True, cotas__isento=False)),
                qtd_cotas_isentas_ann=Count("cotas", filter=Q(cotas__isento=True)),
            )

            if cond_param:
                try:
                    cid = int(cond_param)
                    if user.is_superuser or conds is None or cid in conds:
                        periodos_publicados = periodos_publicados.filter(condominio_id=cid)
                    elif conds is not None:
                        periodos_publicados = periodos_publicados.filter(condominio_id__in=conds)
                except (ValueError, TypeError):
                    if conds is not None:
                        periodos_publicados = periodos_publicados.filter(condominio_id__in=conds)
            elif conds is not None:
                periodos_publicados = periodos_publicados.filter(condominio_id__in=conds)

            periodos_publicados = list(periodos_publicados.order_by("-data_inicio_prestacao"))
            totais_map = calcular_totais_periodos_em_lote(periodos_publicados)
            for p in periodos_publicados:
                t = totais_map[p.id]
                lista_prestas.append({
                    "id": p.id,
                    "condominio_id": p.condominio.id,
                    "condominio_nome": p.condominio.nome,
                    "mes_referencia_rotulo": p.mes_referencia_rotulo,
                    "status": p.status,
                    "data_inicio": p.data_inicio_prestacao,
                    "data_fim": p.data_fim_prestacao,
                    "data_vencimento": p.data_vencimento,
                    "data_publicacao": p.publicado_em,
                    "sindico_nome": p.sindico_nome,
                    "valor_cota_padrao": float(p.valor_cota_padrao),
                    "cota_extra": float(p.cota_extra) if p.cota_extra else None,
                    "valor_cota_total": float(p.valor_cota_total),
                    "total_receitas": float(t["total_receitas"]),
                    "total_cotas_regulares": float(t["total_cotas_regulares"]),
                    "total_receitas_extras": float(t["total_receitas_extras"]),
                    "total_despesas": float(t["total_despesas"]),
                    "total_despesas_fixas": float(t["total_despesas_fixas"]),
                    "total_despesas_variaveis": float(t["total_despesas_variaveis"]),
                    "saldo_mes": float(t["saldo_mes"]),
                    "total_saldo_bancario": float(t["total_saldo_bancario"]),
                    "diferenca_saldo": float(t["diferenca_saldo"]),
                    "cotas_pagas": p.qtd_cotas_pagas_ann,
                    "cotas_pendentes": p.qtd_cotas_pendentes_ann,
                    "cotas_isentas": p.qtd_cotas_isentas_ann,
                    "cotas_total": p.qtd_cotas_total_ann,
                    "unidades_total": p.qtd_cotas_unidades_ann,
                })

        # Cotas do morador (apenas das unidades vinculadas ao usuário logado e de períodos PUBLICADOS)
        minhas_cotas = []
        minhas_unidades = []
        if unidades_ids:
            from core.models import Unidade
            unidades_qs = Unidade.objects.filter(id__in=unidades_ids).order_by("identificador")
            minhas_unidades = [
                {"id": u.id, "identificador": u.identificador, "bloco": u.bloco_torre or ""}
                for u in unidades_qs
            ]

            cotas_qs = ReceitaCota.objects.filter(
                unidade_id__in=unidades_ids,
            ).filter(
                Q(periodo__status=PeriodoPrestacao.StatusPeriodo.PUBLICADO)
                | Q(periodo__isnull=True)
            )
            if cond_param:
                try:
                    cid = int(cond_param)
                    cotas_qs = cotas_qs.filter(unidade__condominio_id=cid)
                except (ValueError, TypeError):
                    logger.debug("cond_param inválido ignorado: %r", cond_param)

            cotas_qs = cotas_qs.select_related("periodo", "unidade").order_by(
                "-data_vencimento", "unidade__identificador"
            )

            for c in cotas_qs:
                minhas_cotas.append({
                    "id": c.id,
                    "unidade_id": c.unidade_id,
                    "unidade": c.unidade.identificador,
                    "periodo_id": c.periodo_id,
                    "periodo_rotulo": c.rotulo_referencia,
                    "tipo_lancamento": c.tipo_lancamento,
                    "tipo_lancamento_display": c.get_tipo_lancamento_display(),
                    "data_vencimento": c.data_vencimento,
                    "valor_titulo": c.valor_titulo,
                    "data_pagamento": c.data_pagamento,
                    "valor_pago": c.valor_pago,
                    "isento": c.isento,
                    "status": "ISENTO" if c.isento else ("PAGO" if c.data_pagamento else "PENDENTE"),
                    "observacao": c.observacao,
                })

        return Response({
            "prestacoes_publicadas": lista_prestas,
            "minhas_cotas": minhas_cotas,
            "minhas_unidades": minhas_unidades,
        })
