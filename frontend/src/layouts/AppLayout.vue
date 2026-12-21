<template>
  <div class="flex h-screen supports-[height:100dvh]:h-[100dvh] bg-slate-50 overflow-hidden">
    <!-- Backdrop escuro para Smartphone e Tablet quando o menu estiver aberto -->
    <div
      v-if="sidebarOpen"
      @click="sidebarOpen = false"
      class="fixed inset-0 bg-slate-950/65 backdrop-blur-[2px] z-40 lg:hidden transition-opacity"
      aria-hidden="true"
    ></div>

    <!-- Modal Informativo do Sistema ("i") -->
    <div
      v-if="showSystemInfo"
      @click.self="showSystemInfo = false"
      class="fixed inset-0 z-[60] flex items-center justify-center bg-slate-950/60 backdrop-blur-xs p-4"
    >
      <div class="bg-slate-900 border border-slate-700/80 text-slate-200 rounded-2xl shadow-2xl max-w-sm w-full overflow-hidden">
        <div class="p-5 border-b border-slate-800 flex items-center justify-between bg-slate-900/90">
          <div class="flex items-center gap-3">
            <div class="w-10 h-10 rounded-xl bg-gradient-to-br from-blue-500 to-blue-700 flex items-center justify-center font-bold text-white shadow-lg shadow-blue-500/30 shrink-0">
              CG
            </div>
            <div>
              <h2 class="font-bold text-base text-white tracking-tight">CondoGestão</h2>
              <span class="inline-block text-[11px] px-2 py-0.5 rounded-full bg-blue-950 text-blue-300 border border-blue-800/80 font-semibold mt-0.5">
                Versão 1.0
              </span>
            </div>
          </div>
          <button
            type="button"
            @click="showSystemInfo = false"
            class="p-1.5 rounded-xl text-slate-400 hover:text-white hover:bg-slate-800 transition"
            aria-label="Fechar informações do sistema"
          >
            <svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <div class="p-5 space-y-4 text-xs">
          <p class="text-slate-300 leading-relaxed">
            Plataforma integrada de administração condominial, prestação de contas, transparência financeira e autoatendimento do morador.
          </p>

          <div class="bg-slate-800/70 border border-slate-700/60 rounded-xl p-3.5 space-y-2">
            <div class="flex items-center justify-between">
              <span class="text-slate-400">Sistema</span>
              <span class="font-semibold text-white">CondoGestão Administração</span>
            </div>
            <div class="flex items-center justify-between">
              <span class="text-slate-400">Versão</span>
              <span class="font-mono font-semibold text-emerald-400">v1.0.0</span>
            </div>
            <div class="flex items-center justify-between">
              <span class="text-slate-400">Condomínio Ativo</span>
              <span class="font-semibold text-slate-200 truncate max-w-[170px]" :title="condominioAtivoNome">
                {{ condominioAtivoNome }}
              </span>
            </div>
            <div class="flex items-center justify-between">
              <span class="text-slate-400">Perfil em Uso</span>
              <span class="px-2 py-0.5 rounded-full text-[10px] font-semibold" :class="roleBadgeClass">
                {{ roleDisplayName }}
              </span>
            </div>
          </div>
        </div>

        <div class="px-5 py-3.5 bg-slate-950/60 border-t border-slate-800 flex justify-end">
          <button
            type="button"
            @click="showSystemInfo = false"
            class="px-4 py-1.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold transition shadow-sm"
          >
            Fechar
          </button>
        </div>
      </div>
    </div>

    <!-- Sidebar (Drawer deslizante em Smartphone/Tablet, retrátil no estilo Hambúrguer no PC lg+) -->
    <aside
      :class="[
        sidebarOpen ? 'translate-x-0' : '-translate-x-full',
        sidebarCollapsed ? 'lg:w-20' : 'lg:w-64'
      ]"
      class="fixed inset-y-0 left-0 z-50 w-72 max-w-[85vw] bg-gradient-to-b from-slate-900 via-slate-900 to-slate-950 text-slate-200 border-r border-slate-800/80 flex flex-col shadow-2xl lg:shadow-xl transform transition-all duration-200 ease-in-out lg:static lg:translate-x-0 shrink-0 overflow-y-auto overscroll-contain lg:overflow-hidden"
    >
      <!-- Bloco Unificado: Controles (Hambúrguer / Info) + Usuário & Condomínio -->
      <div
        :class="sidebarCollapsed ? 'lg:mx-2 lg:my-2.5 lg:p-2 lg:flex lg:flex-col lg:items-center lg:space-y-2.5' : 'p-3.5 mx-3 my-3 space-y-3'"
        class="p-3.5 mx-3 my-3 bg-slate-800/60 rounded-2xl border border-slate-700/60 shadow-sm shrink-0 transition-all"
      >
        <!-- Modo Recolhido no Desktop: Hambúrguer no topo -->
        <button
          v-if="sidebarCollapsed"
          type="button"
          @click="toggleDesktopSidebar"
          class="hidden lg:inline-flex w-9 h-9 items-center justify-center rounded-xl text-slate-300 hover:text-white bg-slate-900/80 hover:bg-slate-800 border border-slate-700/70 transition cursor-pointer"
          title="Expandir menu"
          aria-label="Expandir menu lateral"
        >
          <svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>

        <!-- Linha Superior Mesclada: Avatar + Nome/Perfil + Botões ("i" e Hambúrguer/Fechar) -->
        <div
          class="flex items-center justify-between gap-2"
          :class="sidebarCollapsed ? 'lg:justify-center' : ''"
        >
          <div
            class="flex items-center min-w-0"
            :class="sidebarCollapsed ? 'lg:justify-center' : 'space-x-2.5 flex-1'"
            :title="`${userFullName} (${roleDisplayName}) - ${condominioAtivoNome}`"
          >
            <div
              @click="sidebarCollapsed ? toggleDesktopSidebar() : null"
              :class="sidebarCollapsed ? 'lg:cursor-pointer' : ''"
              class="w-9 h-9 rounded-xl bg-gradient-to-br from-blue-500 to-indigo-600 flex items-center justify-center font-bold text-white text-sm shadow-md shrink-0"
            >
              {{ (authStore.user?.first_name || authStore.user?.username || 'U').charAt(0).toUpperCase() }}
            </div>
            <div class="min-w-0 flex-1" :class="sidebarCollapsed ? 'lg:hidden' : ''">
              <p class="text-xs font-bold text-white truncate leading-tight">
                {{ userFullName }}
              </p>
              <div class="flex items-center gap-1.5 mt-1">
                <span class="inline-block text-[10px] px-2 py-0.5 rounded-full font-semibold leading-none" :class="roleBadgeClass">
                  {{ roleDisplayName }}
                </span>
              </div>
            </div>
          </div>

          <!-- Ações integradas no canto direito do card (quando expandido ou no mobile) -->
          <div class="flex items-center gap-1 shrink-0" :class="sidebarCollapsed ? 'lg:hidden' : ''">
            <!-- Botão "i" Informativo do Sistema -->
            <button
              type="button"
              @click="showSystemInfo = true"
              class="w-7 h-7 rounded-lg text-slate-400 hover:text-blue-300 hover:bg-slate-700/60 flex items-center justify-center transition cursor-pointer"
              title="Informações do sistema"
              aria-label="Informações do sistema"
            >
              <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </button>

            <!-- Botão Hambúrguer (Desktop: recolher menu) -->
            <button
              type="button"
              @click="toggleDesktopSidebar"
              class="hidden lg:inline-flex w-7 h-7 items-center justify-center rounded-lg text-slate-400 hover:text-white hover:bg-slate-700/60 transition cursor-pointer"
              title="Recolher menu"
              aria-label="Recolher menu lateral"
            >
              <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16M4 18h16" />
              </svg>
            </button>

            <!-- Botão Fechar Menu (Mobile/Tablet) -->
            <button
              type="button"
              @click="sidebarOpen = false"
              class="lg:hidden w-7 h-7 inline-flex items-center justify-center rounded-lg text-slate-400 hover:text-white hover:bg-slate-700/60 transition"
              aria-label="Fechar menu"
            >
              <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        </div>

        <!-- Modo Recolhido no Desktop: Botão "i" compacto abaixo do avatar -->
        <button
          v-if="sidebarCollapsed"
          type="button"
          @click="showSystemInfo = true"
          class="hidden lg:inline-flex w-8 h-8 items-center justify-center rounded-lg text-slate-400 hover:text-blue-300 hover:bg-slate-700/60 transition cursor-pointer"
          title="Informações do sistema"
          aria-label="Informações do sistema"
        >
          <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
        </button>

        <!-- Condomínio Ativo (oculto no modo recolhido desktop) -->
        <div class="pt-2.5 border-t border-slate-700/50" :class="sidebarCollapsed ? 'lg:hidden' : ''">
          <label class="block text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1 flex items-center gap-1">
            <span>🏢</span> Condomínio Ativo
          </label>
          <div v-if="meusCondominios.length > 1 || authStore.user?.is_superuser">
            <select
              :value="authStore.activeCondominioId"
              @change="handleCondominioChange($event.target.value)"
              class="w-full text-xs font-semibold bg-slate-950/90 border border-slate-700/80 rounded-xl px-2.5 py-1.5 text-white focus:outline-none focus:border-blue-500 shadow-inner"
            >
              <option v-for="c in meusCondominios" :key="c.id" :value="String(c.id)">
                {{ c.nome }}
              </option>
            </select>
          </div>
          <div v-else class="text-[11px] font-semibold text-slate-200 bg-slate-950/60 px-2.5 py-1.5 rounded-xl border border-slate-700/50 truncate" :title="condominioAtivoNome">
            {{ condominioAtivoNome }}
          </div>
        </div>

        <!-- Seletor rápido de Perfil (caso o usuário tenha múltiplos perfis) -->
        <div
          v-if="authStore.user?.perfis?.length > 1 || authStore.user?.is_superuser"
          class="pt-2.5 border-t border-slate-700/50"
          :class="sidebarCollapsed ? 'lg:hidden' : ''"
        >
          <label class="block text-[10px] font-bold uppercase tracking-wider text-slate-400 mb-1">Alternar Visão:</label>
          <select
            :value="authStore.currentRole"
            @change="handleProfileChange($event.target.value)"
            class="w-full text-xs bg-slate-950/90 border border-slate-700/80 rounded-xl px-2.5 py-1.5 text-slate-200 focus:outline-none focus:border-blue-500"
          >
            <option value="SINDICO">Síndico (Total)</option>
            <option value="SUBSINDICO">{{ authStore.isSubSindicoAcessoTotal ? 'Subsíndico (Acesso Total)' : 'Subsíndico' }}</option>
            <option value="CONSELHEIRO">Conselheiro</option>
            <option value="CONDOMINO">Condômino</option>
            <option value="INQUILINO">Inquilino</option>
            <option value="FUNCIONARIO">Funcionário</option>
          </select>
        </div>
      </div>

      <!-- Navigation Links -->
      <nav class="flex-1 lg:overflow-y-auto px-3 space-y-1 py-1.5">
        <router-link
          v-if="!isInquilinoView"
          to="/"
          title="Dashboard"
          :class="[
            $route.name === 'Dashboard'
              ? 'bg-gradient-to-r from-blue-600 to-blue-500 text-white shadow-md shadow-blue-600/20 border border-blue-400/25'
              : 'text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent',
            sidebarCollapsed ? 'lg:justify-center lg:px-0' : 'px-3'
          ]"
          class="group flex items-center py-2 rounded-xl text-xs font-semibold transition-all"
        >
          <span
            :class="[
              sidebarCollapsed ? 'lg:mr-0 mr-2.5' : 'mr-2.5',
              $route.name === 'Dashboard' ? 'bg-white/20 text-white' : 'bg-slate-800/90 text-blue-400 group-hover:bg-slate-700/80 group-hover:text-blue-300'
            ]"
            class="w-7 h-7 rounded-lg flex items-center justify-center shrink-0 transition-colors"
          >
            <!-- Ícone de Painel / Grid Dashboard -->
            <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 5a1 1 0 011-1h4a1 1 0 011 1v5a1 1 0 01-1 1H5a1 1 0 01-1-1V5zm10 0a1 1 0 011-1h4a1 1 0 011 1v2a1 1 0 01-1 1h-4a1 1 0 01-1-1V5zM4 15a1 1 0 011-1h4a1 1 0 011 1v4a1 1 0 01-1 1H5a1 1 0 01-1-1v-4zm10-3a1 1 0 011-1h4a1 1 0 011 1v7a1 1 0 01-1 1h-4a1 1 0 01-1-1v-7z" />
            </svg>
          </span>
          <span :class="sidebarCollapsed ? 'lg:hidden' : ''" class="truncate">Dashboard</span>
        </router-link>

        <div
          v-if="canViewManagement"
          :class="sidebarCollapsed ? 'lg:hidden' : ''"
          class="pt-3.5 pb-1 px-2 flex items-center gap-2 text-[10px] font-bold uppercase tracking-widest text-slate-500"
        >
          <span>Prestação de Contas</span>
          <span class="flex-1 border-t border-slate-800/80"></span>
        </div>
        <div v-if="canViewManagement && sidebarCollapsed" class="hidden lg:block my-2 border-t border-slate-800 mx-2"></div>

        <router-link
          v-if="canViewManagement"
          to="/prestacao"
          title="Dashboard Financeiro"
          :class="[
            $route.path === '/prestacao'
              ? 'bg-gradient-to-r from-blue-600 to-blue-500 text-white shadow-md shadow-blue-600/20 border border-blue-400/25'
              : 'text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent',
            sidebarCollapsed ? 'lg:justify-center lg:px-0' : 'px-3'
          ]"
          class="group flex items-center py-2 rounded-xl text-xs font-semibold transition-all"
        >
          <span
            :class="[
              sidebarCollapsed ? 'lg:mr-0 mr-2.5' : 'mr-2.5',
              $route.path === '/prestacao' ? 'bg-white/20 text-white' : 'bg-slate-800/90 text-indigo-400 group-hover:bg-slate-700/80 group-hover:text-indigo-300'
            ]"
            class="w-7 h-7 rounded-lg flex items-center justify-center shrink-0 transition-colors"
          >
            <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
            </svg>
          </span>
          <span :class="sidebarCollapsed ? 'lg:hidden' : ''" class="truncate">Dashboard Financeiro</span>
        </router-link>

        <router-link
          v-if="canViewManagement"
          to="/prestacao/periodos"
          title="Períodos & Parâmetros"
          :class="[
            $route.path.startsWith('/prestacao/periodos')
              ? 'bg-gradient-to-r from-blue-600 to-blue-500 text-white shadow-md shadow-blue-600/20 border border-blue-400/25'
              : 'text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent',
            sidebarCollapsed ? 'lg:justify-center lg:px-0' : 'px-3'
          ]"
          class="group flex items-center py-2 rounded-xl text-xs font-semibold transition-all"
        >
          <span
            :class="[
              sidebarCollapsed ? 'lg:mr-0 mr-2.5' : 'mr-2.5',
              $route.path.startsWith('/prestacao/periodos') ? 'bg-white/20 text-white' : 'bg-slate-800/90 text-slate-400 group-hover:bg-slate-700/80 group-hover:text-white'
            ]"
            class="w-7 h-7 rounded-lg flex items-center justify-center shrink-0 transition-colors"
          >
            <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
            </svg>
          </span>
          <span :class="sidebarCollapsed ? 'lg:hidden' : ''" class="truncate">Períodos & Parâmetros</span>
        </router-link>

        <router-link
          v-if="canViewManagement"
          to="/prestacao/pagamentos"
          title="Lançar Pagamentos"
          :class="[
            $route.path.startsWith('/prestacao/pagamentos')
              ? 'bg-gradient-to-r from-blue-600 to-blue-500 text-white shadow-md shadow-blue-600/20 border border-blue-400/25'
              : 'text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent',
            sidebarCollapsed ? 'lg:justify-center lg:px-0' : 'px-3'
          ]"
          class="group flex items-center py-2 rounded-xl text-xs font-semibold transition-all"
        >
          <span
            :class="[
              sidebarCollapsed ? 'lg:mr-0 mr-2.5' : 'mr-2.5',
              $route.path.startsWith('/prestacao/pagamentos') ? 'bg-white/20 text-white' : 'bg-slate-800/90 text-emerald-400 group-hover:bg-slate-700/80 group-hover:text-emerald-300'
            ]"
            class="w-7 h-7 rounded-lg flex items-center justify-center shrink-0 transition-colors"
          >
            <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </span>
          <span :class="sidebarCollapsed ? 'lg:hidden' : ''" class="truncate">Lançar Pagamentos</span>
        </router-link>

        <router-link
          v-if="canViewManagement"
          to="/prestacao/despesas"
          title="Despesas (Fixas/Var.)"
          :class="[
            $route.path.startsWith('/prestacao/despesas')
              ? 'bg-gradient-to-r from-blue-600 to-blue-500 text-white shadow-md shadow-blue-600/20 border border-blue-400/25'
              : 'text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent',
            sidebarCollapsed ? 'lg:justify-center lg:px-0' : 'px-3'
          ]"
          class="group flex items-center py-2 rounded-xl text-xs font-semibold transition-all"
        >
          <span
            :class="[
              sidebarCollapsed ? 'lg:mr-0 mr-2.5' : 'mr-2.5',
              $route.path.startsWith('/prestacao/despesas') ? 'bg-white/20 text-white' : 'bg-slate-800/90 text-amber-400 group-hover:bg-slate-700/80 group-hover:text-amber-300'
            ]"
            class="w-7 h-7 rounded-lg flex items-center justify-center shrink-0 transition-colors"
          >
            <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 9V7a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2m2 4h10a2 2 0 002-2v-6a2 2 0 00-2-2H9a2 2 0 00-2 2v6a2 2 0 002 2zm7-5a2 2 0 11-4 0 2 2 0 014 0z" />
            </svg>
          </span>
          <span :class="sidebarCollapsed ? 'lg:hidden' : ''" class="truncate">Despesas (Fixas/Var.)</span>
        </router-link>

        <router-link
          v-if="canViewManagement"
          to="/prestacao/relatorio"
          title="Prestação de Contas"
          :class="[
            $route.path.startsWith('/prestacao/relatorio')
              ? 'bg-gradient-to-r from-blue-600 to-blue-500 text-white shadow-md shadow-blue-600/20 border border-blue-400/25'
              : 'text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent',
            sidebarCollapsed ? 'lg:justify-center lg:px-0' : 'px-3'
          ]"
          class="group flex items-center py-2 rounded-xl text-xs font-semibold transition-all"
        >
          <span
            :class="[
              sidebarCollapsed ? 'lg:mr-0 mr-2.5' : 'mr-2.5',
              $route.path.startsWith('/prestacao/relatorio') ? 'bg-white/20 text-white' : 'bg-slate-800/90 text-slate-400 group-hover:bg-slate-700/80 group-hover:text-white'
            ]"
            class="w-7 h-7 rounded-lg flex items-center justify-center shrink-0 transition-colors"
          >
            <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
          </span>
          <span :class="sidebarCollapsed ? 'lg:hidden' : ''" class="truncate">Prestação de Contas</span>
        </router-link>

        <router-link
          v-if="canViewManagement"
          to="/boletos"
          title="Envio de Boletos"
          :class="[
            $route.path.startsWith('/boletos')
              ? 'bg-gradient-to-r from-blue-600 to-blue-500 text-white shadow-md shadow-blue-600/20 border border-blue-400/25'
              : 'text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent',
            sidebarCollapsed ? 'lg:justify-center lg:px-0' : 'px-3'
          ]"
          class="group flex items-center py-2 rounded-xl text-xs font-semibold transition-all"
        >
          <span
            :class="[
              sidebarCollapsed ? 'lg:mr-0 mr-2.5' : 'mr-2.5',
              $route.path.startsWith('/boletos') ? 'bg-white/20 text-white' : 'bg-slate-800/90 text-sky-400 group-hover:bg-slate-700/80 group-hover:text-sky-300'
            ]"
            class="w-7 h-7 rounded-lg flex items-center justify-center shrink-0 transition-colors"
          >
            <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
            </svg>
          </span>
          <span :class="sidebarCollapsed ? 'lg:hidden' : ''" class="truncate">Envio de Boletos</span>
        </router-link>

        <router-link
          v-if="canViewManagement"
          to="/inadimplencia"
          title="Inadimplência e Nada Consta"
          :class="[
            $route.path.startsWith('/inadimplencia')
              ? 'bg-gradient-to-r from-rose-600 to-rose-500 text-white shadow-md shadow-rose-600/20 border border-rose-400/25'
              : 'text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent',
            sidebarCollapsed ? 'lg:justify-center lg:px-0' : 'px-3'
          ]"
          class="group flex items-center py-2 rounded-xl text-xs font-semibold transition-all"
        >
          <span
            :class="[
              sidebarCollapsed ? 'lg:mr-0 mr-2.5' : 'mr-2.5',
              $route.path.startsWith('/inadimplencia') ? 'bg-white/20 text-white' : 'bg-slate-800/90 text-rose-400 group-hover:bg-slate-700/80 group-hover:text-rose-300'
            ]"
            class="w-7 h-7 rounded-lg flex items-center justify-center shrink-0 transition-colors"
          >
            <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
          </span>
          <span :class="sidebarCollapsed ? 'lg:hidden' : ''" class="truncate">Inadimplência e Nada Consta</span>
        </router-link>

        <router-link
          v-if="canViewManagement"
          to="/prestacao/morador"
          title="Prestações Publicadas"
          :class="[
            $route.path.startsWith('/prestacao/morador')
              ? 'bg-gradient-to-r from-blue-600 to-blue-500 text-white shadow-md shadow-blue-600/20 border border-blue-400/25'
              : 'text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent',
            sidebarCollapsed ? 'lg:justify-center lg:px-0' : 'px-3'
          ]"
          class="group flex items-center py-2 rounded-xl text-xs font-semibold transition-all"
        >
          <span
            :class="[
              sidebarCollapsed ? 'lg:mr-0 mr-2.5' : 'mr-2.5',
              $route.path.startsWith('/prestacao/morador') ? 'bg-white/20 text-white' : 'bg-slate-800/90 text-emerald-400 group-hover:bg-slate-700/80 group-hover:text-emerald-300'
            ]"
            class="w-7 h-7 rounded-lg flex items-center justify-center shrink-0 transition-colors"
          >
            <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </span>
          <span :class="sidebarCollapsed ? 'lg:hidden' : ''" class="truncate">Prestações Publicadas</span>
        </router-link>

        <div
          v-if="canViewManagement"
          :class="sidebarCollapsed ? 'lg:hidden' : ''"
          class="pt-3.5 pb-1 px-2 flex items-center gap-2 text-[10px] font-bold uppercase tracking-widest text-slate-500"
        >
          <span>Cadastros & Gestão</span>
          <span class="flex-1 border-t border-slate-800/80"></span>
        </div>
        <div v-if="canViewManagement && sidebarCollapsed" class="hidden lg:block my-2 border-t border-slate-800 mx-2"></div>

        <router-link
          v-if="canViewManagement"
          to="/unidades"
          title="Unidades"
          :class="[
            $route.path.startsWith('/unidades')
              ? 'bg-gradient-to-r from-blue-600 to-blue-500 text-white shadow-md shadow-blue-600/20 border border-blue-400/25'
              : 'text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent',
            sidebarCollapsed ? 'lg:justify-center lg:px-0' : 'px-3'
          ]"
          class="group flex items-center py-2 rounded-xl text-xs font-semibold transition-all"
        >
          <span
            :class="[
              sidebarCollapsed ? 'lg:mr-0 mr-2.5' : 'mr-2.5',
              $route.path.startsWith('/unidades') ? 'bg-white/20 text-white' : 'bg-slate-800/90 text-slate-400 group-hover:bg-slate-700/80 group-hover:text-white'
            ]"
            class="w-7 h-7 rounded-lg flex items-center justify-center shrink-0 transition-colors"
          >
            <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 14v3m4-3v3m4-3v3M3 21h18M3 10h18M3 7l9-4 9 4M4 10h16v11H4V10z"/>
            </svg>
          </span>
          <span :class="sidebarCollapsed ? 'lg:hidden' : ''" class="truncate">Unidades</span>
        </router-link>

        <router-link
          v-if="canViewManagement"
          to="/pessoas"
          title="Pessoas"
          :class="[
            $route.path.startsWith('/pessoas')
              ? 'bg-gradient-to-r from-blue-600 to-blue-500 text-white shadow-md shadow-blue-600/20 border border-blue-400/25'
              : 'text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent',
            sidebarCollapsed ? 'lg:justify-center lg:px-0' : 'px-3'
          ]"
          class="group flex items-center py-2 rounded-xl text-xs font-semibold transition-all"
        >
          <span
            :class="[
              sidebarCollapsed ? 'lg:mr-0 mr-2.5' : 'mr-2.5',
              $route.path.startsWith('/pessoas') ? 'bg-white/20 text-white' : 'bg-slate-800/90 text-slate-400 group-hover:bg-slate-700/80 group-hover:text-white'
            ]"
            class="w-7 h-7 rounded-lg flex items-center justify-center shrink-0 transition-colors"
          >
            <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z"/>
            </svg>
          </span>
          <span :class="sidebarCollapsed ? 'lg:hidden' : ''" class="truncate">Pessoas</span>
        </router-link>

        <router-link
          v-if="canViewManagement"
          to="/vinculos"
          title="Vínculos Unidade"
          :class="[
            $route.path.startsWith('/vinculos')
              ? 'bg-gradient-to-r from-blue-600 to-blue-500 text-white shadow-md shadow-blue-600/20 border border-blue-400/25'
              : 'text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent',
            sidebarCollapsed ? 'lg:justify-center lg:px-0' : 'px-3'
          ]"
          class="group flex items-center py-2 rounded-xl text-xs font-semibold transition-all"
        >
          <span
            :class="[
              sidebarCollapsed ? 'lg:mr-0 mr-2.5' : 'mr-2.5',
              $route.path.startsWith('/vinculos') ? 'bg-white/20 text-white' : 'bg-slate-800/90 text-slate-400 group-hover:bg-slate-700/80 group-hover:text-white'
            ]"
            class="w-7 h-7 rounded-lg flex items-center justify-center shrink-0 transition-colors"
          >
            <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1"/>
            </svg>
          </span>
          <span :class="sidebarCollapsed ? 'lg:hidden' : ''" class="truncate">Vínculos Unidade</span>
        </router-link>

        <router-link
          v-if="canViewManagement"
          to="/funcionarios"
          title="Funcionários"
          :class="[
            $route.path.startsWith('/funcionarios')
              ? 'bg-gradient-to-r from-blue-600 to-blue-500 text-white shadow-md shadow-blue-600/20 border border-blue-400/25'
              : 'text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent',
            sidebarCollapsed ? 'lg:justify-center lg:px-0' : 'px-3'
          ]"
          class="group flex items-center py-2 rounded-xl text-xs font-semibold transition-all"
        >
          <span
            :class="[
              sidebarCollapsed ? 'lg:mr-0 mr-2.5' : 'mr-2.5',
              $route.path.startsWith('/funcionarios') ? 'bg-white/20 text-white' : 'bg-slate-800/90 text-slate-400 group-hover:bg-slate-700/80 group-hover:text-white'
            ]"
            class="w-7 h-7 rounded-lg flex items-center justify-center shrink-0 transition-colors"
          >
            <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 13.255A23.931 23.931 0 0112 15c-3.183 0-6.22-.62-9-1.745M16 6V4a2 2 0 00-2-2h-4a2 2 0 00-2 2v2m4 6h.01M5 20h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"/>
            </svg>
          </span>
          <span :class="sidebarCollapsed ? 'lg:hidden' : ''" class="truncate">Funcionários</span>
        </router-link>

        <router-link
          v-if="canViewManagement"
          to="/cargos"
          title="Mandatos & Cargos"
          :class="[
            $route.path.startsWith('/cargos')
              ? 'bg-gradient-to-r from-blue-600 to-blue-500 text-white shadow-md shadow-blue-600/20 border border-blue-400/25'
              : 'text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent',
            sidebarCollapsed ? 'lg:justify-center lg:px-0' : 'px-3'
          ]"
          class="group flex items-center py-2 rounded-xl text-xs font-semibold transition-all"
        >
          <span
            :class="[
              sidebarCollapsed ? 'lg:mr-0 mr-2.5' : 'mr-2.5',
              $route.path.startsWith('/cargos') ? 'bg-white/20 text-white' : 'bg-slate-800/90 text-slate-400 group-hover:bg-slate-700/80 group-hover:text-white'
            ]"
            class="w-7 h-7 rounded-lg flex items-center justify-center shrink-0 transition-colors"
          >
            <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"/>
            </svg>
          </span>
          <span :class="sidebarCollapsed ? 'lg:hidden' : ''" class="truncate">Mandatos & Cargos</span>
        </router-link>

        <div
          v-if="canViewUsers"
          :class="sidebarCollapsed ? 'lg:hidden' : ''"
          class="pt-3.5 pb-1 px-2 flex items-center gap-2 text-[10px] font-bold uppercase tracking-widest text-slate-500"
        >
          <span>Acessos & Segurança</span>
          <span class="flex-1 border-t border-slate-800/80"></span>
        </div>
        <div v-if="canViewUsers && sidebarCollapsed" class="hidden lg:block my-2 border-t border-slate-800 mx-2"></div>

        <router-link
          v-if="canViewUsers"
          to="/usuarios"
          title="Usuários & Perfis"
          :class="[
            $route.path.startsWith('/usuarios')
              ? 'bg-gradient-to-r from-blue-600 to-blue-500 text-white shadow-md shadow-blue-600/20 border border-blue-400/25'
              : 'text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent',
            sidebarCollapsed ? 'lg:justify-center lg:px-0' : 'px-3'
          ]"
          class="group flex items-center py-2 rounded-xl text-xs font-semibold transition-all"
        >
          <span
            :class="[
              sidebarCollapsed ? 'lg:mr-0 mr-2.5' : 'mr-2.5',
              $route.path.startsWith('/usuarios') ? 'bg-white/20 text-white' : 'bg-slate-800/90 text-purple-400 group-hover:bg-slate-700/80 group-hover:text-purple-300'
            ]"
            class="w-7 h-7 rounded-lg flex items-center justify-center shrink-0 transition-colors"
          >
            <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"/>
            </svg>
          </span>
          <span :class="sidebarCollapsed ? 'lg:hidden' : ''" class="truncate">Usuários & Perfis</span>
        </router-link>

        <router-link
          v-if="canViewUsers"
          to="/configuracao-smtp"
          title="E-mail / SMTP"
          :class="[
            $route.path.startsWith('/configuracao-smtp')
              ? 'bg-gradient-to-r from-blue-600 to-blue-500 text-white shadow-md shadow-blue-600/20 border border-blue-400/25'
              : 'text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent',
            sidebarCollapsed ? 'lg:justify-center lg:px-0' : 'px-3'
          ]"
          class="group flex items-center py-2 rounded-xl text-xs font-semibold transition-all"
        >
          <span
            :class="[
              sidebarCollapsed ? 'lg:mr-0 mr-2.5' : 'mr-2.5',
              $route.path.startsWith('/configuracao-smtp') ? 'bg-white/20 text-white' : 'bg-slate-800/90 text-sky-400 group-hover:bg-slate-700/80 group-hover:text-sky-300'
            ]"
            class="w-7 h-7 rounded-lg flex items-center justify-center shrink-0 transition-colors"
          >
            <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"/>
            </svg>
          </span>
          <span :class="sidebarCollapsed ? 'lg:hidden' : ''" class="truncate">E-mail / SMTP</span>
        </router-link>

        <div
          :class="sidebarCollapsed ? 'lg:hidden' : ''"
          class="pt-3.5 pb-1 px-2 flex items-center gap-2 text-[10px] font-bold uppercase tracking-widest text-slate-500"
        >
          <span>Área do Morador</span>
          <span class="flex-1 border-t border-slate-800/80"></span>
        </div>
        <div v-if="sidebarCollapsed" class="hidden lg:block my-2 border-t border-slate-800 mx-2"></div>

        <router-link
          to="/meu-espaco"
          title="Meu Espaço (Morador)"
          :class="[
            $route.path.startsWith('/meu-espaco')
              ? 'bg-gradient-to-r from-blue-600 to-blue-500 text-white shadow-md shadow-blue-600/20 border border-blue-400/25'
              : 'text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent',
            sidebarCollapsed ? 'lg:justify-center lg:px-0' : 'px-3'
          ]"
          class="group flex items-center py-2 rounded-xl text-xs font-semibold transition-all"
        >
          <span
            :class="[
              sidebarCollapsed ? 'lg:mr-0 mr-2.5' : 'mr-2.5',
              $route.path.startsWith('/meu-espaco') ? 'bg-white/20 text-white' : 'bg-slate-800/90 text-teal-400 group-hover:bg-slate-700/80 group-hover:text-teal-300'
            ]"
            class="w-7 h-7 rounded-lg flex items-center justify-center shrink-0 transition-colors"
          >
            <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6"/>
            </svg>
          </span>
          <span :class="sidebarCollapsed ? 'lg:hidden' : ''" class="truncate">Meu Espaço (Morador)</span>
        </router-link>

        <router-link
          to="/reservas"
          title="Reserva de Deck"
          :class="[
            $route.path.startsWith('/reservas')
              ? 'bg-gradient-to-r from-blue-600 to-blue-500 text-white shadow-md shadow-blue-600/20 border border-blue-400/25'
              : 'text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent',
            sidebarCollapsed ? 'lg:justify-center lg:px-0' : 'px-3'
          ]"
          class="group flex items-center py-2 rounded-xl text-xs font-semibold transition-all"
        >
          <span
            :class="[
              sidebarCollapsed ? 'lg:mr-0 mr-2.5' : 'mr-2.5',
              $route.path.startsWith('/reservas') ? 'bg-white/20 text-white' : 'bg-slate-800/90 text-cyan-400 group-hover:bg-slate-700/80 group-hover:text-cyan-300'
            ]"
            class="w-7 h-7 rounded-lg flex items-center justify-center shrink-0 transition-colors"
          >
            <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
            </svg>
          </span>
          <span :class="sidebarCollapsed ? 'lg:hidden' : ''" class="truncate">Reserva de Deck</span>
        </router-link>

        <router-link
          v-if="!isInquilinoView"
          to="/prestacao/morador"
          title="Prestações Publicadas"
          :class="[
            $route.path.startsWith('/prestacao/morador')
              ? 'bg-gradient-to-r from-blue-600 to-blue-500 text-white shadow-md shadow-blue-600/20 border border-blue-400/25'
              : 'text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent',
            sidebarCollapsed ? 'lg:justify-center lg:px-0' : 'px-3'
          ]"
          class="group flex items-center py-2 rounded-xl text-xs font-semibold transition-all"
        >
          <span
            :class="[
              sidebarCollapsed ? 'lg:mr-0 mr-2.5' : 'mr-2.5',
              $route.path.startsWith('/prestacao/morador') ? 'bg-white/20 text-white' : 'bg-slate-800/90 text-emerald-400 group-hover:bg-slate-700/80 group-hover:text-emerald-300'
            ]"
            class="w-7 h-7 rounded-lg flex items-center justify-center shrink-0 transition-colors"
          >
            <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </span>
          <span :class="sidebarCollapsed ? 'lg:hidden' : ''" class="truncate">Prestações Publicadas</span>
        </router-link>

        <router-link
          v-if="!canViewManagement && !isInquilinoView"
          to="/prestacao/relatorio"
          title="Relatório de Prestação"
          :class="[
            $route.path.startsWith('/prestacao/relatorio')
              ? 'bg-gradient-to-r from-blue-600 to-blue-500 text-white shadow-md shadow-blue-600/20 border border-blue-400/25'
              : 'text-slate-300 hover:bg-slate-800/70 hover:text-white border border-transparent',
            sidebarCollapsed ? 'lg:justify-center lg:px-0' : 'px-3'
          ]"
          class="group flex items-center py-2 rounded-xl text-xs font-semibold transition-all"
        >
          <span
            :class="[
              sidebarCollapsed ? 'lg:mr-0 mr-2.5' : 'mr-2.5',
              $route.path.startsWith('/prestacao/relatorio') ? 'bg-white/20 text-white' : 'bg-slate-800/90 text-amber-400 group-hover:bg-slate-700/80 group-hover:text-amber-300'
            ]"
            class="w-7 h-7 rounded-lg flex items-center justify-center shrink-0 transition-colors"
          >
            <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
          </span>
          <span :class="sidebarCollapsed ? 'lg:hidden' : ''" class="truncate">Relatório de Prestação</span>
        </router-link>
      </nav>

      <!-- Footer logout -->
      <div class="p-3 border-t border-slate-800/80 shrink-0 sticky bottom-0 lg:static bg-slate-900/95">
        <button
          @click="handleLogout"
          title="Sair do Sistema"
          :class="sidebarCollapsed ? 'lg:px-0' : 'px-4'"
          class="w-full flex items-center justify-center py-2.5 bg-slate-800/80 hover:bg-rose-950/50 text-slate-300 hover:text-rose-400 rounded-xl text-xs font-semibold border border-slate-700/60 hover:border-rose-800/60 transition-colors cursor-pointer"
        >
          <svg :class="sidebarCollapsed ? 'lg:mr-0 mr-2' : 'mr-2'" class="w-4 h-4 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"/>
          </svg>
          <span :class="sidebarCollapsed ? 'lg:hidden' : ''">Sair do Sistema</span>
        </button>
      </div>
    </aside>

    <!-- Main Content Area -->
    <div class="flex-1 flex flex-col min-w-0 overflow-hidden">
      <!-- Top Bar Mobile & Tablet (< lg) -->
      <header class="lg:hidden bg-slate-900 text-white border-b border-slate-800 px-3.5 sm:px-5 py-2.5 flex items-center justify-between gap-3 shadow-md z-30 shrink-0">
        <div class="flex items-center gap-2.5 min-w-0">
          <button
            type="button"
            @click="sidebarOpen = true"
            class="p-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700/80 transition shrink-0"
            aria-label="Abrir menu de navegação"
          >
            <svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16M4 18h16" />
            </svg>
          </button>

          <div class="min-w-0">
            <div class="font-bold text-xs text-white truncate leading-tight">{{ condominioAtivoNome }}</div>
          </div>
        </div>

        <div class="flex items-center gap-2 shrink-0">
          <button
            type="button"
            @click="showSystemInfo = true"
            class="w-8 h-8 rounded-xl bg-slate-800/90 border border-slate-700/70 flex items-center justify-center text-slate-300 hover:text-blue-300 transition"
            title="Informações do sistema"
            aria-label="Informações do sistema"
          >
            <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </button>

          <button
            type="button"
            @click="sidebarOpen = true"
            class="flex items-center gap-2 pl-2.5 pr-1.5 py-1 rounded-xl bg-slate-800/90 border border-slate-700/70 shrink-0"
            title="Ver perfil e opções"
          >
            <span class="hidden sm:inline-block text-[10px] px-2 py-0.5 rounded-full font-semibold" :class="roleBadgeClass">
              {{ roleDisplayName }}
            </span>
            <span class="w-7 h-7 rounded-lg bg-blue-600 flex items-center justify-center font-bold text-xs text-white">
              {{ (authStore.user?.first_name || authStore.user?.username || 'U').charAt(0).toUpperCase() }}
            </span>
          </button>
        </div>
      </header>

      <!-- Main Body -->
      <main class="flex-1 overflow-y-auto overflow-x-hidden p-3.5 sm:p-5 md:p-6 lg:p-8 bg-slate-50">
        <router-view />
      </main>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount } from "vue"
