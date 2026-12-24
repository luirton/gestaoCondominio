<template>
  <div class="space-y-6">
    <PageHeader
      eyebrow="Área do Morador"
      :title="tituloPagina"
      :subtitle="subtituloPagina"
    >
      <template #badge>
        <StatusBadge
          :label="isInquilino ? 'Portal do Inquilino' : 'Portal do Condômino'"
          variant="info"
        />
      </template>

      <template #actions>
        <div class="flex flex-wrap items-center gap-4">
          <div v-if="unidades.length > 1" class="w-full sm:w-auto sm:min-w-[220px]">
            <label for="meu-espaco-visao" class="sr-only">Visualização financeira</label>
            <select
              id="meu-espaco-visao"
              v-model="unidadeSelecionadaId"
              class="h-10 w-full rounded-xl border border-white/40 bg-white px-3 text-sm font-semibold text-ink-primary shadow-sm focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
              @change="carregarSituacaoFinanceira"
            >
              <option value="CONSOLIDADO">Todas as Unidades (Consolidado)</option>
              <option v-for="u in unidades" :key="u.unidade_id" :value="u.unidade_id">
                {{ u.identificador }} ({{ u.condominio_nome }})
              </option>
            </select>
          </div>

          <div>
            <p class="text-xs font-medium text-white">Unidades</p>
            <p class="text-3xl font-black leading-tight text-white">{{ unidades.length }}</p>
          </div>

          <router-link
            to="/reservas"
            class="inline-flex items-center justify-center gap-2 rounded-xl border border-transparent bg-white px-3.5 py-2 text-sm font-semibold text-brand-800 shadow-sm transition-colors hover:bg-blue-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
          >
            <CalendarCheck2 class="h-4 w-4" aria-hidden="true" />
            <span>Reservar Deck</span>
          </router-link>
        </div>
      </template>
    </PageHeader>

    <!-- Meus Dados Cadastrais -->
    <section
      class="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
      aria-labelledby="dados-civis-titulo"
    >
      <h2
        id="dados-civis-titulo"
        class="mb-4 flex items-center text-xs font-bold uppercase tracking-wider text-slate-700"
      >
        <User class="mr-2 h-4 w-4 text-brand-700" aria-hidden="true" />
        Meus Dados Civis
      </h2>
      <div class="grid grid-cols-1 gap-4 text-xs sm:grid-cols-2 md:grid-cols-4">
        <div class="rounded-xl bg-slate-50 p-3">
          <span class="mb-1 block text-ink-muted">Nome Completo</span>
          <p class="font-semibold text-slate-800">{{ authStore.displayName || 'Não informado' }}</p>
        </div>
        <div class="rounded-xl bg-slate-50 p-3">
          <span class="mb-1 block text-ink-muted">Login de Acesso</span>
          <p class="break-all font-mono font-semibold text-slate-800">{{ authStore.user?.username }}</p>
        </div>
        <div class="rounded-xl bg-slate-50 p-3">
          <span class="mb-1 block text-ink-muted">E-mail</span>
          <p class="break-all font-semibold text-slate-800">{{ authStore.user?.email || 'Não informado' }}</p>
        </div>
        <div class="rounded-xl bg-slate-50 p-3">
          <span class="mb-1 block text-ink-muted">Perfil Ativo</span>
          <span
            class="inline-block rounded-full px-2.5 py-0.5 font-bold"
            :class="isInquilino ? 'bg-teal-100 text-teal-800' : 'bg-emerald-100 text-emerald-800'"
          >
            {{ perfilExibicaoLabel }}
          </span>
        </div>
      </div>
    </section>

    <!-- Minhas Unidades Vinculadas -->
    <section
      class="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
      aria-labelledby="unidades-titulo"
    >
      <div class="mb-4 flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <h2
          id="unidades-titulo"
          class="flex items-center text-xs font-bold uppercase tracking-wider text-slate-700"
        >
          <Building2 class="mr-2 h-4 w-4 text-brand-700" aria-hidden="true" />
          Minhas Unidades Vinculadas ({{ unidades.length }})
        </h2>
        <span class="text-[11px] text-ink-muted">Clique ou use o seletor acima para alternar</span>
      </div>

      <EmptyErrorState v-if="loading" type="loading" title="Carregando unidades..." />
      <EmptyErrorState
        v-else-if="unidades.length === 0"
        type="empty"
        title="Nenhuma unidade vinculada"
        description="Nenhuma unidade associada ao seu cadastro no momento. Entre em contato com a administração."
      />

      <div v-else class="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
        <button
          v-for="u in unidades"
          :key="u.vinculo_id"
          type="button"
          :aria-pressed="unidadeSelecionadaId === u.unidade_id"
          class="relative w-full rounded-2xl border p-4 text-left transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600"
          :class="u.unidade_id === unidadeSelecionadaId ? 'border-emerald-600 bg-emerald-50/40 ring-2 ring-emerald-600/20' : 'border-slate-200 bg-slate-50/50 hover:border-emerald-400'"
          @click="selecionarUnidadeCard(u.unidade_id)"
        >
          <span class="flex items-center justify-between gap-2">
            <span class="min-w-0">
              <span class="block text-[11px] uppercase tracking-wider text-ink-muted">{{ u.condominio_nome }}</span>
              <span class="mt-0.5 block text-lg font-bold text-slate-900">
                {{ u.identificador }}
                <span v-if="u.bloco" class="text-xs font-normal text-slate-600">({{ u.bloco }})</span>
              </span>
            </span>
            <StatusBadge v-if="u.responsavel" label="Responsável" variant="info" />
          </span>

          <span class="mt-3 flex items-center justify-between gap-2 border-t border-slate-200 pt-3 text-[11px] text-slate-700">
            <span>Tipo: <strong class="text-slate-900">{{ u.tipo }}</strong></span>
            <span class="inline-flex items-center gap-1 font-semibold text-brand-700">
              Ver Extrato
              <ArrowRight class="h-3.5 w-3.5" aria-hidden="true" />
            </span>
          </span>
        </button>
      </div>
    </section>

    <!-- SITUAÇÃO FINANCEIRA & QUITAÇÃO (NADA CONSTA / DÉBITOS) -->
    <section
      class="space-y-5 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
      aria-labelledby="situacao-financeira-titulo"
    >
      <div class="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <div class="flex flex-wrap items-center gap-2">
            <h2
              id="situacao-financeira-titulo"
              class="flex items-center text-sm font-bold uppercase tracking-wider text-slate-800"
            >
              <Scale class="mr-2 h-4 w-4 text-brand-700" aria-hidden="true" />
              Situação Financeira &amp; Quitação
            </h2>
            <StatusBadge
              v-if="isConsolidado"
              label="Visão Consolidada (Tudo Junto)"
              variant="info"
            />
          </div>
          <p v-if="extratoMorador" class="mt-0.5 text-xs text-ink-muted">
            {{ isConsolidado
              ? `Consolidando ${unidades.length} unidade(s) • Atualizado até ${formatData(extratoMorador.data_atualizacao)}`
              : `Unidade avaliada: ${extratoMorador.unidade.identificador} • Atualizado até ${formatData(extratoMorador.data_atualizacao)}`
            }}
          </p>
        </div>

        <div class="flex items-center gap-2">
          <StatusBadge
            v-if="statusFinanceiroCarregado"
            :label="temDebitoAberto ? 'Pendências Financeiras' : 'Adimplente / Em Dia'"
            :variant="temDebitoAberto ? 'danger' : 'success'"
          />
        </div>
      </div>

      <EmptyErrorState
        v-if="carregandoFinanceiro"
        type="loading"
        title="Verificando situação financeira da unidade..."
      />

      <!-- CENÁRIO A: CONDÔMINO COM DÉBITOS EM ABERTO -->
      <div v-else-if="temDebitoAberto && extratoMorador" class="space-y-4">
        <div class="flex items-start gap-3 rounded-xl border border-rose-200 bg-rose-50 p-4">
          <AlertTriangle class="mt-0.5 h-5 w-5 shrink-0 text-rose-700" aria-hidden="true" />
          <div class="space-y-1 text-xs text-rose-900">
            <p class="text-sm font-bold">
              {{ isConsolidado
                ? `Constam títulos pendentes de pagamento em suas unidades (${extratoMorador.unidades_com_debito_nomes}).`
                : `Constam títulos pendentes de pagamento para a sua unidade (${extratoMorador.unidade.identificador}).`
              }}
            </p>
            <p>
              Você possui <strong>{{ extratoMorador.qtd_titulos }}</strong> cota(s) em aberto totalizando
              <strong>{{ formatMoeda(extratoMorador.totais.total_geral) }}</strong> com encargos atualizados até {{ formatData(extratoMorador.data_atualizacao) }}.
            </p>
          </div>
        </div>

        <!-- Tabela de débitos (telas >= md) -->
        <div class="hidden md:block">
          <div class="overflow-x-auto rounded-xl border border-slate-200">
          <table class="w-full border-collapse text-left text-xs">
            <caption class="sr-only">Débitos vencidos em aberto</caption>
            <thead class="border-b bg-slate-100 font-bold text-slate-700">
              <tr>
                <th scope="col" class="p-2.5 text-center">#</th>
                <th scope="col" class="p-2.5">Referência</th>
                <th scope="col" class="p-2.5">Vencimento</th>
                <th scope="col" class="p-2.5 text-center">Dias Atraso</th>
                <th scope="col" class="p-2.5 text-right">Taxa</th>
                <th scope="col" class="p-2.5 text-right">Multa</th>
                <th scope="col" class="p-2.5 text-right">Juros</th>
                <th scope="col" class="p-2.5 text-right">Total a Pagar</th>
                <th scope="col" class="p-2.5">Observação / Unidade</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-100">
              <tr v-for="it in extratoMorador.itens" :key="it.cota_id || it.item" class="hover:bg-slate-50">
                <td class="p-2.5 text-center font-bold text-slate-600 tabular-nums-money">{{ it.item }}</td>
                <td class="p-2.5 font-medium text-slate-800">{{ it.periodo_rotulo }}</td>
                <td class="p-2.5 text-slate-700 tabular-nums-money">{{ formatData(it.vencimento) }}</td>
                <td class="p-2.5 text-center text-slate-600 tabular-nums-money">{{ it.dias_atraso }}</td>
                <td class="p-2.5 text-right text-slate-700 tabular-nums-money">{{ formatMoeda(it.taxa) }}</td>
                <td class="p-2.5 text-right text-slate-700 tabular-nums-money">{{ formatMoeda(it.multa) }}</td>
                <td class="p-2.5 text-right text-slate-700 tabular-nums-money">{{ formatMoeda(it.juros) }}</td>
                <td class="p-2.5 text-right font-bold text-rose-700 tabular-nums-money">{{ formatMoeda(it.total) }}</td>
                <td class="p-2.5 text-slate-600">{{ it.observacao || '-' }}</td>
              </tr>
            </tbody>
            <tfoot class="border-t bg-slate-50 font-bold text-slate-800">
              <tr>
                <td colspan="4" class="p-2.5 text-left">SALDO DEVEDOR CONSOLIDADO:</td>
                <td class="p-2.5 text-right tabular-nums-money">{{ formatMoeda(extratoMorador.totais.taxa) }}</td>
                <td class="p-2.5 text-right tabular-nums-money">{{ formatMoeda(extratoMorador.totais.multa) }}</td>
                <td class="p-2.5 text-right tabular-nums-money">{{ formatMoeda(extratoMorador.totais.juros) }}</td>
                <td class="p-2.5 text-right text-sm text-rose-700 tabular-nums-money">{{ formatMoeda(extratoMorador.totais.total_geral) }}</td>
                <td class="p-2.5"></td>
              </tr>
            </tfoot>
          </table>
          </div>
        </div>

        <!-- Cards de débitos empilhados (telas < md) -->
        <div class="space-y-3 md:hidden">
          <ul class="space-y-3">
            <li
              v-for="it in extratoMorador.itens"
              :key="`debito-mobile-${it.cota_id || it.item}`"
              class="rounded-xl border border-slate-200 bg-white p-4 text-xs"
            >
              <div class="flex items-start justify-between gap-2">
                <p class="font-bold text-slate-900">{{ it.periodo_rotulo }}</p>
                <span class="shrink-0 text-ink-muted">Item {{ it.item }}</span>
              </div>

              <dl class="mt-3 grid grid-cols-2 gap-x-4 gap-y-2.5">
                <div>
                  <dt class="text-ink-muted">Vencimento</dt>
                  <dd class="font-semibold text-slate-800 tabular-nums-money">{{ formatData(it.vencimento) }}</dd>
                </div>
                <div>
                  <dt class="text-ink-muted">Dias de atraso</dt>
                  <dd class="font-semibold text-slate-800 tabular-nums-money">{{ it.dias_atraso }}</dd>
                </div>
                <div>
                  <dt class="text-ink-muted">Taxa</dt>
                  <dd class="font-semibold text-slate-800 tabular-nums-money">{{ formatMoeda(it.taxa) }}</dd>
                </div>
                <div>
                  <dt class="text-ink-muted">Multa</dt>
                  <dd class="font-semibold text-slate-800 tabular-nums-money">{{ formatMoeda(it.multa) }}</dd>
                </div>
                <div>
                  <dt class="text-ink-muted">Juros</dt>
                  <dd class="font-semibold text-slate-800 tabular-nums-money">{{ formatMoeda(it.juros) }}</dd>
                </div>
              </dl>

              <div class="mt-3 flex items-center justify-between gap-2 border-t border-slate-200 pt-3">
                <span class="font-bold text-slate-800">Total a Pagar</span>
                <span class="font-bold text-rose-700 tabular-nums-money">{{ formatMoeda(it.total) }}</span>
              </div>

              <p v-if="it.observacao" class="mt-2 text-ink-muted">
                Observação / Unidade: <span class="font-medium text-slate-700">{{ it.observacao }}</span>
              </p>
            </li>
          </ul>

          <div class="flex items-center justify-between gap-2 rounded-xl border border-rose-200 bg-rose-50 p-4 text-xs font-bold text-slate-900">
            <span>SALDO DEVEDOR CONSOLIDADO</span>
            <span class="shrink-0 text-sm text-rose-700 tabular-nums-money">{{ formatMoeda(extratoMorador.totais.total_geral) }}</span>
          </div>
        </div>

        <div class="flex flex-col items-center justify-between gap-3 pt-2 sm:flex-row">
          <p class="text-xs text-ink-muted">
            Dúvidas ou negociações: contate <strong class="text-slate-800">{{ extratoMorador.parametro?.email_cobranca }}</strong>
          </p>
          <div class="flex w-full flex-wrap items-center gap-2.5 sm:w-auto">
            <!-- Se for visão consolidada e houver algumas unidades adimplentes, permite emitir o Nada Consta das adimplentes -->
            <BaseButton
              v-if="isConsolidado && extratoMorador.qtd_unidades_em_dia > 0"
              variant="primary"
              :loading="emitindoCertidao"
              class="w-full sm:w-auto"
              :title="`Emitir Nada Consta concatenando as casas adimplentes: ${extratoMorador.unidades_em_dia_nomes}`"
              @click="solicitarNadaConstaConsolidado"
            >
              <template #icon-left>
                <FileCheck2 class="h-4 w-4" aria-hidden="true" />
              </template>
              Nada Consta (Casas em Dia: {{ extratoMorador.unidades_em_dia_nomes }})
            </BaseButton>

            <!-- Baixar Aviso de Débito (Individual ou Tudo Junto) -->
            <BaseButton
              variant="danger"
              :loading="baixandoPdfMorador"
              class="w-full sm:w-auto"
              @click="baixarAvisoDebitoMorador"
            >
              <template #icon-left>
                <FileDown class="h-4 w-4" aria-hidden="true" />
              </template>
              {{ isConsolidado ? 'Baixar Débitos Tudo Junto (PDF)' : 'Baixar Aviso de Débito (PDF)' }}
            </BaseButton>
          </div>
        </div>
      </div>

      <!-- CENÁRIO B: CONDÔMINO ADIMPLENTE (SEM DÉBITOS) -> EMISSÃO DO NADA CONSTA -->
      <div
        v-else-if="statusFinanceiroCarregado && !temDebitoAberto"
        class="flex flex-col items-center justify-between gap-6 rounded-2xl border border-emerald-200 bg-emerald-50/70 p-6 sm:flex-row"
      >
        <div class="space-y-2">
          <StatusBadge label="Adimplente / Em Dia" variant="success" size="md" />
          <p class="text-base font-bold text-emerald-900">
            {{ isConsolidado ? 'Parabéns! Todas as suas unidades estão 100% adimplentes.' : 'Parabéns! Sua unidade está 100% adimplente.' }}
          </p>
          <p class="max-w-xl text-xs text-slate-700">
            Não consta nenhuma pendência em aberto para
            <strong>{{ isConsolidado ? 'todas as suas casas (' + extratoMorador?.unidade?.identificador + ')' : extratoMorador?.unidade?.identificador }}</strong>.
            Você pode emitir a <strong>Declaração de Nada Consta (Certidão de Quitação Condominial)</strong> oficial com validade expressa até o final deste mês.
          </p>
        </div>

        <BaseButton
          variant="primary"
          size="lg"
          :loading="emitindoCertidao"
          class="w-full shrink-0 sm:w-auto"
          @click="solicitarNadaConsta"
        >
          <template #icon-left>
            <FileCheck2 class="h-4 w-4" aria-hidden="true" />
          </template>
          {{ isConsolidado ? 'Emitir Nada Consta Tudo Junto (PDF)' : 'Emitir Declaração de Nada Consta (PDF)' }}
        </BaseButton>
      </div>
    </section>

    <!-- MINHAS COTAS CONDOMINIAIS -->
    <EmptyErrorState
      v-if="carregandoCotas"
      type="loading"
      title="Carregando histórico de cotas condominiais..."
    />

    <EmptyErrorState
      v-else-if="minhasCotas.length === 0"
      type="empty"
      title="Nenhuma cota condominial encontrada"
      description="Ainda não há cotas publicadas para as unidades vinculadas ao seu usuário."
    />

    <section
      v-else
      class="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm"
      aria-labelledby="cotas-titulo"
    >
      <div class="flex flex-col justify-between gap-4 border-b border-slate-200 bg-slate-50/80 p-4 sm:p-5 md:flex-row md:items-center">
        <div>
          <h2 id="cotas-titulo" class="flex items-center gap-2 text-base font-bold text-slate-900">
            <Home class="h-4 w-4 text-brand-700" aria-hidden="true" />
            Minhas Cotas Condominiais
          </h2>
          <p class="mt-0.5 text-xs text-slate-600">
            Histórico de cotas publicadas das unidades vinculadas ao seu usuário:
            <strong class="text-slate-800">{{ minhasUnidadesCotas.map(u => u.identificador).join(', ') }}</strong>
          </p>
        </div>

        <!-- Filtros de Unidade e Status para o Morador -->
        <div class="flex flex-wrap items-center gap-2.5 text-xs">
          <!-- Filtro de Unidade (quando o morador tiver mais de uma casa vinculada) -->
          <div v-if="minhasUnidadesCotas.length > 1" class="flex items-center gap-1.5">
            <label for="cotas-unidade" class="whitespace-nowrap font-bold text-slate-700">Unidade:</label>
            <select
              id="cotas-unidade"
              v-model="filtroUnidade"
              class="rounded-xl border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-ink-primary shadow-sm focus:border-brand-500 focus:ring-2 focus:ring-brand-500"
            >
              <option value="TODAS">Todas as Minhas Unidades ({{ minhasUnidadesCotas.length }})</option>
              <option v-for="u in minhasUnidadesCotas" :key="u.id" :value="u.id">
                {{ u.identificador }}
              </option>
            </select>
          </div>

          <!-- Filtro de Status (Todas, Pagas, Abertas) -->
          <div class="flex items-center gap-1.5">
            <label for="cotas-status" class="whitespace-nowrap font-bold text-slate-700">Status:</label>
            <select
              id="cotas-status"
              v-model="filtroStatus"
              class="rounded-xl border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-ink-primary shadow-sm focus:border-brand-500 focus:ring-2 focus:ring-brand-500"
            >
              <option value="TODAS">Todas ({{ cotasPorUnidade.length }})</option>
              <option value="PAGAS">Pagas ({{ minhasCotasPagasCount }})</option>
              <option value="ABERTAS">Abertas ({{ minhasCotasPendentesCount }})</option>
            </select>
          </div>

          <!-- Resumo de status das minhas cotas filtradas -->
          <div class="flex items-center gap-1.5 border-l border-slate-200 pl-2">
            <button
              type="button"
              :aria-pressed="filtroStatus === 'PAGAS'"
              class="rounded-lg border px-2 py-0.5 text-xs font-bold transition"
              :class="filtroStatus === 'PAGAS' ? 'border-emerald-800 bg-emerald-700 text-white' : 'border-emerald-200 bg-emerald-50 text-emerald-800 hover:bg-emerald-100'"
              title="Filtrar por cotas pagas"
              @click="filtroStatus = filtroStatus === 'PAGAS' ? 'TODAS' : 'PAGAS'"
            >
              {{ minhasCotasPagasCount }} quitada{{ minhasCotasPagasCount !== 1 ? 's' : '' }}
            </button>
            <button
              v-if="minhasCotasPendentesCount > 0 || filtroStatus === 'ABERTAS'"
              type="button"
              :aria-pressed="filtroStatus === 'ABERTAS'"
              class="rounded-lg border px-2 py-0.5 text-xs font-bold transition"
              :class="filtroStatus === 'ABERTAS' ? 'border-rose-800 bg-rose-700 text-white' : 'border-rose-200 bg-rose-50 text-rose-800 hover:bg-rose-100'"
              title="Filtrar por cotas abertas"
              @click="filtroStatus = filtroStatus === 'ABERTAS' ? 'TODAS' : 'ABERTAS'"
            >
              {{ minhasCotasPendentesCount }} aberta{{ minhasCotasPendentesCount !== 1 ? 's' : '' }}
            </button>
            <span
              v-if="minhasCotasIsentasCount > 0"
              class="rounded-lg border border-amber-300 bg-amber-50 px-2 py-0.5 text-xs font-bold text-amber-800"
            >
              {{ minhasCotasIsentasCount }} isenta{{ minhasCotasIsentasCount !== 1 ? 's' : '' }}
            </span>
          </div>
        </div>
      </div>

      <div v-if="cotasFiltradas.length === 0" class="p-4">
        <EmptyErrorState
          type="empty"
          title="Nenhuma cota encontrada"
          description="Nenhuma cota encontrada para os filtros selecionados."
        />
      </div>

      <template v-else>
        <!-- Tabela de cotas (telas >= md) -->
        <div class="hidden md:block">
          <div class="overflow-x-auto">
          <table class="w-full border-collapse text-left text-xs">
            <caption class="sr-only">Histórico de cotas condominiais das unidades vinculadas</caption>
            <thead class="bg-slate-100 font-semibold uppercase text-slate-700">
              <tr>
                <th scope="col" class="px-4 py-3">Unidade</th>
                <th scope="col" class="px-4 py-3">Período de Ref.</th>
                <th scope="col" class="px-4 py-3">Vencimento</th>
                <th scope="col" class="px-4 py-3">Valor Título</th>
                <th scope="col" class="px-4 py-3">Data Pagamento</th>
                <th scope="col" class="px-4 py-3">Valor Pago</th>
                <th scope="col" class="px-4 py-3">Status</th>
                <th scope="col" class="px-4 py-3 text-right">Situação</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-200">
              <tr
                v-for="cota in cotasFiltradas"
                :key="cota.id"
                class="transition-colors hover:bg-slate-50"
                :class="{
                  'bg-amber-50/40': cota.isento || cota.status === 'ISENTO',
                  'bg-emerald-50/20': cota.status === 'PAGO' && !cota.isento
                }"
              >
                <td class="px-4 py-3 font-bold text-slate-800">
                  <div class="flex items-center gap-1.5">
                    <span>{{ cota.unidade }}</span>
                    <StatusBadge
                      v-if="cota.isento || cota.status === 'ISENTO'"
                      label="ISENTO"
                      variant="warning"
                      title="Isenção pelo mandato de gestão condominial"
                    />
                  </div>
                </td>
                <td class="px-4 py-3 font-medium text-slate-700">{{ cota.periodo_rotulo }}</td>
                <td class="px-4 py-3 text-slate-600 tabular-nums-money">{{ formatDateCota(cota.data_vencimento) }}</td>
                <td
                  class="px-4 py-3 tabular-nums-money"
                  :class="cota.isento || cota.status === 'ISENTO' ? 'font-semibold text-amber-800' : 'text-slate-700'"
                  :title="cota.isento || cota.status === 'ISENTO' ? 'Titular isento pelo mandato' : undefined"
                >
                  R$ {{ formatMoneyCota(cota.valor_titulo) }}
                </td>
                <td class="px-4 py-3 text-slate-600 tabular-nums-money">
                  <span v-if="cota.isento || cota.status === 'ISENTO'" class="font-medium italic text-amber-800">Isento</span>
                  <span v-else>{{ formatDateCota(cota.data_pagamento) }}</span>
                </td>
                <td class="px-4 py-3 font-bold text-slate-800 tabular-nums-money">
                  <span v-if="cota.isento || cota.status === 'ISENTO'" class="font-semibold text-amber-800">R$ 0,00</span>
                  <span v-else>{{ cota.valor_pago ? `R$ ${formatMoneyCota(cota.valor_pago)}` : '-' }}</span>
                </td>
                <td class="px-4 py-3">
                  <StatusBadge
                    :label="statusCotaInfo(cota).label"
                    :variant="statusCotaInfo(cota).variant"
                  />
                </td>
                <td class="px-4 py-3 text-right">
                  <StatusBadge
                    v-if="cota.isento || cota.status === 'ISENTO'"
                    label="Isento (Mandato)"
                    variant="warning"
                  />
                  <span v-else-if="cota.status === 'PAGO'" class="font-medium text-emerald-700">Quitada</span>
                  <span v-else class="font-medium text-rose-700">Aguardando Baixa</span>
                </td>
              </tr>
            </tbody>
          </table>
          </div>
        </div>

        <!-- Cards de cotas empilhados (telas < md) -->
        <ul class="space-y-3 p-4 md:hidden">
          <li
            v-for="cota in cotasFiltradas"
            :key="`cota-mobile-${cota.id}`"
            class="rounded-xl border p-4 text-xs"
            :class="cota.isento || cota.status === 'ISENTO'
              ? 'border-amber-200 bg-amber-50/40'
              : cota.status === 'PAGO' ? 'border-emerald-200 bg-emerald-50/30' : 'border-slate-200 bg-white'"
          >
            <div class="flex items-start justify-between gap-2">
              <div class="min-w-0">
                <p class="font-bold text-slate-900">{{ cota.periodo_rotulo }}</p>
                <p class="text-ink-muted">Unidade {{ cota.unidade }}</p>
              </div>
              <StatusBadge
                :label="statusCotaInfo(cota).label"
                :variant="statusCotaInfo(cota).variant"
              />
            </div>

            <dl class="mt-3 grid grid-cols-2 gap-x-4 gap-y-2.5">
              <div>
                <dt class="text-ink-muted">Vencimento</dt>
                <dd class="font-semibold text-slate-800 tabular-nums-money">{{ formatDateCota(cota.data_vencimento) }}</dd>
              </div>
              <div>
                <dt class="text-ink-muted">Valor do Título</dt>
                <dd
                  class="font-semibold tabular-nums-money"
                  :class="cota.isento || cota.status === 'ISENTO' ? 'text-amber-800' : 'text-slate-800'"
                >
                  R$ {{ formatMoneyCota(cota.valor_titulo) }}
                </dd>
              </div>
              <div>
                <dt class="text-ink-muted">Data de Pagamento</dt>
                <dd class="font-semibold" :class="cota.isento || cota.status === 'ISENTO' ? 'italic text-amber-800' : 'text-slate-800'">
                  {{ cota.isento || cota.status === 'ISENTO' ? 'Isento' : formatDateCota(cota.data_pagamento) }}
                </dd>
              </div>
              <div>
                <dt class="text-ink-muted">Valor Pago</dt>
                <dd class="font-semibold text-slate-800 tabular-nums-money">
                  {{ cota.isento || cota.status === 'ISENTO' ? 'R$ 0,00' : (cota.valor_pago ? `R$ ${formatMoneyCota(cota.valor_pago)}` : '-') }}
                </dd>
              </div>
            </dl>

            <div v-if="cota.isento || cota.status === 'ISENTO'" class="mt-3 border-t border-slate-200 pt-3">
              <StatusBadge label="Isento (Mandato)" variant="warning" />
            </div>
            <p v-else-if="cota.status !== 'PAGO'" class="mt-3 border-t border-slate-200 pt-3 font-medium text-rose-700">
              Aguardando Baixa
            </p>
          </li>
        </ul>
      </template>
    </section>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue"
