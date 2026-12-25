<template>
  <div class="space-y-6">
    <!-- Barra Superior de Controles (não imprime) -->
    <RelatorioPrestacaoHeader
      :periodos-disponiveis="periodosDisponiveis"
      :selected-periodo-id="selectedPeriodoId"
      :current-periodo="currentPeriodo"
      :status-info="statusInfo"
      :exporting-pdf="exportingPdf"
      :exporting-excel="exportingExcel"
      :pode-gerenciar="podeGerenciar"
      @update:selected-periodo-id="selectedPeriodoId = $event"
      @change="changePeriodo"
      @export-pdf="exportPdf"
      @export-excel="exportExcel"
      @enviar-email="abrirModalEnvioEmail"
      @acao="requestAction"
    />

    <!-- Estados -->
    <RelatorioPrestacaoEstados
      :loading="loading"
      :load-error="loadError"
      :current-periodo="currentPeriodo"
      :pode-gerenciar="podeGerenciar"
      @retry="reloadAll"
    />

    <!-- FOLHA OFICIAL (espelho do PDF) -->
    <BalanceteFolhaOficial
      v-if="!loading && !loadError && currentPeriodo"
      :current-periodo="currentPeriodo"
      :totais="totais"
      :despesas-fixas="despesasFixas"
      :despesas-variaveis="despesasVariaveis"
    />
    <!-- Modal de envio de e-mail aos condôminos -->
    <EnviarPrestacaoModal
      v-model="showEmailModal"
      :current-periodo="currentPeriodo"
      :email-meta="emailMeta"
      :email-preview="emailPreview"
      :loading-email-preview="loadingEmailPreview"
      :email-form="emailForm"
      :sending-email="sendingEmail"
      :exporting-pdf="exportingPdf"
      :email-result="emailResult"
      @export-pdf="exportPdf"
      @restaurar-padrao="restaurarTextoPadraoEmail"
      @submit="confirmarEnvioEmailCondominos"
      @close="fecharModalEnvioEmail"
    />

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
import { useAuthStore } from "@/stores/auth"
import financeiroApi from "@/api/financeiro"
import { useToast } from "@/composables/useToast"
import ConfirmDialog from "@/components/ui/ConfirmDialog.vue"
import BalanceteFolhaOficial from "@/components/prestacao/BalanceteFolhaOficial.vue"
import EnviarPrestacaoModal from "@/components/prestacao/EnviarPrestacaoModal.vue"
import RelatorioPrestacaoHeader from "@/components/prestacao/RelatorioPrestacaoHeader.vue"
import RelatorioPrestacaoEstados from "@/components/prestacao/RelatorioPrestacaoEstados.vue"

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
  total_aluguel_vaga_antecipada: 0,
  total_cotas_antecipadas: 0,
  total_antecipacoes: 0,
  qtd_aluguel_vaga_antecipada: 0,
  qtd_cotas_antecipadas: 0,
  total_saldo_conciliado: 0,
  total_saldo_bancario: 0,
  observacao_diferenca: "",
})

const despesasFixas = computed(() => despesas.value.filter(d => d.tipo === "FIXA"))
const despesasVariaveis = computed(() => despesas.value.filter(d => d.tipo === "VARIAVEL"))
const podeGerenciar = computed(() => Boolean(authStore.isSindico || authStore.isSubSindico))

const statusInfo = computed(() => {
  const status = currentPeriodo.value?.status
  if (status === "ABERTO") return { label: "Em elaboração", variant: "warning" }
  if (status === "FECHADO") return { label: "Fechado", variant: "info" }
  if (status === "PUBLICADO") return { label: "Publicado oficial", variant: "success" }
  return { label: status || "Sem status", variant: "neutral" }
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
    setTimeout(() => URL.revokeObjectURL(url), 10000)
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
