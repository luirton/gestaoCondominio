<template>
  <div class="flex min-h-screen bg-shell-950 text-ink-primary">
    <a href="#main-content" class="skip-link">Pular para o conteúdo principal</a>
    <div v-if="sidebarOpen" class="fixed inset-0 z-40 bg-shell-950/60 backdrop-blur-sm lg:hidden" @click="closeMobileSidebar(true)" aria-hidden="true"></div>
    <aside
      id="app-sidebar"
      :class="[isMini ? 'lg:w-20' : 'lg:w-64', sidebarOpen ? 'translate-x-0' : '-translate-x-full']"
      class="fixed inset-y-0 left-0 z-50 flex w-72 max-w-[85vw] shrink-0 flex-col bg-shell-900 text-white transition-[width,transform] duration-200 ease-out motion-reduce:transition-none lg:static lg:translate-x-0"
    >
      <!-- Marca: mini rail (desktop recolhido) -->
      <div v-if="isMini" class="flex flex-col items-center gap-2 border-b border-shell-700/50 px-3 py-3">
        <span class="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-brand-600 font-bold">CG</span>
        <button
          ref="sidebarToggleRef"
          type="button"
          class="inline-flex h-9 w-9 items-center justify-center rounded-lg text-slate-300 transition-colors hover:bg-shell-800 hover:text-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-300"
          aria-label="Expandir menu lateral"
          aria-controls="app-sidebar-nav"
          :aria-expanded="String(!sidebarCollapsed)"
          @click="toggleSidebarCollapsed"
        >
          <PanelLeftOpen class="h-5 w-5" aria-hidden="true" />
        </button>
      </div>
      <!-- Marca: completa (desktop expandido e drawer mobile) -->
      <div v-else class="flex h-16 items-center gap-2.5 border-b border-shell-700/50 px-4">
        <span class="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-brand-600 font-bold">CG</span>
        <span class="font-bold">CondoGestão</span>
        <button
          ref="sidebarToggleRef"
          type="button"
          class="ml-1 hidden h-9 w-9 items-center justify-center rounded-lg text-slate-300 transition-colors hover:bg-shell-800 hover:text-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-300 lg:inline-flex"
          aria-label="Recolher menu lateral"
          aria-controls="app-sidebar-nav"
          :aria-expanded="String(!sidebarCollapsed)"
          @click="toggleSidebarCollapsed"
        >
          <PanelLeftClose class="h-5 w-5" aria-hidden="true" />
        </button>
        <button
          ref="closeButtonRef"
          type="button"
          class="ml-auto inline-flex h-9 w-9 items-center justify-center rounded-lg text-slate-300 transition-colors hover:bg-shell-800 hover:text-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-300 lg:hidden"
          aria-label="Fechar menu de navegação"
          @click="closeMobileSidebar(true)"
        >
          <X class="h-5 w-5" aria-hidden="true" />
        </button>
      </div>

      <nav id="app-sidebar-nav" aria-label="Navegação principal" :class="isMini ? 'overflow-visible' : 'overflow-y-auto'" class="flex-1 p-3">
        <ul class="space-y-1">
          <li
            v-for="section in navSections"
            :key="section.id"
            class="relative"
            @mouseenter="onSectionMouseEnter(section.id)"
            @mouseleave="onSectionMouseLeave(section.id)"
            @focusin="onSectionFocusIn(section.id, $event)"
            @focusout="onSectionFocusOut(section.id, $event)"
          >
            <!-- Modo mini (desktop recolhido): ícones + flyout -->
            <template v-if="isMini">
              <router-link
                v-if="section.items.length === 1"
                :to="section.items[0].to"
                :title="section.items[0].label"
                :aria-label="section.items[0].label"
                :aria-current="isItemActive(section.items[0]) ? 'page' : undefined"
                :class="[isItemActive(section.items[0]) ? activeItemClasses : inactiveItemClasses, 'relative mx-auto flex h-11 w-11 items-center justify-center rounded-xl transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-300']"
                @click="onNavLinkClick"
              >
                <component :is="section.items[0].icon" class="h-5 w-5" aria-hidden="true" />
              </router-link>
              <template v-else>
                <button
                  :id="'nav-group-' + section.id"
                  type="button"
                  :aria-label="'Abrir submenu ' + section.label"
                  :aria-haspopup="'true'"
                  :aria-expanded="String(activeFlyoutId === section.id)"
                  :aria-controls="'nav-flyout-' + section.id"
                  :class="[miniGroupStateClasses(section), 'relative mx-auto flex h-11 w-11 items-center justify-center rounded-xl transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-300']"
                  @click="onFlyoutButtonClick(section.id)"
                  @keydown="onFlyoutButtonKeydown(section.id, $event)"
                >
                  <component :is="section.icon" class="h-5 w-5" aria-hidden="true" />
                </button>
                <div
                  v-show="activeFlyoutId === section.id"
                  :id="'nav-flyout-' + section.id"
                  role="region"
                  :aria-labelledby="'nav-flyout-title-' + section.id"
                  class="absolute left-full top-0 z-50 pl-2"
                >
                  <div class="max-h-[calc(100vh-6rem)] w-64 overflow-y-auto rounded-2xl border border-surface-border bg-white p-2 text-ink-primary shadow-card-hover">
                    <p :id="'nav-flyout-title-' + section.id" class="px-3 pb-1.5 pt-2 text-[11px] font-bold uppercase tracking-widest text-ink-muted">{{ section.label }}</p>
                    <router-link
                      v-for="item in section.items"
                      :key="item.to"
                      :to="item.to"
                      :aria-current="isItemActive(item) ? 'page' : undefined"
                      :class="[isItemActive(item) ? 'border-brand-200 bg-brand-50 text-brand-800' : 'border-transparent text-ink-body hover:bg-surface-subtle hover:text-ink-primary', 'flex min-h-[40px] items-center gap-2.5 rounded-xl border px-3 py-2 text-sm font-semibold transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-brand-600']"
                      @click="onNavLinkClick"
                    >
                      <component :is="item.icon" :class="isItemActive(item) ? 'text-brand-700' : 'text-ink-muted'" class="h-4 w-4 shrink-0" aria-hidden="true" />
                      <span>{{ item.label }}</span>
                    </router-link>
                  </div>
                </div>
              </template>
            </template>

            <!-- Modo completo (desktop expandido e drawer mobile) -->
            <template v-else>
              <router-link
                v-if="section.items.length === 1"
                :to="section.items[0].to"
                :aria-current="isItemActive(section.items[0]) ? 'page' : undefined"
                :class="[isItemActive(section.items[0]) ? activeItemClasses : inactiveItemClasses, fullItemClasses]"
                @click="onNavLinkClick"
              >
                <component :is="section.items[0].icon" class="h-5 w-5 shrink-0" aria-hidden="true" />
                <span>{{ section.items[0].label }}</span>
              </router-link>
              <template v-else>
                <button
                  type="button"
                  class="flex min-h-[44px] w-full items-center gap-2 rounded-xl px-3 py-2 text-left transition-colors hover:bg-shell-800/60 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-300"
                  :aria-expanded="String(isSectionOpen(section.id))"
                  :aria-controls="'nav-section-' + section.id"
                  @click="toggleSection(section.id)"
                >
                  <component :is="section.icon" class="h-4 w-4 shrink-0 text-slate-400" aria-hidden="true" />
                  <span class="flex-1 text-[11px] font-bold uppercase tracking-widest text-slate-400">{{ section.label }}</span>
                  <ChevronDown class="h-3.5 w-3.5 shrink-0 text-slate-400 transition-transform motion-reduce:transition-none" :class="{ 'rotate-180': isSectionOpen(section.id) }" aria-hidden="true" />
                </button>
                <ul v-show="isSectionOpen(section.id)" :id="'nav-section-' + section.id" class="mt-1 ml-5 space-y-1 border-l border-shell-700/60 pl-2">
                  <li v-for="item in section.items" :key="item.to">
                    <router-link
                      :to="item.to"
                      :aria-current="isItemActive(item) ? 'page' : undefined"
                      :class="[isItemActive(item) ? activeItemClasses : inactiveItemClasses, fullItemClasses]"
                      @click="onNavLinkClick"
                    >
                      <component :is="item.icon" class="h-5 w-5 shrink-0" aria-hidden="true" />
                      <span>{{ item.label }}</span>
                    </router-link>
                  </li>
                </ul>
              </template>
            </template>
          </li>
        </ul>
      </nav>
    </aside>
    <div class="flex min-w-0 flex-1 flex-col overflow-hidden bg-surface-canvas lg:my-2 lg:mr-2 lg:rounded-3xl lg:border lg:border-shell-700/40 lg:shadow-2xl">
      <header class="flex h-16 shrink-0 items-center justify-between gap-3 border-b border-surface-border bg-white px-4 sm:px-6">
        <div class="flex min-w-0 items-center gap-3">
          <button
            ref="mobileMenuButtonRef"
            type="button"
            class="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-lg text-ink-body hover:bg-surface-subtle focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600 lg:hidden"
            aria-label="Abrir menu de navegação"
            aria-controls="app-sidebar"
            :aria-expanded="String(sidebarOpen)"
            @click="openMobileSidebar"
          >
            <Menu class="h-5 w-5" aria-hidden="true" />
          </button>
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
import { Building2, LayoutDashboard, Landmark, Building, Users, Link2, BriefcaseBusiness, BadgeCheck, UserCog, Mail, House, CalendarRange, Wallet, BarChart3, CircleDollarSign, Receipt, FileText, Send, AlertTriangle, Info, LogOut, ChevronDown, PanelLeftClose, PanelLeftOpen, CircleUserRound, Menu, X } from 'lucide-vue-next'
import BaseModal from '@/components/ui/BaseModal.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import { useAuthStore } from '@/stores/auth'
import apiClient from '@/api/client'
import { getJwtExpMs } from '@/utils/jwt'

