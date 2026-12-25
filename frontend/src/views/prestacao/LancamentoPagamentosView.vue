<template>
  <div class="space-y-6">
    <PageHeader
      title="Lançamento de Pagamentos e Receitas"
      subtitle="Baixa de cotas, isenções por mandato, cálculo de juros e multas e receitas extras do período."
    >
      <template #actions>
        <div class="flex flex-wrap items-center gap-2">
          <label for="lancamento-periodo" class="sr-only">Selecionar período</label>
          <select
            id="lancamento-periodo"
            v-model="selectedPeriodoId"
            class="h-10 rounded-xl border border-white/40 bg-white px-3 text-sm font-semibold text-ink-primary shadow-sm focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
            @change="changePeriodo"
          >
            <option v-for="p in periodos" :key="p.id" :value="p.id">
              {{ p.mes_referencia_rotulo }} ({{ p.status }})
            </option>
          </select>
        </div>
      </template>
    </PageHeader>

    <!-- Banner Informativo / Período Bloqueado -->
    <div
      v-if="currentPeriodo && currentPeriodo.status !== 'ABERTO'"
      role="status"
      class="flex flex-col gap-3 rounded-2xl border border-blue-200 bg-blue-50 p-4 text-xs text-blue-900 sm:flex-row sm:items-center sm:justify-between"
    >
      <div class="flex items-start gap-2.5 sm:items-center">
        <Lock class="mt-0.5 h-4 w-4 shrink-0 text-blue-700 sm:mt-0" aria-hidden="true" />
        <span>
          Este período está com status <strong>{{ currentPeriodo.status }}</strong>. Os valores estão congelados para garantir a integridade histórica.
        </span>
      </div>
      <router-link
        :to="`/prestacao/relatorio/${currentPeriodo.id}`"
        class="inline-flex shrink-0 items-center justify-center gap-1.5 self-start rounded-xl bg-blue-700 px-3 py-2 text-xs font-semibold text-white transition-colors hover:bg-blue-800 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-700 sm:self-auto"
      >
        Ver Prestação
        <ArrowUpRight class="h-3.5 w-3.5" aria-hidden="true" />
      </router-link>
    </div>

    <!-- Estados de carregamento, erro e vazio -->
    <EmptyErrorState
      v-if="loading"
      type="loading"
      title="Carregando pagamentos e receitas do período..."
    />

    <EmptyErrorState
      v-else-if="loadError"
      type="error"
      title="Não foi possível carregar os lançamentos"
      :description="loadError"
      action-label="Tentar novamente"
      @action="reloadAll"
    />

    <EmptyErrorState
      v-else-if="!currentPeriodo"
      type="empty"
      title="Nenhum período de prestação disponível"
      description="Cadastre ou selecione um período para lançar pagamentos e receitas."
    />

    <template v-else>
      <!-- Navegação em Abas (Cotas das Unidades / Receitas Extras) -->
      <div
        role="tablist"
        aria-label="Lançamentos do período"
        class="flex overflow-x-auto border-b border-surface-border"
      >
        <button
          id="tab-cotas"
          type="button"
          role="tab"
          :aria-selected="activeTab === 'cotas'"
          aria-controls="panel-cotas"
          :tabindex="activeTab === 'cotas' ? 0 : -1"
          class="flex shrink-0 items-center gap-2 whitespace-nowrap border-b-2 px-4 py-3 text-sm font-bold transition sm:px-6"
          :class="activeTab === 'cotas' ? 'border-emerald-600 text-emerald-700' : 'border-transparent text-ink-muted hover:text-ink-primary'"
          @click="activeTab = 'cotas'"
          @keydown.right.prevent="ativarAba('extras')"
          @keydown.left.prevent="ativarAba('extras')"
        >
          <span>Cotas do Mês ({{ totalCotasPagantesCount }} a Cobrar)</span>
          <span class="rounded-full bg-slate-100 px-2 py-0.5 text-xs font-normal text-ink-body">
            {{ cotasPagasCount }} pagas
          </span>
          <span v-if="cotasPendentesCount > 0" class="rounded-full bg-rose-100 px-2 py-0.5 text-xs font-medium text-rose-700">
            {{ cotasPendentesCount }} pendente{{ cotasPendentesCount > 1 ? 's' : '' }}
          </span>
          <span v-if="cotasIsentasCount > 0" class="rounded-full bg-amber-100 px-2 py-0.5 text-xs font-bold text-amber-800">
            {{ cotasIsentasCount }} isenta{{ cotasIsentasCount > 1 ? 's' : '' }}
          </span>
        </button>

        <button
          id="tab-extras"
          type="button"
          role="tab"
          :aria-selected="activeTab === 'extras'"
          aria-controls="panel-extras"
          :tabindex="activeTab === 'extras' ? 0 : -1"
          class="flex shrink-0 items-center gap-2 whitespace-nowrap border-b-2 px-4 py-3 text-sm font-bold transition sm:px-6"
          :class="activeTab === 'extras' ? 'border-emerald-600 text-emerald-700' : 'border-transparent text-ink-muted hover:text-ink-primary'"
          @click="activeTab = 'extras'"
          @keydown.right.prevent="ativarAba('cotas')"
          @keydown.left.prevent="ativarAba('cotas')"
        >
          <span>Receitas Extras e Atrasos ({{ receitasExtras.length }})</span>
          <span class="rounded-full bg-emerald-50 px-2 py-0.5 text-xs font-semibold text-emerald-700 tabular-nums-money">
            R$ {{ formatMoney(totalExtrasCalculado) }}
          </span>
        </button>
      </div>

      <!-- ================= ABA 1: COTAS REGULARES ================= -->
      <div
        v-if="activeTab === 'cotas'"
        id="panel-cotas"
        role="tabpanel"
        aria-labelledby="tab-cotas"
        class="space-y-4"
      >
        <!-- Barra de Ferramentas / Marcação em Massa e Filtros -->
        <section
          aria-label="Filtros e ações em massa das cotas"
          class="flex flex-col gap-3 rounded-2xl border border-surface-border bg-surface-card p-4 shadow-card md:flex-row md:items-center md:justify-between"
        >
          <div class="flex w-full flex-col gap-2 sm:flex-row sm:items-center md:w-auto">
            <label for="lancamento-busca" class="sr-only">Buscar cota por unidade, observação ou número</label>
            <input
              id="lancamento-busca"
              v-model="searchQuery"
              type="search"
              placeholder="Buscar por unidade..."
              class="w-full rounded-xl border border-surface-border bg-white px-3 py-2 text-xs text-ink-primary placeholder:text-ink-subtle focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600 sm:w-48"
            />

            <label for="lancamento-status" class="sr-only">Filtrar por status da cota</label>
            <select
              id="lancamento-status"
              v-model="filterStatus"
              class="w-full rounded-xl border border-surface-border bg-white px-3 py-2 text-xs font-medium text-ink-primary focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600 sm:w-auto"
            >
              <option value="ALL">Todas as Cotas</option>
              <option value="PAGO">Somente Pagas</option>
              <option value="PENDENTE">Somente Pendentes</option>
              <option value="ISENTO">Somente Isentas</option>
            </select>
          </div>

          <div v-if="currentPeriodo?.status === 'ABERTO'" class="flex flex-wrap items-center gap-2">
            <span class="text-xs font-medium text-ink-muted">
              Selecionadas: <strong class="tabular-nums-money text-ink-primary">{{ selectedCotaIds.length }}</strong>
            </span>
            <label for="lancamento-data-baixa" class="sr-only">Data de pagamento para baixa em massa</label>
            <input
              id="lancamento-data-baixa"
              v-model="batchDataPagamento"
              type="date"
              class="rounded-xl border border-surface-border bg-white px-2.5 py-2 text-xs tabular-nums-money text-ink-primary focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
            />
            <BaseButton
              variant="primary"
              size="sm"
              :disabled="selectedCotaIds.length === 0 || isUpdating"
              :loading="isUpdating && batchAction === 'BAIXAR'"
              @click="marcarEmMassa('BAIXAR')"
            >
              <template #icon-left><Check class="h-3.5 w-3.5" aria-hidden="true" /></template>
              Baixar Selecionadas
            </BaseButton>
            <BaseButton
              variant="secondary"
              size="sm"
              class="text-rose-700 hover:bg-rose-50 hover:text-rose-800"
              :disabled="selectedCotaIds.length === 0 || isUpdating"
              :loading="isUpdating && batchAction === 'REMOVER_BAIXA'"
              @click="marcarEmMassa('REMOVER_BAIXA')"
            >
              <template #icon-left><X class="h-3.5 w-3.5" aria-hidden="true" /></template>
              Remover Baixa
            </BaseButton>
          </div>
        </section>

        <!-- Tabela Editável das Unidades -->
        <section
          class="overflow-hidden rounded-2xl border border-surface-border bg-surface-card shadow-card"
          aria-label="Cotas regulares do período"
        >
          <EmptyErrorState
            v-if="filteredCotas.length === 0"
            type="empty"
            title="Nenhuma cota localizada"
            :description="cotas.length === 0
              ? 'Ainda não há cotas geradas para este período.'
              : 'Nenhuma cota combina com a busca ou o filtro de status selecionado.'"
          />

          <div v-else class="max-h-[600px] overflow-x-auto overflow-y-auto">
            <table class="w-full border-collapse text-left text-xs">
              <thead class="sticky top-0 z-10 bg-shell-900 text-white">
                <tr>
                  <th scope="col" class="w-10 px-3 py-2.5 text-center">
                    <input
                      type="checkbox"
                      :checked="allFilteredSelected"
                      :disabled="!filteredCotas.some(c => !c.isento)"
                      aria-label="Selecionar todas as cotas não isentas exibidas"
                      class="rounded border-slate-400 text-brand-600 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-400"
                      @change="toggleSelectAll"
                    />
                  </th>
                  <th scope="col" class="w-12 px-3 py-2.5 text-center">Nº</th>
                  <th scope="col" class="px-3 py-2.5">Unidade</th>
                  <th scope="col" class="px-3 py-2.5">Mês Ref.</th>
                  <th scope="col" class="px-3 py-2.5">Vencimento</th>
                  <th scope="col" class="px-3 py-2.5 text-right">Valor Título</th>
                  <th scope="col" class="px-3 py-2.5">Data Pagto</th>
                  <th scope="col" class="px-3 py-2.5 text-right">Cota (R$)</th>
                  <th scope="col" class="px-3 py-2.5 text-right">Valor Pago (R$)</th>
                  <th scope="col" class="px-3 py-2.5 text-right">Juros/Multa (R$)</th>
                  <th scope="col" class="px-3 py-2.5">Observação</th>
                  <th scope="col" class="w-44 px-3 py-2.5 text-center">Situação / Ação</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-surface-border">
                <tr
                  v-for="cota in filteredCotas"
                  :key="cota.id"
                  class="transition-colors hover:bg-surface-subtle/70"
                  :class="{
                    'bg-amber-50/40': cota.isento,
                    'bg-emerald-50/20': cota.data_pagamento && !cota.isento,
                    'bg-white': !cota.data_pagamento && !cota.isento
                  }"
                >
                  <td class="px-3 py-2 text-center">
                    <input
                      v-if="!cota.isento"
                      type="checkbox"
                      :value="cota.id"
                      v-model="selectedCotaIds"
                      :aria-label="`Selecionar cota da unidade ${cota.unidade_identificador}`"
                      class="rounded border-slate-400 text-brand-600 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600"
                    />
                    <span v-else class="font-bold text-amber-600" title="Isento de condomínio" aria-label="Isento de condomínio">•</span>
                  </td>

                  <td class="px-3 py-2 text-center font-bold tabular-nums-money text-ink-body">
                    {{ cota.numero_ordem }}
                  </td>

                  <td class="whitespace-nowrap px-3 py-2">
                    <div class="flex items-center gap-1.5">
                      <span class="font-semibold text-ink-primary">{{ cota.unidade_identificador }}</span>
                      <StatusBadge v-if="cota.isento" label="Isento" variant="warning" :show-dot="false" />
                    </div>
                  </td>

                  <td class="whitespace-nowrap px-3 py-2 tabular-nums-money text-ink-muted">
                    {{ formatDate(cota.mes_referencia) }}
                  </td>

                  <td class="whitespace-nowrap px-3 py-2 tabular-nums-money text-ink-muted">
                    {{ formatDate(cota.data_vencimento) }}
                  </td>

                  <td class="whitespace-nowrap px-3 py-2 text-right font-medium tabular-nums-money text-ink-body">
                    R$ {{ formatMoney(cota.valor_titulo) }}
                  </td>

                  <td class="px-2 py-2">
                    <input
                      type="date"
                      v-model="cota.data_pagamento"
                      :aria-label="`Data de pagamento da unidade ${cota.unidade_identificador}`"
                      :disabled="currentPeriodo?.status !== 'ABERTO' || cota.isento"
                      class="w-32 rounded-lg border border-surface-border bg-white px-2 py-1 text-xs tabular-nums-money text-ink-primary focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600 disabled:bg-surface-subtle disabled:text-ink-muted"
                      @change="onDataPagamentoChange(cota)"
                    />
                  </td>

                  <td class="px-2 py-2">
                    <div class="w-24">
                      <CurrencyInput
                        v-model="cota.cota"
                        size="xs"
                        align="right"
                        :nullable="true"
                        :allow-zero="true"
                        :min="0"
                        :aria-label="`Cota base da unidade ${cota.unidade_identificador}`"
                        :disabled="currentPeriodo?.status !== 'ABERTO' || cota.isento"
                        placeholder="0,00"
                        @blur="recalculateRow(cota)"
                      />
                    </div>
                  </td>

                  <td class="px-2 py-2">
                    <div class="w-24">
                      <CurrencyInput
                        v-model="cota.valor_pago"
                        size="xs"
                        align="right"
                        :nullable="true"
                        :allow-zero="true"
                        :min="0"
                        :aria-label="`Valor pago da unidade ${cota.unidade_identificador}`"
                        :disabled="currentPeriodo?.status !== 'ABERTO' || cota.isento"
                        placeholder="0,00"
                        @blur="recalculateRow(cota)"
                      />
                    </div>
                  </td>

                  <td
                    class="whitespace-nowrap px-3 py-2 text-right font-semibold tabular-nums-money"
                    :class="cota.juros_multa > 0 ? 'text-rose-700' : 'text-ink-muted'"
                  >
                    R$ {{ formatMoney(cota.juros_multa) }}
                  </td>

                  <td class="px-2 py-2">
                    <input
                      type="text"
                      v-model="cota.observacao"
                      :aria-label="`Observação da unidade ${cota.unidade_identificador}`"
                      :disabled="currentPeriodo?.status !== 'ABERTO' || cota.isento"
                      placeholder="Obs..."
                      class="w-full min-w-[140px] rounded-lg border border-surface-border bg-white px-2 py-1 text-xs text-ink-primary focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600 disabled:bg-surface-subtle disabled:text-ink-muted"
                      @change="saveCota(cota)"
                    />
                  </td>

                  <td class="whitespace-nowrap px-3 py-2 text-center">
                    <div v-if="cota.isento" class="flex items-center justify-center">
                      <span title="Isenção pelo mandato de gestão condominial">
                        <StatusBadge label="Isento" variant="warning" :show-dot="false" />
                      </span>
                    </div>

                    <div v-else-if="cota.data_pagamento" class="flex flex-wrap items-center justify-center gap-1.5">
                      <StatusBadge label="Pago" variant="success" :show-dot="false" />
                      <BaseButton
                        v-if="currentPeriodo?.status === 'ABERTO'"
                        variant="ghost"
                        size="xs"
                        class="text-rose-700 hover:bg-rose-50 hover:text-rose-800"
                        title="Estornar baixa de pagamento"
                        @click="removerBaixa(cota)"
                      >
                        <template #icon-left><RotateCcw class="h-3.5 w-3.5" aria-hidden="true" /></template>
                        Remover Baixa
                      </BaseButton>
                    </div>

                    <div v-else class="flex flex-wrap items-center justify-center gap-1.5">
                      <StatusBadge label="Pendente" variant="warning" :show-dot="false" />
                      <BaseButton
                        v-if="currentPeriodo?.status === 'ABERTO'"
                        variant="primary"
                        size="xs"
                        title="Dar baixa no pagamento da cota"
                        @click="darBaixa(cota)"
                      >
                        <template #icon-left><Check class="h-3.5 w-3.5" aria-hidden="true" /></template>
                        Dar Baixa
                      </BaseButton>
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <!-- Rodapé com Totalizadores da Planilha -->
          <div class="flex flex-col gap-3 bg-shell-900 p-4 text-xs text-white md:flex-row md:items-center md:justify-between">
            <div class="flex flex-wrap items-center gap-6">
              <div>
                <span class="block text-slate-300">Total Cotas Regulares:</span>
                <strong class="text-base font-bold tabular-nums-money text-emerald-400">
                  R$ {{ formatMoney(totalCotasCalculado) }}
                </strong>
              </div>
              <div>
                <span class="block text-slate-300">Outras Receitas (Extras):</span>
                <strong class="text-base font-bold tabular-nums-money text-amber-300">
                  R$ {{ formatMoney(totalExtrasCalculado) }}
                </strong>
              </div>
              <div>
                <span class="block text-slate-300">Total Geral das Receitas:</span>
                <strong class="text-base font-bold tabular-nums-money text-white">
                  R$ {{ formatMoney(totalGeralReceitas) }}
                </strong>
              </div>
              <div v-if="totalAntecipacoesCalculado > 0" class="border-l border-slate-700 pl-6">
                <span class="block text-slate-300">Antecipações (Conciliação):</span>
                <strong class="text-sm font-semibold tabular-nums-money text-sky-300">
                  R$ {{ formatMoney(totalAntecipacoesCalculado) }}
                </strong>
              </div>
            </div>

            <div class="text-slate-300">
              {{ cotasPagasCount }} de {{ totalCotasPagantesCount }} cotas quitadas
              <span v-if="cotasIsentasCount > 0" class="ml-1 font-semibold text-amber-300">
                ({{ cotasIsentasCount }} isenta{{ cotasIsentasCount > 1 ? 's' : '' }})
              </span>
            </div>
          </div>
        </section>
      </div>

      <!-- ================= ABA 2: RECEITAS EXTRAS ================= -->
      <div
        v-else
        id="panel-extras"
        role="tabpanel"
        aria-labelledby="tab-extras"
        class="space-y-4"
      >
        <section
          class="flex flex-col gap-3 rounded-2xl border border-surface-border bg-surface-card p-4 shadow-card sm:flex-row sm:items-center sm:justify-between"
        >
          <div>
            <h2 class="text-sm font-bold text-ink-primary">Lançamento de Receitas Extras e Atrasos</h2>
            <p class="mt-0.5 text-xs text-ink-muted">
              Aluguel de vagas (R$ 100,00), rendimento CDB e juros de cotas anteriores recebidas em atraso.
            </p>
          </div>

          <BaseButton
            v-if="currentPeriodo?.status === 'ABERTO'"
            variant="primary"
            size="sm"
            class="self-start sm:self-auto"
            @click="openExtraModal()"
          >
            <template #icon-left><Plus class="h-4 w-4" aria-hidden="true" /></template>
            Nova Receita Extra
          </BaseButton>
        </section>

        <section
          class="overflow-hidden rounded-2xl border border-surface-border bg-surface-card shadow-card"
          aria-label="Receitas extras do período"
        >
          <EmptyErrorState
            v-if="receitasExtras.length === 0"
            type="empty"
            title="Nenhuma receita extra lançada"
            description="Nenhuma receita extra foi registrada neste período. Use Nova Receita Extra para adicionar aluguéis de vaga, juros ou rendimentos."
          />

          <div v-else class="overflow-x-auto">
            <table class="w-full border-collapse text-left text-xs">
              <thead class="border-b border-surface-border bg-surface-subtle uppercase tracking-wider text-ink-muted">
                <tr>
                  <th scope="col" class="px-4 py-3 font-semibold">Descrição da Entrada</th>
                  <th scope="col" class="px-4 py-3 font-semibold">Tipo</th>
                  <th scope="col" class="px-4 py-3 font-semibold">Unidade Relacionada</th>
                  <th scope="col" class="px-4 py-3 font-semibold">Data</th>
                  <th scope="col" class="px-4 py-3 text-right font-semibold">Valor (R$)</th>
                  <th v-if="currentPeriodo?.status === 'ABERTO'" scope="col" class="px-4 py-3 text-right font-semibold">Ações</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-surface-border">
                <tr
                  v-for="extra in receitasExtras"
                  :key="extra.id"
                  class="transition-colors hover:bg-surface-subtle/70"
                >
                  <td class="px-4 py-3 font-semibold text-ink-primary">
                    {{ extra.descricao }}
                  </td>
                  <td class="whitespace-nowrap px-4 py-3">
                    <div class="inline-flex flex-wrap items-center gap-1.5">
                      <StatusBadge
                        :label="extra.tipo_display || extra.tipo"
                        :variant="isAntecipacao(extra) ? 'info' : 'neutral'"
                        :show-dot="false"
                      />
                      <span
                        v-if="isAntecipacao(extra)"
                        class="rounded-md bg-brand-50 px-1.5 py-0.5 text-[10px] font-semibold text-brand-700"
                      >
                        Conciliação
                      </span>
                    </div>
                  </td>
                  <td class="whitespace-nowrap px-4 py-3 text-ink-body">
                    {{ extra.unidade_identificador || '-' }}
                  </td>
                  <td class="whitespace-nowrap px-4 py-3 tabular-nums-money text-ink-muted">
                    {{ formatDate(extra.data) }}
                  </td>
                  <td class="whitespace-nowrap px-4 py-3 text-right font-bold tabular-nums-money text-emerald-700">
                    R$ {{ formatMoney(extra.valor) }}
                  </td>
                  <td v-if="currentPeriodo?.status === 'ABERTO'" class="whitespace-nowrap px-4 py-3">
                    <div class="flex items-center justify-end gap-1">
                      <BaseButton variant="ghost" size="xs" @click="openExtraModal(extra)">
                        <template #icon-left><Pencil class="h-3.5 w-3.5" aria-hidden="true" /></template>
                        Editar
                      </BaseButton>
                      <BaseButton
                        variant="ghost"
                        size="xs"
                        class="text-rose-700 hover:bg-rose-50 hover:text-rose-800"
                        @click="deleteExtra(extra)"
                      >
                        <template #icon-left><Trash2 class="h-3.5 w-3.5" aria-hidden="true" /></template>
                        Excluir
                      </BaseButton>
                    </div>
                  </td>
                </tr>
              </tbody>
              <tfoot class="divide-y divide-surface-border border-t border-surface-border bg-surface-subtle font-bold">
                <tr>
                  <td colspan="4" class="px-4 py-3 text-[11px] uppercase text-ink-muted">TOTAL OUTRAS RECEITAS (MÊS):</td>
                  <td class="whitespace-nowrap px-4 py-3 text-right text-sm tabular-nums-money text-emerald-700">
                    R$ {{ formatMoney(totalExtrasCalculado) }}
                  </td>
                  <td v-if="currentPeriodo?.status === 'ABERTO'"></td>
                </tr>
                <tr v-if="totalAntecipacoesCalculado > 0">
                  <td colspan="4" class="px-4 py-3 text-[11px] uppercase text-brand-700">
                    TOTAL ANTECIPAÇÕES (CONCILIAÇÃO BANCÁRIA):
                  </td>
                  <td class="whitespace-nowrap px-4 py-3 text-right text-sm tabular-nums-money text-brand-700">
                    R$ {{ formatMoney(totalAntecipacoesCalculado) }}
                  </td>
                  <td v-if="currentPeriodo?.status === 'ABERTO'"></td>
                </tr>
              </tfoot>
            </table>
          </div>
        </section>
      </div>
    </template>

    <!-- Modal Nova / Editar Receita Extra -->
    <ReceitaExtraModal
      v-model="showExtraModal"
      :periodo-id="selectedPeriodoId"
      :receita="extraEmEdicao"
      :unidades="unidadesCondominio"
      @saved="loadData"
    />

    <!-- Confirmação: remover baixa individual -->
    <ConfirmDialog
      v-model="confirmRemoverBaixa"
      title="Remover Baixa"
      :message="removerBaixaMensagem"
      confirm-label="Remover Baixa"
      tone="warning"
      :loading="actionLoading"
      @confirm="confirmarRemoverBaixa"
      @cancel="cotaParaRemover = null"
    />

    <!-- Confirmação: remover baixa em massa -->
    <ConfirmDialog
      v-model="confirmRemoverMassa"
      title="Remover Baixa em Massa"
      :message="removerMassaMensagem"
      confirm-label="Remover Baixa"
      tone="warning"
      :loading="isUpdating"
      @confirm="confirmarRemoverEmMassa"
    />

    <!-- Confirmação: excluir receita extra -->
    <ConfirmDialog
      v-model="confirmExcluirExtra"
      title="Excluir Receita Extra"
      :message="excluirExtraMensagem"
      confirm-label="Excluir"
      tone="danger"
      :loading="deletingExtra"
      @confirm="confirmarExcluirExtra"
      @cancel="extraParaExcluir = null"
    />
  </div>
