import { createRouter, createWebHistory } from "vue-router"
import { useAuthStore } from "@/stores/auth"
import { isJwtExpired } from "@/utils/jwt"

import AppLayout from "@/layouts/AppLayout.vue"
import LoginView from "@/views/LoginView.vue"
import RedefinirSenhaView from "@/views/RedefinirSenhaView.vue"
import { PASSWORD_RESET_PATH } from "@/config/appPaths"
import DashboardView from "@/views/DashboardView.vue"
import CondominiosView from "@/views/CondominiosView.vue"
import UnidadesView from "@/views/UnidadesView.vue"
import PessoasView from "@/views/PessoasView.vue"
import VinculosView from "@/views/VinculosView.vue"
import FuncionariosView from "@/views/FuncionariosView.vue"
import CargosView from "@/views/CargosView.vue"
import UsuariosView from "@/views/UsuariosView.vue"
import ConfiguracaoSmtpView from "@/views/ConfiguracaoSmtpView.vue"
import MeuEspacoView from "@/views/MeuEspacoView.vue"
import DashboardFinanceiroView from "@/views/prestacao/DashboardFinanceiroView.vue"
import ConfiguracaoPeriodoView from "@/views/prestacao/ConfiguracaoPeriodoView.vue"
import LancamentoPagamentosView from "@/views/prestacao/LancamentoPagamentosView.vue"
import DespesasView from "@/views/prestacao/DespesasView.vue"
import RelatorioPrestacaoView from "@/views/prestacao/RelatorioPrestacaoView.vue"
import AreaMoradorPrestacaoView from "@/views/prestacao/AreaMoradorPrestacaoView.vue"
import InadimplenciaView from "@/views/prestacao/InadimplenciaView.vue"
import EnvioBoletosView from "@/views/prestacao/EnvioBoletosView.vue"
import MinhaInadimplenciaView from "@/views/MinhaInadimplenciaView.vue"
import ReservasDeckView from "@/views/ReservasDeckView.vue"

