<template>
  <div class="flex min-h-screen bg-shell-950 text-ink-primary">
    <a href="#main-content" class="skip-link">Pular para o conteúdo principal</a>
    <div v-if="sidebarOpen" class="fixed inset-0 z-40 bg-shell-950/60 backdrop-blur-sm lg:hidden" @click="sidebarOpen=false" aria-hidden="true"></div>
    <aside :class="[sidebarOpen ? 'translate-x-0' : '-translate-x-full', sidebarCollapsed ? 'lg:w-20' : 'lg:w-64']" class="fixed inset-y-0 left-0 z-50 flex w-72 max-w-[85vw] flex-col bg-shell-900 text-white transition-all lg:static lg:translate-x-0">
      <div class="flex h-16 items-center gap-3 border-b border-shell-700/50 px-4">
        <span class="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-brand-600 font-bold">CG</span>
        <span v-if="!sidebarCollapsed" class="font-bold">CondoGestão</span>
      </div>
      <nav class="flex-1 space-y-5 overflow-y-auto p-3" aria-label="Navegação principal">
        <section v-for="section in navSections" :key="section.id">
          <h2 v-if="!sidebarCollapsed" class="mb-2 px-3 text-[11px] font-bold uppercase tracking-widest text-slate-400">{{ section.label }}</h2>
          <router-link v-for="item in section.items" :key="item.to" :to="item.to" :title="item.label" :aria-label="sidebarCollapsed ? item.label : undefined" :class="route.path === item.to || (item.to !== '/prestacao' && route.path.startsWith(item.to + '/')) ? 'bg-brand-600/20 text-white border border-brand-400/30 shadow-sm before:absolute before:left-0 before:h-6 before:w-1 before:bg-brand-400' : 'text-slate-300 hover:bg-shell-800 hover:text-white border border-transparent'" class="group relative mb-1 flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-semibold">
            <component :is="item.icon" class="h-5 w-5 shrink-0" aria-hidden="true" />
            <span v-if="!sidebarCollapsed">{{ item.label }}</span>
          </router-link>
        </section>
      </nav>
    </aside>
    <div class="flex min-w-0 flex-1 flex-col overflow-hidden bg-surface-canvas lg:my-2 lg:mr-2 lg:rounded-3xl lg:border lg:border-shell-700/40 lg:shadow-2xl">
      <header class="flex h-16 shrink-0 items-center justify-between gap-3 border-b border-surface-border bg-white px-4 sm:px-6">
        <div class="flex min-w-0 items-center gap-3">
          <button class="rounded-lg p-2 text-ink-body hover:bg-surface-subtle" @click="toggleMenu" aria-label="Abrir ou recolher menu"><PanelLeftClose v-if="!sidebarCollapsed" class="h-5 w-5" aria-hidden="true"/><PanelLeftOpen v-else class="h-5 w-5" aria-hidden="true"/></button>
          <p class="truncate text-base font-bold sm:text-lg">{{ pageTitle }}</p>
        </div>
        <div class="flex items-center gap-2 sm:gap-3">
          <div v-if="meusCondominios.length > 1 || authStore.user?.is_superuser"><label for="topbar-condo" class="sr-only">Condomínio ativo</label><select id="topbar-condo" :value="authStore.activeCondominioId" @change="handleCondominioChange($event.target.value)" class="max-w-36 rounded-lg border border-surface-border bg-white px-2 py-1.5 text-xs text-ink-body sm:max-w-52 sm:text-sm"><option v-for="c in meusCondominios" :key="c.id" :value="String(c.id)">{{ c.nome }}</option></select></div>
          <span v-else class="hidden max-w-40 truncate rounded-lg bg-surface-subtle px-2 py-1.5 text-xs text-ink-body sm:block"><Building2 class="mr-1 inline h-4 w-4" aria-hidden="true"/>{{ condominioAtivoNome }}</span>
          <div v-if="authStore.user?.perfis?.length > 1 || authStore.user?.is_superuser" class="hidden sm:block"><label for="topbar-role" class="sr-only">Alternar perfil</label><select id="topbar-role" :value="authStore.currentRole" @change="handleProfileChange($event.target.value)" class="rounded-lg border border-surface-border bg-white px-2 py-1.5 text-xs text-ink-body"><option v-for="p in authStore.user?.perfis || []" :key="p" :value="typeof p === 'string' ? p : p.role">{{ typeof p === 'string' ? p : p.nome || p.role }}</option></select></div>
          <span v-else class="hidden rounded-full bg-surface-subtle px-2 py-1 text-xs font-semibold text-ink-muted sm:inline">{{ roleDisplayName }}</span>
          <div ref="userMenuRef" class="relative" @focusout="onUserMenuFocusOut">
            <button
              ref="userMenuButtonRef"
              id="user-menu-button"
              type="button"
              aria-haspopup="menu"
              :aria-expanded="String(userMenuOpen)"
              :aria-controls="userMenuOpen ? 'user-menu-dropdown' : undefined"
              :aria-label="`Menu do usuário ${userFullName}`"
              class="inline-flex items-center gap-2 rounded-xl border border-transparent px-2 py-1.5 text-left transition-colors hover:border-surface-border hover:bg-surface-subtle focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
              @click="toggleUserMenu"
            >
              <span class="grid h-8 w-8 shrink-0 place-items-center rounded-full bg-brand-600 text-xs font-bold text-white" aria-hidden="true">{{ userFullName.charAt(0).toUpperCase() }}</span>
              <span class="hidden max-w-36 truncate text-sm font-semibold text-ink-primary md:inline">{{ userFullName }}</span>
              <ChevronDown class="h-4 w-4 shrink-0 text-ink-muted transition-transform" :class="{ 'rotate-180': userMenuOpen }" aria-hidden="true" />
            </button>

            <div
              v-if="userMenuOpen"
              id="user-menu-dropdown"
              role="menu"
              aria-labelledby="user-menu-button"
              class="absolute right-0 z-50 mt-2 w-64 origin-top-right rounded-2xl border border-surface-border bg-white p-1.5 shadow-xl"
              @keydown="onUserMenuKeydown"
            >
              <div class="px-3 py-2.5">
                <p class="truncate text-sm font-bold text-ink-primary">{{ userFullName }}</p>
                <p class="truncate text-xs text-ink-muted">{{ authStore.user?.email || authStore.user?.username }}</p>
                <div class="mt-1.5 flex flex-wrap items-center gap-1.5">
                  <StatusBadge :label="roleDisplayName" variant="info" :show-dot="false" />
                  <span class="truncate text-xs font-medium text-ink-muted sm:hidden">{{ condominioAtivoNome }}</span>
                </div>
              </div>

              <div role="separator" class="my-1 border-t border-surface-border"></div>

              <button
                type="button"
                role="menuitem"
                class="flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-left text-sm font-medium text-ink-body transition-colors hover:bg-surface-subtle hover:text-ink-primary focus-visible:bg-surface-subtle focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
                @click="openSystemInfoFromMenu"
              >
                <Info class="h-4 w-4 shrink-0 text-ink-muted" aria-hidden="true" />
                Informações do sistema
              </button>

              <div role="separator" class="my-1 border-t border-surface-border"></div>

              <button
                type="button"
                role="menuitem"
                class="flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-left text-sm font-semibold text-rose-700 transition-colors hover:bg-rose-50 focus-visible:bg-rose-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-rose-600"
                @click="logoutFromMenu"
              >
                <LogOut class="h-4 w-4 shrink-0" aria-hidden="true" />
                Sair do sistema
              </button>
            </div>
          </div>
        </div>
      </header>
      <main id="main-content" tabindex="-1" class="min-h-0 flex-1 overflow-auto p-4 sm:p-6 lg:p-8">
        <div v-if="!condoContextReady" role="status" class="flex min-h-40 items-center justify-center text-sm text-ink-muted"><span class="mr-2 h-5 w-5 animate-spin rounded-full border-2 border-brand-600 border-t-transparent"></span>Carregando contexto do condomínio…</div>
        <router-view v-else :key="`${authStore.activeCondominioId}-${authStore.currentRole}`" />
      </main>
    </div>
    <BaseModal v-model="showSystemInfo" title="Informações do Sistema" @close="showSystemInfo=false">
      <div class="space-y-3 text-sm text-ink-body"><p>Plataforma integrada de administração condominial, prestação de contas e autoatendimento do morador.</p><p><strong>Sistema:</strong> CondoGestão Administração</p><p><strong>Versão:</strong> 1.0.0</p><p><strong>Condomínio ativo:</strong> {{ condominioAtivoNome }}</p><p><strong>Perfil em uso:</strong> {{ roleDisplayName }}</p></div>
    </BaseModal>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Building2, LayoutDashboard, Building, Users, Link2, BriefcaseBusiness, BadgeCheck, UserCog, Mail, House, CalendarRange, Wallet, BarChart3, CircleDollarSign, Receipt, FileText, Send, AlertTriangle, Info, LogOut, ChevronDown, PanelLeftClose, PanelLeftOpen } from 'lucide-vue-next'