import { useRouter, useRoute } from "vue-router"
import { useAuthStore } from "@/stores/auth"
import apiClient from "@/api/client"

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()
const listaCondominiosGeral = ref([])
const sidebarOpen = ref(false)
const sidebarCollapsed = ref(localStorage.getItem("sidebar_collapsed") === "true")
const showSystemInfo = ref(false)

const toggleDesktopSidebar = () => {
  sidebarCollapsed.value = !sidebarCollapsed.value
  localStorage.setItem("sidebar_collapsed", String(sidebarCollapsed.value))
}

const userFullName = computed(() => {
  if (authStore.user?.first_name) {
    return `${authStore.user.first_name} ${authStore.user.last_name || ""}`.trim()
  }
  return authStore.user?.username || "Usuário"
})

// Fecha automaticamente o drawer ao navegar para outra rota no celular/tablet
watch(
  () => route.fullPath,
  () => {
    sidebarOpen.value = false
  }
)

const handleKeydown = (e) => {
  if (e.key === "Escape") {
    if (showSystemInfo.value) {
      showSystemInfo.value = false
    } else if (sidebarOpen.value) {
      sidebarOpen.value = false
    }
  }
}

const fetchCondos = async () => {
  try {
    const res = await apiClient.get("/condominios/")
    listaCondominiosGeral.value = res.data.results || res.data
    if (!authStore.activeCondominioId && listaCondominiosGeral.value.length > 0) {
      const preferencial = listaCondominiosGeral.value.find((c) => c.id === 3) || listaCondominiosGeral.value[0]
      authStore.setActiveCondominio(preferencial.id)
    }
  } catch (err) {
    console.error("Erro ao buscar condomínios:", err)
  }
}

