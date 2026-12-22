<template>
  <div class="space-y-6">
    <PageHeader
      variant="clean"
      title="Prestações de Contas Publicadas"
      subtitle="Transparência condominial e acesso aos balancetes oficiais publicados pela administração."
    />

    <EmptyErrorState
      v-if="loading"
      type="loading"
      title="Carregando prestações publicadas..."
    />

    <EmptyErrorState
      v-else-if="loadError"
      type="error"
      title="Não foi possível carregar as prestações"
      :description="loadError"
      action-label="Tentar novamente"
      @action="loadData"
    />

    <EmptyErrorState
      v-else-if="prestacoesPublicadas.length === 0"
      type="empty"
      title="Nenhuma prestação publicada disponível"
      description="As prestações aparecerão aqui assim que forem fechadas e publicadas pela administração."
    />

    <section
      v-else
      class="overflow-hidden rounded-2xl border border-surface-border bg-white shadow-card"
      aria-labelledby="prestacoes-publicadas-titulo"
    >
      <!-- Top bar com seletor de Prestações Publicadas -->
      <div class="flex flex-col justify-between gap-4 border-b border-surface-border bg-surface-subtle/60 p-5 md:flex-row md:items-center">
        <div>
          <h2 id="prestacoes-publicadas-titulo" class="flex items-center gap-2 text-base font-bold text-ink-primary">
            <FileCheck2 class="h-5 w-5 shrink-0 text-brand-700" aria-hidden="true" />
            Balancetes e Prestações Oficiais Publicadas
          </h2>
          <p class="mt-0.5 text-xs text-ink-muted">
            Selecione o mês para visualizar o balancete aprovado e baixar o relatório assinado em PDF.
          </p>
        </div>

        <div class="flex w-full flex-col gap-1.5 sm:flex-row sm:items-center sm:gap-2 md:w-auto">
          <label for="morador-prestacao-select" class="whitespace-nowrap text-xs font-bold text-ink-body">
            Prestação Publicada:
          </label>
          <select
            id="morador-prestacao-select"
            v-model="selectedPrestacaoId"
            class="w-full rounded-xl border border-surface-border bg-white px-3.5 py-2 text-xs font-bold text-ink-primary shadow-sm focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600 sm:w-auto sm:min-w-[240px]"
          >
            <option v-for="p in prestacoesPublicadas" :key="p.id" :value="p.id">
              {{ p.mes_referencia_rotulo }} • {{ p.condominio_nome || 'Condomínio' }}
            </option>
          </select>
        </div>
      </div>

      <div v-if="currentPrestacao" class="space-y-6 p-4 sm:p-6">
        <!-- Spotlight da Prestação Selecionada -->
        <div class="flex flex-col gap-4 rounded-2xl border border-emerald-200 bg-emerald-50/40 p-5 md:flex-row md:items-center md:justify-between">
          <div class="flex items-start gap-4">
            <div class="grid h-12 w-12 shrink-0 place-items-center rounded-xl bg-shell-900 text-white shadow-sm">
              <FileText class="h-6 w-6" aria-hidden="true" />
            </div>
            <div class="min-w-0">
              <div class="flex flex-wrap items-center gap-2">
                <StatusBadge label="Publicado oficial" variant="success" />
                <span class="text-xs font-bold text-ink-body">{{ currentPrestacao.condominio_nome }}</span>
              </div>
              <h3 class="mt-1 text-xl font-extrabold text-ink-primary">
                Prestação de Contas • {{ currentPrestacao.mes_referencia_rotulo }}
              </h3>
              <p class="mt-0.5 text-xs text-ink-muted">
                Vigência: <strong class="font-semibold text-ink-body">{{ formatDate(currentPrestacao.data_inicio) }}</strong> a <strong class="font-semibold text-ink-body">{{ formatDate(currentPrestacao.data_fim) }}</strong> •
                Síndico Responsável: <strong class="font-semibold text-ink-body">{{ currentPrestacao.sindico_nome || "Administração do Condomínio" }}</strong>
              </p>
            </div>
          </div>

          <div class="flex flex-wrap items-center gap-2">
            <BaseButton variant="dark" size="sm" @click="verRelatorio(currentPrestacao)">
              Visualizar Balancete
              <template #icon-right>
                <ArrowRight class="h-4 w-4" aria-hidden="true" />
              </template>
            </BaseButton>
            <BaseButton
              variant="danger"
              size="sm"
              :loading="downloadingId === currentPrestacao.id"
              @click="downloadPdf(currentPrestacao)"
            >
              <template #icon-left>
                <FileDown class="h-4 w-4" aria-hidden="true" />
              </template>
              Baixar PDF Assinado
            </BaseButton>
          </div>
        </div>

        <!-- KPIs do Período Selecionado -->
        <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <KpiCard
            variant="hero"
            tone="accent"
            label="Saldo do Mês"
            :value="`R$ ${formatMoney(currentPrestacao.saldo_mes)}`"
            subtitle="Resultado operacional líquido"
          >
            <template #icon>
              <Wallet class="h-5 w-5" aria-hidden="true" />
            </template>
          </KpiCard>

          <KpiCard
            tone="success"
            label="Total Receitas"
            :value="`R$ ${formatMoney(currentPrestacao.total_receitas)}`"
            subtitle="Cotas + Receitas extras"
          >
            <template #icon>
              <TrendingUp class="h-5 w-5" aria-hidden="true" />
            </template>
          </KpiCard>

          <KpiCard
            tone="danger"
            label="Total Despesas"
            :value="`R$ ${formatMoney(currentPrestacao.total_despesas)}`"
            :subtitle="`Fixas: R$ ${formatMoney(currentPrestacao.total_despesas_fixas)} | Var.: R$ ${formatMoney(currentPrestacao.total_despesas_variaveis)}`"
          >
            <template #icon>
              <Receipt class="h-5 w-5" aria-hidden="true" />
            </template>
          </KpiCard>

          <KpiCard
            tone="brand"
            label="Cotas Pagas"
            :value="`${currentPrestacao.cotas_pagas ?? 0} / ${currentPrestacao.cotas_total ?? 0}`"
            :progress="percentualCotasPagas"
            :progress-label="`${percentualCotasPagas}%`"
            :subtitle="cotasResumo"
          >
            <template #icon>
              <CheckCircle2 class="h-5 w-5" aria-hidden="true" />
            </template>
          </KpiCard>
        </div>
      </div>

      <!-- Tabela com histórico de todas as prestações publicadas do condomínio -->
      <div class="border-t border-surface-border">
        <div class="border-b border-surface-border bg-surface-subtle px-4 py-3">
          <h3 class="text-xs font-bold uppercase tracking-wider text-ink-body">
            Histórico de Prestações Publicadas do Condomínio
          </h3>
        </div>

        <div class="overflow-x-auto">
          <table class="w-full border-collapse text-left text-xs">
            <caption class="sr-only">Histórico de prestações publicadas do condomínio</caption>
            <thead class="bg-surface-subtle uppercase text-ink-muted">
              <tr>
                <th scope="col" class="px-4 py-3 font-semibold">Referência</th>
                <th scope="col" class="px-4 py-3 font-semibold">Condomínio</th>
                <th scope="col" class="px-4 py-3 font-semibold">Vigência</th>
                <th scope="col" class="px-4 py-3 text-right font-semibold">Receitas (R$)</th>
                <th scope="col" class="px-4 py-3 text-right font-semibold">Despesas (R$)</th>
                <th scope="col" class="px-4 py-3 text-right font-semibold">Saldo Mês (R$)</th>
                <th scope="col" class="px-4 py-3 text-right font-semibold">Ações</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-surface-border">
              <tr
                v-for="p in prestacoesPublicadas"
                :key="p.id"
                class="transition-colors"
                :class="selectedPrestacaoId === p.id ? 'bg-brand-50/60' : 'hover:bg-surface-subtle/60'"
              >
                <td class="px-4 py-3 font-bold text-ink-primary">
                  {{ p.mes_referencia_rotulo }}
                </td>
                <td class="px-4 py-3 font-medium text-ink-body">
                  {{ p.condominio_nome }}
                </td>
                <td class="whitespace-nowrap px-4 py-3 text-ink-muted">
                  {{ formatDate(p.data_inicio) }} a {{ formatDate(p.data_fim) }}
                </td>
                <td class="px-4 py-3 text-right font-medium text-emerald-700 tabular-nums-money">
                  R$ {{ formatMoney(p.total_receitas) }}
                </td>
                <td class="px-4 py-3 text-right font-medium text-rose-700 tabular-nums-money">
                  R$ {{ formatMoney(p.total_despesas) }}
                </td>
                <td class="px-4 py-3 text-right font-bold text-blue-700 tabular-nums-money">
                  R$ {{ formatMoney(p.saldo_mes) }}
                </td>
                <td class="px-4 py-3">
                  <div class="flex flex-wrap items-center justify-end gap-1.5">
                    <StatusBadge v-if="selectedPrestacaoId === p.id" label="Selecionado" variant="info" />
                    <BaseButton v-else variant="ghost" size="xs" @click="selectedPrestacaoId = p.id">
                      Selecionar
                    </BaseButton>
                    <BaseButton variant="ghost" size="xs" @click="verRelatorio(p)">
                      Ver Detalhes
                    </BaseButton>
                    <BaseButton
                      variant="ghost"
                      size="xs"
                      :loading="downloadingId === p.id"
                      :aria-label="`Baixar PDF assinado da prestação ${p.mes_referencia_rotulo}`"
                      @click="downloadPdf(p)"
                    >
                      <template #icon-left>
                        <FileDown class="h-4 w-4" aria-hidden="true" />
                      </template>
                      PDF
                    </BaseButton>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue"