import BaseModal from '@/components/ui/BaseModal.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import { useAuthStore } from '@/stores/auth'
import apiClient from '@/api/client'

const route = useRoute(); const router = useRouter(); const authStore = useAuthStore()
const listaCondominiosGeral = ref([]); const sidebarOpen = ref(false); const sidebarCollapsed = ref(localStorage.getItem('sidebar_collapsed') === 'true'); const showSystemInfo = ref(false)
const userMenuRef = ref(null); const userMenuButtonRef = ref(null); const userMenuOpen = ref(false)
const condoContextReady = ref(Boolean(authStore.activeCondominioId))
const userFullName = computed(() => authStore.user?.first_name ? `${authStore.user.first_name} ${authStore.user.last_name || ''}`.trim() : authStore.user?.username || 'Usuário')
const meusCondominios = computed(() => authStore.user?.is_superuser ? listaCondominiosGeral.value : (authStore.user?.vinculos_condominios?.length ? authStore.user.vinculos_condominios.map(v => ({ id: v.condominio_id, nome: v.condominio_nome })) : listaCondominiosGeral.value))
const condominioAtivoNome = computed(() => meusCondominios.value.find(c => String(c.id) === String(authStore.activeCondominioId || ''))?.nome || meusCondominios.value[0]?.nome || 'Condomínio Vinculado')
const roleNames = { SINDICO:'Síndico', SUBSINDICO:'Subsíndico', CONSELHEIRO:'Conselheiro', CONDOMINO:'Condômino', INQUILINO:'Inquilino', FUNCIONARIO:'Funcionário' }
const roleDisplayName = computed(() => roleNames[authStore.currentRole] || authStore.currentRole || 'Perfil')
const canViewManagement = computed(() => ['SINDICO','SUBSINDICO','CONSELHEIRO'].includes(authStore.currentRole))
const canViewUsers = computed(() => ['SINDICO','SUBSINDICO'].includes(authStore.currentRole))
const isInquilinoView = computed(() => authStore.currentRole === 'INQUILINO')
const pageTitle = computed(() => route.meta.title || ({ '/':'Visão Geral', '/prestacao':'Dashboard Financeiro', '/prestacao/periodos':'Períodos de Prestação', '/prestacao/pagamentos':'Lançar Pagamentos', '/prestacao/despesas':'Despesas', '/prestacao/relatorio':'Prestação de Contas' }[route.path] || route.name || 'CondoGestão'))
const navSections = computed(() => {
  const item = (label,to,icon) => ({ label,to,icon })
  const sections = [{ id:'geral',label:'Visão Geral',items:[item('Dashboard','/',LayoutDashboard)] }]
  if (canViewManagement.value) sections.push({ id:'financeiro',label:'Financeiro & Prestação',items:[item('Dashboard Financeiro','/prestacao',BarChart3),item('Períodos de Prestação','/prestacao/periodos',CalendarRange),item('Lançar Pagamentos','/prestacao/pagamentos',CircleDollarSign),item('Despesas (Fixas/Var.)','/prestacao/despesas',Receipt),item('Prestação de Contas','/prestacao/relatorio',FileText),item('Envio de Boletos','/boletos',Send),item('Inadimplência e Nada Consta','/inadimplencia',AlertTriangle),item('Prestações Publicadas','/prestacao/morador',BadgeCheck)] })
  if (canViewManagement.value) sections.push({ id:'cadastros',label:'Cadastros',items:[item('Condomínios','/condominios',Building),item('Unidades','/unidades',House),item('Pessoas','/pessoas',Users),item('Vínculos','/vinculos',Link2),item('Funcionários','/funcionarios',BriefcaseBusiness),item('Cargos e Mandatos','/cargos',BadgeCheck),...(canViewUsers.value?[item('Usuários','/usuarios',UserCog),item('Configuração de E-mail / SMTP','/configuracao-smtp',Mail)]:[])] })
  const area = [item('Meu Espaço','/meu-espaco',House),item('Minhas Finanças','/minhas-financas',Wallet),item('Reserva de Deck','/reservas',CalendarRange)]
  if (!canViewManagement.value && !isInquilinoView.value) area.push(item('Prestações Publicadas','/prestacao/morador',BadgeCheck),item('Prestação de Contas','/prestacao/relatorio',FileText))
  sections.push({ id:'morador',label:'Área do Morador',items:area }); return sections
})
const fetchCondos = async () => { try { const res=await apiClient.get('/condominios/'); listaCondominiosGeral.value=res.data.results||res.data; if (!authStore.activeCondominioId && listaCondominiosGeral.value.length) authStore.setActiveCondominio(listaCondominiosGeral.value[0].id) } catch(err) { console.error('Erro ao buscar condomínios:',err) } finally { condoContextReady.value=true } }
const toggleMenu = () => { if (window.matchMedia('(min-width: 1024px)').matches) { sidebarCollapsed.value=!sidebarCollapsed.value; localStorage.setItem('sidebar_collapsed',String(sidebarCollapsed.value)) } else sidebarOpen.value=true }
const handleCondominioChange = id => { authStore.setActiveCondominio(id); window.location.reload() }
const handleProfileChange = role => { authStore.setActiveProfile(role); window.location.reload() }
const handleLogout = async () => { await authStore.logout(); router.push('/login') }
const getUserMenuItems = () => [...(userMenuRef.value?.querySelectorAll('[role="menuitem"]') || [])]
const closeUserMenu = (restoreFocus = false) => {
  if (!userMenuOpen.value) return
  userMenuOpen.value = false
  if (restoreFocus) nextTick(() => userMenuButtonRef.value?.focus())
}
const toggleUserMenu = () => {
  if (userMenuOpen.value) { closeUserMenu(); return }
  userMenuOpen.value = true
  nextTick(() => getUserMenuItems()[0]?.focus())
}
const onUserMenuKeydown = event => {
  if (!userMenuOpen.value || !['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(event.key)) return
  const items = getUserMenuItems()
  if (!items.length) return
  event.preventDefault()
  const currentIndex = items.indexOf(document.activeElement)
  if (event.key === 'Home') { items[0].focus(); return }
  if (event.key === 'End') { items[items.length - 1].focus(); return }
  if (event.key === 'ArrowDown') { items[currentIndex < 0 ? 0 : (currentIndex + 1) % items.length].focus(); return }
  items[currentIndex <= 0 ? items.length - 1 : currentIndex - 1].focus()
}
const onUserMenuFocusOut = event => { if (event.relatedTarget && !userMenuRef.value?.contains(event.relatedTarget)) closeUserMenu() }
const onUserMenuPointerDown = event => { if (userMenuOpen.value && !userMenuRef.value?.contains(event.target)) closeUserMenu() }
const openSystemInfoFromMenu = () => {
  userMenuOpen.value = false
  userMenuButtonRef.value?.focus()
  showSystemInfo.value = true
}
const logoutFromMenu = () => {
  userMenuOpen.value = false
  handleLogout()
}
const onKeydown = e => {
  if (e.key === 'Escape') {
    if (userMenuOpen.value) { closeUserMenu(true); return }
    sidebarOpen.value = false
    showSystemInfo.value = false
  }
}
watch(() => route.fullPath, () => { sidebarOpen.value = false; closeUserMenu() })
onMounted(() => {
  fetchCondos()
  window.addEventListener('keydown', onKeydown)
  document.addEventListener('pointerdown', onUserMenuPointerDown)
})
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  document.removeEventListener('pointerdown', onUserMenuPointerDown)
})
</script>