const routes = [
  {
    path: "/login",
    name: "Login",
    component: LoginView,
    meta: { title: "Acesso ao Sistema", guestOnly: true },
  },
  {
    path: PASSWORD_RESET_PATH,
    name: "RedefinirSenha",
    component: RedefinirSenhaView,
  },
  {
    path: "/",
    component: AppLayout,
    meta: { title: "Visão Geral", requiresAuth: true },
    children: [
      {
        path: "",
        name: "Dashboard",
        component: DashboardView,
        meta: { title: "Visão Geral", allowedRoles: ["SINDICO", "SUBSINDICO", "CONSELHEIRO", "CONDOMINO", "FUNCIONARIO"] },
      },
      {
        path: "condominios",
        name: "Condominios",
        component: CondominiosView,
        meta: { title: "Condomínios", allowedRoles: ["SINDICO", "SUBSINDICO", "CONSELHEIRO"] },
      },
      {
        path: "unidades",
        name: "Unidades",
        component: UnidadesView,
        meta: { title: "Unidades", allowedRoles: ["SINDICO", "SUBSINDICO", "CONSELHEIRO"] },
      },
      {
        path: "pessoas",
        name: "Pessoas",
        component: PessoasView,
        meta: { title: "Pessoas", allowedRoles: ["SINDICO", "SUBSINDICO", "CONSELHEIRO"] },
      },
      {
        path: "vinculos",
        name: "Vinculos",
        component: VinculosView,
        meta: { title: "Vínculos", allowedRoles: ["SINDICO", "SUBSINDICO", "CONSELHEIRO"] },
      },
      {
        path: "funcionarios",
        name: "Funcionarios",
        component: FuncionariosView,
        meta: { title: "Funcionários", allowedRoles: ["SINDICO", "SUBSINDICO", "CONSELHEIRO"] },
      },
      {
        path: "cargos",
        name: "Cargos",
        component: CargosView,
        meta: { title: "Cargos e Mandatos", allowedRoles: ["SINDICO", "SUBSINDICO", "CONSELHEIRO"] },
      },
      {
        path: "usuarios",
        name: "Usuarios",
        component: UsuariosView,
        meta: { title: "Usuários", allowedRoles: ["SINDICO", "SUBSINDICO"] },
      },
      {
        path: "configuracao-smtp",
        name: "ConfiguracaoSmtp",
        component: ConfiguracaoSmtpView,
        meta: { title: "Configuração de E-mail / SMTP", allowedRoles: ["SINDICO", "SUBSINDICO"] },
      },
      {
        path: "meu-espaco",
        name: "MeuEspaco",
        component: MeuEspacoView,
        meta: { title: "Meu Espaço", allowedRoles: ["CONDOMINO", "INQUILINO", "SINDICO", "SUBSINDICO", "CONSELHEIRO"] },
      },
      {
        path: "reservas",
        name: "ReservasDeck",
        component: ReservasDeckView,
        meta: { title: "Reserva de Deck", allowedRoles: ["CONDOMINO", "INQUILINO", "SINDICO", "SUBSINDICO", "CONSELHEIRO", "FUNCIONARIO"] },
      },
      {
        path: "minhas-financas",
        name: "MinhasFinancas",
        component: MinhaInadimplenciaView,
        meta: { title: "Minhas Finanças", allowedRoles: ["CONDOMINO", "INQUILINO", "SINDICO", "SUBSINDICO", "CONSELHEIRO"] },
      },
      // Módulo de Prestação de Contas (Financeiro)
      {
        path: "prestacao",
        name: "PrestacaoDashboard",
        component: DashboardFinanceiroView,
        meta: { title: "Dashboard Financeiro", allowedRoles: ["SINDICO", "SUBSINDICO", "CONSELHEIRO"] },
      },
      {
        path: "prestacao/periodos",
        name: "PrestacaoPeriodos",
        component: ConfiguracaoPeriodoView,
        meta: { title: "Períodos de Prestação", allowedRoles: ["SINDICO", "SUBSINDICO", "CONSELHEIRO"] },
      },
      {
        path: "prestacao/pagamentos/:periodoId?",
        name: "PrestacaoPagamentos",
        component: LancamentoPagamentosView,
        meta: { title: "Lançar Pagamentos", allowedRoles: ["SINDICO", "SUBSINDICO", "CONSELHEIRO"] },
      },
      {
        path: "prestacao/despesas/:periodoId?",
        name: "PrestacaoDespesas",
        component: DespesasView,
        meta: { title: "Despesas", allowedRoles: ["SINDICO", "SUBSINDICO", "CONSELHEIRO"] },
      },
      {
        path: "prestacao/relatorio/:periodoId?",
        name: "PrestacaoRelatorio",
        component: RelatorioPrestacaoView,
        meta: { title: "Prestação de Contas", allowedRoles: ["SINDICO", "SUBSINDICO", "CONSELHEIRO", "CONDOMINO"] },
      },
      {
        path: "prestacao/morador",
        name: "PrestacaoMorador",
        component: AreaMoradorPrestacaoView,
        meta: { title: "Prestação de Contas", allowedRoles: ["CONDOMINO", "SINDICO", "SUBSINDICO", "CONSELHEIRO"] },
      },
      {
        path: "boletos",
        name: "EnvioBoletos",
        component: EnvioBoletosView,
        meta: { title: "Envio de Boletos", allowedRoles: ["SINDICO", "SUBSINDICO", "CONSELHEIRO"] },
      },
      {
        path: "inadimplencia",
        name: "Inadimplencia",
        component: InadimplenciaView,
        meta: { title: "Inadimplência e Nada Consta", allowedRoles: ["SINDICO", "SUBSINDICO", "CONSELHEIRO"] },
      },
    ],
  },
  {
    path: "/:pathMatch(.*)*",
    redirect: "/",
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

const SESSION_STORAGE_KEYS = [
  "access_token",
  "refresh_token",
  "user_data",
  "active_profile",
  "active_condominio_id",
]

function getActiveAuthStore() {
  try {
    return useAuthStore()
  } catch {
    // Pinia pode não estar ativo em testes isolados do guard.
    return null
  }
}

function clearExpiredSession(authStore) {
  SESSION_STORAGE_KEYS.forEach((key) => localStorage.removeItem(key))
  try {
    authStore?.$patch({
      user: null,
      accessToken: null,
      refreshToken: null,
      activeProfile: null,
      activeCondominioId: null,
    })
  } catch {
    // Ignora falha ao resetar a store quando o Pinia não está ativo.
  }
}

// Route Guards
router.beforeEach((to, from, next) => {
  const authStore = getActiveAuthStore()
  const token = localStorage.getItem("access_token")
  const accessExpired = isJwtExpired(token)
  const refresh = localStorage.getItem("refresh_token")
  const canRefresh = Boolean(refresh) && !isJwtExpired(refresh)

  if (token && accessExpired && !canRefresh) {
    clearExpiredSession(authStore)
    if (to.meta.requiresAuth) {
      return next({ path: "/login", query: { motivo: "sessao_expirada" } })
    }
  }

  const isAuthenticated = Boolean(token) && (!accessExpired || canRefresh)

  if (to.meta.guestOnly && isAuthenticated) {
    return next({ path: "/" })
  }

  if (to.meta.requiresAuth && !isAuthenticated) {
    return next({ path: "/login" })
  }

  // Verifica permissão por perfil (Role-Based Access Control)
  if (to.meta.allowedRoles && isAuthenticated) {
    const currentRole = authStore?.currentRole
    const isSuperUser = authStore?.user?.is_superuser
    // Superusuário só ignora allowedRoles quando não estiver simulando um perfil restrito no seletor "Alternar Visão"
    if (isSuperUser && (!authStore?.activeProfile || ["SINDICO", "SUBSINDICO"].includes(currentRole))) {
      return next()
    }

    if (!to.meta.allowedRoles.includes(currentRole)) {
      // Se for condômino ou inquilino e tentar rota não permitida, redireciona para seu espaço
      if (["CONDOMINO", "INQUILINO"].includes(currentRole)) {
        return next({ path: "/meu-espaco" })
      }
      return next({ path: "/" })
    }
  }

  next()
})

export default router