import { useRouter } from "vue-router"
import {
  ArrowRight,
  CheckCircle2,
  FileCheck2,
  FileDown,
  FileText,
  Receipt,
  TrendingUp,
  Wallet,
} from "lucide-vue-next"
import financeiroApi from "@/api/financeiro"
import { useToast } from "@/composables/useToast"
import PageHeader from "@/components/ui/PageHeader.vue"
import EmptyErrorState from "@/components/ui/EmptyErrorState.vue"
import StatusBadge from "@/components/ui/StatusBadge.vue"
import KpiCard from "@/components/ui/KpiCard.vue"
import BaseButton from "@/components/ui/BaseButton.vue"

const router = useRouter()
const toast = useToast()

const loading = ref(true)
const loadError = ref("")
const downloadingId = ref(null)
const prestacoesPublicadas = ref([])
const selectedPrestacaoId = ref(null)

const currentPrestacao = computed(() => {
  if (!selectedPrestacaoId.value) return prestacoesPublicadas.value[0] || null
  return prestacoesPublicadas.value.find(p => p.id === selectedPrestacaoId.value) || prestacoesPublicadas.value[0] || null
})

const percentualCotasPagas = computed(() => {
  const prestacao = currentPrestacao.value
  const total = Number(prestacao?.cotas_total) || 0
  const pagas = Number(prestacao?.cotas_pagas) || 0
  if (total <= 0) return 0
  return Math.min(100, Math.max(0, Math.round((pagas / total) * 100)))
})