onMounted(() => {
  fetchCondos()
  window.addEventListener("keydown", handleKeydown)
})

onBeforeUnmount(() => {
  window.removeEventListener("keydown", handleKeydown)
})

const meusCondominios = computed(() => {
  if (authStore.user?.is_superuser) {
    return listaCondominiosGeral.value
  }
  const vinculos = authStore.user?.vinculos_condominios || []
  if (vinculos.length > 0) {
    return vinculos.map((v) => ({
      id: v.condominio_id,
      nome: v.condominio_nome,
    }))
  }
  return listaCondominiosGeral.value
})

const condominioAtivoNome = computed(() => {
  const cid = String(authStore.activeCondominioId || "")
  const encontrado = meusCondominios.value.find((c) => String(c.id) === cid)
  return encontrado?.nome || meusCondominios.value[0]?.nome || "Condomínio Vinculado"
})

const handleCondominioChange = (cid) => {
  authStore.setActiveCondominio(cid)
  window.location.reload()
}

const roleDisplayName = computed(() => {
  const map = {
    SINDICO: "Síndico",
    SUBSINDICO: "Subsíndico",
    CONSELHEIRO: "Conselheiro",
    CONDOMINO: "Condômino",
    INQUILINO: "Inquilino",
    FUNCIONARIO: "Funcionário",
  }
  return map[authStore.currentRole] || authStore.currentRole
})