const route = useRoute(); const router = useRouter(); const authStore = useAuthStore()
const FLYOUT_CLOSE_DELAY_MS = 120
const SECTIONS_STORAGE_KEY = 'sidebar_sections_open'

const listaCondominiosGeral = ref([]); const sidebarOpen = ref(false); const sidebarCollapsed = ref(localStorage.getItem('sidebar_collapsed') === 'true'); const showSystemInfo = ref(false)
const userMenuRef = ref(null); const userMenuButtonRef = ref(null); const userMenuOpen = ref(false)
const sidebarToggleRef = ref(null); const closeButtonRef = ref(null); const mobileMenuButtonRef = ref(null)
const condoContextReady = ref(Boolean(authStore.activeCondominioId))
const userFullName = computed(() => authStore.displayName || 'Usuário')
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
  const sections = [{ id:'geral',label:'Visão Geral',icon:LayoutDashboard,items:[item('Dashboard','/',LayoutDashboard)] }]
  if (canViewManagement.value) sections.push({ id:'financeiro',label:'Financeiro & Prestação',icon:Landmark,items:[item('Dashboard Financeiro','/prestacao',BarChart3),item('Períodos de Prestação','/prestacao/periodos',CalendarRange),item('Lançar Pagamentos','/prestacao/pagamentos',CircleDollarSign),item('Despesas (Fixas/Var.)','/prestacao/despesas',Receipt),item('Prestação de Contas','/prestacao/relatorio',FileText),item('Envio de Boletos','/boletos',Send),item('Inadimplência e Nada Consta','/inadimplencia',AlertTriangle),item('Prestações Publicadas','/prestacao/morador',BadgeCheck)] })
  if (canViewManagement.value) sections.push({ id:'cadastros',label:'Cadastros',icon:Building2,items:[item('Condomínios','/condominios',Building),item('Unidades','/unidades',House),item('Pessoas','/pessoas',Users),item('Vínculos','/vinculos',Link2),item('Funcionários','/funcionarios',BriefcaseBusiness),item('Cargos e Mandatos','/cargos',BadgeCheck),...(canViewUsers.value?[item('Usuários','/usuarios',UserCog),item('Configuração de E-mail / SMTP','/configuracao-smtp',Mail)]:[])] })
  const area = [item('Meu Espaço','/meu-espaco',House),item('Minhas Finanças','/minhas-financas',Wallet),item('Reserva de Deck','/reservas',CalendarRange)]
  if (!canViewManagement.value && !isInquilinoView.value) area.push(item('Prestações Publicadas','/prestacao/morador',BadgeCheck),item('Prestação de Contas','/prestacao/relatorio',FileText))
  sections.push({ id:'morador',label:'Área do Morador',icon:CircleUserRound,items:area }); return sections
})