import {
  AlertTriangle,
  ArrowRight,
  Building2,
  CalendarCheck2,
  FileCheck2,
  FileDown,
  Home,
  Scale,
  User,
} from "lucide-vue-next"
import { useAuthStore } from "@/stores/auth"
import authApi from "@/api/auth"
import { financeiroApi } from "@/api/financeiro"
import { useToast } from "@/composables/useToast"
import PageHeader from "@/components/ui/PageHeader.vue"
import BaseButton from "@/components/ui/BaseButton.vue"
import StatusBadge from "@/components/ui/StatusBadge.vue"
import EmptyErrorState from "@/components/ui/EmptyErrorState.vue"

const authStore = useAuthStore()
const toast = useToast()
const isInquilino = computed(() => authStore.currentRole === "INQUILINO")
const perfilExibicaoLabel = computed(() => {
  const map = {
    SINDICO: "Síndico",
    SUBSINDICO: "Subsíndico",
    CONSELHEIRO: "Conselheiro",
    CONDOMINO: "Condômino",
    INQUILINO: "Inquilino",
    FUNCIONARIO: "Funcionário",
  }
  return map[authStore.currentRole] || "Condômino"
})
const tituloPagina = computed(
  () => `Meu Espaço • ${authStore.displayName || "Morador"}`
)
const subtituloPagina = computed(() =>
  isInquilino.value
    ? "Seus dados cadastrais, unidade vinculada e situação das cotas condominiais"
    : "Seus dados cadastrais, unidades vinculadas, situação financeira e demonstrativos"
)
const unidades = ref([])
const unidadeSelecionadaId = ref(null)
const loading = ref(false)

