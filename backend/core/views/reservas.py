"""Views e helpers de reserva de espacos comuns."""

import logging
import sys

from django.core.mail import EmailMessage
from django.db.models import Q
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.response import Response

from ..integrations import unidade_possui_inadimplencia
from ..models import BloqueioEspaco, Condominio, EspacoComum, ReservaEspaco, Unidade
from ..permissions import (
    get_request_condominios,
    get_user_profiles,
    has_sindico_full_access,
)
from ..serializers import (
    BloqueioEspacoSerializer,
    EspacoComumSerializer,
    ReservaEspacoSerializer,
)

logger = logging.getLogger(__name__)


def _obter_conexao_email_condominio(condominio):
    views_pkg = sys.modules.get("core.views")
    fn = getattr(views_pkg, "obter_conexao_email_condominio", None)
    if fn is None:
        from core.email_utils import obter_conexao_email_condominio as fn
    return fn(condominio)


# ---------------------------------------------------------------------------
# Helpers e ViewSets: Reserva de Espaços Comuns (Deck)
# ---------------------------------------------------------------------------
def _turnos_conflitantes(turno: str):
    """
    Retorna a lista de turnos que entram em conflito com o turno informado.
    - DIA_INTEIRO conflita com qualquer turno no mesmo dia.
    - DIURNO conflita com DIA_INTEIRO e DIURNO.
    - NOTURNO conflita com DIA_INTEIRO e NOTURNO.
    """
    if turno == ReservaEspaco.TurnoReserva.DIURNO:
        return [ReservaEspaco.TurnoReserva.DIA_INTEIRO, ReservaEspaco.TurnoReserva.DIURNO]
    if turno == ReservaEspaco.TurnoReserva.NOTURNO:
        return [ReservaEspaco.TurnoReserva.DIA_INTEIRO, ReservaEspaco.TurnoReserva.NOTURNO]
    return [
        ReservaEspaco.TurnoReserva.DIA_INTEIRO,
        ReservaEspaco.TurnoReserva.DIURNO,
        ReservaEspaco.TurnoReserva.NOTURNO,
    ]


def _usuario_eh_gestor(user, request, condominio_id=None) -> bool:
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    profiles = get_user_profiles(user, request=request, condominio_id=condominio_id)
    return any(p in profiles for p in ["SINDICO", "SUBSINDICO"])


def _unidades_ativas_usuario(user, condominio_id=None):
    if not user or not user.is_authenticated or not getattr(user, "pessoa", None):
        return Unidade.objects.none()
    qs = Unidade.objects.filter(
        vinculos__pessoa=user.pessoa,
        vinculos__data_fim__isnull=True,
    )
    if condominio_id:
        qs = qs.filter(condominio_id=condominio_id)
    return qs.distinct()


def _unidade_possui_inadimplencia(unidade) -> bool:
    return unidade_possui_inadimplencia(unidade)