// ---------- Layout: breakpoint, mini rail e drawer mobile ----------
const getDesktopMediaQuery = () => {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return null
  return window.matchMedia('(min-width: 1024px)')
}
let desktopMediaQuery = null
const isDesktop = ref(Boolean(getDesktopMediaQuery()?.matches))
const isMini = computed(() => sidebarCollapsed.value && isDesktop.value)
const onBreakpointChange = event => {
  isDesktop.value = event.matches
  closeFlyout()
  if (event.matches) sidebarOpen.value = false
}
const toggleSidebarCollapsed = () => {
  closeFlyout()
  sidebarCollapsed.value = !sidebarCollapsed.value
  localStorage.setItem('sidebar_collapsed', String(sidebarCollapsed.value))
  nextTick(() => sidebarToggleRef.value?.focus())
}
const openMobileSidebar = () => {
  closeFlyout()
  sidebarOpen.value = true
  nextTick(() => closeButtonRef.value?.focus())
}
const closeMobileSidebar = (restoreFocus = true) => {
  const wasOpen = sidebarOpen.value
  sidebarOpen.value = false
  if (restoreFocus && wasOpen) nextTick(() => mobileMenuButtonRef.value?.focus())
}

// ---------- Seções expansíveis (modo completo) ----------
const defaultOpenSections = () => ({ geral: true, financeiro: true, cadastros: true, morador: true })
const loadOpenSections = () => {
  const base = defaultOpenSections()
  try {
    const raw = localStorage.getItem(SECTIONS_STORAGE_KEY)
    if (!raw) return base
    const parsed = JSON.parse(raw)
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) return base
    for (const id of Object.keys(base)) {
      if (typeof parsed[id] === 'boolean') base[id] = parsed[id]
    }
    return base
  } catch (err) {
    return base
  }
}
const openSections = ref(loadOpenSections())
const isSectionOpen = id => openSections.value[id] !== false
const toggleSection = id => {
  openSections.value = { ...openSections.value, [id]: !isSectionOpen(id) }
  try { localStorage.setItem(SECTIONS_STORAGE_KEY, JSON.stringify(openSections.value)) } catch (err) { /* armazenamento indisponível: mantém só em memória */ }
}

