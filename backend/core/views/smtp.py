"""Views e helpers de configuracao SMTP por condominio."""

import logging
import sys

from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.response import Response

from ..audit import registrar_auditoria
from ..models import ConfiguracaoSMTP
from ..permissions import (
    IsSindicoOrSubSindico,
    get_request_condominios,
    resolve_request_condominio,
)
from ..serializers import ConfiguracaoSMTPSerializer

logger = logging.getLogger(__name__)


def _enviar_email_teste_smtp(*args, **kwargs):
    views_pkg = sys.modules.get("core.views")
    fn = getattr(views_pkg, "enviar_email_teste_smtp", None)
    if fn is None:
        from core.email_utils import enviar_email_teste_smtp as fn
    return fn(*args, **kwargs)


def _snapshot_configuracao_smtp(configuracao):
    return {
        "host": configuracao.host,
        "porta": configuracao.porta,
        "usuario_smtp": configuracao.usuario_smtp,
        "usar_tls": configuracao.usar_tls,
        "usar_ssl": configuracao.usar_ssl,
        "ativo": configuracao.ativo,
    }


# ---------------------------------------------------------------------------
# ViewSet: Configuração SMTP por Condomínio (Síndico, Subsíndico e Superuser)
# ---------------------------------------------------------------------------
class ConfiguracaoSMTPViewSet(viewsets.ModelViewSet):
    serializer_class = ConfiguracaoSMTPSerializer
    permission_classes = [IsSindicoOrSubSindico]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["condominio", "ativo", "usar_tls", "usar_ssl"]
    search_fields = ["condominio__nome", "host", "usuario_smtp", "email_remetente", "nome_exibicao_remetente"]
    ordering_fields = ["condominio__nome", "updated_at"]

    def get_queryset(self):
        condos = get_request_condominios(self.request)
        qs = ConfiguracaoSMTP.objects.select_related("condominio")
        if condos is not None:
            qs = qs.filter(condominio_id__in=condos)
        return qs

    def _resolver_condominio_autorizado(self, request, condominio_id=None):
        return resolve_request_condominio(request, condominio_id=condominio_id)

    def create(self, request, *args, **kwargs):
        condominio_id = request.data.get("condominio")
        condominio = self._resolver_condominio_autorizado(request, condominio_id=condominio_id)

        existente = ConfiguracaoSMTP.objects.filter(condominio=condominio).first()
        payload = request.data.copy() if hasattr(request.data, "copy") else dict(request.data)
        payload["condominio"] = condominio.id

        if existente:
            dados_anteriores = _snapshot_configuracao_smtp(existente)
            serializer = self.get_serializer(existente, data=payload, partial=True)
            serializer.is_valid(raise_exception=True)
            configuracao = serializer.save()
            registrar_auditoria(
                entidade="ConfiguracaoSMTP",
                registro_id=configuracao.pk,
                acao="UPDATE",
                request=request,
                condominio=condominio,
                dados_anteriores=dados_anteriores,
                dados_novos=_snapshot_configuracao_smtp(configuracao),
                detalhes="Configuração SMTP do condomínio atualizada.",
            )
            return Response(serializer.data, status=status.HTTP_200_OK)

        serializer = self.get_serializer(data=payload)
        serializer.is_valid(raise_exception=True)
        configuracao = serializer.save()
        registrar_auditoria(
            entidade="ConfiguracaoSMTP",
            registro_id=configuracao.pk,
            acao="CREATE",
            request=request,
            condominio=condominio,
            dados_novos=_snapshot_configuracao_smtp(configuracao),
            detalhes="Configuração SMTP do condomínio criada.",
        )
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def perform_update(self, serializer):
        condos = get_request_condominios(self.request)
        novo_condo = serializer.validated_data.get("condominio", serializer.instance.condominio)
        if condos is not None and (
            serializer.instance.condominio_id not in condos or novo_condo.id not in condos
        ):
            raise PermissionDenied("Você não tem permissão para editar a configuração SMTP deste condomínio.")
        dados_anteriores = _snapshot_configuracao_smtp(serializer.instance)
        configuracao = serializer.save()
        registrar_auditoria(
            entidade="ConfiguracaoSMTP",
            registro_id=configuracao.pk,
            acao="UPDATE",
            request=self.request,
            condominio=configuracao.condominio,
            dados_anteriores=dados_anteriores,
            dados_novos=_snapshot_configuracao_smtp(configuracao),
            detalhes="Configuração SMTP do condomínio atualizada.",
        )

    def perform_destroy(self, instance):
        condos = get_request_condominios(self.request)
        if condos is not None and instance.condominio_id not in condos:
            raise PermissionDenied("Você não tem permissão para remover a configuração SMTP deste condomínio.")
        registro_id = instance.pk
        condominio = instance.condominio
        dados_anteriores = _snapshot_configuracao_smtp(instance)
        instance.delete()
        registrar_auditoria(
            entidade="ConfiguracaoSMTP",
            registro_id=registro_id,
            acao="DELETE",
            request=self.request,
            condominio=condominio,
            dados_anteriores=dados_anteriores,
            detalhes="Configuração SMTP do condomínio excluída.",
        )

    @action(detail=False, methods=["get", "post", "put", "patch"], url_path="atual")
    def atual(self, request):
        """
        Obtém ou salva a configuração SMTP do condomínio ativo selecionado pelo Síndico ou Subsíndico.
        """
        condominio = self._resolver_condominio_autorizado(request)
        existente = ConfiguracaoSMTP.objects.filter(condominio=condominio).first()

        if request.method == "GET":
            if existente:
                return Response({
                    "configurado": True,
                    "condominio": condominio.id,
                    "condominio_nome": condominio.nome,
                    "dados": self.get_serializer(existente).data,
                })
            return Response({
                "configurado": False,
                "condominio": condominio.id,
                "condominio_nome": condominio.nome,
                "dados": {
                    "id": None,
                    "condominio": condominio.id,
                    "condominio_nome": condominio.nome,
                    "nome_exibicao_remetente": condominio.nome,
                    "email_remetente": "",
                    "email_resposta": "",
                    "host": "smtp.gmail.com",
                    "porta": 587,
                    "usuario_smtp": "",
                    "possui_senha": False,
                    "usar_tls": True,
                    "usar_ssl": False,
                    "timeout": 15,
                    "ativo": True,
                },
            })

        payload = request.data.copy() if hasattr(request.data, "copy") else dict(request.data)
        payload["condominio"] = condominio.id

        if existente:
            dados_anteriores = _snapshot_configuracao_smtp(existente)
            serializer = self.get_serializer(existente, data=payload, partial=True)
            serializer.is_valid(raise_exception=True)
            configuracao = serializer.save()
            registrar_auditoria(
                entidade="ConfiguracaoSMTP",
                registro_id=configuracao.pk,
                acao="UPDATE",
                request=request,
                condominio=condominio,
                dados_anteriores=dados_anteriores,
                dados_novos=_snapshot_configuracao_smtp(configuracao),
                detalhes="Configuração SMTP do condomínio atualizada.",
            )
            status_code = status.HTTP_200_OK
        else:
            serializer = self.get_serializer(data=payload)
            serializer.is_valid(raise_exception=True)
            configuracao = serializer.save()
            registrar_auditoria(
                entidade="ConfiguracaoSMTP",
                registro_id=configuracao.pk,
                acao="CREATE",
                request=request,
                condominio=condominio,
                dados_novos=_snapshot_configuracao_smtp(configuracao),
                detalhes="Configuração SMTP do condomínio criada.",
            )
            status_code = status.HTTP_201_CREATED

        return Response(
            {
                "configurado": True,
                "condominio": condominio.id,
                "condominio_nome": condominio.nome,
                "dados": serializer.data,
            },
            status=status_code,
        )

    @action(detail=False, methods=["post"], url_path="testar")
    def testar(self, request):
        """
        Envia um e-mail de teste utilizando os dados informados no formulário (ou salvos no condomínio).
        """
        condominio = self._resolver_condominio_autorizado(request)
        existente = ConfiguracaoSMTP.objects.filter(condominio=condominio).first()

        destinatario = (request.data.get("destinatario_teste") or "").strip()
        if not destinatario:
            return Response(
                {"sucesso": False, "detail": "Informe um endereço de e-mail destinatário para o teste."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        host = request.data.get("host") if request.data.get("host") is not None else (existente.host if existente else "")
        porta = request.data.get("porta") if request.data.get("porta") is not None else (existente.porta if existente else 587)
        usuario_smtp = (
            request.data.get("usuario_smtp")
            if request.data.get("usuario_smtp") is not None
            else (existente.usuario_smtp if existente else "")
        )
        senha_informada = request.data.get("senha_smtp")
        if senha_informada:
            senha_smtp = senha_informada
        elif existente and existente.senha_smtp:
            senha_smtp = existente.get_senha_smtp_plain()
        else:
            senha_smtp = ""

        usar_tls = (
            bool(request.data.get("usar_tls"))
            if "usar_tls" in request.data
            else (existente.usar_tls if existente else True)
        )
        usar_ssl = (
            bool(request.data.get("usar_ssl"))
            if "usar_ssl" in request.data
            else (existente.usar_ssl if existente else False)
        )
        timeout = (
            int(request.data.get("timeout") or 15)
            if "timeout" in request.data
            else (existente.timeout if existente else 15)
        )
        nome_exibicao = (
            request.data.get("nome_exibicao_remetente")
            if "nome_exibicao_remetente" in request.data
            else (existente.nome_exibicao_remetente if existente else condominio.nome)
        )
        email_remetente = (
            request.data.get("email_remetente")
            if "email_remetente" in request.data
            else (existente.email_remetente if existente else "")
        )
        email_resposta = (
            request.data.get("email_resposta")
            if "email_resposta" in request.data
            else (existente.email_resposta if existente else "")
        )

        if not host or not usuario_smtp:
            return Response(
                {"sucesso": False, "detail": "Preencha ao menos o Servidor SMTP (Host) e o Usuário SMTP para testar."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            _enviar_email_teste_smtp(
                host=host,
                porta=porta,
                usuario_smtp=usuario_smtp,
                senha_smtp=senha_smtp,
                usar_tls=usar_tls,
                usar_ssl=usar_ssl,
                timeout=timeout,
                nome_exibicao_remetente=nome_exibicao,
                email_remetente=email_remetente,
                email_resposta=email_resposta,
                destinatario_teste=destinatario,
                condominio_nome=condominio.nome,
            )
            return Response(
                {
                    "sucesso": True,
                    "message": f"E-mail de teste enviado com sucesso para {destinatario}!",
                },
                status=status.HTTP_200_OK,
            )
        except ValueError as err:
            return Response({"sucesso": False, "detail": str(err)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as err:
            logger.warning("Falha inesperada no teste SMTP da configura\u00e7\u00e3o %s (condom\u00ednio %s): %s", getattr(existente, "pk", None), condominio.pk, err, exc_info=True)
            return Response(
                {"sucesso": False, "detail": "Falha ao conectar ou autenticar no servidor SMTP. Verifique as configura\u00e7\u00f5es e tente novamente."},
                status=status.HTTP_400_BAD_REQUEST,
            )
