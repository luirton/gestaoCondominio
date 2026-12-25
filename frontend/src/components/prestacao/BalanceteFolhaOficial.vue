<template>
  <article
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
                <td class="px-4 py-2 text-ink-primary">COTAS – (RECEBIMENTO EM ATRASO / ACORDO / OUTROS)</td>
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
              <template v-else-if="temSaldosLegados">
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
              <template v-else>
                <tr class="odd:bg-white even:bg-surface-subtle">
                  <td class="px-4 py-2 text-ink-primary">Nenhuma conta bancária vinculada a este período</td>
                  <td class="whitespace-nowrap px-4 py-2 text-right text-ink-primary tabular-nums-money">R$ {{ formatMoney(0) }}</td>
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

              <tr v-if="aluguelVagaAntecipada > 0" class="bg-white">
                <td class="px-4 py-2 text-ink-primary">
                  ALUGUEL DE VAGAS ANTECIPADAS{{ qtdAluguelVagaAntecipada > 0 ? ` (${qtdAluguelVagaAntecipada} UN.)` : '' }} (+)
                </td>
                <td class="whitespace-nowrap px-4 py-2 text-right font-semibold text-teal-700 tabular-nums-money">R$ {{ formatMoney(aluguelVagaAntecipada) }}</td>
              </tr>

              <tr v-if="cotasAntecipadas > 0" class="bg-white">
                <td class="px-4 py-2 text-ink-primary">
                  COTAS ANTECIPADAS{{ qtdCotasAntecipadas > 0 ? ` (${qtdCotasAntecipadas} UN.)` : '' }} (+)
                </td>
                <td class="whitespace-nowrap px-4 py-2 text-right font-semibold text-teal-700 tabular-nums-money">R$ {{ formatMoney(cotasAntecipadas) }}</td>
              </tr>

              <tr class="border-t border-slate-400 bg-slate-200 font-bold text-ink-primary">
                <td class="px-4 py-2">
                  TOTAL DO SALDO BANCÁRIO CONCILIADO EM {{ formatDate(currentPeriodo.data_saldo_bancario || currentPeriodo.data_fim_prestacao) }}
                </td>
                <td class="whitespace-nowrap px-4 py-2 text-right tabular-nums-money">R$ {{ formatMoney(saldoBancarioConciliado) }}</td>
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
</template>

<script setup>
import { computed } from "vue"

const props = defineProps({
  currentPeriodo: { type: Object, required: true },
  totais: { type: Object, required: true },
  despesasFixas: { type: Array, default: () => [] },
  despesasVariaveis: { type: Array, default: () => [] },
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

const receitasExtrasSemCdb = computed(() => props.totais.total_receitas_extras_sem_cdb ?? props.totais.total_receitas_extras ?? 0)
const rendimentoCdb = computed(() => props.totais.total_rendimento_cdb ?? 0)
const aluguelVagaAntecipada = computed(() => Number(props.totais?.total_aluguel_vaga_antecipada || 0))
const cotasAntecipadas = computed(() => Number(props.totais?.total_cotas_antecipadas || 0))
const qtdAluguelVagaAntecipada = computed(() => Number(props.totais?.qtd_aluguel_vaga_antecipada || 0))
const qtdCotasAntecipadas = computed(() => Number(props.totais?.qtd_cotas_antecipadas || 0))
const saldoBancarioConciliado = computed(() => props.totais?.total_saldo_conciliado ?? props.totais?.saldo_mes ?? 0)
const temSaldosLegados = computed(() => {
  const t = props.totais || {}
  return [t.saldo_anterior_cc, t.saldo_anterior_aplicacao, t.saldo_anterior_porquinho].some(
    (v) => Number(v || 0) !== 0
  )
})
const notaConciliacao = computed(() => String(props.totais.observacao_diferenca || props.currentPeriodo?.observacao_diferenca || "").trim())

const situacaoInfo = computed(() => {
  const status = props.currentPeriodo?.status
  if (status === "ABERTO") return { texto: "EM ELABORAÇÃO", classe: "text-amber-700" }
  if (status === "FECHADO") return { texto: "FECHADO", classe: "text-brand-700" }
  if (status === "PUBLICADO") return { texto: "PUBLICADO OFICIAL", classe: "text-teal-700" }
  return { texto: status || "-", classe: "text-ink-muted" }
})

const assinaturaLocalData = computed(() => {
  const p = props.currentPeriodo
  if (!p) return ""
  const dataAssinatura = p.data_assinatura ? formatDate(p.data_assinatura) : new Date().toLocaleDateString("pt-BR")
  const cidadeUf = String(p.condominio_cidade_uf || "").trim()
  return cidadeUf ? `${cidadeUf}, ${dataAssinatura}` : dataAssinatura
})
</script>