// ---------- Flyout (modo mini) ----------
const activeFlyoutId = ref(null)
const flyoutPinned = ref(false)
const pointerInsideSectionId = ref(null)
let flyoutCloseTimer = null
let suppressFocusOpenForId = null
const clearFlyoutTimer = () => {
  if (flyoutCloseTimer) { clearTimeout(flyoutCloseTimer); flyoutCloseTimer = null }
}
const closeFlyout = ({ restoreFocus = false } = {}) => {
  clearFlyoutTimer()
  const flyoutId = activeFlyoutId.value
  activeFlyoutId.value = null
  flyoutPinned.value = false
  pointerInsideSectionId.value = null
  if (restoreFocus && flyoutId) {
    // Devolve o foco ao botão do grupo sem que o focusin reabra o flyout.
    suppressFocusOpenForId = flyoutId
    nextTick(() => {
      document.getElementById('nav-group-' + flyoutId)?.focus()
      if (suppressFocusOpenForId === flyoutId) suppressFocusOpenForId = null
    })
  }
}
const openFlyout = (sectionId, { pin = false } = {}) => {
  if (!isMini.value) return
  clearFlyoutTimer()
  if (activeFlyoutId.value !== sectionId) {
    activeFlyoutId.value = sectionId
    flyoutPinned.value = pin
  } else if (pin) {
    flyoutPinned.value = true
  }
}
const onSectionMouseEnter = sectionId => {
  if (!isMini.value) return
  pointerInsideSectionId.value = sectionId
  clearFlyoutTimer()
  if (activeFlyoutId.value !== sectionId) {
    activeFlyoutId.value = sectionId
    flyoutPinned.value = false
  }
}
const onSectionMouseLeave = sectionId => {
  if (!isMini.value) return
  if (pointerInsideSectionId.value === sectionId) pointerInsideSectionId.value = null
  clearFlyoutTimer()
  if (activeFlyoutId.value !== sectionId) return
  flyoutCloseTimer = setTimeout(() => {
    flyoutCloseTimer = null
    if (!isMini.value || activeFlyoutId.value !== sectionId || flyoutPinned.value) return
    const flyoutEl = document.getElementById('nav-flyout-' + sectionId)
    if (flyoutEl && flyoutEl.contains(document.activeElement)) return
    closeFlyout()
  }, FLYOUT_CLOSE_DELAY_MS)
}
const onSectionFocusIn = (sectionId, event) => {
  if (!isMini.value) return
  if (suppressFocusOpenForId === sectionId && event?.target?.id === 'nav-group-' + sectionId) {
    suppressFocusOpenForId = null
    return
  }
  if (activeFlyoutId.value !== sectionId) {
    clearFlyoutTimer()
    activeFlyoutId.value = sectionId
    flyoutPinned.value = false
  }
}
const onSectionFocusOut = (sectionId, event) => {
  if (!isMini.value || activeFlyoutId.value !== sectionId) return
  const nextTarget = event.relatedTarget
  if (nextTarget && event.currentTarget.contains(nextTarget)) return
  if (!nextTarget && pointerInsideSectionId.value === sectionId) return
  closeFlyout()
}
const onFlyoutButtonClick = sectionId => {
  if (!isMini.value) return
  clearFlyoutTimer()
  if (activeFlyoutId.value === sectionId) {
    if (flyoutPinned.value) { closeFlyout(); return }
    flyoutPinned.value = true
    return
  }
  activeFlyoutId.value = sectionId
  flyoutPinned.value = true
}
const onFlyoutButtonKeydown = (sectionId, event) => {
  if (!isMini.value || !['ArrowRight', 'ArrowDown'].includes(event.key)) return
  event.preventDefault()
  clearFlyoutTimer()
  if (activeFlyoutId.value !== sectionId) {
    activeFlyoutId.value = sectionId
    flyoutPinned.value = false
  }
  nextTick(() => {
    const flyoutEl = document.getElementById('nav-flyout-' + sectionId)
    flyoutEl?.querySelector('a')?.focus()
  })
}

