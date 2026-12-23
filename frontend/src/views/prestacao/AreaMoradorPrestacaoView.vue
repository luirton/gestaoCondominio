<template>
  <div class="space-y-6">
    <PageHeader
      variant="clean"
      title="Prestações de Contas Publicadas"
      subtitle="Transparência condominial e acesso aos balancetes oficiais publicados pela administração."
    />

    <AreaMoradorPrestacaoEstados
      :loading="loading"
      :load-error="loadError"
      :is-empty="prestacoesPublicadas.length === 0"
      @retry="loadData"
    />

    <section
      v-if="!loading && !loadError && prestacoesPublicadas.length > 0"
      class="overflow-hidden rounded-2xl border border-surface-border bg-white shadow-card"
      aria-labelledby="prestacoes-publicadas-titulo"
    >
      <AreaMoradorPrestacaoHeader
        v-model:selected-id="selectedPrestacaoId"
        :prestacoes="prestacoesPublicadas"
      />

      <div v-if="currentPrestacao" class="space-y-6 p-4 sm:p-6">
        <AreaMoradorPrestacaoSpotlight
          :prestacao="currentPrestacao"
          :downloading="downloadingId === currentPrestacao.id"
          @ver-relatorio="verRelatorio"
          @baixar-pdf="downloadPdf"
        />

        <AreaMoradorPrestacaoKpis
          :prestacao="currentPrestacao"
          :percentual-cotas-pagas="percentualCotasPagas"
          :cotas-resumo="cotasResumo"
        />
      </div>

      <AreaMoradorPrestacaoTabela
        :prestacoes="prestacoesPublicadas"
        :selected-id="selectedPrestacaoId"
        :downloading-id="downloadingId"
        @selecionar="selectedPrestacaoId = $event"
        @ver-relatorio="verRelatorio"
        @baixar-pdf="downloadPdf"
      />
    </section>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue"
import { useRouter } from "vue-router"
import financeiroApi from "@/api/financeiro"
import { useToast } from "@/composables/useToast"
import PageHeader from "@/components/ui/PageHeader.vue"
import AreaMoradorPrestacaoEstados from "@/components/prestacao/AreaMoradorPrestacaoEstados.vue"
import AreaMoradorPrestacaoHeader from "@/components/prestacao/AreaMoradorPrestacaoHeader.vue"
import AreaMoradorPrestacaoSpotlight from "@/components/prestacao/AreaMoradorPrestacaoSpotlight.vue"
import AreaMoradorPrestacaoKpis from "@/components/prestacao/AreaMoradorPrestacaoKpis.vue"
import AreaMoradorPrestacaoTabela from "@/components/prestacao/AreaMoradorPrestacaoTabela.vue"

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
      setTimeout(() => URL.revokeObjectURL(url), 10000)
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