const cotasResumo = computed(() => {
  const prestacao = currentPrestacao.value
  if (!prestacao) return ""
  return `Quitadas: ${prestacao.cotas_pagas ?? 0} | Pendentes: ${prestacao.cotas_pendentes ?? 0} | Isentas: ${prestacao.cotas_isentas ?? 0}`
})

function formatDate(val) {
  if (!val) return "-"
  const d = new Date(val + "T00:00:00")
  return d.toLocaleDateString("pt-BR")
}

function formatMoney(val) {
  if (val === undefined || val === null || val === "") return "0,00"
  return Number(val).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

function verRelatorio(prestacao) {
  if (!prestacao?.id) return
  router.push(`/prestacao/relatorio/${prestacao.id}`)
}

async function loadData() {
  loading.value = true
  loadError.value = ""
  try {
    const activeCondId = localStorage.getItem("active_condominio_id")
    const res = await financeiroApi.getAreaMorador(activeCondId ? { condominio: activeCondId } : {})
    prestacoesPublicadas.value = res.data.prestacoes_publicadas || []
    if (prestacoesPublicadas.value.length > 0) {
      selectedPrestacaoId.value = prestacoesPublicadas.value[0].id
    } else {
      selectedPrestacaoId.value = null
    }
  } catch (err) {
    console.error("Erro ao carregar área do morador:", err)
    prestacoesPublicadas.value = []
    selectedPrestacaoId.value = null
    loadError.value = err.response?.data?.detail || err.response?.data?.error || "Não foi possível carregar as prestações publicadas."
  } finally {
    loading.value = false
  }
}

async function downloadPdf(prestacao) {
  if (!prestacao?.id) return
  downloadingId.value = prestacao.id
  try {
    const res = await financeiroApi.exportarPdf(prestacao.id)
    const blob = new Blob([res.data], { type: "application/pdf" })
    const url = URL.createObjectURL(blob)
    const link = document.createElement("a")
    link.href = url
    link.download = `Prestacao_Contas_${(prestacao.mes_referencia_rotulo || 'periodo').replace('/', '_')}.pdf`
    document.body.appendChild(link)
    try {
      link.click()
    } finally {
      link.remove()
      setTimeout(() => URL.revokeObjectURL(url), 1000)
    }
  } catch (err) {
    console.error("Erro ao baixar PDF da prestação:", err)
    toast.error(err.response?.data?.detail || "Erro ao baixar PDF da prestação.")
  } finally {
    if (downloadingId.value === prestacao.id) downloadingId.value = null
  }
}

onMounted(() => {
  loadData()
})
</script>