// ---------- Rotas ativas ----------
const isItemActive = item => route.path === item.to || (item.to !== '/prestacao' && route.path.startsWith(item.to + '/'))
const isSectionActive = section => section.items.some(isItemActive)
const activeItemClasses = 'border border-brand-400/30 bg-brand-600/20 text-white shadow-sm before:absolute before:left-0 before:h-6 before:w-1 before:rounded-r before:bg-brand-400'
const inactiveItemClasses = 'border border-transparent text-slate-300 hover:bg-shell-800 hover:text-white'
const fullItemClasses = 'relative flex min-h-[44px] items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-semibold transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-300'
const miniGroupStateClasses = section => {
  if (isSectionActive(section)) return activeItemClasses
  if (activeFlyoutId.value === section.id) return 'border-transparent bg-shell-800 text-white'
  return inactiveItemClasses
}
const onNavLinkClick = () => {
  closeFlyout()
  if (sidebarOpen.value) closeMobileSidebar(false)
}

const fetchCondos = async () => { try { const res=await apiClient.get('/condominios/'); listaCondominiosGeral.value=res.data.results||res.data; if (!authStore.activeCondominioId && listaCondominiosGeral.value.length) authStore.setActiveCondominio(listaCondominiosGeral.value[0].id) } catch(err) { console.error('Erro ao buscar condomínios:',err) } finally { condoContextReady.value=true } }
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
const onDocumentPointerDown = event => {
  if (activeFlyoutId.value) {
    const flyoutEl = document.getElementById('nav-flyout-' + activeFlyoutId.value)
    const triggerEl = document.getElementById('nav-group-' + activeFlyoutId.value)
    const clickedInsideFlyout = flyoutEl && flyoutEl.contains(event.target)
    const clickedTrigger = triggerEl && triggerEl.contains(event.target)
    if (!clickedInsideFlyout && !clickedTrigger) closeFlyout()
  }
  if (userMenuOpen.value && !userMenuRef.value?.contains(event.target)) closeUserMenu()
}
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
  if (e.key !== 'Escape') return
  if (activeFlyoutId.value) { closeFlyout({ restoreFocus: true }); return }
  if (userMenuOpen.value) { closeUserMenu(true); return }
  if (sidebarOpen.value) { closeMobileSidebar(true); return }
  if (showSystemInfo.value) { showSystemInfo.value = false; userMenuButtonRef.value?.focus() }
}
// ---------- Verificação proativa de expiração da sessão ----------
const MAX_SESSION_TIMEOUT_MS = 2147483647
let sessionTimerId = null
const clearSessionTimer = () => {
  if (sessionTimerId !== null) {
    clearTimeout(sessionTimerId)
    sessionTimerId = null
  }
}
const scheduleSessionCheck = () => {
  clearSessionTimer()
  const expMs = getJwtExpMs(authStore.accessToken)
  if (!Number.isFinite(expMs)) return
  const delay = Math.min(Math.max(0, expMs - Date.now() + 1000), MAX_SESSION_TIMEOUT_MS)
  sessionTimerId = window.setTimeout(() => {
    sessionTimerId = null
    authStore.checkSessionExpiration()
  }, delay)
}
const verifySessionActivity = () => {
  const expired = authStore.checkSessionExpiration()
  if (!expired) scheduleSessionCheck()
}
const onVisibilityChange = () => {
  if (document.visibilityState === 'visible') verifySessionActivity()
}
const onWindowFocus = () => {
  verifySessionActivity()
}
watch(() => authStore.accessToken, scheduleSessionCheck, { immediate: true })