def _enviar_notificacao_reserva(reserva: ReservaEspaco, evento: str, detalhe_extra: str = ""):
    """
    Envia e-mail informativo ao morador responsável sobre confirmação,
    solicitação pendente, reagendamento, aprovação/recusa ou cancelamento.
    """
    destinatarios = []
    if reserva.pessoa_responsavel and reserva.pessoa_responsavel.email:
        destinatarios.append(reserva.pessoa_responsavel.email)
    if reserva.solicitante and reserva.solicitante.email and reserva.solicitante.email not in destinatarios:
        destinatarios.append(reserva.solicitante.email)

    if not destinatarios:
        return

    data_fmt = reserva.data_reserva.strftime("%d/%m/%Y") if reserva.data_reserva else ""
    turno_lbl = reserva.get_turno_display()
    espaco_nome = reserva.espaco.nome
    condo_nome = reserva.condominio.nome
    unidade_lbl = reserva.unidade.identificador
    if reserva.unidade.bloco_torre:
        unidade_lbl = f"{unidade_lbl} ({reserva.unidade.bloco_torre})"

    titulos = {
        "CRIADA": f"Reserva Confirmada: {espaco_nome} em {data_fmt}",
        "PENDENTE": f"Solicitação de Reserva Recebida: {espaco_nome} em {data_fmt}",
        "REAGENDADA": f"Reserva Reagendada: {espaco_nome} para {data_fmt}",
        "APROVADA": f"Reserva Aprovada: {espaco_nome} em {data_fmt}",
        "RECUSADA": f"Reserva Não Aprovada: {espaco_nome} em {data_fmt}",
        "CANCELADA": f"Reserva Cancelada: {espaco_nome} ({data_fmt})",
    }
    assunto = f"[{condo_nome}] {titulos.get(evento, f'Atualização de Reserva - {espaco_nome}')}"

    nome_morador = (
        reserva.pessoa_responsavel.nome
        if reserva.pessoa_responsavel
        else (reserva.solicitante.get_full_name() or reserva.solicitante.username if reserva.solicitante else "Morador(a)")
    )

    linhas = [
        f"Olá, {nome_morador}!",
        "",
        f"Informamos uma atualização referente à reserva do espaço '{espaco_nome}' no {condo_nome}:",
        "",
        f"• Espaço: {espaco_nome}",
        f"• Unidade: {unidade_lbl}",
        f"• Data: {data_fmt} ({turno_lbl})",
        f"• Status Atual: {reserva.get_status_display()}",
    ]
    if reserva.data_anterior and evento == "REAGENDADA":
        linhas.append(f"• Data Anterior Liberada: {reserva.data_anterior.strftime('%d/%m/%Y')}")
    if reserva.valor_taxa and reserva.valor_taxa > 0:
        linhas.append(f"• Taxa de Reserva: R$ {reserva.valor_taxa:.2f}")
    if detalhe_extra:
        linhas.extend(["", f"Observação / Motivo: {detalhe_extra}"])

    linhas.extend([
        "",
        "Você pode consultar o calendário atualizado a qualquer momento no portal CondoGestão.",
        "",
        f"Atenciosamente,\nAdministração - {condo_nome}",
    ])

    try:
        connection, remetente, reply_to, _origem = _obter_conexao_email_condominio(reserva.condominio)
        EmailMessage(
            subject=assunto,
            body="\n".join(linhas),
            from_email=remetente,
            to=destinatarios,
            reply_to=reply_to,
            connection=connection,
        ).send(fail_silently=False)
    except Exception:
        logger.warning("Falha ao enviar e-mail da reserva %s", reserva.id, exc_info=True)


class EspacoComumPermission(permissions.BasePermission):
    """
    Qualquer usuário autenticado do condomínio visualiza os espaços (Deck, etc.).
    Criação e edição das regras do espaço: Síndico e Subsíndico.
    Exclusão: Síndico ou Superusuário.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        if request.user.is_superuser:
            return True
        profiles = get_user_profiles(request.user, request=request)
        if request.method == "DELETE":
            return has_sindico_full_access(request.user, request=request)
        return any(p in profiles for p in ["SINDICO", "SUBSINDICO"])


class EspacoComumViewSet(viewsets.ModelViewSet):
    serializer_class = EspacoComumSerializer
    permission_classes = [EspacoComumPermission]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["condominio", "ativo"]
    search_fields = ["nome", "descricao"]
    ordering_fields = ["nome", "created_at"]

    def _garantir_deck_padrao(self, condominios_ids):
        """
        Garante que cada condomínio ativo consultado já possua o 'Deck' criado
        automaticamente na primeira abertura da tela, facilitando a operação imediata.
        """
        if condominios_ids is None:
            condos = Condominio.objects.filter(ativo=True)
        elif condominios_ids:
            condos = Condominio.objects.filter(id__in=condominios_ids, ativo=True)
        else:
            return

        for condo in condos:
            if not EspacoComum.objects.filter(condominio=condo).exists():
                EspacoComum.objects.create(
                    condominio=condo,
                    nome="Deck & Churrasqueira",
                    descricao="Espaço gourmet de convivência para eventos e confraternizações dos moradores.",
                    capacidade_pessoas=40,
                )

    def get_queryset(self):
        allowed_condos = get_request_condominios(self.request)
        self._garantir_deck_padrao(allowed_condos)

        qs = EspacoComum.objects.select_related("condominio").all()
        if allowed_condos is not None:
            qs = qs.filter(condominio_id__in=allowed_condos)

        if not _usuario_eh_gestor(self.request.user, self.request):
            qs = qs.filter(ativo=True)
        return qs

    def perform_create(self, serializer):
        allowed_condos = get_request_condominios(self.request)
        condominio = serializer.validated_data.get("condominio")
        if allowed_condos is not None and condominio.id not in allowed_condos:
            raise PermissionDenied("Você não tem permissão para criar espaços neste condomínio.")
        serializer.save()


class BloqueioEspacoPermission(permissions.BasePermission):
    """
    Todos os usuários autenticados do condomínio visualizam os dias bloqueados no calendário.
    Criar, editar ou remover bloqueios (manutenção/limpeza/eventos): Síndico e Subsíndico.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return _usuario_eh_gestor(request.user, request)


