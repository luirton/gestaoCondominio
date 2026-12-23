"""View de estatisticas do dashboard."""

from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import permissions, serializers
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from ..integrations import obter_resumo_ultima_prestacao
from ..models import CargoCondominial, Condominio, Funcionario
from ..permissions import (
    can_read_financeiro_gestao,
    get_request_condominios,
    get_user_profiles,
    has_sindico_full_access,
    is_condominio_manager,
)


# ---------------------------------------------------------------------------
# Endpoint: /api/dashboard/stats/
# ---------------------------------------------------------------------------
class DashboardStatsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary="Estatísticas do dashboard e informações da última prestação",
        responses={
            200: inline_serializer(
                name="DashboardStatsResponse",
                fields={
                    "is_sindico": serializers.BooleanField(),
                    "is_gestao": serializers.BooleanField(),
                    "condominio_atual": serializers.DictField(),
                    "equipe_gestao": serializers.DictField(),
                    "ultima_prestacao": serializers.DictField(allow_null=True),
                },
            ),
        },
    )
    def get(self, request):
        user = request.user
        condos = get_request_condominios(request)

        # Condomínio ativo
        condominios_qs = Condominio.objects.filter(ativo=True)
        if condos is not None:
            condominios_qs = condominios_qs.filter(id__in=condos)

        active_condo = condominios_qs.first()

        # Helper para buscar identificador da unidade da pessoa
        def get_unidade_str(pessoa, condo_id=None):
            if not pessoa:
                return None
            vu = pessoa.vinculos_unidade.filter(data_fim__isnull=True)
            if condo_id:
                vu = vu.filter(unidade__condominio_id=condo_id)
            v_obj = vu.select_related("unidade").first()
            if v_obj and v_obj.unidade:
                bloco = f" ({v_obj.unidade.bloco_torre})" if v_obj.unidade.bloco_torre else ""
                return f"{v_obj.unidade.identificador}{bloco}"
            return None

        # 1. Equipe & Gestão (Síndicos, Subsíndicos, Conselheiros)
        mandatos_qs = CargoCondominial.objects.filter(ativo=True).select_related("pessoa", "condominio")
        if condos is not None:
            mandatos_qs = mandatos_qs.filter(condominio_id__in=condos)

        sindicos = []
        subsindicos = []
        conselheiros = []

        for m in mandatos_qs.order_by("cargo", "pessoa__nome"):
            item = {
                "id": m.id,
                "nome": m.pessoa.nome,
                "cargo": m.cargo,
                "cargo_display": m.get_cargo_display(),
                "telefone": m.pessoa.telefone or "",
                "email": m.pessoa.email or "",
                "data_inicio": m.data_inicio,
                "data_fim": m.data_fim,
                "isento_condominio": m.isento_condominio,
                "acesso_total_sindico": m.acesso_total_sindico,
                "unidade": get_unidade_str(m.pessoa, m.condominio_id),
                "condominio_nome": m.condominio.nome,
            }
            if m.cargo == CargoCondominial.TipoCargo.SINDICO:
                sindicos.append(item)
            elif m.cargo == CargoCondominial.TipoCargo.SUBSINDICO:
                subsindicos.append(item)
            else:
                conselheiros.append(item)

        # 2. Funcionários
        funcs_qs = Funcionario.objects.filter(ativo=True).select_related("pessoa", "condominio")
        if condos is not None:
            funcs_qs = funcs_qs.filter(condominio_id__in=condos)

        funcionarios = []
        for f in funcs_qs.order_by("cargo", "pessoa__nome"):
            funcionarios.append({
                "id": f.id,
                "nome": f.pessoa.nome,
                "cargo": f.cargo,
                "cargo_display": f.get_cargo_display(),
                "data_admissao": f.data_admissao,
                "telefone": f.pessoa.telefone or "",
                "email": f.pessoa.email or "",
                "condominio_nome": f.condominio.nome,
            })

        active_condo_id = active_condo.id if active_condo else None
        is_sindico = has_sindico_full_access(user, request=request, condominio_id=active_condo_id)
        perfis_usuario = get_user_profiles(user, request=request, condominio_id=active_condo_id)
        if perfis_usuario == ["INQUILINO"] or (not perfis_usuario and not user.is_superuser):
            raise PermissionDenied("O perfil de Inquilino possui acesso exclusivo \u00e0 tela 'Meu Espa\u00e7o'.")
        is_gestao = can_read_financeiro_gestao(
            user, request=request, condominio_id=active_condo_id
        )

        # 3. Informações da Última Prestação de Contas
        pode_ver_nao_publicada = is_condominio_manager(
            user, request=request, condominio_id=active_condo_id
        )
        ultima_prestacao = obter_resumo_ultima_prestacao(
            condos=condos,
            pode_ver_nao_publicada=pode_ver_nao_publicada,
        )

        return Response({
            "is_sindico": is_sindico,
            "is_gestao": is_gestao,
            "condominio_atual": {
                "id": active_condo.id if active_condo else None,
                "nome": active_condo.nome if active_condo else "Condomínio",
            },
            "equipe_gestao": {
                "sindicos": sindicos,
                "subsindicos": subsindicos,
                "conselheiros": conselheiros,
                "funcionarios": funcionarios,
                "total_mandatos": len(sindicos) + len(subsindicos) + len(conselheiros),
                "total_funcionarios": len(funcionarios),
            },
            "ultima_prestacao": ultima_prestacao,
        })