</template>

<script setup>
import { ref, onMounted, computed, watch, nextTick } from "vue"
import { useRoute, useRouter } from "vue-router"
import { Plus, Pencil, Trash2, Check, X, RotateCcw, Lock, ArrowUpRight } from "lucide-vue-next"
import financeiroApi from "@/api/financeiro"
import unidadesApi from "@/api/unidades"
import { useToast } from "@/composables/useToast"
import PageHeader from "@/components/ui/PageHeader.vue"
import EmptyErrorState from "@/components/ui/EmptyErrorState.vue"
import StatusBadge from "@/components/ui/StatusBadge.vue"
import BaseButton from "@/components/ui/BaseButton.vue"
import ConfirmDialog from "@/components/ui/ConfirmDialog.vue"
import CurrencyInput from "@/components/ui/CurrencyInput.vue"
import ReceitaExtraModal from "@/components/prestacao/ReceitaExtraModal.vue"

const route = useRoute()
const router = useRouter()
const toast = useToast()

const loading = ref(true)
const loadError = ref("")
const isUpdating = ref(false)
const batchAction = ref("")
const periodos = ref([])
const selectedPeriodoId = ref(null)
const currentPeriodo = ref(null)
const activeTab = ref("cotas")

const totaisOficiais = ref(null)
const cotas = ref([])
const receitasExtras = ref([])
const unidadesCondominio = ref([])
const unidadesCachePorCondominio = new Map()
const selectedCotaIds = ref([])
const batchDataPagamento = ref(new Date().toISOString().substring(0, 10))

