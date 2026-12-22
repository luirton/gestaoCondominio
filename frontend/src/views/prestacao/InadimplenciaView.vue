<template>
  <div class="space-y-6">
    <!-- Cabeçalho -->
    <div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
      <div>
        <h1 class="text-2xl font-bold text-slate-800">Gestão de Inadimplência & Cobrança</h1>
        <p class="text-slate-500 text-sm">
          Acompanhamento de débitos, emissão de avisos de cobrança em atraso e parâmetros financeiros.
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-2.5">
        <button
          v-if="authStore.canEdit"
          @click="abrirModalNovoDebito"
          class="inline-flex items-center gap-2 px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-lg text-sm font-semibold shadow-sm transition"
          title="Lançar cota não paga anterior, cota extra ou multa aplicada diretamente na inadimplência"
        >
          <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
          </svg>
          Lançar Débito / Multa
        </button>

        <button
          v-if="devedoresFiltrados.length > 0"
          @click="baixarPdfLote()"
          :disabled="baixandoPdfLote"
          class="inline-flex items-center gap-2 px-3.5 py-2 border border-rose-200 rounded-lg text-sm font-semibold text-rose-700 bg-rose-50 hover:bg-rose-100 shadow-sm transition disabled:opacity-50"
          title="Gera um único PDF com os avisos de todas as unidades (ou das selecionadas) para impressão"
        >
          <svg v-if="baixandoPdfLote" class="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
          </svg>
          <svg v-else class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
          {{ unidadesLoteSelecionadasIds.length > 0 ? `Baixar PDFs (${unidadesLoteSelecionadasIds.length})` : 'Baixar Todos (PDF)' }}
        </button>

        <button
          v-if="devedoresFiltrados.length > 0"
          @click="abrirModalEmailLote"
          class="inline-flex items-center gap-2 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-sm font-semibold shadow-sm transition"
        >
          <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
          </svg>
          {{ unidadesLoteSelecionadasIds.length > 0 ? `Enviar Avisos (${unidadesLoteSelecionadasIds.length})` : 'Enviar Todos os Avisos' }}
        </button>

        <button
          @click="abrirModalParametros"
          class="inline-flex items-center gap-2 px-4 py-2 border border-slate-300 rounded-lg text-sm font-medium text-slate-700 bg-white hover:bg-slate-50 shadow-sm transition"
        >
          <svg class="w-4 h-4 text-slate-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
          </svg>
          Parâmetros de Cobrança
        </button>

        <button
          @click="carregarDados"
          class="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-medium shadow-sm transition"
        >
          <svg class="w-4 h-4" :class="{ 'animate-spin': carregando }" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
          </svg>
          Atualizar
        </button>
      </div>
    </div>

    <!-- Cards de Resumo Financeiro da Inadimplência -->
    <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      <div class="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
        <span class="text-xs font-semibold text-slate-500 uppercase tracking-wider">Unidades Inadimplentes</span>
        <div class="mt-2 flex items-baseline justify-between">
          <span class="text-2xl font-bold text-slate-900">{{ relatorio?.total_inadimplentes || 0 }}</span>
          <span class="text-xs font-medium px-2 py-0.5 rounded-full" :class="taxaBadgeColor">
            {{ relatorio?.taxa_inadimplencia_percentual || 0 }}% do condomínio
          </span>
        </div>
      </div>

      <div class="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
        <span class="text-xs font-semibold text-slate-500 uppercase tracking-wider">Principal em Atraso</span>
        <div class="mt-2 text-2xl font-bold text-slate-900">
          {{ formatMoeda(relatorio?.totais_consolidados?.total_taxas) }}
        </div>
        <p class="text-xs text-slate-400 mt-1">{{ relatorio?.totais_consolidados?.total_titulos || 0 }} títulos vencidos</p>
      </div>

      <div class="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
        <span class="text-xs font-semibold text-slate-500 uppercase tracking-wider">Multas & Juros Apurados</span>
        <div class="mt-2 text-2xl font-bold text-amber-600">
          {{ formatMoeda((relatorio?.totais_consolidados?.total_multas || 0) + (relatorio?.totais_consolidados?.total_juros || 0)) }}
        </div>
        <p class="text-xs text-slate-400 mt-1">
          Multa: {{ formatMoeda(relatorio?.totais_consolidados?.total_multas) }} | Juros: {{ formatMoeda(relatorio?.totais_consolidados?.total_juros) }}
        </p>
      </div>

      <div class="bg-white p-5 rounded-xl border border-rose-200 bg-rose-50/30 shadow-sm">
        <span class="text-xs font-semibold text-rose-700 uppercase tracking-wider">Saldo Devedor Consolidado</span>
        <div class="mt-2 text-2xl font-bold text-rose-700">
          {{ formatMoeda(relatorio?.totais_consolidados?.total_saldo_devedor) }}
        </div>
        <p class="text-xs text-rose-500 mt-1">Calculado até {{ formatData(relatorio?.data_atualizacao) }}</p>
      </div>
    </div>

    <!-- Filtros e Barra de Ações -->
    <div class="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row gap-4 items-center justify-between">
      <div class="flex flex-col sm:flex-row flex-1 sm:items-center gap-3 w-full md:w-auto">
        <div class="relative flex-1 w-full sm:max-w-sm">
          <input
            v-model="filtroTexto"
            type="text"
            placeholder="Buscar por unidade ou proprietário..."
            class="w-full pl-9 pr-4 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <svg class="w-4 h-4 text-slate-400 absolute left-3 top-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
        </div>

        <select
          v-model="filtroCriticidade"
          class="w-full sm:w-auto border border-slate-300 rounded-lg text-sm px-3 py-2 bg-white text-slate-700 focus:outline-none focus:ring-2 focus:ring-blue-500"
        >
          <option value="TODOS">Todas as Unidades</option>
          <option value="AJUIZAMENTO">Sujeito a Ajuizamento (6+ parcelas)</option>
          <option value="ATE_3">Até 3 parcelas</option>
        </select>
      </div>

      <div class="flex items-center gap-3 text-xs text-slate-500">
        <span v-if="unidadesLoteSelecionadasIds.length > 0" class="px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 font-semibold">
          {{ unidadesLoteSelecionadasIds.length }} selecionada(s)
          <button @click="unidadesLoteSelecionadasIds = []" class="ml-1 text-emerald-900 hover:underline font-bold">&times;</button>
        </span>
        <span>
          Mostrando <b>{{ devedoresFiltrados.length }}</b> de <b>{{ relatorio?.devedores?.length || 0 }}</b> inadimplentes
        </span>
      </div>
    </div>

    <!-- Tabela de Inadimplentes -->
    <div class="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
      <div v-if="carregando" class="p-12 text-center text-slate-500">
        <svg class="w-8 h-8 animate-spin mx-auto text-blue-600 mb-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
        </svg>
        Carregando dados de inadimplência...
      </div>

      <div v-else-if="devedoresFiltrados.length === 0" class="p-12 text-center">
        <svg class="w-12 h-12 text-emerald-500 mx-auto mb-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
        <h3 class="text-base font-semibold text-slate-800">Nenhum débito encontrado!</h3>
        <p class="text-sm text-slate-500 mt-1">Todas as unidades estão em dia com suas cotas para os critérios selecionados.</p>
      </div>

      <div v-else class="overflow-x-auto">
        <table class="w-full text-left border-collapse text-sm">
          <thead>
            <tr class="bg-slate-50 border-b border-slate-200 text-slate-600 font-semibold text-xs uppercase tracking-wider">
              <th class="p-4 w-10 text-center">
                <input
                  type="checkbox"
                  :checked="todasUnidadesFiltradasSelecionadas"
                  @change="toggleSelecionarTodasUnidades"
                  title="Selecionar todas as unidades listadas"
                  class="rounded border-slate-300 text-emerald-600 focus:ring-emerald-500 cursor-pointer"
                />
              </th>
              <th class="p-4">Unidade</th>
              <th class="p-4">Proprietário / Morador</th>
              <th class="p-4 text-center">Qtd. Parcelas</th>
              <th class="p-4 text-right">Taxa Principal</th>
              <th class="p-4 text-right">Multas + Juros</th>
              <th class="p-4 text-right">Total Devedor</th>
              <th class="p-4 text-center">Ações</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100">
            <tr
              v-for="dev in devedoresFiltrados"
              :key="dev.unidade.id"
              class="hover:bg-slate-50/80 transition-colors"
              :class="{
                'bg-rose-50/20': dev.sujeito_ajuizamento && !unidadesLoteSelecionadasIds.includes(dev.unidade.id),
                'bg-emerald-50/40': unidadesLoteSelecionadasIds.includes(dev.unidade.id),
              }"
            >
              <td class="p-4 text-center">
                <input
                  type="checkbox"
                  v-model="unidadesLoteSelecionadasIds"
                  :value="dev.unidade.id"
                  class="rounded border-slate-300 text-emerald-600 focus:ring-emerald-500 cursor-pointer"
                />
              </td>
              <td class="p-4 font-bold text-slate-900">
                <div class="flex items-center gap-2">
                  <span>{{ dev.unidade.identificador }}</span>
                  <span
                    v-if="dev.sujeito_ajuizamento"
                    title="Débito com 6 ou mais parcelas em atraso (Sujeito a Ajuizamento)"
                    class="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-100 text-rose-700 border border-rose-200"
                  >
                    Ajuizamento
                  </span>
                </div>
              </td>
              <td class="p-4">
                <div class="font-medium text-slate-800">{{ dev.responsavel.nome }}</div>
                <div class="text-xs text-slate-400">{{ dev.responsavel.email || 'Sem e-mail cadastrado' }}</div>
                <div v-if="obterTelefoneDevedor(dev)" class="text-xs text-emerald-700 font-medium mt-0.5">
                  📱 {{ formatarTelefoneExibicao(obterTelefoneDevedor(dev)) }}
                </div>
                <div v-else class="text-[11px] text-slate-400 mt-0.5">
                  Sem telefone p/ WhatsApp
                </div>
              </td>
              <td class="p-4 text-center font-semibold text-slate-700">
                <span class="inline-block px-2.5 py-1 rounded-full text-xs font-semibold" :class="dev.qtd_titulos >= 6 ? 'bg-rose-100 text-rose-800' : 'bg-amber-100 text-amber-800'">
                  {{ dev.qtd_titulos }} cotas
                </span>
              </td>
              <td class="p-4 text-right font-medium text-slate-700">
                {{ formatMoeda(dev.totais.taxa) }}
              </td>
              <td class="p-4 text-right font-medium text-amber-700">
                {{ formatMoeda(dev.totais.multa + dev.totais.juros) }}
              </td>
              <td class="p-4 text-right font-bold text-rose-700 text-base">
                {{ formatMoeda(dev.totais.total_geral) }}
              </td>
              <td class="p-4 text-center">
                <div class="flex items-center justify-center gap-2">
                  <!-- Botão Verde Enviar WhatsApp Direto (1 Clique com link seguro do Aviso de Débito) -->
                  <button
                    @click="enviarWhatsAppInadimplencia(dev)"
                    :disabled="!devedorPossuiWhatsAppValido(dev)"
                    :title="devedorPossuiWhatsAppValido(dev) ? `Enviar Aviso de Débito via WhatsApp para ${dev.responsavel.nome}` : 'Morador não possui telefone celular/WhatsApp válido cadastrado'"
                    class="px-2.5 py-1.5 rounded-lg bg-green-600 hover:bg-green-700 disabled:bg-slate-200 disabled:text-slate-400 text-white font-semibold text-xs transition inline-flex items-center gap-1.5 shadow-sm"
                  >
                    <svg class="w-3.5 h-3.5 fill-current shrink-0" viewBox="0 0 24 24">
                      <path d="M12.031 6.172c-3.181 0-5.767 2.586-5.768 5.766-.001 1.298.38 2.27 1.019 3.287l-.582 2.128 2.182-.573c.978.58 1.911.928 3.145.929 3.178 0 5.767-2.587 5.768-5.766.001-3.187-2.575-5.77-5.764-5.771zm3.392 8.244c-.144.405-.837.774-1.17.824-.299.045-.677.063-1.092-.069-.252-.08-.575-.187-.988-.365-1.739-.751-2.874-2.502-2.961-2.617-.087-.116-.708-.94-.708-1.793s.448-1.273.607-1.446c.159-.173.346-.217.462-.217l.332.006c.106.005.249-.04.39.298.144.347.491 1.2.534 1.287.043.087.072.188.014.304-.058.116-.087.188-.173.289l-.26.304c-.087.086-.177.18-.076.354.101.174.449.741.964 1.201.662.591 1.221.774 1.394.86s.274.072.376-.043c.101-.116.433-.506.549-.68.116-.173.231-.145.39-.087s1.011.477 1.184.564.289.13.332.202c.045.072.045.419-.1.824zm-3.423-14.416c-6.627 0-12 5.373-12 12 0 2.125.554 4.189 1.604 6.007l-1.704 6.223 6.371-1.671c1.76.961 3.743 1.469 5.729 1.469 6.627 0 12-5.373 12-12s-5.373-11.999-12-11.999z"/>
                    </svg>
                    <span>{{ whatsappAbertoPorUnidade[dev.unidade.id] ? '✓ WhatsApp' : 'Enviar WhatsApp' }}</span>
                  </button>

                  <!-- Botão Detalhes / Ver Espelho da Planilha -->
                  <button
                    @click="abrirModalDetalhes(dev)"
                    title="Visualizar Espelho dos Débitos"
                    class="p-1.5 text-slate-600 hover:text-blue-600 hover:bg-blue-50 rounded-lg transition"
                  >
                    <svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                    </svg>
                  </button>

                  <!-- Botão Download PDF do Aviso de Débito -->
                  <button
                    @click="baixarPdf(dev)"
                    :disabled="baixandoPdfId === dev.unidade.id"
                    title="Baixar Aviso de Débito em PDF"
                    class="p-1.5 text-slate-600 hover:text-rose-600 hover:bg-rose-50 rounded-lg transition disabled:opacity-50"
                  >
                    <svg v-if="baixandoPdfId === dev.unidade.id" class="w-5 h-5 animate-spin text-rose-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                    </svg>
                    <svg v-else class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                    </svg>
                  </button>

                  <!-- Botão Enviar E-mail com edição livre -->
                  <button
                    @click="abrirModalEmail(dev)"
                    title="Enviar Cobrança por E-mail"
                    class="p-1.5 text-slate-600 hover:text-emerald-600 hover:bg-emerald-50 rounded-lg transition"
                  >
                    <svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                    </svg>
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- MODAL 1: DETALHAMENTO DA FICHA DE COBRANÇA (ESPELHO DA PLANILHA) -->
    <div
      v-if="modalDetalhesAberto && unidadeSelecionada"
      class="fixed inset-0 z-50 overflow-y-auto bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4"
    >
      <div class="bg-white rounded-2xl shadow-2xl max-w-4xl w-full max-h-[90vh] flex flex-col overflow-hidden animate-fadeIn">
        <!-- Topo da Ficha -->
        <div class="p-4 sm:p-6 bg-slate-800 text-white flex flex-wrap items-center justify-between gap-3">
          <div>
            <span class="text-xs font-semibold uppercase tracking-wider text-blue-400">Aviso de Débito em Atraso</span>
            <h2 class="text-xl font-bold mt-0.5">{{ unidadeSelecionada.unidade.identificador }} - {{ unidadeSelecionada.responsavel.nome }}</h2>
          </div>
          <div class="flex flex-wrap items-center gap-2">
            <button
              v-if="devedorPossuiWhatsAppValido(unidadeSelecionada)"
              @click="enviarWhatsAppInadimplencia(unidadeSelecionada)"
              class="px-3 py-1.5 bg-green-600 hover:bg-green-700 text-white rounded-lg text-xs font-semibold inline-flex items-center gap-1.5 transition"
            >
              <svg class="w-4 h-4 fill-current" viewBox="0 0 24 24">
                <path d="M12.031 6.172c-3.181 0-5.767 2.586-5.768 5.766-.001 1.298.38 2.27 1.019 3.287l-.582 2.128 2.182-.573c.978.58 1.911.928 3.145.929 3.178 0 5.767-2.587 5.768-5.766.001-3.187-2.575-5.77-5.764-5.771zm3.392 8.244c-.144.405-.837.774-1.17.824-.299.045-.677.063-1.092-.069-.252-.08-.575-.187-.988-.365-1.739-.751-2.874-2.502-2.961-2.617-.087-.116-.708-.94-.708-1.793s.448-1.273.607-1.446c.159-.173.346-.217.462-.217l.332.006c.106.005.249-.04.39.298.144.347.491 1.2.534 1.287.043.087.072.188.014.304-.058.116-.087.188-.173.289l-.26.304c-.087.086-.177.18-.076.354.101.174.449.741.964 1.201.662.591 1.221.774 1.394.86s.274.072.376-.043c.101-.116.433-.506.549-.68.116-.173.231-.145.39-.087s1.011.477 1.184.564.289.13.332.202c.045.072.045.419-.1.824zm-3.423-14.416c-6.627 0-12 5.373-12 12 0 2.125.554 4.189 1.604 6.007l-1.704 6.223 6.371-1.671c1.76.961 3.743 1.469 5.729 1.469 6.627 0 12-5.373 12-12s-5.373-11.999-12-11.999z"/>
              </svg>
              Enviar WhatsApp
            </button>
            <button
              @click="baixarPdf(unidadeSelecionada)"
              :disabled="baixandoPdfId === unidadeSelecionada.unidade.id"
              class="px-3 py-1.5 bg-rose-600 hover:bg-rose-700 disabled:opacity-50 text-white rounded-lg text-xs font-semibold inline-flex items-center gap-1.5 transition"
            >
              <svg v-if="baixandoPdfId === unidadeSelecionada.unidade.id" class="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
              </svg>
              <svg v-else class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
              Baixar PDF Oficial
            </button>
            <button @click="modalDetalhesAberto = false" class="text-slate-400 hover:text-white p-1">
              <svg class="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        </div>

        <!-- Grade de Itens (Tabela Idêntica à Planilha) -->
        <div class="p-4 sm:p-6 overflow-y-auto space-y-4">
          <div class="text-xs text-slate-500 flex flex-wrap justify-between items-center gap-2 border-b pb-2">
            <span>Cálculo atualizado até: <b>{{ formatData(unidadeSelecionada.data_atualizacao) }}</b></span>
            <span>Regra de Juros: <b>0,24% ao dia</b> | Multa: <b>R$ 10,00</b></span>
          </div>

          <!-- Barra de Ações em Lote (quando há cotas marcadas) -->
          <div v-if="cotasSelecionadasIds.length > 0" class="p-3 bg-blue-50 border border-blue-200 rounded-xl flex flex-col sm:flex-row sm:items-center justify-between gap-2 animate-fadeIn">
            <span class="text-xs font-semibold text-blue-900">
              ✓ <b>{{ cotasSelecionadasIds.length }}</b> cota(s) selecionada(s) (Total: <b>{{ formatMoeda(totalSelecionadasCalculado) }}</b>)
            </span>
            <button
              @click="abrirModalBaixaLote"
              class="px-3.5 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-bold inline-flex items-center gap-1.5 shadow-sm transition"
            >
              <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7" />
              </svg>
              Baixar Cotas Selecionadas
            </button>
          </div>

          <div class="overflow-x-auto border border-slate-200 rounded-xl">
            <table class="w-full text-left border-collapse text-xs">
              <thead>
                <tr class="bg-blue-900 text-white font-bold">
                <th class="p-2.5 text-center w-8">
                  <input
                    type="checkbox"
                    :checked="todosSelecionados"
                    @change="toggleSelecionarTodos"
                    class="rounded text-blue-600 focus:ring-blue-500 cursor-pointer"
                    title="Selecionar todas as cotas"
                  />
                </th>
                <th class="p-2.5 text-center">#</th>
                <th class="p-2.5">Vencimento</th>
                <th class="p-2.5 text-center">Dias Atraso</th>
                <th class="p-2.5 text-right">Taxa (R$)</th>
                <th class="p-2.5 text-right">Multa (R$)</th>
                <th class="p-2.5 text-right">Juros (R$)</th>
                <th class="p-2.5 text-right">Total a Pagar</th>
                <th class="p-2.5">Observação</th>
                <th class="p-2.5 text-center">Ação</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-200">
              <tr
                v-for="it in unidadeSelecionada.itens"
                :key="it.cota_id"
                class="hover:bg-slate-50 transition-colors"
                :class="{ 'bg-blue-50/50': cotasSelecionadasIds.includes(it.cota_id) }"
              >
                <td class="p-2.5 text-center">
                  <input
                    type="checkbox"
                    v-model="cotasSelecionadasIds"
                    :value="it.cota_id"
                    class="rounded text-blue-600 focus:ring-blue-500 cursor-pointer"
                  />
                </td>
                <td class="p-2.5 text-center font-bold text-slate-600">{{ it.item }}</td>
                <td class="p-2.5 font-medium text-slate-800">
                  <div>{{ formatData(it.vencimento) }}</div>
                  <div class="flex flex-wrap items-center gap-1 mt-0.5">
                    <span
                      v-if="it.tipo_lancamento && it.tipo_lancamento !== 'COTA'"
                      class="inline-block px-1.5 py-0.5 rounded text-[10px] font-semibold"
                      :class="it.tipo_lancamento === 'MULTA' ? 'bg-rose-100 text-rose-700' : 'bg-indigo-100 text-indigo-700'"
                    >
                      {{ it.tipo_lancamento_display || it.tipo_lancamento }}
                    </span>
                    <span v-if="it.periodo_rotulo" class="text-[11px] text-slate-500">
                      {{ it.periodo_rotulo }}
                    </span>
                  </div>
                </td>
                <td class="p-2.5 text-center text-slate-600">{{ it.dias_atraso }}</td>
                <td class="p-2.5 text-right text-slate-700">{{ formatMoeda(it.taxa) }}</td>
                <td class="p-2.5 text-right text-slate-700">{{ formatMoeda(it.multa) }}</td>
                <td class="p-2.5 text-right text-slate-700">{{ formatMoeda(it.juros) }}</td>
                <td class="p-2.5 text-right font-bold text-slate-900">{{ formatMoeda(it.total) }}</td>
                <td class="p-2.5 text-slate-500 italic">{{ it.observacao || '-' }}</td>
                <td class="p-2.5 text-center">
                  <div class="inline-flex items-center gap-1.5">
                    <button
                      @click="abrirModalBaixaIndividual(it)"
                      class="px-2.5 py-1 bg-emerald-600 hover:bg-emerald-700 text-white rounded-md text-[11px] font-semibold inline-flex items-center gap-1 shadow-sm transition"
                      title="Dar baixa nesta cota em atraso"
                    >
                      <svg class="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7" />
                      </svg>
                      Baixar
                    </button>
                    <button
                      v-if="it.avulso && authStore.canEdit"
                      @click="excluirDebitoAvulso(it)"
                      class="p-1.5 text-rose-600 hover:bg-rose-50 rounded-md transition"
                      title="Excluir lançamento avulso"
                    >
                      <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                      </svg>
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
            <tfoot>
              <tr class="bg-rose-700 text-white font-bold text-sm">
                <td colspan="4" class="p-3 text-left">SALDO DEVEDOR CONSOLIDADO</td>
                <td class="p-3 text-right">{{ formatMoeda(unidadeSelecionada.totais.taxa) }}</td>
                <td class="p-3 text-right">{{ formatMoeda(unidadeSelecionada.totais.multa) }}</td>
                <td class="p-3 text-right">{{ formatMoeda(unidadeSelecionada.totais.juros) }}</td>
                <td class="p-3 text-right text-base">{{ formatMoeda(unidadeSelecionada.totais.total_geral) }}</td>
                <td colspan="2"></td>
              </tr>
            </tfoot>
            </table>
          </div>

          <div class="p-4 bg-amber-50 border border-amber-200 rounded-xl text-xs text-amber-900 space-y-1">
            <p><b>OBS.:</b> {{ unidadeSelecionada.parametro?.prazo_negociacao_info }}</p>
            <p><b>OBS.:</b> {{ unidadeSelecionada.parametro?.aviso_protesto_info }}</p>
            <p><b>OBS.:</b> {{ unidadeSelecionada.parametro?.aviso_ajuizamento_info }}</p>
          </div>
        </div>

        <div class="p-4 bg-slate-50 border-t border-slate-200 flex justify-end">
          <button
            @click="modalDetalhesAberto = false"
            class="px-4 py-2 bg-slate-200 hover:bg-slate-300 text-slate-800 rounded-lg text-sm font-medium transition"
          >
            Fechar
          </button>
        </div>
      </div>
    </div>

    <!-- MODAL 2: ENVIO DE E-MAIL COM EDIÇÃO LIVRE DO TEXTO -->
    <div
      v-if="modalEmailAberto && unidadeSelecionada"
      class="fixed inset-0 z-50 overflow-y-auto bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4"
    >
      <div class="bg-white rounded-2xl shadow-2xl max-w-2xl w-full max-h-[92vh] flex flex-col overflow-hidden animate-fadeIn">
        <div class="p-4 sm:p-6 bg-slate-900 text-white flex items-center justify-between">
          <div class="flex items-center gap-3">
            <div class="w-10 h-10 rounded-xl bg-blue-600/30 flex items-center justify-center text-blue-400">
              <svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
              </svg>
            </div>
            <div>
              <h2 class="text-lg font-bold">Enviar Cobrança por E-mail</h2>
              <p class="text-xs text-slate-400">Unidade: {{ unidadeSelecionada.unidade.identificador }} ({{ formatMoeda(unidadeSelecionada.totais.total_geral) }})</p>
            </div>
          </div>
          <button @click="modalEmailAberto = false" class="text-slate-400 hover:text-white">
            <svg class="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <form @submit.prevent="dispararEmailCobranca" class="p-4 sm:p-6 overflow-y-auto space-y-4">
          <div>
            <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">Destinatário(s)</label>
            <input
              v-model="formEmail.destinatario"
              type="text"
              required
              placeholder="ex: morador@email.com, proprietario@email.com"
              class="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <p class="text-[11px] text-slate-400 mt-1">Você pode separar múltiplos e-mails com vírgula.</p>
          </div>

          <div>
            <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">Assunto do E-mail</label>
            <input
              v-model="formEmail.assunto"
              type="text"
              required
              class="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div>
            <div class="flex items-center justify-between mb-1">
              <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider">
                Mensagem do E-mail (Edição Livre)
              </label>
              <button
                type="button"
                @click="restaurarMensagemPadrao"
                class="text-xs text-blue-600 hover:underline"
              >
                Restaurar texto padrão
              </button>
            </div>
            <textarea
              v-model="formEmail.mensagem"
              rows="8"
              required
              class="w-full p-3 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 font-sans leading-relaxed"
              placeholder="Digite a mensagem que o condômino irá receber..."
            ></textarea>
          </div>

          <div class="p-3 bg-slate-50 border border-slate-200 rounded-lg flex items-center gap-3">
            <svg class="w-6 h-6 text-rose-600 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 21h10a2 2 0 002-2V9.414a1 1 0 00-.293-.707l-5.414-5.414A1 1 0 0012.586 3H7a2 2 0 00-2 2v14a2 2 0 002 2z" />
            </svg>
            <div class="text-xs text-slate-600">
              <span class="font-semibold text-slate-800">Anexo Automático:</span>
              O PDF oficial do <b>Aviso de Débito em Atraso</b> será gerado com os cálculos do dia e anexado automaticamente ao e-mail.
            </div>
          </div>

          <!-- Anexo opcional de Boleto PDF avulso -->
          <div class="p-3 bg-blue-50/50 border border-blue-200 rounded-lg space-y-2 text-xs">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <span class="font-semibold text-blue-900">Anexar Boleto(s) PDF junto ao Aviso (Opcional)</span>
              <label class="cursor-pointer px-2.5 py-1 rounded-md bg-blue-600 hover:bg-blue-700 text-white font-semibold text-[11px] transition">
                + Selecionar Boleto PDF
                <input type="file" multiple accept=".pdf,application/pdf" class="hidden" @change="onSelecionarBoletoIndividual" />
              </label>
            </div>
            <div v-if="boletosIndividuaisAnexos.length > 0" class="flex flex-wrap gap-1.5">
              <span
                v-for="(arq, idx) in boletosIndividuaisAnexos"
                :key="idx"
                class="inline-flex items-center gap-1.5 px-2 py-0.5 rounded bg-white border border-blue-200 text-blue-800 font-medium"
              >
                <span>📎 {{ arq.name }}</span>
                <button type="button" @click="boletosIndividuaisAnexos.splice(idx, 1)" class="text-rose-600 font-bold">&times;</button>
              </span>
            </div>
          </div>

          <div v-if="erroEnvio" class="p-3 bg-rose-50 border border-rose-200 text-rose-700 rounded-lg text-xs">
            {{ erroEnvio }}
          </div>

          <div class="flex justify-end gap-3 pt-2">
            <button
              type="button"
              @click="modalEmailAberto = false"
              class="px-4 py-2 border border-slate-300 rounded-lg text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancelar
            </button>
            <button
              type="submit"
              :disabled="enviandoEmail"
              class="px-5 py-2 bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white rounded-lg text-sm font-medium inline-flex items-center gap-2 shadow-sm transition"
            >
              <svg v-if="enviandoEmail" class="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
              </svg>
              {{ enviandoEmail ? 'Disparando...' : 'Confirmar e Enviar E-mail' }}
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- MODAL 2B: ENVIO DE TODOS OS AVISOS DE DÉBITO EM LOTE -->
    <div
      v-if="modalEmailLoteAberto"
      class="fixed inset-0 z-50 overflow-y-auto bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4"
    >
      <div class="bg-white rounded-2xl shadow-2xl max-w-3xl w-full max-h-[92vh] flex flex-col overflow-hidden animate-fadeIn">
        <div class="p-4 sm:p-6 bg-slate-900 text-white flex items-center justify-between">
          <div class="flex items-center gap-3">
            <div class="w-10 h-10 rounded-xl bg-emerald-600/30 flex items-center justify-center text-emerald-400">
              <svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
              </svg>
            </div>
            <div>
              <h2 class="text-lg font-bold">Enviar Avisos de Débito em Lote</h2>
              <p class="text-xs text-slate-400">
                Disparo simultâneo com o PDF individual atualizado anexado para cada unidade inadimplente
              </p>
            </div>
          </div>
          <button @click="modalEmailLoteAberto = false" class="text-slate-400 hover:text-white">
            <svg class="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <div class="p-4 sm:p-6 overflow-y-auto space-y-4">
          <!-- Resumo de Destinatários -->
          <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div class="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
              <span class="text-[11px] font-semibold uppercase text-slate-500">Unidades no Lote</span>
              <div class="text-xl font-bold text-slate-800 mt-0.5">{{ alvosLote.length }}</div>
            </div>
            <div class="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200">
              <span class="text-[11px] font-semibold uppercase text-emerald-700">Com E-mail (Prontas)</span>
              <div class="text-xl font-bold text-emerald-700 mt-0.5">{{ alvosLoteComEmail.length }}</div>
            </div>
            <div class="p-3.5 rounded-xl" :class="alvosLoteSemEmail.length > 0 ? 'bg-amber-50 border border-amber-200' : 'bg-slate-50 border border-slate-200'">
              <span class="text-[11px] font-semibold uppercase" :class="alvosLoteSemEmail.length > 0 ? 'text-amber-700' : 'text-slate-500'">Sem E-mail Cadastrado</span>
              <div class="text-xl font-bold mt-0.5" :class="alvosLoteSemEmail.length > 0 ? 'text-amber-700' : 'text-slate-400'">{{ alvosLoteSemEmail.length }}</div>
            </div>
          </div>

          <!-- Aviso sobre unidades sem e-mail -->
          <div v-if="alvosLoteSemEmail.length > 0" class="p-3.5 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <span class="font-bold">⚠️ {{ alvosLoteSemEmail.length }} unidade(s) sem e-mail cadastrado</span>
              <span class="block text-[11px] text-amber-800 mt-0.5">
                Ignoradas no disparo por e-mail:
                <b>{{ alvosLoteSemEmail.map(d => d.unidade.identificador).join(", ") }}</b>
              </span>
            </div>
            <button
              type="button"
              @click="baixarPdfLote(alvosLoteSemEmail.map(d => d.unidade.id))"
              :disabled="baixandoPdfLote"
              class="shrink-0 px-3 py-1.5 bg-amber-700 hover:bg-amber-800 text-white rounded-lg text-[11px] font-semibold transition"
            >
              Baixar PDFs p/ Impressão
            </button>
          </div>

          <!-- Resultado após disparo em lote -->
          <div v-if="resultadoEnvioLote" class="space-y-3">
            <div
              :class="resultadoEnvioLote.falhas === 0 && resultadoEnvioLote.enviados > 0 ? 'bg-emerald-50 border-emerald-200 text-emerald-900' : 'bg-amber-50 border-amber-200 text-amber-900'"
              class="p-4 rounded-xl border text-xs space-y-1"
            >
              <div class="font-bold text-sm">
                Processamento do lote concluído!
              </div>
              <div>
                Enviados com sucesso: <b>{{ resultadoEnvioLote.enviados }}</b> &nbsp;|&nbsp;
                Falhas: <b>{{ resultadoEnvioLote.falhas }}</b> &nbsp;|&nbsp;
                Sem e-mail: <b>{{ resultadoEnvioLote.sem_email }}</b>
              </div>
            </div>

            <div v-if="resultadoEnvioLote.detalhes?.length" class="border border-slate-200 rounded-xl overflow-hidden max-h-60 overflow-y-auto">
              <div class="overflow-x-auto">
                <table class="w-full text-left text-xs border-collapse">
                <thead class="bg-slate-50 border-b text-slate-600 font-semibold sticky top-0">
                  <tr>
                    <th class="p-2.5">Unidade</th>
                    <th class="p-2.5">Responsável</th>
                    <th class="p-2.5">E-mail</th>
                    <th class="p-2.5 text-center">Resultado</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-slate-100">
                  <tr v-for="det in resultadoEnvioLote.detalhes" :key="det.unidade_id">
                    <td class="p-2.5 font-bold text-slate-800">{{ det.unidade }}</td>
                    <td class="p-2.5 text-slate-700">{{ det.responsavel }}</td>
                    <td class="p-2.5 text-slate-500">{{ det.email || '—' }}</td>
                    <td class="p-2.5 text-center">
                      <span v-if="det.status === 'ENVIADO'" class="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 font-bold text-[10px]">
                        Enviado
                      </span>
                      <span v-else-if="det.status === 'SEM_EMAIL'" class="px-2 py-0.5 rounded-full bg-amber-100 text-amber-800 font-bold text-[10px]">
                        Sem E-mail
                      </span>
                      <span v-else :title="det.erro" class="px-2 py-0.5 rounded-full bg-rose-100 text-rose-800 font-bold text-[10px]">
                        Falha
                      </span>
                    </td>
                  </tr>
                </tbody>
                </table>
              </div>
            </div>
          </div>

          <!-- Formulário de Template do Lote (exibido antes do disparo) -->
          <form v-else @submit.prevent="dispararEmailsLote" id="formEmailLote" class="space-y-4">
            <div>
              <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
                Assunto Padrão dos E-mails
              </label>
              <input
                v-model="formEmailLote.assunto"
                type="text"
                required
                class="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
              />
            </div>

            <div>
              <div class="flex flex-wrap items-center justify-between gap-2 mb-1.5">
                <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider">
                  Mensagem Padrão (Personalizada Automaticamente)
                </label>
                <div class="flex flex-wrap items-center gap-1 text-[11px]">
                  <span class="text-slate-400 mr-1">Variáveis:</span>
                  <button
                    v-for="tag in ['{nome}', '{unidade}', '{condominio}', '{qtd_titulos}', '{valor_total}']"
                    :key="tag"
                    type="button"
                    @click="inserirVariavelLote(tag)"
                    class="px-1.5 py-0.5 rounded bg-slate-100 hover:bg-emerald-50 text-slate-700 hover:text-emerald-700 border border-slate-200 font-mono transition"
                  >
                    {{ tag }}
                  </button>
                </div>
              </div>
              <textarea
                v-model="formEmailLote.mensagem"
                rows="7"
                required
                class="w-full p-3 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500 font-sans leading-relaxed"
              ></textarea>
            </div>

            <div class="p-3 bg-slate-50 border border-slate-200 rounded-lg flex items-center gap-3 text-xs text-slate-600">
              <svg class="w-6 h-6 text-rose-600 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 21h10a2 2 0 002-2V9.414a1 1 0 00-.293-.707l-5.414-5.414A1 1 0 0012.586 3H7a2 2 0 00-2 2v14a2 2 0 002 2z" />
              </svg>
              <div>
                Cada morador receberá individualmente apenas o <b>PDF oficial da sua própria unidade</b> com os valores e encargos atualizados.
              </div>
            </div>

            <!-- Pasta opcional de Boletos para anexar junto aos avisos em lote -->
            <div class="p-3.5 bg-blue-50/50 border border-blue-200 rounded-lg space-y-2 text-xs">
              <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div>
                  <span class="font-bold text-blue-900">📁 Anexar Boletos de uma Pasta (Opcional)</span>
                  <span class="block text-[11px] text-blue-700">
                    Reconhece pelo número inicial do PDF (ex: <code>42_NOME.pdf</code> → <code>CASA 42</code>) e envia junto se encontrar.
                  </span>
                </div>
                <div class="flex items-center gap-2 shrink-0">
                  <label class="cursor-pointer px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white font-semibold text-[11px] transition">
                    Selecionar Pasta
                    <input type="file" webkitdirectory directory multiple accept=".pdf,application/pdf" class="hidden" @change="onSelecionarPastaBoletosLote" />
                  </label>
                  <button
                    v-if="qtdBoletosLoteCasados > 0"
                    type="button"
                    @click="boletosLotePorUnidadeId = {}"
                    class="px-2 py-1.5 rounded-lg bg-white border border-slate-300 text-slate-600 text-[11px] font-semibold"
                  >
                    Limpar
                  </button>
                </div>
              </div>
              <div v-if="qtdBoletosLoteCasados > 0" class="text-[11px] font-semibold text-emerald-700">
                ✓ {{ qtdBoletosLoteCasados }} boleto(s) PDF vinculado(s) automaticamente às unidades inadimplentes deste lote!
              </div>
            </div>

            <div v-if="erroEnvioLote" class="p-3 bg-rose-50 border border-rose-200 text-rose-700 rounded-lg text-xs">
              {{ erroEnvioLote }}
            </div>
          </form>
        </div>

        <div class="p-4 bg-slate-50 border-t border-slate-200 flex justify-end gap-3">
          <button
            type="button"
            @click="modalEmailLoteAberto = false"
            class="px-4 py-2 border border-slate-300 rounded-lg text-sm font-medium text-slate-700 bg-white hover:bg-slate-100"
          >
            {{ resultadoEnvioLote ? 'Fechar' : 'Cancelar' }}
          </button>
          <button
            v-if="!resultadoEnvioLote"
            type="submit"
            form="formEmailLote"
            :disabled="enviandoEmailLote || alvosLoteComEmail.length === 0"
            class="px-5 py-2 bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white rounded-lg text-sm font-semibold inline-flex items-center gap-2 shadow-sm transition"
          >
            <svg v-if="enviandoEmailLote" class="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
            {{ enviandoEmailLote ? `Enviando ${alvosLoteComEmail.length} avisos...` : `Disparar Todos os Avisos (${alvosLoteComEmail.length})` }}
          </button>
        </div>
      </div>
    </div>

    <!-- MODAL 3: PARÂMETROS DE COBRANÇA COM HISTÓRICO DE VIGÊNCIAS -->
    <div
      v-if="modalParametrosAberto"
      class="fixed inset-0 z-50 overflow-y-auto bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4"
    >
      <div class="bg-white rounded-2xl shadow-2xl max-w-2xl w-full max-h-[90vh] flex flex-col overflow-hidden animate-fadeIn">
        <div class="p-4 sm:p-6 bg-slate-800 text-white flex items-center justify-between">
          <div>
            <h2 class="text-lg font-bold">Parâmetros de Cobrança & Vigências</h2>
            <p class="text-xs text-slate-400 mt-0.5">Histórico de regras de multas e juros por período de vencimento</p>
          </div>
          <button @click="modalParametrosAberto = false" class="text-slate-400 hover:text-white">
            <svg class="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <div class="p-4 sm:p-6 overflow-y-auto space-y-6">
          <!-- Tabela de Histórico de Vigências Cadastradas -->
          <div>
            <h3 class="text-xs font-bold text-slate-700 uppercase tracking-wider mb-2 flex flex-wrap items-center justify-between gap-1">
              <span>📜 Histórico de Vigências Registradas</span>
              <span class="text-[11px] text-slate-400 font-normal">Cálculo pela data de vencimento da cota</span>
            </h3>
            <div class="border border-slate-200 rounded-xl overflow-hidden">
              <div class="overflow-x-auto">
                <table class="w-full text-left text-xs border-collapse">
                <thead class="bg-slate-50 text-slate-600 font-semibold border-b">
                  <tr>
                    <th class="p-2.5">Início Vigência</th>
                    <th class="p-2.5">Fim Vigência</th>
                    <th class="p-2.5">Multa</th>
                    <th class="p-2.5">Juros Diário</th>
                    <th class="p-2.5 text-center">Status</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-slate-100">
                  <tr v-for="vig in listaHistoricoParametros" :key="vig.id" :class="{ 'bg-blue-50/40 font-medium': !vig.data_fim }">
                    <td class="p-2.5 text-slate-800 font-bold">{{ formatData(vig.data_inicio) }}</td>
                    <td class="p-2.5 text-slate-600">{{ vig.data_fim ? formatData(vig.data_fim) : 'Atualmente em vigor' }}</td>
                    <td class="p-2.5 text-slate-800">
                      {{ vig.tipo_multa === 'FIXO' ? formatMoeda(vig.valor_multa) : `${vig.valor_multa}%` }}
                    </td>
                    <td class="p-2.5 text-slate-800">{{ (parseFloat(vig.percentual_juros_dia) * 100).toFixed(2) }}% / dia</td>
                    <td class="p-2.5 text-center">
                      <span v-if="!vig.data_fim" class="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-100 text-emerald-800 border border-emerald-200">
                        Ativa
                      </span>
                      <span v-else class="px-2 py-0.5 rounded text-[10px] font-semibold bg-slate-100 text-slate-600">
                        Encerrada
                      </span>
                    </td>
                  </tr>
                </tbody>
                </table>
              </div>
            </div>
          </div>

          <hr class="border-slate-200" />

          <!-- Formulário de Alteração / Nova Vigência -->
          <form @submit.prevent="salvarParametros" class="space-y-4">
            <h3 class="text-xs font-bold text-slate-700 uppercase tracking-wider">
              ⚙️ Atualizar Regra Atual ou Criar Nova Vigência
            </h3>

            <div class="p-3 bg-blue-50/60 border border-blue-200 rounded-xl space-y-2">
              <label class="flex items-center gap-2 cursor-pointer">
                <input type="checkbox" v-model="criarNovaVigencia" class="rounded text-blue-600 focus:ring-blue-500" />
                <span class="text-xs font-bold text-blue-900">Iniciar uma nova vigência a partir de uma data específica</span>
              </label>
              <div v-if="criarNovaVigencia" class="pt-2">
                <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
                  Data de Início da Nova Vigência
                </label>
                <input
                  v-model="novaDataInicio"
                  type="date"
                  required
                  class="w-full px-3 py-2 border border-blue-300 rounded-lg text-sm bg-white"
                />
                <p class="text-[11px] text-blue-600 mt-1">
                  A vigência anterior será encerrada automaticamente no dia imediatamente anterior.
                </p>
              </div>
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">Tipo de Multa</label>
                <select
                  v-model="parametrosForm.tipo_multa"
                  class="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white"
                >
                  <option value="FIXO">Valor Fixo (R$)</option>
                  <option value="PERCENTUAL">Percentual (%)</option>
                </select>
              </div>

              <div>
                <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
                  {{ parametrosForm.tipo_multa === 'FIXO' ? 'Valor da Multa (R$)' : 'Percentual da Multa (%)' }}
                </label>
                <input
                  v-model="parametrosForm.valor_multa"
                  type="number"
                  step="0.01"
                  required
                  class="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
                />
              </div>
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
                  Juros por Dia (Fator Decimal)
                </label>
                <input
                  v-model="parametrosForm.percentual_juros_dia"
                  type="number"
                  step="0.0001"
                  required
                  class="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
                />
                <p class="text-[11px] text-slate-400 mt-0.5">Ex: 0.0024 = 0,24% ao dia</p>
              </div>

              <div>
                <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
                  Qtd. Cotas para Ajuizamento
                </label>
                <input
                  v-model="parametrosForm.qtd_parcelas_ajuizamento"
                  type="number"
                  min="1"
                  required
                  class="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
                />
              </div>
            </div>

            <div>
              <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">E-mail de Contato para Cobrança</label>
              <input
                v-model="parametrosForm.email_cobranca"
                type="email"
                required
                class="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
              />
            </div>

            <div>
              <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">Texto: Prazo de Negociação</label>
              <input
                v-model="parametrosForm.prazo_negociacao_info"
                type="text"
                class="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
              />
            </div>

            <div class="flex justify-end gap-3 pt-3">
              <button
                type="button"
                @click="modalParametrosAberto = false"
                class="px-4 py-2 border border-slate-300 rounded-lg text-sm font-medium text-slate-700 hover:bg-slate-50"
              >
                Cancelar
              </button>
              <button
                type="submit"
                :disabled="salvandoParametros"
                class="px-5 py-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white rounded-lg text-sm font-medium transition"
              >
                {{ salvandoParametros ? 'Salvando...' : (criarNovaVigencia ? 'Criar Nova Vigência' : 'Salvar Regra Vigente') }}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>

    <!-- MODAL 4: BAIXA DE COTA(S) EM ATRASO -->
    <div
      v-if="modalBaixaAberto && unidadeSelecionada"
      class="fixed inset-0 z-50 overflow-y-auto bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4"
    >
      <div class="bg-white rounded-2xl shadow-2xl max-w-lg w-full max-h-[92vh] flex flex-col overflow-hidden animate-fadeIn">
        <div class="p-4 sm:p-6 bg-slate-900 text-white flex items-center justify-between">
          <div class="flex items-center gap-3">
            <div class="w-10 h-10 rounded-xl bg-emerald-600/30 flex items-center justify-center text-emerald-400">
              <svg class="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </div>
            <div>
              <h2 class="text-lg font-bold">Dar Baixa em Cota em Atraso</h2>
              <p class="text-xs text-slate-400">Unidade {{ unidadeSelecionada.unidade.identificador }} - {{ unidadeSelecionada.responsavel.nome }}</p>
            </div>
          </div>
          <button @click="modalBaixaAberto = false" class="text-slate-400 hover:text-white">
            <svg class="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <form @submit.prevent="confirmarBaixa" class="p-4 sm:p-6 overflow-y-auto space-y-4">
          <!-- Resumo das Cotas que serão baixadas -->
          <div class="p-3.5 bg-slate-50 border border-slate-200 rounded-xl space-y-2 text-xs">
            <div class="flex justify-between font-semibold text-slate-700">
              <span>Cotas a liquidar:</span>
              <span class="text-blue-600 font-bold">{{ cotasParaBaixa.length }} parcela(s)</span>
            </div>
            <div class="text-slate-500 max-h-28 overflow-y-auto space-y-1 pr-1 divide-y divide-slate-100">
              <div v-for="c in cotasParaBaixa" :key="c.cota_id" class="flex justify-between pt-1">
                <span>Ref. {{ c.periodo_rotulo || formatData(c.vencimento) }} (Principal: {{ formatMoeda(c.taxa) }})</span>
                <span class="font-bold text-slate-800">{{ formatMoeda(c.total) }}</span>
              </div>
            </div>
            <div class="pt-2 flex justify-between font-bold text-slate-800 border-t border-slate-200">
              <span>Total Calculado (com Encargos):</span>
              <span class="text-emerald-700 font-extrabold text-sm">{{ formatMoeda(totalCotasParaBaixa) }}</span>
            </div>
          </div>

          <!-- Campos da Baixa -->
          <div>
            <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
              Data do Pagamento *
            </label>
            <input
              v-model="formBaixa.data_pagamento"
              type="date"
              required
              class="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white focus:outline-none focus:ring-2 focus:ring-emerald-500"
            />
          </div>

          <div>
            <div class="flex justify-between items-center mb-1">
              <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider">
                Valor Efetivamente Pago (R$) *
              </label>
              <span class="text-[11px] text-slate-500">Editável se houver desconto</span>
            </div>
            <input
              v-model="formBaixa.valor_pago"
              type="number"
              step="0.01"
              required
              class="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white font-bold text-slate-900 focus:outline-none focus:ring-2 focus:ring-emerald-500"
            />
            <p v-if="parseFloat(formBaixa.valor_pago) < parseFloat(totalCotasParaBaixa)" class="text-[11px] text-amber-600 font-medium mt-1">
              ⚠️ O valor informado é menor que o total com encargos. O desconto de juros/multa será registrado automaticamente.
            </p>
          </div>

          <div>
            <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
              Observação / Justificativa
            </label>
            <textarea
              v-model="formBaixa.observacao"
              rows="2"
              placeholder="Ex: Pago via PIX conforme acordo com o síndico..."
              class="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
            ></textarea>
          </div>

          <div>
            <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
              Comprovante de Pagamento (Opcional)
            </label>
            <input
              type="file"
              @change="onComprovanteChange"
              accept="image/*,application/pdf"
              class="w-full text-xs text-slate-500 file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100 cursor-pointer"
            />
          </div>

          <!-- Informação Contábil / Regime de Caixa -->
          <div class="p-3 bg-emerald-50/70 border border-emerald-200 rounded-xl text-[11px] text-emerald-900 space-y-1">
            <p class="font-bold flex items-center gap-1">
              <span>🏛️ Regime de Caixa Automático (Abordagem A):</span>
            </p>
            <p>
              Ao confirmar a baixa, a cota sairá imediatamente da inadimplência e a unidade estará liberada para emissão de certidão de Nada Consta. Caso a cota pertença a um período anterior já fechado, a entrada financeira será computada automaticamente na prestação em aberto atual.
            </p>
          </div>

          <div class="pt-3 flex justify-end gap-3 border-t border-slate-200">
            <button
              type="button"
              @click="modalBaixaAberto = false"
              class="px-4 py-2 border border-slate-300 rounded-lg text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancelar
            </button>
            <button
              type="submit"
              :disabled="salvandoBaixa"
              class="px-5 py-2 bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white rounded-lg text-sm font-medium inline-flex items-center gap-2 shadow-sm transition"
            >
              <svg v-if="salvandoBaixa" class="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
              </svg>
              {{ salvandoBaixa ? 'Processando baixa...' : 'Confirmar Baixa' }}
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- MODAL 5: LANÇAR DÉBITO / MULTA AVULSA -->
    <div
      v-if="modalNovoDebitoAberto"
      class="fixed inset-0 z-50 overflow-y-auto bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4"
    >
      <div class="bg-white rounded-2xl shadow-2xl max-w-lg w-full max-h-[92vh] flex flex-col overflow-hidden animate-fadeIn">
        <div class="p-4 sm:p-6 bg-slate-900 text-white flex items-center justify-between">
          <div>
            <h2 class="text-lg font-bold">Lançar Débito / Multa Avulsa</h2>
            <p class="text-xs text-slate-400">
              Inclua cotas antigas não pagas, cotas extras ou multas aplicadas diretamente na inadimplência da unidade.
            </p>
          </div>
          <button @click="modalNovoDebitoAberto = false" class="text-slate-400 hover:text-white">
            <svg class="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <form @submit.prevent="salvarNovoDebito" class="p-4 sm:p-6 overflow-y-auto space-y-4">
          <div v-if="erroNovoDebito" class="p-3 bg-rose-50 border border-rose-200 rounded-lg text-xs text-rose-700 font-medium">
            {{ erroNovoDebito }}
          </div>

          <div>
            <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
              Unidade *
            </label>
            <select
              v-model="formNovoDebito.unidade"
              required
              class="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
            >
              <option value="" disabled>Selecione a unidade...</option>
              <option v-for="u in unidadesDisponiveis" :key="u.id" :value="u.id">
                {{ u.identificador }}{{ u.proprietario_nome ? ` — ${u.proprietario_nome}` : '' }}
              </option>
            </select>
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
                Tipo de Lançamento *
              </label>
              <select
                v-model="formNovoDebito.tipo_lancamento"
                required
                class="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
              >
                <option value="COTA">Cota Condominial</option>
                <option value="COTA_EXTRA">Cota Extra</option>
                <option value="MULTA">Multa Aplicada</option>
                <option value="OUTRO">Outro Débito</option>
              </select>
            </div>

            <div>
              <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
                Data de Vencimento *
              </label>
              <input
                v-model="formNovoDebito.data_vencimento"
                type="date"
                required
                class="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </div>
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
                Valor (R$) *
              </label>
              <input
                v-model="formNovoDebito.valor_titulo"
                type="number"
                step="0.01"
                min="0.01"
                required
                placeholder="0,00"
                class="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white font-semibold focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </div>

            <div>
              <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
                Referência / Descrição
              </label>
              <input
                v-model="formNovoDebito.descricao"
                type="text"
                maxlength="150"
                :placeholder="formNovoDebito.tipo_lancamento === 'MULTA' ? 'Ex: Multa por barulho' : 'Ex: OUTUBRO/2025'"
                class="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </div>
          </div>

          <div>
            <label class="block text-xs font-semibold text-slate-700 uppercase tracking-wider mb-1">
              Observação
            </label>
            <textarea
              v-model="formNovoDebito.observacao"
              rows="2"
              placeholder="Detalhes adicionais (opcional)..."
              class="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
            ></textarea>
          </div>

          <p class="text-[11px] text-slate-500 bg-slate-50 border border-slate-200 rounded-lg p-2.5">
            Itens com vencimento anterior à data atual aparecerão imediatamente na lista de inadimplência com cálculo automático de multa e juros.
          </p>

          <div class="flex justify-end gap-2 pt-2 border-t border-slate-100">
            <button
              type="button"
              @click="modalNovoDebitoAberto = false"
              class="px-4 py-2 border border-slate-300 rounded-lg text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancelar
            </button>
            <button
              type="submit"
              :disabled="salvandoNovoDebito"
              class="px-5 py-2 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white rounded-lg text-sm font-medium inline-flex items-center gap-2 shadow-sm transition"
            >
              {{ salvandoNovoDebito ? 'Salvando...' : 'Lançar Débito' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue"
import apiClient from "@/api/client"
import { financeiroApi } from "@/api/financeiro"
import { useAuthStore } from "@/stores/auth"
import {
  normalizarTelefoneWhatsApp,
  formatarTelefoneExibicao,
  primeiroNome,
  montarUrlWaMe,
} from "@/utils/whatsapp"

const authStore = useAuthStore()

const relatorio = ref(null)
const whatsappAbertoPorUnidade = ref({})
const carregando = ref(false)
const filtroTexto = ref("")
const filtroCriticidade = ref("TODOS")

// Modais
const modalDetalhesAberto = ref(false)
const modalEmailAberto = ref(false)
const modalParametrosAberto = ref(false)
const modalBaixaAberto = ref(false)
const modalNovoDebitoAberto = ref(false)
const unidadeSelecionada = ref(null)

// Lançamento de Débito / Multa Avulsa
const unidadesDisponiveis = ref([])
const salvandoNovoDebito = ref(false)
const erroNovoDebito = ref("")
const formNovoDebito = ref({
  unidade: "",
  tipo_lancamento: "COTA",
  data_vencimento: "",
  valor_titulo: "",
  descricao: "",
  observacao: "",
})

const abrirModalNovoDebito = async () => {
  erroNovoDebito.value = ""
  formNovoDebito.value = {
    unidade: "",
    tipo_lancamento: "COTA",
    data_vencimento: "",
    valor_titulo: "",
    descricao: "",
    observacao: "",
  }
  modalNovoDebitoAberto.value = true
  if (unidadesDisponiveis.value.length === 0) {
    try {
      const { data } = await apiClient.get("/unidades/", { params: { no_page: "true" } })
      unidadesDisponiveis.value = Array.isArray(data) ? data : (data.results || [])
    } catch (e) {
      erroNovoDebito.value = "Não foi possível carregar a lista de unidades."
    }
  }
}

const salvarNovoDebito = async () => {
  if (!formNovoDebito.value.unidade || !formNovoDebito.value.data_vencimento || !formNovoDebito.value.valor_titulo) {
    erroNovoDebito.value = "Preencha unidade, data de vencimento e valor."
    return
  }
  salvandoNovoDebito.value = true
  erroNovoDebito.value = ""
  try {
    const mesRef = `${formNovoDebito.value.data_vencimento.slice(0, 7)}-01`
    await financeiroApi.createCota({
      periodo: null,
      unidade: formNovoDebito.value.unidade,
      tipo_lancamento: formNovoDebito.value.tipo_lancamento,
      mes_referencia: mesRef,
      data_vencimento: formNovoDebito.value.data_vencimento,
      valor_titulo: formNovoDebito.value.valor_titulo,
      descricao: formNovoDebito.value.descricao?.trim() || "",
      observacao: formNovoDebito.value.observacao?.trim() || "",
      status: "PENDENTE",
    })
    modalNovoDebitoAberto.value = false
    await carregarDados()
  } catch (e) {
    erroNovoDebito.value =
      e.response?.data?.detail ||
      e.response?.data?.error ||
      "Erro ao salvar lançamento avulso."
  } finally {
    salvandoNovoDebito.value = false
  }
}

const excluirDebitoAvulso = async (item) => {
  if (!confirm(`Deseja excluir o lançamento avulso "${item.periodo_rotulo || formatData(item.vencimento)}"?`)) {
    return
  }
  try {
    await financeiroApi.deleteCota(item.cota_id)
    await carregarDados()
    if (unidadeSelecionada.value) {
      const atualizada = relatorio.value?.devedores?.find(
        (d) => d.unidade.id === unidadeSelecionada.value.unidade.id
      )
      if (atualizada) {
        unidadeSelecionada.value = atualizada
      } else {
        modalDetalhesAberto.value = false
        unidadeSelecionada.value = null
      }
    }
  } catch (e) {
    alert(e.response?.data?.detail || "Não foi possível excluir o lançamento.")
  }
}

// Baixa de Cotas em Atraso
const cotasSelecionadasIds = ref([])
const cotasParaBaixa = ref([])
const salvandoBaixa = ref(false)
const formBaixa = ref({
  data_pagamento: "",
  valor_pago: 0,
  observacao: "",
  comprovante: null,
})

// Envio de E-mail Individual
const formEmail = ref({
  destinatario: "",
  assunto: "",
  mensagem: "",
})
const enviandoEmail = ref(false)
const erroEnvio = ref("")
const boletosIndividuaisAnexos = ref([])
const boletosLotePorUnidadeId = ref({})

// Seleção e Envio de Avisos em Lote (Todos de uma só vez)
const unidadesLoteSelecionadasIds = ref([])
const modalEmailLoteAberto = ref(false)
const enviandoEmailLote = ref(false)
const baixandoPdfLote = ref(false)
const erroEnvioLote = ref("")
const resultadoEnvioLote = ref(null)
const formEmailLote = ref({
  assunto: "[{condominio}] Aviso de Débito em Atraso - {unidade}",
  mensagem: "",
})

// Parâmetros de Cobrança
const parametrosForm = ref({
  tipo_multa: "FIXO",
  valor_multa: 10.00,
  percentual_juros_dia: 0.0024,
  qtd_parcelas_ajuizamento: 6,
  email_cobranca: "",
  prazo_negociacao_info: "O PRAZO PARA NEGOCIAÇÃO OU RENEGOCIAÇÃO DE DÍVIDAS ENCERRA-SE NO FINAL DESTE MÊS.",
})
const salvandoParametros = ref(false)

const formatMoeda = (val) => {
  if (val === undefined || val === null) return "R$ 0,00"
  const n = typeof val === "string" ? parseFloat(val) : val
  return n.toLocaleString("pt-BR", { style: "currency", currency: "BRL" })
}

const formatData = (d) => {
  if (!d) return ""
  if (typeof d === "string" && d.includes("-")) {
    const [y, m, dia] = d.split("-")
    return `${dia}/${m}/${y}`
  }
  return d
}

const taxaBadgeColor = computed(() => {
  const taxa = relatorio.value?.taxa_inadimplencia_percentual || 0
  if (taxa > 15) return "bg-rose-100 text-rose-800"
  if (taxa > 5) return "bg-amber-100 text-amber-800"
  return "bg-emerald-100 text-emerald-800"
})

const devedoresFiltrados = computed(() => {
  if (!relatorio.value?.devedores) return []
  return relatorio.value.devedores.filter((dev) => {
    // Filtro de texto
    const busca = filtroTexto.value.toLowerCase().trim()
    const matchTexto =
      !busca ||
      dev.unidade.identificador.toLowerCase().includes(busca) ||
      dev.responsavel.nome.toLowerCase().includes(busca)

    // Filtro de criticidade
    let matchCrit = true
    if (filtroCriticidade.value === "AJUIZAMENTO") {
      matchCrit = dev.sujeito_ajuizamento
    } else if (filtroCriticidade.value === "ATE_3") {
      matchCrit = dev.qtd_titulos <= 3
    }

    return matchTexto && matchCrit
  })
})

const baixandoPdfId = ref(null)

const todasUnidadesFiltradasSelecionadas = computed(() => {
  return (
    devedoresFiltrados.value.length > 0 &&
    devedoresFiltrados.value.every((d) => unidadesLoteSelecionadasIds.value.includes(d.unidade.id))
  )
})

const toggleSelecionarTodasUnidades = () => {
  if (todasUnidadesFiltradasSelecionadas.value) {
    const idsFiltrados = new Set(devedoresFiltrados.value.map((d) => d.unidade.id))
    unidadesLoteSelecionadasIds.value = unidadesLoteSelecionadasIds.value.filter((id) => !idsFiltrados.has(id))
  } else {
    const conjunto = new Set(unidadesLoteSelecionadasIds.value)
    devedoresFiltrados.value.forEach((d) => conjunto.add(d.unidade.id))
    unidadesLoteSelecionadasIds.value = Array.from(conjunto)
  }
}

const alvosLote = computed(() => {
  if (unidadesLoteSelecionadasIds.value.length > 0) {
    return (relatorio.value?.devedores || []).filter((d) =>
      unidadesLoteSelecionadasIds.value.includes(d.unidade.id)
    )
  }
  return devedoresFiltrados.value
})

const unidadePossuiEmail = (dev) => {
  const todos = (dev.responsavel?.emails_todos || []).filter((e) => e && e.trim())
  return todos.length > 0 || !!(dev.responsavel?.email && dev.responsavel.email.trim())
}

const obterTelefoneDevedor = (dev) => {
  const tel = (dev?.responsavel?.telefone || "").trim()
  if (tel) return tel
  const todos = (dev?.responsavel?.telefones_todos || []).filter((t) => t && t.trim())
  return todos[0] || ""
}

const devedorPossuiWhatsAppValido = (dev) => {
  return !!normalizarTelefoneWhatsApp(obterTelefoneDevedor(dev))
}

const enviarWhatsAppInadimplencia = (dev) => {
  if (!dev || !devedorPossuiWhatsAppValido(dev)) return
  const foneRaw = obterTelefoneDevedor(dev)
  const nomeCurto = primeiroNome(dev.responsavel?.nome)
  const urlAviso = dev.aviso_debito_public_url || ""
  const totalFormatado = formatMoeda(dev.totais?.total_geral)
  const condNome = dev.condominio?.nome || relatorio.value?.condominio?.nome || "Condomínio"

  const linhas = [
    `Olá, ${nomeCurto}! Constatamos em nosso sistema ${dev.qtd_titulos} cota(s) condominial(is) pendente(s) referente(s) à ${dev.unidade.identificador} (${condNome}), com saldo atualizado de ${totalFormatado}.`,
  ]
  if (urlAviso) {
    linhas.push(`⚠️ Demonstrativo de débitos em aberto: ${urlAviso}`)
  }
  linhas.push(
    "Caso o pagamento já tenha sido efetuado recentemente, por favor nos envie o comprovante para regularização cadastral."
  )

  const waUrl = montarUrlWaMe(foneRaw, linhas.join("\n\n"))
  if (!waUrl) return

  whatsappAbertoPorUnidade.value[dev.unidade.id] = true
  window.open(waUrl, "_blank", "noopener,noreferrer")
}

const alvosLoteComEmail = computed(() => alvosLote.value.filter(unidadePossuiEmail))
const alvosLoteSemEmail = computed(() => alvosLote.value.filter((d) => !unidadePossuiEmail(d)))

const abrirModalEmailLote = () => {
  erroEnvioLote.value = ""
  resultadoEnvioLote.value = null
  boletosLotePorUnidadeId.value = {}
  const primeiro = alvosLote.value[0] || relatorio.value?.devedores?.[0]
  const msgPadrao =
    primeiro?.parametro?.mensagem_email_padrao ||
    "Prezado(a) {nome},\n\n" +
      "Constatamos em nosso sistema {qtd_titulos} título(s) pendente(s) referentes à unidade {unidade} no {condominio}, totalizando {valor_total}.\n" +
      "Em anexo enviamos o demonstrativo atualizado de débitos com os cálculos detalhados.\n\n" +
      "Caso já tenha efetuado a quitação, pedimos a gentileza de nos encaminhar o comprovante.\n\n" +
      "Atenciosamente,\nAdministração do Condomínio"

  formEmailLote.value = {
    assunto: "[{condominio}] Aviso de Débito em Atraso - {unidade}",
    mensagem: msgPadrao,
  }
  modalEmailLoteAberto.value = true
}

const inserirVariavelLote = (tag) => {
  formEmailLote.value.mensagem = (formEmailLote.value.mensagem || "") + tag
}

const extrairNumeroInicialPdf = (nomeArquivo) => {
  if (!nomeArquivo) return null
  const base = nomeArquivo.split("/").pop().split("\\").pop().trim()
  if (!base.toLowerCase().endsWith(".pdf")) return null
  const m = base.match(/^\s*0*(\d+)(?:[\s_\-.]|$)/)
  if (m) return parseInt(m[1], 10)
  const mZero = base.match(/^\s*(0+)(?:[\s_\-.]|$)/)
  return mZero ? 0 : null
}

const extrairNumeroIdentificadorUnidade = (ident) => {
  const m = String(ident || "").match(/(\d+)/)
  return m ? parseInt(m[1], 10) : null
}

const onSelecionarBoletoIndividual = (e) => {
  const files = Array.from(e.target.files || [])
  boletosIndividuaisAnexos.value.push(...files)
  e.target.value = ""
}

const onSelecionarPastaBoletosLote = (e) => {
  const files = Array.from(e.target.files || []).filter((f) => f.name.toLowerCase().endsWith(".pdf"))
  const mapaUnidadePorNum = {}
  alvosLote.value.forEach((d) => {
    const num = extrairNumeroIdentificadorUnidade(d.unidade.identificador)
    if (num !== null) mapaUnidadePorNum[num] = d.unidade.id
  })

  const resultado = {}
  files.forEach((f) => {
    const numArq = extrairNumeroInicialPdf(f.name)
    if (numArq !== null && mapaUnidadePorNum[numArq]) {
      const uid = mapaUnidadePorNum[numArq]
      if (!resultado[uid]) resultado[uid] = []
      resultado[uid].push(f)
    }
  })
  boletosLotePorUnidadeId.value = resultado
  e.target.value = ""
}

const qtdBoletosLoteCasados = computed(() => {
  return Object.values(boletosLotePorUnidadeId.value).reduce((acc, arr) => acc + arr.length, 0)
})

const dispararEmailsLote = async () => {
  if (alvosLoteComEmail.value.length === 0) return
  enviandoEmailLote.value = true
  erroEnvioLote.value = ""
  try {
    let payload
    if (qtdBoletosLoteCasados.value > 0) {
      const fd = new FormData()
      fd.append("unidades_ids", JSON.stringify(alvosLote.value.map((d) => d.unidade.id)))
      fd.append("assunto", formEmailLote.value.assunto)
      fd.append("mensagem", formEmailLote.value.mensagem)
      Object.entries(boletosLotePorUnidadeId.value).forEach(([uid, arquivos]) => {
        arquivos.forEach((file) => fd.append(`boleto_${uid}`, file, file.name))
      })
      payload = fd
    } else {
      payload = {
        unidades_ids: alvosLote.value.map((d) => d.unidade.id),
        assunto: formEmailLote.value.assunto,
        mensagem: formEmailLote.value.mensagem,
      }
    }
    const res = await financeiroApi.enviarEmailsCobrancaLote(payload)
    resultadoEnvioLote.value = res.data
  } catch (err) {
    console.error("Erro ao disparar avisos em lote:", err)
    erroEnvioLote.value =
      err.response?.data?.erro ||
      err.response?.data?.detail ||
      "Falha ao processar o envio em lote de avisos de débito."
  } finally {
    enviandoEmailLote.value = false
  }
}

const baixarPdfLote = async (idsCustom = null) => {
  const ids = Array.isArray(idsCustom)
    ? idsCustom
    : unidadesLoteSelecionadasIds.value.length > 0
      ? unidadesLoteSelecionadasIds.value
      : devedoresFiltrados.value.map((d) => d.unidade.id)

  if (!ids || ids.length === 0) return
  baixandoPdfLote.value = true
  try {
    const res = await financeiroApi.getAvisosDebitoLotePdf(ids)
    const blob = new Blob([res.data], { type: "application/pdf" })
    const url = URL.createObjectURL(blob)
    const link = document.createElement("a")
    link.href = url
    link.download = `avisos_debito_lote_${ids.length}_unidades.pdf`
    link.click()
    URL.revokeObjectURL(url)
  } catch (err) {
    console.error("Erro ao baixar PDFs em lote:", err)
    alert("Erro ao gerar o PDF consolidado com todos os avisos de débito.")
  } finally {
    baixandoPdfLote.value = false
  }
}

const baixarPdf = async (dev) => {
  if (!dev) return
  baixandoPdfId.value = dev.unidade.id
  try {
    const res = await financeiroApi.getAvisoDebitoPdf(dev.unidade.id)
    const blob = new Blob([res.data], { type: "application/pdf" })
    const url = URL.createObjectURL(blob)
    const link = document.createElement("a")
    link.href = url
    link.download = `aviso_debito_${dev.unidade.identificador.replace(/\s+/g, '_').toLowerCase()}.pdf`
    link.click()
    URL.revokeObjectURL(url)
  } catch (err) {
    console.error("Erro ao baixar PDF:", err)
    alert("Erro ao gerar o PDF de aviso de débito.")
  } finally {
    baixandoPdfId.value = null
  }
}

const carregarDados = async () => {
  carregando.value = true
  try {
    const res = await financeiroApi.getInadimplenciaGeral()
    relatorio.value = res.data
  } catch (err) {
    console.error("Erro ao carregar inadimplência:", err)
  } finally {
    carregando.value = false
  }
}

const getPdfUrl = (unidadeId) => {
  return financeiroApi.getAvisoDebitoPdfUrl(unidadeId)
}

const abrirModalDetalhes = (dev) => {
  unidadeSelecionada.value = dev
  cotasSelecionadasIds.value = []
  modalDetalhesAberto.value = true
}

const todosSelecionados = computed(() => {
  const itens = unidadeSelecionada.value?.itens
  return itens && itens.length > 0 && cotasSelecionadasIds.value.length === itens.length
})

const totalSelecionadasCalculado = computed(() => {
  if (!unidadeSelecionada.value?.itens) return 0
  return unidadeSelecionada.value.itens
    .filter((it) => cotasSelecionadasIds.value.includes(it.cota_id))
    .reduce((acc, it) => acc + (parseFloat(it.total) || 0), 0)
})

const totalCotasParaBaixa = computed(() => {
  return cotasParaBaixa.value.reduce((acc, c) => acc + (parseFloat(c.total) || 0), 0)
})

const toggleSelecionarTodos = () => {
  if (todosSelecionados.value) {
    cotasSelecionadasIds.value = []
  } else {
    cotasSelecionadasIds.value = (unidadeSelecionada.value?.itens || []).map((it) => it.cota_id)
  }
}

const abrirModalBaixaIndividual = (it) => {
  cotasParaBaixa.value = [it]
  formBaixa.value = {
    data_pagamento: new Date().toISOString().split("T")[0],
    valor_pago: parseFloat(it.total),
    observacao: "",
    comprovante: null,
  }
  modalBaixaAberto.value = true
}

const abrirModalBaixaLote = () => {
  if (cotasSelecionadasIds.value.length === 0) return
  const itens = (unidadeSelecionada.value?.itens || []).filter((it) =>
    cotasSelecionadasIds.value.includes(it.cota_id)
  )
  cotasParaBaixa.value = itens
  const total = itens.reduce((acc, it) => acc + (parseFloat(it.total) || 0), 0)
  formBaixa.value = {
    data_pagamento: new Date().toISOString().split("T")[0],
    valor_pago: parseFloat(total.toFixed(2)),
    observacao: "",
    comprovante: null,
  }
  modalBaixaAberto.value = true
}

const onComprovanteChange = (e) => {
  formBaixa.value.comprovante = e.target.files[0] || null
}

const confirmarBaixa = async () => {
  if (cotasParaBaixa.value.length === 0) return
  salvandoBaixa.value = true

  try {
    if (cotasParaBaixa.value.length === 1) {
      // Baixa Individual
      const cota = cotasParaBaixa.value[0]
      let payload
      if (formBaixa.value.comprovante) {
        payload = new FormData()
        payload.append("data_pagamento", formBaixa.value.data_pagamento)
        payload.append("valor_pago", formBaixa.value.valor_pago)
        payload.append("observacao", formBaixa.value.observacao || "")
        payload.append("comprovante", formBaixa.value.comprovante)
      } else {
        payload = {
          data_pagamento: formBaixa.value.data_pagamento,
          valor_pago: formBaixa.value.valor_pago,
          observacao: formBaixa.value.observacao,
        }
      }

      await financeiroApi.darBaixaCotaAtrasada(cota.cota_id, payload)
    } else {
      // Baixa em Lote
      const payloadLote = {
        cota_ids: cotasParaBaixa.value.map((c) => c.cota_id),
        data_pagamento: formBaixa.value.data_pagamento,
        observacao: formBaixa.value.observacao,
      }
      await financeiroApi.darBaixaCotasAtrasadasLote(payloadLote)
    }

    modalBaixaAberto.value = false
    cotasSelecionadasIds.value = []
    alert("Baixa registrada com sucesso! Cota liquidada no sistema.")

    // Atualiza dados
    const unidadeIdAtual = unidadeSelecionada.value?.unidade?.id
    await carregarDados()

    if (unidadeIdAtual) {
      const devedorAtualizado = (relatorio.value?.devedores || []).find(
        (dev) => dev.unidade.id === unidadeIdAtual
      )
      if (devedorAtualizado) {
        unidadeSelecionada.value = devedorAtualizado
      } else {
        modalDetalhesAberto.value = false
        alert("🎉 Parabéns! Todas as pendências desta unidade foram quitadas. A unidade está 100% adimplente!")
      }
    }
  } catch (err) {
    if (err.response?.status === 409) {
      const detail = err.response?.data?.detail || err.response?.data?.error || 'Esta cota j? foi alterada por outra requisi??o.'
      alert(detail)
      modalBaixaAberto.value = false
      cotasSelecionadasIds.value = []
      await carregarDados()
      return
    }
    console.error("Erro ao registrar baixa:", err)
    const msg = err.response?.data?.error || err.response?.data?.detail || "Erro ao processar baixa da cota."
    alert(`Erro ao dar baixa: ${msg}`)
  } finally {
    salvandoBaixa.value = false
  }
}

const abrirModalEmail = (dev) => {
  unidadeSelecionada.value = dev
  erroEnvio.value = ""
  boletosIndividuaisAnexos.value = []
  
  // Pré-preenche os dados com liberdade de edição
  const emails = dev.responsavel.emails_todos?.length
    ? dev.responsavel.emails_todos.join(", ")
    : dev.responsavel.email || ""

  formEmail.value = {
    destinatario: emails,
    assunto: `[${dev.condominio.nome}] Aviso de Débito em Atraso - ${dev.unidade.identificador}`,
    mensagem: dev.parametro?.mensagem_email_padrao || (
      `Prezado(a) ${dev.responsavel.nome},\n\n` +
      `Constatamos títulos pendentes referentes à ${dev.unidade.identificador}.\n` +
      `Encaminhamos anexo o demonstrativo com os cálculos de encargos.\n\n` +
      `Atenciosamente,\nAdministração do Condomínio`
    ),
  }
  modalEmailAberto.value = true
}

const restaurarMensagemPadrao = () => {
  if (unidadeSelecionada.value?.parametro?.mensagem_email_padrao) {
    formEmail.value.mensagem = unidadeSelecionada.value.parametro.mensagem_email_padrao
  }
}

const dispararEmailCobranca = async () => {
  if (!unidadeSelecionada.value) return
  enviandoEmail.value = true
  erroEnvio.value = ""

  try {
    let payload
    if (boletosIndividuaisAnexos.value.length > 0) {
      const fd = new FormData()
      fd.append("destinatario_email", formEmail.value.destinatario)
      fd.append("assunto", formEmail.value.assunto)
      fd.append("mensagem", formEmail.value.mensagem)
      boletosIndividuaisAnexos.value.forEach((file) => fd.append("boletos", file, file.name))
      payload = fd
    } else {
      payload = {
        destinatario_email: formEmail.value.destinatario,
        assunto: formEmail.value.assunto,
        mensagem: formEmail.value.mensagem,
      }
    }
    await financeiroApi.enviarEmailCobranca(unidadeSelecionada.value.unidade.id, payload)
    modalEmailAberto.value = false
    alert("E-mail de cobrança enviado com sucesso acompanhado do PDF em anexo!")
  } catch (err) {
    console.error("Erro ao enviar e-mail:", err)
    erroEnvio.value = err.response?.data?.erro || err.response?.data?.detail || "Falha ao enviar e-mail de cobrança."
  } finally {
    enviandoEmail.value = false
  }
}

const listaHistoricoParametros = ref([])
const criarNovaVigencia = ref(false)
const novaDataInicio = ref("")

const abrirModalParametros = async () => {
  modalParametrosAberto.value = true
  criarNovaVigencia.value = false
  novaDataInicio.value = ""
  try {
    const [resAtual, resHist] = await Promise.all([
      financeiroApi.getParametrosCobranca(),
      financeiroApi.getHistoricoParametrosCobranca(),
    ])
    parametrosForm.value = resAtual.data
    listaHistoricoParametros.value = resHist.data
  } catch (err) {
    console.error("Erro ao carregar parâmetros:", err)
  }
}

const salvarParametros = async () => {
  salvandoParametros.value = true
  try {
    const payload = { ...parametrosForm.value }
    if (criarNovaVigencia.value && novaDataInicio.value) {
      payload.nova_data_inicio = novaDataInicio.value
    }
    await financeiroApi.salvarParametrosCobranca(payload)
    modalParametrosAberto.value = false
    alert(criarNovaVigencia.value ? "Nova vigência de cobrança criada com sucesso!" : "Parâmetros atualizados com sucesso!")
    carregarDados()
  } catch (err) {
    console.error("Erro ao salvar parâmetros:", err)
    alert("Erro ao salvar parâmetros de cobrança.")
  } finally {
    salvandoParametros.value = false
  }
}

onMounted(() => {
  carregarDados()
})
</script>

<style scoped>
@keyframes fadeIn {
  from { opacity: 0; transform: scale(0.97); }
  to { opacity: 1; transform: scale(1); }
}
.animate-fadeIn {
  animation: fadeIn 0.15s ease-out forwards;
}
</style>