// Financeiro / Nada Consta
const statusFinanceiroCarregado = ref(false)
const carregandoFinanceiro = ref(false)
const temDebitoAberto = ref(false)
const extratoMorador = ref(null)
const baixandoPdfMorador = ref(false)
const emitindoCertidao = ref(false)

// Minhas Cotas Condominiais
const carregandoCotas = ref(false)
const minhasCotas = ref([])
const minhasUnidadesCotas = ref([])
const filtroUnidade = ref("TODAS")
const filtroStatus = ref("TODAS")

function isCotaIsenta(cota) {
  return Boolean(cota.isento || cota.status === "ISENTO")
}

function isCotaPaga(cota) {
  return !isCotaIsenta(cota) && (cota.status === "PAGO" || Boolean(cota.data_pagamento))
}

function isCotaAberta(cota) {
  return !isCotaIsenta(cota) && !isCotaPaga(cota)
}

function statusCotaInfo(cota) {
  if (isCotaIsenta(cota)) return { label: "ISENTO", variant: "warning" }
  if (cota.status === "PAGO") return { label: "PAGO", variant: "success" }
  if (cota.status === "VENCIDO") return { label: "VENCIDO", variant: "danger" }
  if (cota.status === "ABERTO") return { label: "ABERTO", variant: "info" }
  return { label: "PENDENTE", variant: "neutral" }
}

