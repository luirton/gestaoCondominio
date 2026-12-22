<template>
  <div class="space-y-6">
    <!-- Barra Superior de Controles (não imprime) -->
    <div class="print:hidden">
      <PageHeader
        variant="clean"
        title="Relatório de Prestação de Contas"
        subtitle="Demonstrativo oficial espelhado no PDF para assembleia e publicação aos moradores."
      >
        <template #badge>
          <StatusBadge v-if="currentPeriodo" :label="statusInfo.label" :variant="statusInfo.variant" />
        </template>

        <template #actions>
          <div class="flex flex-wrap items-center gap-2">
            <label for="relatorio-periodo" class="sr-only">Selecionar período de prestação</label>
            <select
              id="relatorio-periodo"
              v-if="periodosDisponiveis.length > 0"
              v-model="selectedPeriodoId"
              @change="changePeriodo"
              class="rounded-xl border border-surface-border bg-white px-3 py-2 text-sm font-semibold text-ink-primary shadow-sm focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
            >
              <option v-for="p in periodosDisponiveis" :key="p.id" :value="p.id">
                {{ p.mes_referencia_rotulo }} {{ (authStore.isSindico || authStore.isSubSindico) ? `(${p.status})` : '' }}
              </option>
            </select>

            <BaseButton v-if="currentPeriodo" variant="danger" size="sm" :loading="exportingPdf" @click="exportPdf">
              <template #icon-left><FileDown class="h-4 w-4" aria-hidden="true" /></template>
              Exportar PDF
            </BaseButton>

            <BaseButton v-if="currentPeriodo" variant="secondary" size="sm" :loading="exportingExcel" @click="exportExcel">
              <template #icon-left><FileSpreadsheet class="h-4 w-4" aria-hidden="true" /></template>
              Exportar Excel
            </BaseButton>

            <template v-if="(authStore.isSindico || authStore.isSubSindico) && currentPeriodo">
              <BaseButton variant="primary" size="sm" @click="abrirModalEnvioEmail">
                <template #icon-left><Mail class="h-4 w-4" aria-hidden="true" /></template>
                Enviar aos Condôminos
              </BaseButton>

              <BaseButton v-if="currentPeriodo.status === 'ABERTO'" variant="dark" size="sm" @click="requestAction('fechar')">
                <template #icon-left><Lock class="h-4 w-4" aria-hidden="true" /></template>
                Fechar Período
              </BaseButton>

              <BaseButton v-if="currentPeriodo.status === 'FECHADO'" variant="primary" size="sm" @click="requestAction('publicar')">
                <template #icon-left><Globe class="h-4 w-4" aria-hidden="true" /></template>
                Publicar
              </BaseButton>

              <BaseButton v-if="currentPeriodo.status !== 'ABERTO'" variant="ghost" size="sm" @click="requestAction('reabrir')">
                <template #icon-left><RotateCcw class="h-4 w-4" aria-hidden="true" /></template>
                Reabrir
              </BaseButton>
            </template>
          </div>
        </template>
      </PageHeader>
    </div>

    <!-- Estados -->
    <EmptyErrorState
      v-if="loading"
      type="loading"
      title="Consolidando balancete do período..."
    />

    <EmptyErrorState
      v-else-if="loadError"
      type="error"
      title="Não foi possível carregar o relatório"
      :description="loadError"
      action-label="Tentar novamente"
      @action="reloadAll"
    />

    <EmptyErrorState
      v-else-if="!currentPeriodo"
      type="empty"
      title="Nenhuma prestação de contas disponível"
      :description="(authStore.isSindico || authStore.isSubSindico)
        ? 'Não encontramos prestações de contas cadastradas para este condomínio.'
        : 'As prestações de contas deste condomínio ainda estão em fase de fechamento e serão disponibilizadas assim que forem publicadas pela administração.'"
    />

    <!-- FOLHA OFICIAL (espelho do PDF) -->
    <article
      v-else
      aria-label="Folha oficial da prestação de contas"
      class="prestacao-folha mx-auto max-w-[840px] overflow-hidden rounded-2xl border border-slate-300 bg-white shadow-card print:max-w-none print:rounded-none print:border-0 print:shadow-none"
    >
      <!-- A. Barra institucional -->
      <div class="h-2 bg-shell-900" aria-hidden="true"></div>
      <div class="h-0.5 bg-teal-700" aria-hidden="true"></div>

      <!-- B. Cabeçalho institucional -->
      <div class="grid grid-cols-1 gap-4 px-5 pb-4 pt-6 sm:grid-cols-[1fr_240px] sm:px-8">
        <div class="min-w-0">
          <p class="text-lg font-extrabold uppercase tracking-tight text-ink-primary sm:text-xl">
            {{ currentPeriodo.condominio_nome || 'CONDOMÍNIO' }}
          </p>
          <p v-if="currentPeriodo.condominio_endereco" class="mt-1 text-xs text-ink-muted">
            {{ currentPeriodo.condominio_endereco }}
          </p>
          <p v-if="currentPeriodo.condominio_cnpj" class="mt-0.5 text-xs text-ink-muted">
            CNPJ: <span class="font-semibold text-ink-primary">{{ currentPeriodo.condominio_cnpj }}</span>
          </p>
        </div>

        <div class="rounded-xl border border-slate-300 bg-surface-subtle px-3.5 py-2.5 text-left sm:text-right">
          <p class="text-[10px] font-bold uppercase tracking-wider text-ink-muted">Competência / Referência</p>
          <p class="text-sm font-extrabold text-teal-700">{{ currentPeriodo.mes_referencia_rotulo }}</p>
          <p class="mt-1.5 text-[10px] font-bold uppercase tracking-wider text-ink-muted">Situação</p>
          <p class="text-xs font-bold" :class="situacaoInfo.classe">{{ situacaoInfo.texto }}</p>
        </div>
      </div>

      <div class="space-y-5 px-5 pb-6 sm:px-8">
        <!-- C. Faixa do período + KPIs consolidados -->
        <div class="prestacao-keep-together overflow-hidden rounded-xl border border-slate-300">
          <div class="bg-shell-900 px-4 py-2 text-center text-xs font-bold uppercase tracking-wider text-white">
            PRESTAÇÃO DE CONTAS • PERÍODO DE {{ formatDate(currentPeriodo.data_inicio_prestacao) }} A {{ formatDate(currentPeriodo.data_fim_prestacao) }}
          </div>
          <div class="grid grid-cols-2 divide-y divide-surface-border bg-surface-subtle sm:grid-cols-4 sm:divide-x sm:divide-y-0">
            <div class="px-3 py-2.5">
              <p class="text-[10px] font-bold uppercase tracking-wider text-ink-muted">Saldo Anterior</p>
              <p class="mt-1 text-sm font-extrabold tabular-nums-money text-ink-primary sm:text-base">R$ {{ formatMoney(totais.saldo_anterior_total) }}</p>
            </div>
            <div class="px-3 py-2.5">
              <p class="text-[10px] font-bold uppercase tracking-wider text-ink-muted">Total Receitas (+)</p>
              <p class="mt-1 text-sm font-extrabold tabular-nums-money text-teal-700 sm:text-base">R$ {{ formatMoney(totais.total_receitas) }}</p>
            </div>
            <div class="px-3 py-2.5">
              <p class="text-[10px] font-bold uppercase tracking-wider text-ink-muted">Total Despesas (-)</p>
              <p class="mt-1 text-sm font-extrabold tabular-nums-money text-red-700 sm:text-base">R$ {{ formatMoney(totais.total_despesas) }}</p>
            </div>
            <div class="px-3 py-2.5">
              <p class="text-[10px] font-bold uppercase tracking-wider text-ink-muted">Saldo Final Mês</p>
              <p class="mt-1 text-sm font-extrabold tabular-nums-money sm:text-base" :class="Number(totais.saldo_mes) < 0 ? 'text-red-700' : 'text-brand-900'">R$ {{ formatMoney(totais.saldo_mes) }}</p>
            </div>
          </div>
        </div>

        <!-- D.1. Receitas -->
        <section class="prestacao-keep-together overflow-hidden rounded-xl border border-slate-300">
          <div class="overflow-x-auto">
            <table class="w-full border-collapse text-left text-xs">
              <caption class="sr-only">1. Receitas do período</caption>
              <thead>
                <tr class="bg-teal-700">
                  <th scope="col" class="px-4 py-2 text-xs font-bold uppercase tracking-wider text-white">1. Receitas do Período</th>
                  <th scope="col" class="w-36 px-4 py-2 text-right text-xs font-bold uppercase tracking-wider text-white sm:w-44">Valor (R$)</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-surface-border">
                <tr class="odd:bg-white even:bg-surface-subtle">
                  <td class="px-4 py-2 text-ink-primary">
                    COTAS – REFERENTES AO MÊS DE {{ currentPeriodo.mes_referencia_rotulo }} COM VENC. EM {{ formatDate(currentPeriodo.data_vencimento) }}
                  </td>
                  <td class="whitespace-nowrap px-4 py-2 text-right text-ink-primary tabular-nums-money">R$ {{ formatMoney(totais.total_cotas_regulares) }}</td>
                </tr>
                <tr class="odd:bg-white even:bg-surface-subtle">
                  <td class="px-4 py-2 text-ink-primary">COTAS – (RECEBIMENTO EM ATRASO / ACORDO / ANTECIPAÇÃO / OUTROS)</td>
                  <td class="whitespace-nowrap px-4 py-2 text-right text-ink-primary tabular-nums-money">R$ {{ formatMoney(receitasExtrasSemCdb) }}</td>
                </tr>
                <tr class="odd:bg-white even:bg-surface-subtle">
                  <td class="px-4 py-2 text-ink-primary">RENDIMENTO INVESTIMENTO CDB</td>
                  <td class="whitespace-nowrap px-4 py-2 text-right text-ink-primary tabular-nums-money">R$ {{ formatMoney(rendimentoCdb) }}</td>
                </tr>
              </tbody>
              <tfoot>
                <tr class="border-t border-slate-400 bg-emerald-50 font-bold text-ink-primary">
                  <td class="px-4 py-2">TOTAL DAS RECEITAS</td>
                  <td class="whitespace-nowrap px-4 py-2 text-right tabular-nums-money">R$ {{ formatMoney(totais.total_receitas) }}</td>
                </tr>
              </tfoot>
            </table>
          </div>
        </section>

        <!-- D.2. Despesas fixas -->
        <section class="prestacao-keep-together overflow-hidden rounded-xl border border-slate-300">
          <div class="overflow-x-auto">
            <table class="w-full border-collapse text-left text-xs">
              <caption class="sr-only">2. Despesas fixas</caption>
              <thead>
                <tr class="bg-brand-900">
                  <th scope="col" class="px-4 py-2 text-xs font-bold uppercase tracking-wider text-white">2. Despesas Fixas</th>
                  <th scope="col" class="w-36 px-4 py-2 text-right text-xs font-bold uppercase tracking-wider text-white sm:w-44">Valor (R$)</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-surface-border">
                <tr v-for="d in despesasFixas" :key="d.id" class="odd:bg-white even:bg-surface-subtle">
                  <td class="px-4 py-2 text-ink-primary">{{ d.descricao }}</td>
                  <td class="whitespace-nowrap px-4 py-2 text-right text-ink-primary tabular-nums-money">R$ {{ formatMoney(d.valor) }}</td>
                </tr>
                <tr v-if="despesasFixas.length === 0" class="bg-white">
                  <td class="px-4 py-2 text-ink-primary">Sem lançamentos de despesas fixas no período</td>
                  <td class="whitespace-nowrap px-4 py-2 text-right text-ink-primary tabular-nums-money">R$ 0,00</td>
                </tr>
              </tbody>
              <tfoot>
                <tr class="border-t border-slate-400 bg-brand-50 font-bold text-ink-primary">
                  <td class="px-4 py-2">TOTAL DAS DESPESAS FIXAS</td>
                  <td class="whitespace-nowrap px-4 py-2 text-right tabular-nums-money">R$ {{ formatMoney(totais.total_despesas_fixas) }}</td>
                </tr>
              </tfoot>
            </table>
          </div>
        </section>

        <!-- D.3. Despesas variáveis -->
        <section class="prestacao-keep-together overflow-hidden rounded-xl border border-slate-300">
          <div class="overflow-x-auto">
            <table class="w-full border-collapse text-left text-xs">
              <caption class="sr-only">3. Despesas variáveis</caption>
              <thead>
                <tr class="bg-slate-700">
                  <th scope="col" class="px-4 py-2 text-xs font-bold uppercase tracking-wider text-white">3. Despesas Variáveis</th>
                  <th scope="col" class="w-36 px-4 py-2 text-right text-xs font-bold uppercase tracking-wider text-white sm:w-44">Valor (R$)</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-surface-border">
                <tr v-for="d in despesasVariaveis" :key="d.id" class="odd:bg-white even:bg-surface-subtle">
                  <td class="px-4 py-2 text-ink-primary">{{ d.descricao }}</td>
                  <td class="whitespace-nowrap px-4 py-2 text-right text-ink-primary tabular-nums-money">R$ {{ formatMoney(d.valor) }}</td>
                </tr>
                <tr v-if="despesasVariaveis.length === 0" class="bg-white">
                  <td class="px-4 py-2 text-ink-primary">Sem lançamentos de despesas variáveis no período</td>
                  <td class="whitespace-nowrap px-4 py-2 text-right text-ink-primary tabular-nums-money">R$ 0,00</td>
                </tr>
              </tbody>
              <tfoot>
                <tr class="border-t border-slate-400 bg-slate-100 font-bold text-ink-primary">
                  <td class="px-4 py-2">TOTAL DAS DESPESAS VARIÁVEIS</td>
                  <td class="whitespace-nowrap px-4 py-2 text-right tabular-nums-money">R$ {{ formatMoney(totais.total_despesas_variaveis) }}</td>
                </tr>
              </tfoot>
            </table>
          </div>
        </section>

        <!-- D.4. Resultado e conciliação bancária -->
        <section class="prestacao-keep-together overflow-hidden rounded-xl border border-slate-300">
          <div class="overflow-x-auto">
            <table class="w-full border-collapse text-left text-xs">
              <caption class="sr-only">4. Resultado e conciliação bancária</caption>
              <thead>
                <tr class="bg-shell-900">
                  <th scope="col" class="px-4 py-2 text-xs font-bold uppercase tracking-wider text-white">4. Resultado e Conciliação Bancária</th>
                  <th scope="col" class="w-36 px-4 py-2 text-right text-xs font-bold uppercase tracking-wider text-white sm:w-44">Valor (R$)</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-surface-border">
                <template v-if="currentPeriodo.saldos_contas && currentPeriodo.saldos_contas.length > 0">
                  <tr v-for="sc in currentPeriodo.saldos_contas" :key="sc.id" class="odd:bg-white even:bg-surface-subtle">
                    <td class="px-4 py-2 text-ink-primary">SALDO ANTERIOR – {{ formatContaNome(sc) }}</td>
                    <td class="whitespace-nowrap px-4 py-2 text-right text-ink-primary tabular-nums-money">R$ {{ formatMoney(sc.saldo_anterior) }}</td>
                  </tr>
                </template>
                <template v-else>
                  <tr class="odd:bg-white even:bg-surface-subtle">
                    <td class="px-4 py-2 text-ink-primary">SALDO ANTERIOR INTER (CONTA CORRENTE)</td>
                    <td class="whitespace-nowrap px-4 py-2 text-right text-ink-primary tabular-nums-money">R$ {{ formatMoney(totais.saldo_anterior_cc) }}</td>
                  </tr>
                  <tr class="odd:bg-white even:bg-surface-subtle">
                    <td class="px-4 py-2 text-ink-primary">SALDO ANTERIOR INTER (APLICAÇÃO CDB)</td>
                    <td class="whitespace-nowrap px-4 py-2 text-right text-ink-primary tabular-nums-money">R$ {{ formatMoney(totais.saldo_anterior_aplicacao) }}</td>
                  </tr>
                  <tr class="odd:bg-white even:bg-surface-subtle">
                    <td class="px-4 py-2 text-ink-primary">SALDO PORQUINHO (FÉRIAS/13º)</td>
                    <td class="whitespace-nowrap px-4 py-2 text-right text-ink-primary tabular-nums-money">R$ {{ formatMoney(totais.saldo_anterior_porquinho) }}</td>
                  </tr>
                </template>

                <tr class="border-t border-slate-400 bg-slate-100 font-bold text-ink-primary">
                  <td class="px-4 py-2">SALDO ANTERIOR TOTAL</td>
                  <td class="whitespace-nowrap px-4 py-2 text-right tabular-nums-money">R$ {{ formatMoney(totais.saldo_anterior_total) }}</td>
                </tr>

                <tr class="bg-white">
                  <td class="px-4 py-2 text-ink-primary">RECEITAS DO MÊS (+)</td>
                  <td class="whitespace-nowrap px-4 py-2 text-right font-semibold text-teal-700 tabular-nums-money">R$ {{ formatMoney(totais.total_receitas) }}</td>
                </tr>

                <tr class="border-t border-slate-400 bg-brand-50 font-bold text-ink-primary">
                  <td class="px-4 py-2">SUBTOTAL DISPONÍVEL</td>
                  <td class="whitespace-nowrap px-4 py-2 text-right tabular-nums-money">R$ {{ formatMoney(totais.subtotal) }}</td>
                </tr>

                <tr class="bg-white">
                  <td class="px-4 py-2 text-ink-primary">TOTAL DAS DESPESAS DO MÊS (-)</td>
                  <td class="whitespace-nowrap px-4 py-2 text-right font-semibold text-red-700 tabular-nums-money">R$ {{ formatMoney(totais.total_despesas) }}</td>
                </tr>

                <tr
                  class="font-bold"
                  :class="Number(totais.saldo_mes) >= 0 ? 'border-t-2 border-teal-700 bg-emerald-50 text-ink-primary' : 'border-t-2 border-red-700 bg-rose-50 text-red-700'"
                >
                  <td class="px-4 py-2.5">SALDO CONTÁBIL DO MÊS</td>
                  <td class="whitespace-nowrap px-4 py-2.5 text-right tabular-nums-money">R$ {{ formatMoney(totais.saldo_mes) }}</td>
                </tr>

                <tr class="border-t border-slate-400 bg-slate-200 font-bold text-ink-primary">
                  <td class="px-4 py-2">
                    TOTAL DO SALDO BANCÁRIO CONCILIADO EM {{ formatDate(currentPeriodo.data_saldo_bancario || currentPeriodo.data_fim_prestacao) }}
                  </td>
                  <td class="whitespace-nowrap px-4 py-2 text-right tabular-nums-money">R$ {{ formatMoney(totais.total_saldo_bancario) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        <!-- E. Nota de conciliação -->
        <div
          v-if="notaConciliacao"
          class="prestacao-keep-together rounded-xl border border-slate-300 border-l-4 border-l-teal-700 bg-surface-subtle px-3.5 py-2.5 text-xs text-ink-body"
        >
          <strong class="text-ink-primary">NOTA DE CONCILIAÇÃO:</strong> {{ notaConciliacao }}
        </div>

        <!-- F. Assinatura oficial -->
        <div class="prestacao-keep-together flex justify-center pt-6 sm:justify-end">
          <div class="w-72 max-w-full text-center">
            <p class="mb-8 text-xs text-ink-body">{{ assinaturaLocalData }}</p>
            <div class="border-t border-slate-400 pt-2">
              <p class="text-xs font-bold uppercase text-ink-primary">{{ currentPeriodo.sindico_nome || 'Administração do Condomínio' }}</p>
              <p class="mt-0.5 text-xs text-ink-muted">
                Síndico(a){{ currentPeriodo.sindico_cpf ? ` • CPF: ${currentPeriodo.sindico_cpf}` : '' }}
              </p>
            </div>
          </div>
        </div>
      </div>

      <!-- G. Rodapé institucional -->
      <footer class="flex flex-col justify-between gap-1 border-t border-surface-border bg-surface-subtle/60 px-5 py-3 text-[11px] text-ink-muted sm:flex-row sm:items-center sm:px-8">
        <span>CondoGestão • Demonstrativo Mensal de Prestação de Contas Condominial</span>
        <span>Demonstrativo oficial • Ref. {{ currentPeriodo.mes_referencia_rotulo }}</span>
      </footer>
    </article>

    <!-- Modal de envio de e-mail aos condôminos -->
    <BaseModal
      v-model="showEmailModal"
      title="Enviar Prestação para Todos os Condôminos"
      :subtitle="`${currentPeriodo?.condominio_nome || 'Condomínio'} • Ref. ${emailMeta.mesAnoBarra}`"
      size="lg"
      :persistent="sendingEmail"
    >
      <form id="email-prestacao-form" class="space-y-4" @submit.prevent="confirmarEnvioEmailCondominos">
        <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <div class="flex items-center gap-3 rounded-xl border border-indigo-200 bg-indigo-50/70 p-3">
            <div class="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-indigo-100 text-indigo-700">
              <Users class="h-4 w-4" aria-hidden="true" />
            </div>
            <div class="min-w-0">
              <span class="block text-[11px] font-bold uppercase tracking-wider text-indigo-800">Destinatários</span>
              <p v-if="loadingEmailPreview" class="text-xs text-indigo-700">Consultando condôminos...</p>
              <p v-else class="truncate text-xs font-semibold text-ink-primary">
                {{ emailPreview.total_destinatarios }} condômino{{ emailPreview.total_destinatarios !== 1 ? 's' : '' }} com e-mail
                <span v-if="emailPreview.total_sem_email > 0" class="text-[11px] font-normal text-amber-700">
                  ({{ emailPreview.total_sem_email }} sem e-mail)
                </span>
              </p>
            </div>
          </div>

          <div class="flex items-center justify-between gap-2 rounded-xl border border-rose-200 bg-rose-50/70 p-3">
            <div class="flex min-w-0 items-center gap-2.5">
              <div class="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-rose-100 text-rose-700">
                <FileText class="h-4 w-4" aria-hidden="true" />
              </div>
              <div class="min-w-0">
                <span class="block text-[11px] font-bold uppercase tracking-wider text-rose-800">Anexo Automático</span>
                <p class="truncate text-xs font-semibold text-ink-primary" :title="emailPreview.nome_arquivo">{{ emailPreview.nome_arquivo }}</p>
              </div>
            </div>
            <BaseButton variant="secondary" size="xs" :loading="exportingPdf" @click="exportPdf">
              <template #icon-left><FileDown class="h-3.5 w-3.5" aria-hidden="true" /></template>
              Baixar
            </BaseButton>
          </div>
        </div>

        <FormField label="Título do E-mail (Assunto)" id="email-assunto" required v-slot="{ id, describedBy, inputClass }">
          <input
            :id="id"
            v-model="emailForm.assunto"
            type="text"
            required
            :disabled="sendingEmail"
            placeholder="Ex: PRESTAÇÃO DE CONTAS RESUMIDA - OUTUBRO/2026"
            :aria-describedby="describedBy"
            :class="inputClass"
          />
        </FormField>

        <FormField label="Mensagem (Corpo do E-mail)" id="email-mensagem" required v-slot="{ id }">
          <div class="mb-1 flex justify-end">
            <BaseButton variant="ghost" size="xs" :disabled="sendingEmail" @click="restaurarTextoPadraoEmail">
              Restaurar texto padrão
            </BaseButton>
          </div>
          <RichTextEditor
            :id="id"
            role="group"
            aria-label="Mensagem (Corpo do E-mail)"
            v-model="emailForm.mensagem_html"
            @update:plainText="emailForm.mensagem = $event"
            :disabled="sendingEmail"
            placeholder="Escreva e formate a mensagem que será enviada aos condôminos..."
          />
        </FormField>

        <div
          v-if="emailResult"
          :role="emailResult.sucesso ? 'status' : 'alert'"
          class="space-y-1 rounded-xl border p-3.5 text-xs"
          :class="emailResult.sucesso ? 'border-emerald-200 bg-emerald-50 text-emerald-900' : 'border-rose-200 bg-rose-50 text-rose-900'"
        >
          <p class="flex items-start gap-2 font-bold">
            <CheckCircle2 v-if="emailResult.sucesso" class="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
            <AlertCircle v-else class="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
            <span>
              {{ emailResult.sucesso
                ? `Prestação enviada com sucesso para ${emailResult.enviados} condômino(s)!`
                : `Não foi possível concluir o envio: ${emailResult.erro || 'Verifique as configurações de E-mail / SMTP.'}`
              }}
            </span>
          </p>
          <p v-if="emailResult.falhas > 0" class="text-[11px] text-rose-700">
            Falhas registradas: {{ emailResult.falhas }} destinatário(s).
          </p>
        </div>
      </form>

      <template #footer>
        <BaseButton variant="secondary" :disabled="sendingEmail" @click="fecharModalEnvioEmail">
          {{ emailResult?.sucesso ? 'Fechar' : 'Cancelar' }}
        </BaseButton>
        <BaseButton
          v-if="!emailResult?.sucesso"
          variant="primary"
          type="submit"
          form="email-prestacao-form"
          :loading="sendingEmail"
          :disabled="loadingEmailPreview || emailPreview.total_destinatarios === 0"
        >
          Enviar Prestação com Anexo
        </BaseButton>
      </template>
    </BaseModal>

    <!-- Confirmação de ações do período -->
    <ConfirmDialog
      v-model="showActionConfirm"
      :title="acaoAtual?.titulo || 'Confirmar ação'"
      :message="acaoAtual?.mensagem || ''"
      :confirm-label="acaoAtual?.rotulo || 'Confirmar'"
      :tone="acaoAtual?.tone || 'warning'"
      :loading="actionLoading"
      @confirm="confirmAction"
    />
  </div>
</template>

<script setup>
import { ref, onMounted, computed, watch } from "vue"
import { useRoute, useRouter } from "vue-router"
import { AlertCircle, CheckCircle2, FileDown, FileSpreadsheet, FileText, Globe, Lock, Mail, RotateCcw, Users } from "lucide-vue-next"
import { useAuthStore } from "@/stores/auth"
import financeiroApi from "@/api/financeiro"
import { useToast } from "@/composables/useToast"
import RichTextEditor from "@/components/RichTextEditor.vue"
import PageHeader from "@/components/ui/PageHeader.vue"
import EmptyErrorState from "@/components/ui/EmptyErrorState.vue"
import StatusBadge from "@/components/ui/StatusBadge.vue"
import BaseButton from "@/components/ui/BaseButton.vue"
import BaseModal from "@/components/ui/BaseModal.vue"
import ConfirmDialog from "@/components/ui/ConfirmDialog.vue"
import FormField from "@/components/ui/FormField.vue"

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const toast = useToast()

const loading = ref(true)
const loadError = ref("")
const exportingPdf = ref(false)
const exportingExcel = ref(false)
const showEmailModal = ref(false)
const loadingEmailPreview = ref(false)
const sendingEmail = ref(false)
const emailResult = ref(null)
const showActionConfirm = ref(false)
const actionType = ref(null)
const actionLoading = ref(false)
const emailPreview = ref({
  total_destinatarios: 0,
  total_sem_email: 0,
  nome_arquivo: "Prestacao_Contas.pdf",
})
const emailForm = ref({
  assunto: "",
  mensagem: "",
  mensagem_html: "",
})
const periodos = ref([])
const selectedPeriodoId = ref(null)
const currentPeriodo = ref(null)
const despesas = ref([])
const totais = ref({
  total_cotas_regulares: 0,
  total_receitas_extras: 0,
  total_rendimento_cdb: 0,
  total_receitas_extras_sem_cdb: 0,
  total_receitas: 0,
  total_despesas_fixas: 0,
  total_despesas_variaveis: 0,
  total_despesas: 0,
  saldo_anterior_cc: 0,
  saldo_anterior_aplicacao: 0,
  saldo_anterior_porquinho: 0,
  saldo_anterior_total: 0,
  subtotal: 0,
  saldo_mes: 0,
  total_saldo_bancario: 0,
  observacao_diferenca: "",
})

function formatDate(val) {
  if (!val) return "-"
  const d = new Date(val + "T00:00:00")
  return d.toLocaleDateString("pt-BR")
}

function formatMoney(val) {
  if (val === undefined || val === null) return "0,00"
  return Number(val).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

function formatContaNome(sc) {
  const nome = sc?.conta_descricao || `${sc?.conta_banco || ''} (${sc?.conta_tipo_display || sc?.conta_tipo || ''})`
  return (nome || "").trim().toUpperCase()
}

const despesasFixas = computed(() => despesas.value.filter(d => d.tipo === "FIXA"))
const despesasVariaveis = computed(() => despesas.value.filter(d => d.tipo === "VARIAVEL"))
const receitasExtrasSemCdb = computed(() => totais.value.total_receitas_extras_sem_cdb ?? totais.value.total_receitas_extras ?? 0)
const rendimentoCdb = computed(() => totais.value.total_rendimento_cdb ?? 0)
const notaConciliacao = computed(() => String(totais.value.observacao_diferenca || currentPeriodo.value?.observacao_diferenca || "").trim())

const statusInfo = computed(() => {
  const status = currentPeriodo.value?.status
  if (status === "ABERTO") return { label: "Em elaboração", variant: "warning" }
  if (status === "FECHADO") return { label: "Fechado", variant: "info" }
  if (status === "PUBLICADO") return { label: "Publicado oficial", variant: "success" }
  return { label: status || "Sem status", variant: "neutral" }
})

const situacaoInfo = computed(() => {
  const status = currentPeriodo.value?.status
  if (status === "ABERTO") return { texto: "EM ELABORAÇÃO", classe: "text-amber-700" }
  if (status === "FECHADO") return { texto: "FECHADO", classe: "text-brand-700" }
  if (status === "PUBLICADO") return { texto: "PUBLICADO OFICIAL", classe: "text-teal-700" }
  return { texto: status || "-", classe: "text-ink-muted" }
})

const assinaturaLocalData = computed(() => {
  const p = currentPeriodo.value
  if (!p) return ""
  const dataAssinatura = p.data_assinatura ? formatDate(p.data_assinatura) : new Date().toLocaleDateString("pt-BR")
  const cidadeUf = String(p.condominio_cidade_uf || "").trim()
  return cidadeUf ? `${cidadeUf}, ${dataAssinatura}` : dataAssinatura
})

const periodosDisponiveis = computed(() => {
  if (authStore.isSindico || authStore.isSubSindico) return periodos.value
  return periodos.value.filter(p => p.status === "PUBLICADO")
})

async function loadPeriodos() {
  try {
    const res = await financeiroApi.getPeriodos()
    periodos.value = res.data.results || res.data
    const disponiveis = periodosDisponiveis.value
    const pIdParam = route.params.periodoId
    if (pIdParam && disponiveis.some(p => Number(p.id) === Number(pIdParam))) {
      selectedPeriodoId.value = Number(pIdParam)
    } else if (disponiveis.length > 0) {
      // Prioriza uma prestação publicada ou com movimentação ao invés de período vazio
      const pub = disponiveis.find(p => p.status === "PUBLICADO") || disponiveis[0]
      selectedPeriodoId.value = pub.id
    } else {
      selectedPeriodoId.value = null
    }
  } catch (err) {
    console.error("Erro ao carregar períodos:", err)
    loadError.value = err.response?.data?.detail || err.response?.data?.error || "Não foi possível carregar os períodos de prestação."
  }
}

async function loadData() {
  loadError.value = ""
  if (!selectedPeriodoId.value) {
    if (periodosDisponiveis.value.length > 0) {
      const pub = periodosDisponiveis.value.find(p => p.status === "PUBLICADO") || periodosDisponiveis.value[0]
      selectedPeriodoId.value = pub.id
    } else {
      currentPeriodo.value = null
      loading.value = false
      return
    }
  }
  loading.value = true
  try {
    const p = periodosDisponiveis.value.find(item => Number(item.id) === Number(selectedPeriodoId.value))
    if (!p) {
      if (periodosDisponiveis.value.length > 0) {
        selectedPeriodoId.value = periodosDisponiveis.value[0].id
        currentPeriodo.value = periodosDisponiveis.value[0]
      } else {
        currentPeriodo.value = null
        loading.value = false
        return
      }
    } else {
      currentPeriodo.value = p
    }

    const [totaisRes, despesasRes] = await Promise.all([
      financeiroApi.getTotais(selectedPeriodoId.value),
      financeiroApi.getDespesasAll({ periodo: selectedPeriodoId.value }),
    ])
    totais.value = totaisRes.data || totais.value
    despesas.value = Array.isArray(despesasRes) ? despesasRes : (despesasRes?.data?.results || despesasRes?.data || [])
  } catch (err) {
    console.error("Erro ao carregar relatório:", err)
    despesas.value = []
    if (!totais.value?.total_receitas && currentPeriodo.value?.totais) {
      totais.value = currentPeriodo.value.totais
    }
    loadError.value = err.response?.data?.detail || err.response?.data?.error || "Não foi possível carregar o relatório da prestação de contas."
  } finally {
    loading.value = false
  }
}

async function reloadAll() {
  loadError.value = ""
  await loadPeriodos()
  await loadData()
}

function changePeriodo() {
  if (!selectedPeriodoId.value) return
  if (Number(route.params.periodoId) !== Number(selectedPeriodoId.value)) {
    router.push(`/prestacao/relatorio/${selectedPeriodoId.value}`)
  } else {
    loadData()
  }
}

function triggerBlobDownload(blob, filename) {
  const url = URL.createObjectURL(blob)
  const link = document.createElement("a")
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  try {
    link.click()
  } finally {
    link.remove()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  }
}

watch(
  () => route.params.periodoId,
  (newId) => {
    if (newId) {
      selectedPeriodoId.value = Number(newId)
    } else if (periodosDisponiveis.value.length > 0) {
      const pub = periodosDisponiveis.value.find(p => p.status === "PUBLICADO") || periodosDisponiveis.value[0]
      selectedPeriodoId.value = pub.id
    }
    loadData()
  }
)

async function exportPdf() {
  if (!selectedPeriodoId.value) return
  exportingPdf.value = true
  try {
    const res = await financeiroApi.exportarPdf(selectedPeriodoId.value)
    const blob = new Blob([res.data], { type: "application/pdf" })
    triggerBlobDownload(blob, `Prestacao_Contas_${(currentPeriodo.value?.mes_referencia_rotulo || 'periodo').replace('/', '_')}.pdf`)
  } catch (err) {
    console.error("Erro ao exportar PDF:", err)
    toast.error("Erro ao exportar PDF.")
  } finally {
    exportingPdf.value = false
  }
}

async function exportExcel() {
  if (!selectedPeriodoId.value) return
  exportingExcel.value = true
  try {
    const res = await financeiroApi.exportarExcel(selectedPeriodoId.value)
    const blob = new Blob([res.data], {
      type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    })
    triggerBlobDownload(blob, `Prestacao_Contas_${(currentPeriodo.value?.mes_referencia_rotulo || 'periodo').replace('/', '_')}.xlsx`)
  } catch (err) {
    console.error("Erro ao exportar Excel:", err)
    toast.error("Erro ao exportar Excel.")
  } finally {
    exportingExcel.value = false
  }
}

const mesesPt = [
  "JANEIRO", "FEVEREIRO", "MARÇO", "ABRIL", "MAIO", "JUNHO",
  "JULHO", "AGOSTO", "SETEMBRO", "OUTUBRO", "NOVEMBRO", "DEZEMBRO"
]

const emailMeta = computed(() => {
  const p = currentPeriodo.value
  if (!p) {
    return { mesAnoBarra: "", mesAnoEspaco: "" }
  }
  const rotulo = (p.mes_referencia_rotulo || "").trim().toUpperCase()
  if (rotulo && rotulo.includes("/")) {
    const [mesParte, anoParte] = rotulo.split("/").map(s => s.trim())
    if (mesParte && anoParte) {
      return {
        mesAnoBarra: `${mesParte}/${anoParte}`,
        mesAnoEspaco: `${mesParte} ${anoParte}`,
      }
    }
  }
  const dtStr = p.mes_referencia || p.data_inicio_prestacao
  if (dtStr) {
    const parts = String(dtStr).split("-")
    if (parts.length >= 2) {
      const ano = parts[0]
      const mesIdx = parseInt(parts[1], 10) - 1
      const nomeMes = mesesPt[mesIdx] || "MÊS"
      return {
        mesAnoBarra: `${nomeMes}/${ano}`,
        mesAnoEspaco: `${nomeMes} ${ano}`,
      }
    }
  }
  return {
    mesAnoBarra: rotulo || "PERÍODO",
    mesAnoEspaco: (rotulo || "PERÍODO").replace("/", " "),
  }
})

function montarAssuntoPadrao() {
  return `PRESTAÇÃO DE CONTAS RESUMIDA - ${emailMeta.value.mesAnoBarra}`
}

function montarMensagemPadrao() {
  return (
    `Boa noite , prezados condôminos.\n` +
    `Estou encaminhando em anexo a prestação de contas resumida, referente ao mês de  ${emailMeta.value.mesAnoEspaco}.\n` +
    `Atenciosamente, Administração`
  )
}

function montarMensagemHtmlPadrao() {
  return (
    `<p>Boa noite , prezados condôminos.</p>` +
    `<p>Estou encaminhando em anexo a prestação de contas resumida, referente ao mês de  <strong>${emailMeta.value.mesAnoEspaco}</strong>.</p>` +
    `<p>Atenciosamente, Administração</p>`
  )
}

function restaurarTextoPadraoEmail() {
  emailForm.value.assunto = montarAssuntoPadrao()
  emailForm.value.mensagem = montarMensagemPadrao()
  emailForm.value.mensagem_html = montarMensagemHtmlPadrao()
}

async function abrirModalEnvioEmail() {
  if (!currentPeriodo.value) return
  emailResult.value = null
  restaurarTextoPadraoEmail()
  emailPreview.value = {
    total_destinatarios: 0,
    total_sem_email: 0,
    nome_arquivo: `Prestacao_Contas_${emailMeta.value.mesAnoBarra.replace("/", "_")}.pdf`,
  }
  showEmailModal.value = true
  loadingEmailPreview.value = true
  try {
    const res = await financeiroApi.getPreviewEnvioPrestacao(currentPeriodo.value.id)
    emailPreview.value = {
      total_destinatarios: res.data.total_destinatarios ?? 0,
      total_sem_email: res.data.total_sem_email ?? 0,
      nome_arquivo: res.data.nome_arquivo || emailPreview.value.nome_arquivo,
    }
    if (res.data.assunto_sugerido) {
      emailForm.value.assunto = res.data.assunto_sugerido
    }
    if (res.data.mensagem_sugerida) {
      emailForm.value.mensagem = res.data.mensagem_sugerida
    }
    if (res.data.mensagem_html_sugerida) {
      emailForm.value.mensagem_html = res.data.mensagem_html_sugerida
    }
  } catch (err) {
    console.error("Erro ao consultar destinatários da prestação:", err)
    toast.error(err.response?.data?.detail || "Não foi possível consultar os destinatários da prestação.")
  } finally {
    loadingEmailPreview.value = false
  }
}

function fecharModalEnvioEmail() {
  if (sendingEmail.value) return
  showEmailModal.value = false
  emailResult.value = null
}

async function confirmarEnvioEmailCondominos() {
  if (!currentPeriodo.value || sendingEmail.value) return
  if (!(emailForm.value.mensagem || "").trim() && !(emailForm.value.mensagem_html || "").trim()) {
    toast.error("Por favor, preencha a mensagem do e-mail.")
    return
  }
  sendingEmail.value = true
  emailResult.value = null
  try {
    const res = await financeiroApi.enviarPrestacaoCondominos(currentPeriodo.value.id, {
      assunto: emailForm.value.assunto,
      mensagem: emailForm.value.mensagem,
      mensagem_html: emailForm.value.mensagem_html,
    })
    emailResult.value = res.data
  } catch (err) {
    const errData = err.response?.data || {}
    emailResult.value = {
      sucesso: false,
      erro: errData.erro || errData.detail || "Falha ao enviar os e-mails da prestação de contas.",
      enviados: errData.enviados || 0,
      falhas: errData.falhas || 0,
    }
  } finally {
    sendingEmail.value = false
  }
}

const acoes = {
  fechar: {
    titulo: "Fechar período de prestação",
    mensagem: "Tem certeza que deseja fechar a prestação de contas? Os valores serão congelados em snapshot.",
    rotulo: "Fechar Período",
    tone: "warning",
    sucesso: "Período fechado com sucesso.",
    erro: "Erro ao fechar período.",
    executar: () => financeiroApi.fecharPeriodo(selectedPeriodoId.value),
  },
  publicar: {
    titulo: "Publicar prestação de contas",
    mensagem: "Publicar a prestação de contas tornará o balancete visível para todos os moradores. Confirmar?",
    rotulo: "Publicar",
    tone: "primary",
    sucesso: "Período publicado com sucesso.",
    erro: "Erro ao publicar período.",
    executar: () => financeiroApi.publicarPeriodo(selectedPeriodoId.value),
  },
  reabrir: {
    titulo: "Reabrir período de prestação",
    mensagem: "Deseja reabrir este período para edição?",
    rotulo: "Reabrir",
    tone: "warning",
    sucesso: "Período reaberto com sucesso.",
    erro: "Erro ao reabrir período.",
    executar: () => financeiroApi.reabrirPeriodo(selectedPeriodoId.value),
  },
}

const acaoAtual = computed(() => acoes[actionType.value] || null)

function requestAction(type) {
  if (!acoes[type]) return
  actionType.value = type
  showActionConfirm.value = true
}

async function confirmAction() {
  const acao = acaoAtual.value
  if (!acao || actionLoading.value) return
  actionLoading.value = true
  try {
    await acao.executar()
    toast.success(acao.sucesso)
    showActionConfirm.value = false
    await reloadAll()
  } catch (err) {
    console.error(`Erro na ação ${actionType.value}:`, err)
    toast.error(err.response?.data?.error || err.response?.data?.detail || acao.erro)
  } finally {
    actionLoading.value = false
  }
}

onMounted(async () => {
  await loadPeriodos()
  await loadData()
})
</script>