class BloqueioEspacoViewSet(viewsets.ModelViewSet):
    serializer_class = BloqueioEspacoSerializer
    permission_classes = [BloqueioEspacoPermission]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["condominio", "espaco", "data_bloqueio", "turno"]
    search_fields = ["motivo", "espaco__nome"]
    ordering_fields = ["data_bloqueio", "created_at"]

    def get_queryset(self):
        qs = BloqueioEspaco.objects.select_related("condominio", "espaco", "criado_por", "criado_por__pessoa").all()
        allowed_condos = get_request_condominios(self.request)
        if allowed_condos is not None:
            qs = qs.filter(condominio_id__in=allowed_condos)

        mes = self.request.query_params.get("mes")  # Formato YYYY-MM
        if mes and "-" in mes:
            try:
                ano_str, mes_str = mes.split("-", 1)
                qs = qs.filter(data_bloqueio__year=int(ano_str), data_bloqueio__month=int(mes_str))
            except (ValueError, TypeError):
                logger.debug("Filtro mes inválido ignorado: %r", mes)
        return qs

    def perform_create(self, serializer):
        from django.db import transaction

        espaco = serializer.validated_data["espaco"]
        data_bloqueio = serializer.validated_data["data_bloqueio"]
        turno = serializer.validated_data.get("turno") or ReservaEspaco.TurnoReserva.DIA_INTEIRO
        allowed_condos = get_request_condominios(self.request)
        if allowed_condos is not None and espaco.condominio_id not in allowed_condos:
            raise PermissionDenied("Sem permissão para bloquear datas neste condomínio.")

        if not espaco.permite_turnos:
            turno = ReservaEspaco.TurnoReserva.DIA_INTEIRO

        with transaction.atomic():
            conflitos_turnos = _turnos_conflitantes(turno)
            if BloqueioEspaco.objects.filter(
                espaco=espaco,
                data_bloqueio=data_bloqueio,
                turno__in=conflitos_turnos,
            ).exists():
                raise ValidationError({"data_bloqueio": "Esta data/turno já possui um bloqueio ativo."})

            reserva_ativa = ReservaEspaco.objects.filter(
                espaco=espaco,
                data_reserva=data_bloqueio,
                turno__in=conflitos_turnos,
                status__in=[ReservaEspaco.StatusReserva.CONFIRMADA, ReservaEspaco.StatusReserva.PENDENTE],
            ).select_related("unidade").first()
            if reserva_ativa:
                raise ValidationError(
                    {
                        "data_bloqueio": (
                            f"Existe uma reserva ativa da unidade {reserva_ativa.unidade.identificador} nesta data. "
                            f"Reagende ou cancele a reserva antes de bloquear o dia."
                        )
                    }
                )

            serializer.save(
                condominio=espaco.condominio,
                turno=turno,
                criado_por=self.request.user,
            )