const cotasPorUnidade = computed(() => {
  return minhasCotas.value.filter(cota => {
    if (filtroUnidade.value === "TODAS") return true
    return (
      String(cota.unidade_id) === String(filtroUnidade.value) ||
      cota.unidade === filtroUnidade.value
    )
  })
})

const cotasFiltradas = computed(() => {
  return cotasPorUnidade.value.filter(cota => {
    if (filtroStatus.value === "PAGAS") return isCotaPaga(cota)
    if (filtroStatus.value === "ABERTAS") return isCotaAberta(cota)
    return true
  })
})

const minhasCotasPagasCount = computed(() => {
  return cotasPorUnidade.value.filter(c => isCotaPaga(c)).length
})

const minhasCotasIsentasCount = computed(() => {
  return cotasPorUnidade.value.filter(c => isCotaIsenta(c)).length
})

const minhasCotasPendentesCount = computed(() => {
  return cotasPorUnidade.value.filter(c => isCotaAberta(c)).length
})

function formatDateCota(val) {
  if (!val) return "-"
  const d = new Date(val + "T00:00:00")
  return d.toLocaleDateString("pt-BR")
}

function formatMoneyCota(val) {
  if (val === undefined || val === null || val === "") return "0,00"
  return Number(val).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

const carregarMinhasCotas = async () => {
  carregandoCotas.value = true
  try {
    const activeCondId = localStorage.getItem("active_condominio_id")
    const res = await financeiroApi.getAreaMorador(activeCondId ? { condominio: activeCondId } : {})
    minhasCotas.value = res.data.minhas_cotas || []
    minhasUnidadesCotas.value = res.data.minhas_unidades || []
  } catch (err) {
    console.error("Erro ao carregar minhas cotas condominiais:", err)
  } finally {
    carregandoCotas.value = false
  }
}

const isConsolidado = computed(() => unidadeSelecionadaId.value === "CONSOLIDADO")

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

const selecionarUnidadeCard = (unidId) => {
  unidadeSelecionadaId.value = unidId
  carregarSituacaoFinanceira()
}

const carregarSituacaoFinanceira = async () => {
  if (!unidadeSelecionadaId.value) return
  carregandoFinanceiro.value = true
  try {
    if (unidadeSelecionadaId.value === "CONSOLIDADO") {
      const res = await financeiroApi.getInadimplenciaConsolidadaMorador()
      extratoMorador.value = res.data
      temDebitoAberto.value = !res.data.esta_em_dia
    } else {
      const res = await financeiroApi.getInadimplenciaUnidade(unidadeSelecionadaId.value)
      extratoMorador.value = res.data
      temDebitoAberto.value = !res.data.esta_em_dia
    }
    statusFinanceiroCarregado.value = true
  } catch (err) {
    console.error("Erro ao verificar situação financeira:", err)
  } finally {
    carregandoFinanceiro.value = false
  }
}

const baixarAvisoDebitoMorador = async () => {
  baixandoPdfMorador.value = true
  try {
    let res
    let nomeArquivo
    if (isConsolidado.value) {
      res = await financeiroApi.getAvisoDebitoConsolidadoPdf()
      nomeArquivo = `aviso_debito_consolidado_${authStore.user?.username || 'morador'}.pdf`
    } else {
      res = await financeiroApi.getAvisoDebitoPdf(unidadeSelecionadaId.value)
      nomeArquivo = `aviso_debito_${extratoMorador.value?.unidade?.identificador?.replace(/\s+/g, '_')?.toLowerCase() || 'unidade'}.pdf`
    }
    const blob = new Blob([res.data], { type: "application/pdf" })
    const url = URL.createObjectURL(blob)
    const link = document.createElement("a")
    link.href = url
    link.download = nomeArquivo
    link.click()
    setTimeout(() => URL.revokeObjectURL(url), 10000)
  } catch (err) {
    console.error("Erro ao baixar PDF:", err)
    toast.error("Erro ao gerar o PDF de aviso de débito.")
  } finally {
    baixandoPdfMorador.value = false
  }
}

const solicitarNadaConstaConsolidado = async () => {
  emitindoCertidao.value = true
  try {
    const res = await financeiroApi.emitirNadaConstaConsolidado()
    if (res.data.sucesso) {
      const idsStr = res.data.ids ? res.data.ids.join(",") : ""
      const pdfRes = await financeiroApi.getNadaConstaConsolidadoPdf(idsStr)
      const blob = new Blob([pdfRes.data], { type: "application/pdf" })
      const url = URL.createObjectURL(blob)
      const link = document.createElement("a")
      link.href = url
      const unidadesStr = (res.data.unidades_adimplentes || []).join("_").toLowerCase().replace(/\s+/g, "")
      link.download = `nada_consta_consolidado_${unidadesStr || "adimplentes"}.pdf`
      link.click()
      setTimeout(() => URL.revokeObjectURL(url), 10000)
    }
  } catch (err) {
    console.error("Erro ao emitir nada consta consolidado:", err)
    toast.error(err.response?.data?.detail || "Não foi possível emitir a Certidão de Nada Consta.")
  } finally {
    emitindoCertidao.value = false
  }
}

const solicitarNadaConsta = async () => {
  if (isConsolidado.value) {
    return solicitarNadaConstaConsolidado()
  }

  if (!unidadeSelecionadaId.value) return
  emitindoCertidao.value = true

  try {
    const res = await financeiroApi.emitirNadaConsta(unidadeSelecionadaId.value)
    if (res.data.sucesso) {
      const pdfRes = await financeiroApi.getNadaConstaPdf(res.data.certidao.id)
      const blob = new Blob([pdfRes.data], { type: "application/pdf" })
      const url = URL.createObjectURL(blob)
      const link = document.createElement("a")
      link.href = url
      link.download = `nada_consta_${extratoMorador.value?.unidade?.identificador?.replace(/\s+/g, '_')?.toLowerCase() || 'certidao'}.pdf`
      link.click()
      setTimeout(() => URL.revokeObjectURL(url), 10000)
    }
  } catch (err) {
    console.error("Erro ao emitir nada consta:", err)
    toast.error(err.response?.data?.detail || "Não foi possível emitir a Certidão de Nada Consta.")
  } finally {
    emitindoCertidao.value = false
  }
}

const fetchMinhasUnidades = async () => {
  loading.value = true
  try {
    const res = await authApi.getMe()
    unidades.value = res.data.unidades_vinculadas || []
    if (unidades.value.length > 0) {
      // Se tiver mais de uma casa, pode iniciar em consolidado ou na primeira unidade
      unidadeSelecionadaId.value = unidades.value[0].unidade_id
      await carregarSituacaoFinanceira()
    }
  } catch (err) {
    console.error("Erro ao carregar dados do usuário:", err)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  fetchMinhasUnidades()
  carregarMinhasCotas()
})
</script>