watch(() => route.fullPath, () => {
  closeFlyout()
  if (sidebarOpen.value) closeMobileSidebar(false)
  closeUserMenu()
})
onMounted(() => {
  fetchCondos()
  desktopMediaQuery = getDesktopMediaQuery()
  if (desktopMediaQuery) {
    isDesktop.value = desktopMediaQuery.matches
    if (typeof desktopMediaQuery.addEventListener === 'function') desktopMediaQuery.addEventListener('change', onBreakpointChange)
    else if (typeof desktopMediaQuery.addListener === 'function') desktopMediaQuery.addListener(onBreakpointChange)
  }
  window.addEventListener('keydown', onKeydown)
  document.addEventListener('pointerdown', onDocumentPointerDown)
  document.addEventListener('visibilitychange', onVisibilityChange)
  window.addEventListener('focus', onWindowFocus)
})
onBeforeUnmount(() => {
  clearFlyoutTimer()
  clearSessionTimer()
  if (desktopMediaQuery) {
    if (typeof desktopMediaQuery.removeEventListener === 'function') desktopMediaQuery.removeEventListener('change', onBreakpointChange)
    else if (typeof desktopMediaQuery.removeListener === 'function') desktopMediaQuery.removeListener(onBreakpointChange)
  }
  window.removeEventListener('keydown', onKeydown)
  document.removeEventListener('pointerdown', onDocumentPointerDown)
  document.removeEventListener('visibilitychange', onVisibilityChange)
  window.removeEventListener('focus', onWindowFocus)
})
</script>
