<template>
  <div class="space-y-6">
    <PageHeader title="Dashboard Financeiro" subtitle="Visão executiva de receitas, despesas, conciliação e fechamento mensal.">
      <template #actions>
        <div class="flex flex-wrap gap-2">
          <router-link v-if="periodoAtual" :to="`/prestacao/relatorio/${periodoAtual.periodo_id}`" class="inline-flex items-center justify-center gap-2 rounded-xl border border-transparent bg-white px-3.5 py-2 text-sm font-semibold text-brand-800 shadow-sm transition-colors hover:bg-blue-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white">Ver Prestação</router-link>
          <router-link v-if="periodoAtual" :to="`/prestacao/pagamentos/${periodoAtual.periodo_id}`" class="inline-flex items-center justify-center gap-2 rounded-xl border border-white/30 bg-shell-900/35 px-3.5 py-2 text-sm font-semibold text-white transition-colors hover:bg-shell-900/55 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white">Lançar Pagamentos</router-link>
          <router-link v-if="periodoAtual" :to="`/prestacao/despesas/${periodoAtual.periodo_id}`" class="inline-flex items-center justify-center gap-2 rounded-xl border border-white/30 bg-shell-900/35 px-3.5 py-2 text-sm font-semibold text-white transition-colors hover:bg-shell-900/55 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white">Lançar Despesas</router-link>
          <router-link to="/prestacao/periodos" class="inline-flex items-center justify-center gap-2 rounded-xl border border-white/30 bg-shell-900/35 px-3.5 py-2 text-sm font-semibold text-white transition-colors hover:bg-shell-900/55 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white">Períodos</router-link>
        </div>
      </template>
      <template #badge>
        <StatusBadge v-if="periodoAtual" :label="periodoAtual.status" :variant="statusVariant(periodoAtual.status)" />
      </template>
    </PageHeader>

    <EmptyErrorState v-if="loading" type="loading" title="Carregando dados financeiros…" />
    <EmptyErrorState v-else-if="error" type="error" title="Não foi possível carregar o dashboard" :description="error" action-label="Tentar novamente" @action="loadData" />
    <EmptyErrorState v-else-if="!periodoAtual" type="empty" title="Nenhum período de prestação cadastrado" description="Crie o primeiro período para iniciar o acompanhamento financeiro." />

    <div v-else class="space-y-6">
      <FinanceiroDashboardKpis
        :periodo-atual="periodoAtual"
        :spark-saldo="sparkSaldo"
        :spark-receitas="sparkReceitas"
        :spark-despesas="sparkDespesas"
        :progress="progress"
        :progress-label="progressLabel"
      />

      <section class="grid gap-6 xl:grid-cols-12">
        <FinanceiroEvolucaoChart :historico="historico" />
        <FinanceiroComposicaoCard :periodo-atual="periodoAtual" :progress="progress" />
      </section>

      <FinanceiroHistoricoAuditoria :historico="historico" :periodo-atual="periodoAtual" />
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from "vue"
import financeiroApi from "@/api/financeiro"
import PageHeader from "@/components/ui/PageHeader.vue"
import StatusBadge from "@/components/ui/StatusBadge.vue"
import EmptyErrorState from "@/components/ui/EmptyErrorState.vue"
import FinanceiroDashboardKpis from "@/components/prestacao/FinanceiroDashboardKpis.vue"
import FinanceiroEvolucaoChart from "@/components/prestacao/FinanceiroEvolucaoChart.vue"
import FinanceiroComposicaoCard from "@/components/prestacao/FinanceiroComposicaoCard.vue"
import FinanceiroHistoricoAuditoria from "@/components/prestacao/FinanceiroHistoricoAuditoria.vue"

const loading = ref(true)
const error = ref("")
const periodoAtual = ref(null)
const historico = ref([])

const statusVariant = (status) =>
  ({ PUBLICADO: "success", FECHADO: "info", ABERTO: "warning", Positivo: "success", Déficit: "danger" })[status] || "neutral"

const spark = (key) => historico.value.map((p) => Number(p[key] || 0))
const sparkSaldo = computed(() => spark("saldo_mes"))
const sparkReceitas = computed(() => spark("receitas"))
const sparkDespesas = computed(() => spark("despesas"))

const progress = computed(() => {
  const total = Number(periodoAtual.value?.cotas_total || 0)
  return total ? Math.round((Number(periodoAtual.value?.cotas_pagas || 0) / total) * 100) : 0
})
const progressLabel = computed(() => `${periodoAtual.value?.cotas_pagas || 0}/${periodoAtual.value?.cotas_total || 0} cotas`)

async function loadData() {
  loading.value = true
  error.value = ""
  try {
    const res = await financeiroApi.getDashboard()
    periodoAtual.value = res.data.periodo_atual
    historico.value = res.data.historico_grafico || []
  } catch (e) {
    console.error("Erro ao carregar dashboard financeiro:", e)
    error.value = "Verifique sua conexão e tente novamente."
  } finally {
    loading.value = false
  }
}

onMounted(loadData)
</script>