const roleBadgeClass = computed(() => {
  const map = {
    SINDICO: "bg-blue-900/60 text-blue-300 border border-blue-700",
    SUBSINDICO: "bg-indigo-900/60 text-indigo-300 border border-indigo-700",
    CONSELHEIRO: "bg-amber-900/60 text-amber-300 border border-amber-700",
    CONDOMINO: "bg-emerald-900/60 text-emerald-300 border border-emerald-700",
    INQUILINO: "bg-teal-900/60 text-teal-300 border border-teal-700",
    FUNCIONARIO: "bg-purple-900/60 text-purple-300 border border-purple-700",
  }
  return map[authStore.currentRole] || "bg-slate-700 text-slate-300"
})

const isInquilinoView = computed(() => authStore.currentRole === "INQUILINO")

const canViewManagement = computed(() => {
  return ["SINDICO", "SUBSINDICO", "CONSELHEIRO"].includes(authStore.currentRole)
})

const canViewUsers = computed(() => {
  return ["SINDICO", "SUBSINDICO"].includes(authStore.currentRole)
})

const handleProfileChange = (role) => {
  authStore.setActiveProfile(role)
  if (role === "INQUILINO") {
    window.location.href = "/meu-espaco"
    return
  }
  window.location.reload()
}

const handleLogout = () => {
  authStore.logout()
  router.push("/login")
}
</script>