class ReservaEspacoViewSet(viewsets.ModelViewSet):
    """
    Calendário compartilhado e gestão completa de reservas do Deck / Áreas Comuns:
    - Todos os perfis do condomínio visualizam o calendário de ocupação (com privacidade para vizinhos).
    - Morador (CONDOMINO) e Inquilino (INQUILINO) podem reservar para sua unidade, reagendar e cancelar dentro das regras do espaço.
    - Síndico e Subsíndico têm controle geral: reservam para qualquer unidade, aprovam/recusam,
      reagendam ou cancelam a qualquer momento com justificativa.
    """
    serializer_class = ReservaEspacoSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["condominio", "espaco", "unidade", "status", "data_reserva", "turno"]
    search_fields = ["unidade__identificador", "pessoa_responsavel__nome", "titulo_evento"]
    ordering_fields = ["data_reserva", "created_at", "status"]

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        user = self.request.user
        if user and user.is_authenticated and getattr(user, "pessoa", None):
            ctx["user_unidades_ids"] = set(
                user.pessoa.vinculos_unidade.filter(data_fim__isnull=True).values_list("unidade_id", flat=True)
            )
        else:
            ctx["user_unidades_ids"] = set()
        return ctx

    def get_queryset(self):
        qs = ReservaEspaco.objects.select_related(
            "condominio",
            "espaco",
            "unidade",
            "solicitante",
            "pessoa_responsavel",
            "atualizado_por",
            "atualizado_por__pessoa",
        ).all()
        allowed_condos = get_request_condominios(self.request)
        if allowed_condos is not None:
            qs = qs.filter(condominio_id__in=allowed_condos)

        mes = self.request.query_params.get("mes")  # YYYY-MM
        if mes and "-" in mes:
            try:
                ano_str, mes_str = mes.split("-", 1)
                qs = qs.filter(data_reserva__year=int(ano_str), data_reserva__month=int(mes_str))
            except (ValueError, TypeError):
                logger.debug("Filtro mes inválido ignorado: %r", mes)

        apenas_ativas = self.request.query_params.get("ativas")
        if apenas_ativas in ("1", "true", "True"):
            qs = qs.filter(status__in=[ReservaEspaco.StatusReserva.CONFIRMADA, ReservaEspaco.StatusReserva.PENDENTE])

        minhas = self.request.query_params.get("minhas")
        if minhas in ("1", "true", "True"):
            minhas_unidades = _unidades_ativas_usuario(self.request.user)
            qs = qs.filter(Q(solicitante=self.request.user) | Q(unidade__in=minhas_unidades))

        return qs

    def _validar_disponibilidade_e_regras(
        self,
        *,
        espaco: EspacoComum,
        unidade: Unidade,
        data_reserva,
        turno: str,
        is_gestor: bool,
        ignorar_reserva_id=None,
        forcar_regras: bool = False,
    ):
        from datetime import date as date_cls

        hoje = date_cls.today()
        if not espaco.ativo and not is_gestor:
            raise ValidationError({"espaco": "Este espaço está temporariamente desativado para novas reservas."})

        if unidade.condominio_id != espaco.condominio_id:
            raise ValidationError({"unidade": "A unidade selecionada não pertence ao mesmo condomínio do espaço."})

        if data_reserva < hoje and not (is_gestor and forcar_regras):
            raise ValidationError({"data_reserva": "Não é permitido agendar reserva em data passada."})

        # Regras automáticas para moradores (ou gestores quando não estão forçando exceção administrativa)
        if not is_gestor:
            dias_antecedencia = (data_reserva - hoje).days
            if dias_antecedencia < espaco.antecedencia_minima_dias:
                raise ValidationError(
                    {
                        "data_reserva": (
                            f"A reserva exige antecedência mínima de {espaco.antecedencia_minima_dias} dia(s)."
                        )
                    }
                )
            if espaco.antecedencia_maxima_dias > 0 and dias_antecedencia > espaco.antecedencia_maxima_dias:
                raise ValidationError(
                    {
                        "data_reserva": (
                            f"A reserva pode ser feita com no máximo {espaco.antecedencia_maxima_dias} dias de antecedência."
                        )
                    }
                )

            if espaco.bloquear_inadimplentes and _unidade_possui_inadimplencia(unidade):
                raise ValidationError(
                    {
                        "unidade": (
                            "Constam cotas condominiais vencidas em aberto para esta unidade. "
                            "Regularize a situação financeira ou procure a administração para reservar o espaço."
                        )
                    }
                )

            if espaco.limite_reservas_mes_unidade > 0:
                qs_limite = ReservaEspaco.objects.filter(
                    espaco=espaco,
                    unidade=unidade,
                    data_reserva__year=data_reserva.year,
                    data_reserva__month=data_reserva.month,
                    status__in=[ReservaEspaco.StatusReserva.CONFIRMADA, ReservaEspaco.StatusReserva.PENDENTE],
                )
                if ignorar_reserva_id:
                    qs_limite = qs_limite.exclude(id=ignorar_reserva_id)
                if qs_limite.count() >= espaco.limite_reservas_mes_unidade:
                    raise ValidationError(
                        {
                            "data_reserva": (
                                f"Limite atingido: cada unidade pode ter até {espaco.limite_reservas_mes_unidade} "
                                f"reserva(s) ativa(s) neste espaço por mês."
                            )
                        }
                    )

        conflitos_turnos = _turnos_conflitantes(turno)

        # Verifica bloqueios de manutenção/eventos
        bloqueio = BloqueioEspaco.objects.filter(
            espaco=espaco,
            data_bloqueio=data_reserva,
            turno__in=conflitos_turnos,
        ).first()
        if bloqueio:
            raise ValidationError(
                {"data_reserva": f"Data indisponível para reserva ({bloqueio.motivo})."}
            )

        # Verifica colisão com outra reserva ativa
        qs_conflito = ReservaEspaco.objects.select_for_update().filter(
            espaco=espaco,
            data_reserva=data_reserva,
            turno__in=conflitos_turnos,
            status__in=[ReservaEspaco.StatusReserva.CONFIRMADA, ReservaEspaco.StatusReserva.PENDENTE],
        )
        if ignorar_reserva_id:
            qs_conflito = qs_conflito.exclude(id=ignorar_reserva_id)

        ocupada = qs_conflito.select_related("unidade").first()
        if ocupada:
            raise ValidationError(
                {
                    "data_reserva": (
                        f"Esta data/turno já está reservada para a unidade {ocupada.unidade.identificador}."
                    )
                }
            )

    def create(self, request, *args, **kwargs):
        from django.db import transaction

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        espaco = serializer.validated_data["espaco"]
        unidade = serializer.validated_data["unidade"]
        data_reserva = serializer.validated_data["data_reserva"]
        turno = serializer.validated_data.get("turno") or ReservaEspaco.TurnoReserva.DIA_INTEIRO
        if not espaco.permite_turnos:
            turno = ReservaEspaco.TurnoReserva.DIA_INTEIRO

        allowed_condos = get_request_condominios(request)
        if allowed_condos is not None and espaco.condominio_id not in allowed_condos:
            raise PermissionDenied("Você não tem acesso a este condomínio.")

        is_gestor = _usuario_eh_gestor(request.user, request, condominio_id=espaco.condominio_id)
        profiles = get_user_profiles(request.user, request=request, condominio_id=espaco.condominio_id)

        if not is_gestor:
            if not any(p in profiles for p in ["CONDOMINO", "INQUILINO"]):
                raise PermissionDenied("Apenas moradores/inquilinos vinculados ou a administração podem realizar reservas.")
            minhas_unidades_ids = set(
                _unidades_ativas_usuario(request.user, condominio_id=espaco.condominio_id).values_list("id", flat=True)
            )
            if unidade.id not in minhas_unidades_ids:
                raise PermissionDenied("Você só pode realizar reservas para uma unidade vinculada ao seu cadastro.")

        qtd_convidados = serializer.validated_data.get("quantidade_convidados") or 0
        if espaco.capacidade_pessoas and qtd_convidados > espaco.capacidade_pessoas and not is_gestor:
            raise ValidationError(
                {"quantidade_convidados": f"A capacidade máxima do {espaco.nome} é de {espaco.capacidade_pessoas} pessoas."}
            )

        if not serializer.validated_data.get("aceitou_termo", True):
            raise ValidationError({"aceitou_termo": "É necessário aceitar o Termo de Uso do espaço para concluir a reserva."})

        # Define pessoa responsável
        pessoa_resp = serializer.validated_data.get("pessoa_responsavel")
        if not pessoa_resp:
            if not is_gestor and getattr(request.user, "pessoa", None):
                pessoa_resp = request.user.pessoa
            else:
                vinculo_resp = (
                    unidade.vinculos.filter(data_fim__isnull=True)
                    .order_by("-responsavel", "id")
                    .select_related("pessoa")
                    .first()
                )
                pessoa_resp = vinculo_resp.pessoa if vinculo_resp else getattr(request.user, "pessoa", None)

        status_inicial = (
            ReservaEspaco.StatusReserva.CONFIRMADA
            if (is_gestor or not espaco.exigir_aprovacao)
            else ReservaEspaco.StatusReserva.PENDENTE
        )

        with transaction.atomic():
            self._validar_disponibilidade_e_regras(
                espaco=espaco,
                unidade=unidade,
                data_reserva=data_reserva,
                turno=turno,
                is_gestor=is_gestor,
                forcar_regras=bool(request.data.get("forcar_regras")) and is_gestor,
            )

            reserva = serializer.save(
                condominio=espaco.condominio,
                turno=turno,
                solicitante=request.user,
                pessoa_responsavel=pessoa_resp,
                status=status_inicial,
                valor_taxa=espaco.taxa_reserva,
                atualizado_por=request.user,
            )

        _enviar_notificacao_reserva(
            reserva,
            "CRIADA" if status_inicial == ReservaEspaco.StatusReserva.CONFIRMADA else "PENDENTE",
        )

        output = self.get_serializer(reserva)
        return Response(output.data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        reserva = self.get_object()
        if not _usuario_eh_gestor(request.user, request, condominio_id=reserva.condominio_id):
            raise PermissionDenied("Utilize as ações de Reagendar ou Cancelar para alterar sua reserva.")
        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        reserva = self.get_object()
        if not has_sindico_full_access(request.user, request=request, condominio_id=reserva.condominio_id):
            raise PermissionDenied("Apenas o Síndico (ou Subsíndico com acesso total) pode excluir permanentemente registros do histórico. Utilize Cancelar.")
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["post"], url_path="reagendar")
    def reagendar(self, request, pk=None):
        from datetime import date as date_cls
        from django.db import transaction

        reserva = self.get_object()
        is_gestor = _usuario_eh_gestor(request.user, request, condominio_id=reserva.condominio_id)
        minhas_unidades_ids = set(
            _unidades_ativas_usuario(request.user, condominio_id=reserva.condominio_id).values_list("id", flat=True)
        )
        is_owner = (reserva.solicitante_id == request.user.id) or (reserva.unidade_id in minhas_unidades_ids)

        if not (is_gestor or is_owner):
            raise PermissionDenied("Você não tem permissão para reagendar esta reserva.")

        if reserva.status not in [ReservaEspaco.StatusReserva.CONFIRMADA, ReservaEspaco.StatusReserva.PENDENTE]:
            raise ValidationError({"detail": "Apenas reservas ativas (Confirmadas ou Pendentes) podem ser reagendadas."})

        nova_data_raw = request.data.get("nova_data") or request.data.get("data_reserva")
        if not nova_data_raw:
            raise ValidationError({"nova_data": "Informe a nova data desejada para o reagendamento."})

        try:
            nova_data = date_cls.fromisoformat(str(nova_data_raw))
        except ValueError:
            raise ValidationError({"nova_data": "Formato de data inválido. Use AAAA-MM-DD."})

        novo_turno = request.data.get("turno") or reserva.turno
        if not reserva.espaco.permite_turnos:
            novo_turno = ReservaEspaco.TurnoReserva.DIA_INTEIRO

        if nova_data == reserva.data_reserva and novo_turno == reserva.turno:
            raise ValidationError({"nova_data": "Selecione uma data ou turno diferente da reserva atual."})

        hoje = date_cls.today()
        if not is_gestor:
            dias_ate_reserva_atual = (reserva.data_reserva - hoje).days
            if dias_ate_reserva_atual < reserva.espaco.prazo_cancelamento_dias:
                raise ValidationError(
                    {
                        "detail": (
                            f"O prazo para reagendamento pelo morador é de até "
                            f"{reserva.espaco.prazo_cancelamento_dias} dia(s) antes da data reservada. "
                            f"Em caso de urgência, solicite ao Síndico ou Subsíndico."
                        )
                    }
                )

        motivo = (request.data.get("motivo") or "").strip()

        with transaction.atomic():
            self._validar_disponibilidade_e_regras(
                espaco=reserva.espaco,
                unidade=reserva.unidade,
                data_reserva=nova_data,
                turno=novo_turno,
                is_gestor=is_gestor,
                ignorar_reserva_id=reserva.id,
                forcar_regras=bool(request.data.get("forcar_regras")) and is_gestor,
            )

            reserva.data_anterior = reserva.data_reserva
            reserva.turno_anterior = reserva.turno
            reserva.data_reserva = nova_data
            reserva.turno = novo_turno
            reserva.total_reagendamentos = (reserva.total_reagendamentos or 0) + 1
            reserva.atualizado_por = request.user
            if "titulo_evento" in request.data:
                reserva.titulo_evento = request.data.get("titulo_evento") or ""
            if "quantidade_convidados" in request.data:
                reserva.quantidade_convidados = int(request.data.get("quantidade_convidados") or 0)
            if "observacoes" in request.data:
                reserva.observacoes = request.data.get("observacoes") or ""
            if motivo:
                reserva.motivo_cancelamento = f"Reagendado: {motivo}"
            # Se o espaço exige aprovação e foi o morador que reagendou, volta para pendente; gestor mantém confirmada
            if not is_gestor and reserva.espaco.exigir_aprovacao:
                reserva.status = ReservaEspaco.StatusReserva.PENDENTE
            reserva.save()

        _enviar_notificacao_reserva(reserva, "REAGENDADA", detalhe_extra=motivo)
        return Response(self.get_serializer(reserva).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"], url_path="cancelar")
    def cancelar(self, request, pk=None):
        from datetime import date as date_cls
        from django.utils import timezone

        reserva = self.get_object()
        is_gestor = _usuario_eh_gestor(request.user, request, condominio_id=reserva.condominio_id)
        minhas_unidades_ids = set(
            _unidades_ativas_usuario(request.user, condominio_id=reserva.condominio_id).values_list("id", flat=True)
        )
        is_owner = (reserva.solicitante_id == request.user.id) or (reserva.unidade_id in minhas_unidades_ids)

        if not (is_gestor or is_owner):
            raise PermissionDenied("Você não tem permissão para cancelar esta reserva.")

        if reserva.status in [ReservaEspaco.StatusReserva.CANCELADA, ReservaEspaco.StatusReserva.RECUSADA]:
            raise ValidationError({"detail": "Esta reserva já se encontra cancelada/encerrada."})

        hoje = date_cls.today()
        if not is_gestor:
            dias_restantes = (reserva.data_reserva - hoje).days
            if dias_restantes < reserva.espaco.prazo_cancelamento_dias:
                raise ValidationError(
                    {
                        "detail": (
                            f"O cancelamento direto pelo portal deve ser feito com no mínimo "
                            f"{reserva.espaco.prazo_cancelamento_dias} dia(s) de antecedência. "
                            f"Entre em contato com o Síndico ou Subsíndico."
                        )
                    }
                )

        motivo = (request.data.get("motivo") or "").strip()
        if is_gestor and not is_owner and not motivo:
            motivo = "Cancelado pela administração do condomínio."

        reserva.status = ReservaEspaco.StatusReserva.CANCELADA
        reserva.motivo_cancelamento = motivo
        reserva.atualizado_por = request.user
        reserva.cancelado_em = timezone.now()
        reserva.save(update_fields=["status", "motivo_cancelamento", "atualizado_por", "cancelado_em", "updated_at"])

        _enviar_notificacao_reserva(reserva, "CANCELADA", detalhe_extra=motivo)
        return Response(self.get_serializer(reserva).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"], url_path="aprovar")
    def aprovar(self, request, pk=None):
        reserva = self.get_object()
        if not _usuario_eh_gestor(request.user, request, condominio_id=reserva.condominio_id):
            raise PermissionDenied("Apenas o Síndico ou Subsíndico pode aprovar reservas.")

        if reserva.status != ReservaEspaco.StatusReserva.PENDENTE:
            raise ValidationError({"detail": "Apenas reservas pendentes podem ser aprovadas."})

        reserva.status = ReservaEspaco.StatusReserva.CONFIRMADA
        reserva.atualizado_por = request.user
        reserva.save(update_fields=["status", "atualizado_por", "updated_at"])

        _enviar_notificacao_reserva(reserva, "APROVADA")
        return Response(self.get_serializer(reserva).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"], url_path="recusar")
    def recusar(self, request, pk=None):
        from django.utils import timezone

        reserva = self.get_object()
        if not _usuario_eh_gestor(request.user, request, condominio_id=reserva.condominio_id):
            raise PermissionDenied("Apenas o Síndico ou Subsíndico pode recusar reservas.")

        if reserva.status != ReservaEspaco.StatusReserva.PENDENTE:
            raise ValidationError({"detail": "Apenas reservas pendentes podem ser recusadas."})

        motivo = (request.data.get("motivo") or "Solicitação recusada pela administração.").strip()
        reserva.status = ReservaEspaco.StatusReserva.RECUSADA
        reserva.motivo_cancelamento = motivo
        reserva.atualizado_por = request.user
        reserva.cancelado_em = timezone.now()
        reserva.save(update_fields=["status", "motivo_cancelamento", "atualizado_por", "cancelado_em", "updated_at"])

        _enviar_notificacao_reserva(reserva, "RECUSADA", detalhe_extra=motivo)
        return Response(self.get_serializer(reserva).data, status=status.HTTP_200_OK)