const TIPOS_ANTECIPACAO = ["ALUGUEL_VAGA_ANTECIPADA", "COTA_ANTECIPADA"]

function isAntecipacao(extra) {
  return TIPOS_ANTECIPACAO.includes(extra?.tipo)
}

const searchQuery = ref("")
const filterStatus = ref("ALL")

// Receita Extra Modal
const showExtraModal = ref(false)
const extraEmEdicao = ref(null)

// Confirmações e carregamento das ações
const actionLoading = ref(false)
const confirmRemoverBaixa = ref(false)
const cotaParaRemover = ref(null)
const confirmRemoverMassa = ref(false)
const deletingExtra = ref(false)
const confirmExcluirExtra = ref(false)
const extraParaExcluir = ref(null)

function formatDate(val) {
  if (!val) return "-"
  const d = new Date(val + "T00:00:00")
  return d.toLocaleDateString("pt-BR")
}

function formatMoney(val) {
  if (val === undefined || val === null || val === "") return "0,00"
  return Number(val).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

function ativarAba(aba) {
  activeTab.value = aba
  nextTick(() => {
    document.getElementById(aba === "cotas" ? "tab-cotas" : "tab-extras")?.focus()
  })
}

const filteredCotas = computed(() => {
  return cotas.value.filter(c => {
    if (filterStatus.value === "ISENTO" && !c.isento) return false
    if (filterStatus.value === "PAGO" && (!c.data_pagamento || c.isento)) return false
    if (filterStatus.value === "PENDENTE" && (c.data_pagamento || c.isento)) return false
    if (searchQuery.value) {
      const q = searchQuery.value.toLowerCase()
      const unid = (c.unidade_identificador || "").toLowerCase()
      const obs = (c.observacao || "").toLowerCase()
      return unid.includes(q) || obs.includes(q) || String(c.numero_ordem).includes(q)
    }
    return true
  })
})

const allFilteredSelected = computed(() => {
  const eligible = filteredCotas.value.filter(c => !c.isento)
  if (!eligible.length) return false
  return eligible.every(c => selectedCotaIds.value.includes(c.id))
})

function toggleSelectAll(e) {
  if (e.target.checked) {
    const ids = filteredCotas.value.filter(c => !c.isento).map(c => c.id)
    selectedCotaIds.value = Array.from(new Set([...selectedCotaIds.value, ...ids]))
  } else {
    const unselectIds = filteredCotas.value.map(c => c.id)
    selectedCotaIds.value = selectedCotaIds.value.filter(id => !unselectIds.includes(id))
  }
}

const cotasPagasCount = computed(() => {
  return cotas.value.filter(c => c.data_pagamento && !c.isento).length
})

const cotasPendentesCount = computed(() => {
  return cotas.value.filter(c => !c.data_pagamento && !c.isento).length
})

const cotasIsentasCount = computed(() => {
  return cotas.value.filter(c => c.isento).length
})

const totalCotasPagantesCount = computed(() => {
  return cotas.value.filter(c => !c.isento).length
})

// Exclui completamente as cotas isentas do somatório regular
const totalCotasCalculado = computed(() => {
  if (totaisOficiais.value) return Number(totaisOficiais.value.total_cotas_regulares ?? 0)
  return cotas.value.reduce((acc, c) => {
    if (c.data_pagamento && !c.isento) {
      const valor = c.cota !== null && c.cota !== undefined && c.cota !== "" ? c.cota : c.valor_titulo
      return acc + (Number(valor) || 0)
    }
    return acc
  }, 0)
})

const totalExtrasCalculado = computed(() => {
  if (
    totaisOficiais.value &&
    totaisOficiais.value.total_receitas_extras !== undefined &&
    totaisOficiais.value.total_receitas_extras !== null
  ) {
    return Number(totaisOficiais.value.total_receitas_extras)
  }
  return receitasExtras.value.reduce(
    (acc, e) => (!isAntecipacao(e) ? acc + (Number(e.valor) || 0) : acc),
    0
  )
})

const totalAntecipacoesCalculado = computed(() => {
  if (
    totaisOficiais.value &&
    totaisOficiais.value.total_antecipacoes !== undefined &&
    totaisOficiais.value.total_antecipacoes !== null
  ) {
    return Number(totaisOficiais.value.total_antecipacoes)
  }
  return receitasExtras.value.reduce(
    (acc, e) => (isAntecipacao(e) ? acc + (Number(e.valor) || 0) : acc),
    0
  )
})

const totalGeralReceitas = computed(() => {
  return totaisOficiais.value ? Number(totaisOficiais.value.total_receitas ?? 0) : totalCotasCalculado.value + totalExtrasCalculado.value
})

const removerBaixaMensagem = computed(() => {
  const cota = cotaParaRemover.value
  return cota ? `Deseja remover a baixa da unidade ${cota.unidade_identificador}?` : ""
})

const removerMassaMensagem = computed(() => {
  return `Deseja remover a baixa de ${selectedCotaIds.value.length} cota(s) selecionada(s)?`
})

const excluirExtraMensagem = computed(() => {
  const extra = extraParaExcluir.value
  return extra ? `Deseja remover "${extra.descricao}"?\n\nEsta ação não pode ser desfeita.` : ""
})

async function loadPeriodos() {
  try {
    const res = await financeiroApi.getPeriodos()
    periodos.value = res.data.results || res.data
    const pIdParam = route.params.periodoId
    if (pIdParam) {
      selectedPeriodoId.value = Number(pIdParam)
    } else if (periodos.value.length > 0) {
      selectedPeriodoId.value = periodos.value[0].id
    }
  } catch (err) {
    console.error("Erro ao carregar períodos:", err)
    loadError.value = err.response?.data?.detail || err.response?.data?.error || "Não foi possível carregar os períodos."
  }
}

async function carregarUnidadesCondominio(condominioId) {
  if (!condominioId) {
    unidadesCondominio.value = []
    return
  }
  const cacheKey = String(condominioId)
  if (unidadesCachePorCondominio.has(cacheKey)) {
    unidadesCondominio.value = unidadesCachePorCondominio.get(cacheKey)
    return
  }
  if (typeof unidadesApi?.listAll !== "function") {
    unidadesCondominio.value = []
    return
  }
  try {
    const lista = await unidadesApi.listAll({ condominio: condominioId })
    const normalizada = Array.isArray(lista) ? lista : (lista?.data?.results || lista?.data || [])
    unidadesCachePorCondominio.set(cacheKey, normalizada)
    unidadesCondominio.value = normalizada
  } catch (err) {
    console.error("Erro ao carregar unidades do condomínio:", err)
    unidadesCondominio.value = []
  }
}

async function loadData() {
  if (!selectedPeriodoId.value) {
    currentPeriodo.value = null
    unidadesCondominio.value = []
    loading.value = false
    return
  }
  loading.value = true
  loadError.value = ""
  try {
    currentPeriodo.value = periodos.value.find(p => p.id === selectedPeriodoId.value) || null

    const [cotasRes, extrasRes, totaisRes] = await Promise.all([
      financeiroApi.getCotas({ periodo: selectedPeriodoId.value }),
      financeiroApi.getReceitasExtras({ periodo: selectedPeriodoId.value }),
      financeiroApi.getTotais(selectedPeriodoId.value),
      carregarUnidadesCondominio(currentPeriodo.value?.condominio),
    ])
    cotas.value = cotasRes.data.results || cotasRes.data
    receitasExtras.value = extrasRes.data.results || extrasRes.data
    totaisOficiais.value = totaisRes.data
  } catch (err) {
    console.error("Erro ao carregar pagamentos:", err)
    loadError.value = err.response?.data?.detail || err.response?.data?.error || "Não foi possível carregar os pagamentos e receitas do período."
  } finally {
    loading.value = false
  }
}

async function reloadAll() {
  loadError.value = ""
  loading.value = true
  await loadPeriodos()
  if (loadError.value) {
    loading.value = false
    return
  }
  await loadData()
}

function changePeriodo() {
  if (!selectedPeriodoId.value) return
  if (Number(route.params.periodoId) !== Number(selectedPeriodoId.value)) {
    router.push(`/prestacao/pagamentos/${selectedPeriodoId.value}`)
  } else {
    loadData()
  }
}

watch(
  () => route.params.periodoId,
  (newId) => {
    if (newId) {
      selectedPeriodoId.value = Number(newId)
    } else if (periodos.value.length > 0) {
      selectedPeriodoId.value = periodos.value[0].id
    }
    loadData()
  }
)

// Ação explícita de Dar Baixa com data padrão
async function darBaixa(cota) {
  if (cota.isento) return
  const dataPgto = batchDataPagamento.value || new Date().toISOString().substring(0, 10)
  try {
    const res = await financeiroApi.darBaixaCota(cota.id, {
      data_pagamento: dataPgto,
      valor_pago: cota.valor_titulo,
      cota: cota.valor_titulo,
    })
    Object.assign(cota, res.data)
    toast.success(`Baixa registrada para a unidade ${cota.unidade_identificador}.`)
  } catch (err) {
    if (err.response?.status === 409) {
      toast.warning(err.response?.data?.detail || err.response?.data?.error || "Esta cota já foi alterada por outra requisição.")
      await loadData()
    } else {
      toast.error(err.response?.data?.error || err.response?.data?.detail || "Erro ao dar baixa na cota.")
    }
  }
}

// Ação explícita de Remover Baixa
function removerBaixa(cota) {
  cotaParaRemover.value = cota
  confirmRemoverBaixa.value = true
}

async function confirmarRemoverBaixa() {
  const cota = cotaParaRemover.value
  if (!cota) return
  actionLoading.value = true
  try {
    const res = await financeiroApi.removerBaixaCota(cota.id)
    Object.assign(cota, res.data)
    toast.success(`Baixa removida da unidade ${cota.unidade_identificador}.`)
    confirmRemoverBaixa.value = false
    cotaParaRemover.value = null
  } catch (err) {
    if (err.response?.status === 409) {
      toast.warning(err.response?.data?.detail || err.response?.data?.error || "Esta cota já foi alterada por outra requisição.")
      confirmRemoverBaixa.value = false
      cotaParaRemover.value = null
      await loadData()
    } else {
      toast.error(err.response?.data?.error || err.response?.data?.detail || "Erro ao remover baixa da cota.")
    }
  } finally {
    actionLoading.value = false
  }
}

function onDataPagamentoChange(cota) {
  if (cota.isento) return
  if (cota.data_pagamento) {
    if (!cota.cota) cota.cota = cota.valor_titulo
    if (!cota.valor_pago) cota.valor_pago = cota.valor_titulo
    cota.status = "PAGO"
  } else {
    cota.cota = null
    cota.valor_pago = null
    cota.juros_multa = 0
    cota.status = "PENDENTE"
  }
  recalculateRow(cota)
}

function recalculateRow(cota) {
  if (cota.isento) return
  const cotaBase = Number(cota.cota) || 0
  const vPago = Number(cota.valor_pago) || 0
  if (vPago > cotaBase) {
    cota.juros_multa = Number((vPago - cotaBase).toFixed(2))
  } else {
    cota.juros_multa = 0
  }
  saveCota(cota)
}

function normalizarValorMonetario(val) {
  if (val === null || val === undefined || val === "") return null
  const num = Number(val)
  if (!Number.isFinite(num)) return null
  return Number(num.toFixed(2))
}

async function saveCota(cota) {
  if (cota.isento) return
  try {
    await financeiroApi.updateCota(cota.id, {
      data_pagamento: cota.data_pagamento,
      cota: normalizarValorMonetario(cota.cota),
      valor_pago: normalizarValorMonetario(cota.valor_pago),
      juros_multa: cota.juros_multa,
      observacao: cota.observacao,
      status: cota.data_pagamento ? "PAGO" : "PENDENTE",
    })
  } catch (err) {
    console.error("Erro ao salvar cota:", err)
  }
}

function marcarEmMassa(acao = "BAIXAR") {
  if (acao === "BAIXAR") {
    if (!batchDataPagamento.value) {
      toast.warning("Selecione a data de pagamento para a baixa em massa.")
      return
    }
    executarMassa("BAIXAR")
    return
  }
  if (acao === "REMOVER_BAIXA" && selectedCotaIds.value.length > 0) {
    confirmRemoverMassa.value = true
  }
}

async function confirmarRemoverEmMassa() {
  await executarMassa("REMOVER_BAIXA")
}

async function executarMassa(acao) {
  isUpdating.value = true
  batchAction.value = acao
  try {
    const res = await financeiroApi.marcarCotasEmMassa({
      cota_ids: selectedCotaIds.value,
      data_pagamento: batchDataPagamento.value,
      acao: acao,
    })
    selectedCotaIds.value = []
    confirmRemoverMassa.value = false
    toast.success(res.data.message || "Cotas atualizadas com sucesso.")
    await loadData()
  } catch (err) {
    if (err.response?.status === 409) {
      toast.warning(err.response?.data?.detail || err.response?.data?.error || "Esta cota já foi alterada por outra requisição.")
      confirmRemoverMassa.value = false
      await loadData()
    } else {
      toast.error(err.response?.data?.error || err.response?.data?.detail || "Erro ao processar cotas em massa.")
    }
  } finally {
    isUpdating.value = false
    batchAction.value = ""
  }
}

// Receitas Extras
function openExtraModal(extra = null) {
  extraEmEdicao.value = extra
  showExtraModal.value = true
}

function deleteExtra(extra) {
  extraParaExcluir.value = extra
  confirmExcluirExtra.value = true
}

async function confirmarExcluirExtra() {
  const extra = extraParaExcluir.value
  if (!extra) return
  deletingExtra.value = true
  try {
    await financeiroApi.deleteReceitaExtra(extra.id)
    toast.success("Receita extra excluída com sucesso.")
    confirmExcluirExtra.value = false
    extraParaExcluir.value = null
    await loadData()
  } catch (err) {
    toast.error(err.response?.data?.detail || err.response?.data?.error || "Erro ao excluir receita extra.")
  } finally {
    deletingExtra.value = false
  }
}

onMounted(async () => {
  await loadPeriodos()
  await loadData()
})
</script>
