<template>
  <div class="space-y-6">
    <PageHeader
      title="Configuração de Períodos"
      subtitle="Configuração de parâmetros de datas, saldos anteriores e bancários por conta e geração das cotas mensais."
    >
      <template #actions>
        <BaseButton v-if="authStore.canEdit" variant="on-banner" @click="openModal()">
          <template #icon-left><Plus class="h-4 w-4" aria-hidden="true" /></template>
          Novo Período
        </BaseButton>
      </template>
    </PageHeader>

    <TabelaPeriodos
      :periodos="periodos"
      :loading="loading"
      :error="loadError"
      :can-edit="authStore.canEdit"
      :is-superuser="Boolean(authStore.user?.is_superuser)"
      @editar="openModal"
      @excluir="excluirPeriodo"
      @gerar-cotas="gerarCotas"
      @retry="loadData"
    />

    <PeriodoFormModal
      v-model="showModal"
      v-model:seletor-mes-ano="seletorMesAno"
      :editing-id="editingId"
      :form="form"
      :condominios-list="condominiosList"
      :saldos-contas-form="saldosContasForm"
      :sindicos-ativos="sindicosAtivos"
      :loading-saldos-ant="loadingSaldosAnt"
      :saving="saving"
      :saving-conta="savingConta"
      :error-message="errorMessage"
      :conta-error="contaError"
      :can-create-conta="canCreateConta"
      :is-sub-sindico="isSubSindico"
      :contas-disponiveis="contasDisponiveis"
      :ultima-conta-removida="ultimaContaRemovida"
      :can-edit-periodo="canEditPeriodo"
      :total-contas-condominio="contasBancarias.length"
      @submit="savePeriodo"
      @condominio-change="onCondominioChange"
      @mes-ano-change="aplicarPreenchimentoAutomaticoDatas"
      @mes-referencia-change="onMesReferenciaChange"
      @carregar-saldos-anteriores="carregarSaldosPeriodoAnterior(true)"
      @sync-sindico="carregarSindicoAtivo"
      @select-sindico="selecionarSindicoAssinatura"
      @criar-conta="salvarNovaContaBancaria"
      @remover-conta="removerContaDoPeriodo"
      @desfazer-remocao-conta="desfazerRemocaoConta"
      @incluir-conta="incluirContaNoPeriodo"
      @incluir-todas-contas="incluirTodasContasNoPeriodo"
    />

    <ConfirmDialog
      v-model="confirmState.open"
      :title="confirmState.titulo"
      :message="confirmState.mensagem"
      :confirm-label="confirmState.rotulo"
      :tone="confirmState.tone"
      :loading="confirmState.loading"
      @confirm="confirmState.onConfirm"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue"
import { Plus } from "lucide-vue-next"
import financeiroApi from "@/api/financeiro"
import condominiosApi from "@/api/condominios"
import { useAuthStore } from "@/stores/auth"
import { useToast } from "@/composables/useToast"
import PageHeader from "@/components/ui/PageHeader.vue"
import BaseButton from "@/components/ui/BaseButton.vue"
import ConfirmDialog from "@/components/ui/ConfirmDialog.vue"
import TabelaPeriodos from "@/components/prestacao/TabelaPeriodos.vue"
import PeriodoFormModal from "@/components/prestacao/PeriodoFormModal.vue"

const authStore = useAuthStore()
const toast = useToast()

const loading = ref(true)
const loadError = ref("")
const periodos = ref([])
const condominiosList = ref([])
const showModal = ref(false)
const editingId = ref(null)
const saving = ref(false)
const errorMessage = ref("")

const seletorMesAno = ref("")
const contasBancarias = ref([])
const saldosContasForm = ref([])
const saldosContasModificados = ref(false)
const periodoOriginalTinhaContas = ref(false)
const contasRemovidasCache = ref({})
const ultimaContaRemovida = ref(null)
const ultimoMapaSaldosAnteriores = ref({})
const loadingSaldosAnt = ref(false)
const sindicosAtivos = ref([])

const savingConta = ref(false)
const contaError = ref("")

const canCreateConta = computed(() => authStore.isSindico)
const isSubSindico = computed(() => authStore.isSubSindico)
const contasDisponiveis = computed(() =>
  contasBancarias.value.filter(
    (c) =>
      c.ativo !== false &&
      !saldosContasForm.value.some((s) => Number(s.conta) === Number(c.id))
  )
)
const canEditPeriodo = computed(() => {
  if (!editingId.value) return authStore.canEdit
  return (
    authStore.canEdit &&
    (form.value.status === "ABERTO" || Boolean(authStore.user?.is_superuser))
  )
})

const confirmState = ref({
  open: false,
  titulo: "",
  mensagem: "",
  rotulo: "Confirmar",
  tone: "warning",
  loading: false,
  onConfirm: () => {},
})

const form = ref({
  condominio: null,
  mes_referencia: "",
  mes_referencia_rotulo: "",
  data_vencimento: "",
  mes_prox_vencimento: "",
  data_prox_vencimento: "",
  data_inicio_prestacao: "",
  data_fim_prestacao: "",
  valor_cota_padrao: 0,
  cota_extra: null,
  saldo_anterior_cc: 0,
  saldo_anterior_aplicacao: 0,
  saldo_anterior_porquinho: 0,
  total_saldo_bancario: 0,
  data_saldo_bancario: "",
  sindico_nome: "",
  sindico_cpf: "",
  data_assinatura: "",
})

function formatMoney(val) {
  if (val === undefined || val === null || val === "") return "0,00"
  return Number(val).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

function onMesReferenciaChange() {
  if (!form.value.mes_referencia) return
  const parts = form.value.mes_referencia.split("-")
  if (parts.length >= 2) {
    const ano = parseInt(parts[0], 10)
    const mes = parseInt(parts[1], 10)
    const ultimoDia = new Date(ano, mes, 0).getDate()
    form.value.data_assinatura = `${ano}-${String(mes).padStart(2, "0")}-${String(ultimoDia).padStart(2, "0")}`
  }
}

function aplicarPreenchimentoAutomaticoDatas() {
  if (!seletorMesAno.value) return
  const [anoStr, mesStr] = seletorMesAno.value.split("-")
  const ano = parseInt(anoStr, 10)
  const mes = parseInt(mesStr, 10) // 1 a 12

  const nomesMeses = [
    "JANEIRO", "FEVEREIRO", "MARÇO", "ABRIL", "MAIO", "JUNHO",
    "JULHO", "AGOSTO", "SETEMBRO", "OUTUBRO", "NOVEMBRO", "DEZEMBRO"
  ]

  const nomeMesAtual = nomesMeses[mes - 1]
  const ultimoDia = new Date(ano, mes, 0).getDate()

  // 1. Rótulo: SETEMBRO/2026
  form.value.mes_referencia_rotulo = `${nomeMesAtual}/${ano}`

  // 2. Mês de referência: último dia do mês
  form.value.mes_referencia = `${ano}-${String(mes).padStart(2, "0")}-${String(ultimoDia).padStart(2, "0")}`

  // 3. Início e fim da prestação: 1º e último dia do mês
  form.value.data_inicio_prestacao = `${ano}-${String(mes).padStart(2, "0")}-01`
  form.value.data_fim_prestacao = `${ano}-${String(mes).padStart(2, "0")}-${String(ultimoDia).padStart(2, "0")}`
  form.value.data_saldo_bancario = `${ano}-${String(mes).padStart(2, "0")}-${String(ultimoDia).padStart(2, "0")}`

  // 4. Data de vencimento da cota: dia 05 do mês seguinte
  const proxMesIndex = mes % 12 // 0 a 11
  const proxAno = mes === 12 ? ano + 1 : ano
  const nomeProxMes = nomesMeses[proxMesIndex]

  form.value.data_vencimento = `${proxAno}-${String(proxMesIndex + 1).padStart(2, "0")}-05`
  form.value.mes_prox_vencimento = nomeProxMes

  // Próximo vencimento: dia 05 do 2º mês seguinte
  const proxProxMesIndex = (mes + 1) % 12
  const proxProxAno = mes >= 11 ? ano + 1 : ano
  form.value.data_prox_vencimento = `${proxProxAno}-${String(proxProxMesIndex + 1).padStart(2, "0")}-05`

  // Data da assinatura: sempre o último dia do mês de referência
  form.value.data_assinatura = `${ano}-${String(mes).padStart(2, "0")}-${String(ultimoDia).padStart(2, "0")}`

  // Sempre carrega os saldos da prestação anterior se for um novo período
  if (!editingId.value) {
    carregarSaldosPeriodoAnterior(false)
  }
}

async function carregarSaldosPeriodoAnterior(notificar = false) {
  const condId = form.value.condominio || localStorage.getItem("active_condominio_id")
  if (!condId) return
  loadingSaldosAnt.value = true
  try {
    const res = await financeiroApi.getSaldosPeriodoAnterior({
      condominio: condId,
      mes_referencia: form.value.data_inicio_prestacao || form.value.mes_referencia || seletorMesAno.value,
    })
    if (res.data?.encontrado && res.data.saldos_contas) {
      const mapaSaldosAnt = {}
      for (const sc of res.data.saldos_contas) {
        mapaSaldosAnt[sc.conta] = Number(sc.saldo_final) || 0
      }
      ultimoMapaSaldosAnteriores.value = { ...mapaSaldosAnt }
      for (const item of saldosContasForm.value) {
        if (mapaSaldosAnt[item.conta] !== undefined) {
          item.saldo_anterior = mapaSaldosAnt[item.conta]
        }
      }
      if (res.data.saldo_anterior_cc !== undefined) {
        form.value.saldo_anterior_cc = Number(res.data.saldo_anterior_cc) || 0
      }
      if (res.data.saldo_anterior_aplicacao !== undefined) {
        form.value.saldo_anterior_aplicacao = Number(res.data.saldo_anterior_aplicacao) || 0
      }
      if (res.data.saldo_anterior_porquinho !== undefined) {
        form.value.saldo_anterior_porquinho = Number(res.data.saldo_anterior_porquinho) || 0
      }
      if (notificar) {
        toast.success(`Saldos finais da prestação anterior (${res.data.periodo_anterior_rotulo}) carregados com sucesso!`)
      }
    } else if (notificar) {
      toast.warning("Nenhuma prestação anterior localizada para este condomínio.")
    }
  } catch (err) {
    console.error("Erro ao carregar saldos da prestação anterior:", err)
    if (notificar) toast.error("Erro ao carregar saldos da prestação anterior.")
  } finally {
    loadingSaldosAnt.value = false
  }
}

async function onCondominioChange() {
  await carregarContasBancarias(form.value.condominio)
  inicializarSaldosContasForm(editingId.value ? form.value : null)
  await carregarSindicoAtivo()
  if (!editingId.value) {
    await carregarSaldosPeriodoAnterior(false)
  }
}

function selecionarSindicoAssinatura(mandatoId) {
  const escolhido = sindicosAtivos.value.find((s) => String(s.id) === String(mandatoId))
  if (escolhido) {
    form.value.sindico_nome = escolhido.nome
    form.value.sindico_cpf = escolhido.cpf || ""
  }
}

async function carregarSindicoAtivo() {
  const condId = form.value.condominio || localStorage.getItem("active_condominio_id")
  if (!condId) return
  try {
    const res = await financeiroApi.getSindicoAtivo(condId)
    sindicosAtivos.value = res.data?.sindicos || []
    if (res.data?.nome) {
      form.value.sindico_nome = res.data.nome
      form.value.sindico_cpf = res.data.cpf || ""
    }
  } catch (err) {
    console.error("Erro ao buscar síndico ativo:", err)
  }
}

async function carregarContasBancarias(condId) {
  try {
    const res = await financeiroApi.getContasBancarias({ condominio: condId })
    contasBancarias.value = res.data.results || res.data
  } catch (err) {
    console.error("Erro ao carregar contas bancárias:", err)
  }
}

function inicializarSaldosContasForm(periodo = null) {
  saldosContasModificados.value = false
  contasRemovidasCache.value = {}
  ultimaContaRemovida.value = null
  ultimoMapaSaldosAnteriores.value = {}

  if (periodo != null) {
    const saldosExistentes = Array.isArray(periodo.saldos_contas) ? periodo.saldos_contas : []
    saldosContasForm.value = saldosExistentes.map((sc) => {
      const contaId = sc.conta ?? sc.conta_id
      const conta = contasBancarias.value.find((c) => Number(c.id) === Number(contaId))
      return {
        conta: contaId,
        conta_id: contaId,
        banco_nome: conta?.banco_nome || sc.conta_banco || "",
        descricao: conta?.descricao || sc.conta_descricao || "",
        tipo_display: conta?.tipo_display || sc.conta_tipo_display || "",
        agencia: conta?.agencia ?? sc.conta_agencia ?? "",
        conta_num: conta?.conta ?? sc.conta_numero ?? "",
        saldo_anterior: Number(sc.saldo_anterior) || 0,
        saldo_final: Number(sc.saldo_final) || 0,
      }
    })
    periodoOriginalTinhaContas.value = saldosContasForm.value.length > 0
    return
  }

  saldosContasForm.value = contasBancarias.value
    .filter((c) => c.ativo !== false)
    .map((c) => ({
      conta: c.id,
      conta_id: c.id,
      banco_nome: c.banco_nome,
      descricao: c.descricao,
      tipo_display: c.tipo_display,
      agencia: c.agencia,
      conta_num: c.conta,
      saldo_anterior: 0,
      saldo_final: 0,
    }))
  periodoOriginalTinhaContas.value = false
}

function montarContaDeSaldos(conta, contaId) {
  const cacheKey = String(contaId)
  const emCache = contasRemovidasCache.value[cacheKey]
  return {
    conta: contaId,
    conta_id: contaId,
    banco_nome: conta.banco_nome || "",
    descricao: conta.descricao || "",
    tipo_display: conta.tipo_display || "",
    agencia: conta.agencia || "",
    conta_num: conta.conta || "",
    saldo_anterior: emCache
      ? Number(emCache.item.saldo_anterior) || 0
      : Number(ultimoMapaSaldosAnteriores.value[cacheKey] ?? 0) || 0,
    saldo_final: emCache ? Number(emCache.item.saldo_final) || 0 : 0,
  }
}

function removerContaDoPeriodo(contaId) {
  if (!canEditPeriodo.value) return
  const index = saldosContasForm.value.findIndex((s) => Number(s.conta) === Number(contaId))
  if (index === -1) return
  const item = saldosContasForm.value[index]
  contasRemovidasCache.value[String(contaId)] = { item: { ...item }, index }
  ultimaContaRemovida.value = { ...item, index }
  saldosContasForm.value.splice(index, 1)
  saldosContasModificados.value = true
}

function desfazerRemocaoConta() {
  if (!canEditPeriodo.value) return
  const ultima = ultimaContaRemovida.value
  if (!ultima) return
  const { index, ...item } = ultima
  const posicao = Math.min(Math.max(Number(index) || 0, 0), saldosContasForm.value.length)
  saldosContasForm.value.splice(posicao, 0, { ...item })
  delete contasRemovidasCache.value[String(item.conta)]
  ultimaContaRemovida.value = null
  saldosContasModificados.value = true
}

function incluirContaNoPeriodo(contaId) {
  if (!canEditPeriodo.value) return
  const conta = contasBancarias.value.find((c) => Number(c.id) === Number(contaId))
  if (!conta) return
  if (saldosContasForm.value.some((s) => Number(s.conta) === Number(conta.id))) {
    delete contasRemovidasCache.value[String(contaId)]
    if (
      ultimaContaRemovida.value &&
      Number(ultimaContaRemovida.value.conta) === Number(contaId)
    ) {
      ultimaContaRemovida.value = null
    }
    return
  }
  saldosContasForm.value.push(montarContaDeSaldos(conta, conta.id))
  delete contasRemovidasCache.value[String(contaId)]
  if (
    ultimaContaRemovida.value &&
    Number(ultimaContaRemovida.value.conta) === Number(contaId)
  ) {
    ultimaContaRemovida.value = null
  }
  saldosContasModificados.value = true
}

function incluirTodasContasNoPeriodo() {
  if (!canEditPeriodo.value) return
  const disponiveis = contasDisponiveis.value.slice()
  for (const conta of disponiveis) {
    incluirContaNoPeriodo(conta.id)
  }
}

async function loadData() {
  loading.value = true
  loadError.value = ""
  try {
    const res = await financeiroApi.getPeriodos()
    periodos.value = res.data.results || res.data
  } catch (err) {
    console.error("Erro ao carregar períodos:", err)
    loadError.value = err.response?.data?.detail || err.response?.data?.error || "Não foi possível carregar os períodos de prestação."
  } finally {
    loading.value = false
  }
}

async function openModal(periodo = null) {
  if (!periodo && !authStore.canEdit) return
  errorMessage.value = ""
  let activeCondId = localStorage.getItem("active_condominio_id")
  if (!activeCondId && periodos.value.length > 0) {
    activeCondId = periodos.value[0].condominio
  }
  const condId = periodo?.condominio || activeCondId || 1

  await carregarContasBancarias(condId)

  if (periodo) {
    editingId.value = periodo.id
    form.value = { ...periodo }
    if (periodo.mes_referencia) {
      seletorMesAno.value = periodo.mes_referencia.substring(0, 7)
    }
    inicializarSaldosContasForm(periodo)
    try {
      const resSind = await financeiroApi.getSindicoAtivo(condId)
      sindicosAtivos.value = resSind.data?.sindicos || []
    } catch (_) {
      sindicosAtivos.value = []
    }
  } else {
    editingId.value = null

    // Projeta o próximo mês com base nos períodos existentes para evitar duplicidade
    let proximoMesAno = new Date().toISOString().substring(0, 7)
    if (periodos.value.length > 0) {
      const datasFim = periodos.value
        .map(p => p.data_fim_prestacao)
        .filter(Boolean)
        .sort()
      if (datasFim.length > 0) {
        const ultDataStr = datasFim[datasFim.length - 1] // ex: '2026-10-31'
        const [anoU, mesU] = ultDataStr.split("-").map(Number)
        const proxMes = mesU === 12 ? 1 : mesU + 1
        const proxAno = mesU === 12 ? anoU + 1 : anoU
        proximoMesAno = `${proxAno}-${String(proxMes).padStart(2, "0")}`
      }
    }
    seletorMesAno.value = proximoMesAno

    form.value = {
      condominio: condId,
      mes_referencia: "",
      mes_referencia_rotulo: "",
      data_vencimento: "",
      mes_prox_vencimento: "",
      data_prox_vencimento: "",
      data_inicio_prestacao: "",
      data_fim_prestacao: "",
      valor_cota_padrao: 0,
      cota_extra: null,
      saldo_anterior_cc: 0,
      saldo_anterior_aplicacao: 0,
      saldo_anterior_porquinho: 0,
      total_saldo_bancario: 0,
      data_saldo_bancario: "",
      sindico_nome: "",
      sindico_cpf: "",
      data_assinatura: "",
    }

    aplicarPreenchimentoAutomaticoDatas()
    await carregarSindicoAtivo()
    inicializarSaldosContasForm(null)
    await carregarSaldosPeriodoAnterior(false)
  }
  showModal.value = true
}

async function salvarNovaContaBancaria(payloadConta) {
  if (!canEditPeriodo.value) return
  savingConta.value = true
  contaError.value = ""
  try {
    const condId = payloadConta?.condominio || form.value.condominio || 1
    const res = await financeiroApi.createContaBancaria({
      ...payloadConta,
      condominio: condId,
    })
    await carregarContasBancarias(condId)
    // Adiciona nova linha ao formulário de saldos
    saldosContasForm.value.push({
      conta: res.data.id,
      conta_id: res.data.id,
      banco_nome: res.data.banco_nome,
      descricao: res.data.descricao,
      tipo_display: res.data.tipo_display,
      agencia: res.data.agencia,
      conta_num: res.data.conta,
      saldo_anterior: 0,
      saldo_final: 0,
    })
    saldosContasModificados.value = true
    toast.success("Conta bancária cadastrada com sucesso.")
  } catch (err) {
    console.error("Erro ao cadastrar conta bancária:", err)
    contaError.value = err.response?.data?.detail || err.response?.data?.error || "Erro ao cadastrar conta bancária."
    toast.error(contaError.value)
  } finally {
    savingConta.value = false
  }
}

const totalSaldoFinalCalculado = computed(() => {
  return saldosContasForm.value.reduce((acc, item) => acc + (Number(item.saldo_final) || 0), 0)
})

async function savePeriodo() {
  if (!canEditPeriodo.value) return
  saving.value = true
  errorMessage.value = ""

  // Prepara payload com master-detail saldos_contas arredondando para 2 casas decimais
  const semSaldosContas = saldosContasForm.value.length === 0
  const omitirSaldosLegados =
    Boolean(editingId.value) &&
    !periodoOriginalTinhaContas.value &&
    !saldosContasModificados.value &&
    semSaldosContas
  const { saldos_contas: _saldosIgnorados, ...formBase } = form.value
  const payload = {
    ...formBase,
    valor_cota_padrao: Number(Number(form.value.valor_cota_padrao || 0).toFixed(2)),
    cota_extra: form.value.cota_extra != null && form.value.cota_extra > 0 ? Number(Number(form.value.cota_extra).toFixed(2)) : null,
  }

  if (!omitirSaldosLegados) {
    payload.saldos_contas = saldosContasForm.value.map(s => ({
      conta: s.conta,
      saldo_anterior: Number(Number(s.saldo_anterior || 0).toFixed(2)),
      saldo_final: Number(Number(s.saldo_final || 0).toFixed(2)),
    }))
    if (semSaldosContas) {
      payload.saldo_anterior_cc = 0
      payload.saldo_anterior_aplicacao = 0
      payload.saldo_anterior_porquinho = 0
      payload.total_saldo_bancario = 0
    } else {
      payload.total_saldo_bancario = Number(Number(totalSaldoFinalCalculado.value || 0).toFixed(2))
    }
  }

  try {
    if (editingId.value) {
      await financeiroApi.updatePeriodo(editingId.value, payload)
    } else {
      await financeiroApi.createPeriodo(payload)
    }
    showModal.value = false
    await loadData()
  } catch (err) {
    const data = err.response?.data
    if (typeof data === "object") {
      const msgs = []
      for (const [k, v] of Object.entries(data)) {
        const vStr = typeof v === "object" ? JSON.stringify(v) : String(v)
        if (
          vStr.includes("unique_periodo_por_condominio") ||
          vStr.includes("set único") ||
          vStr.includes("data_inicio_prestacao, data_fim_prestacao")
        ) {
          msgs.push("Já existe uma prestação de contas cadastrada para este condomínio no mesmo mês/intervalo de datas. Selecione outro mês no calendário ou edite o período já existente.")
        } else {
          msgs.push(`${k === "non_field_errors" ? "Aviso" : k}: ${vStr}`)
        }
      }
      errorMessage.value = msgs.join(" | ")
    } else {
      errorMessage.value = "Erro ao salvar período."
    }
  } finally {
    saving.value = false
  }
}

function excluirPeriodo(periodo) {
  if (!authStore.canEdit) return
  if (periodo.status === "PUBLICADO") {
    toast.warning("Este período está com status PUBLICADO. Para excluí-lo, reabra-o primeiro na tela de Prestação.")
    return
  }
  confirmState.value = {
    open: true,
    titulo: "Excluir período de prestação",
    mensagem: `Atenção: Deseja realmente excluir o período de prestação "${periodo.mes_referencia_rotulo}"?\n\nTodas as cotas geradas, despesas e saldos vinculados a este período serão excluídos permanentemente.`,
    rotulo: "Excluir",
    tone: "danger",
    loading: false,
    onConfirm: async () => {
      confirmState.value.loading = true
      try {
        await financeiroApi.deletePeriodo(periodo.id)
        toast.success("Período de prestação de contas excluído com sucesso.")
        confirmState.value.open = false
        await loadData()
      } catch (err) {
        toast.error(err.response?.data?.error || err.response?.data?.detail || "Erro ao excluir período.")
      } finally {
        confirmState.value.loading = false
      }
    },
  }
}

function gerarCotas(periodo) {
  if (!authStore.canEdit) return
  const valorExibir = formatMoney(periodo.valor_cota_total || periodo.valor_cota_padrao)
  confirmState.value = {
    open: true,
    titulo: "Gerar cotas do período",
    mensagem: `Deseja gerar as cotas de R$ ${valorExibir} para todas as unidades ativas? (Titulares com mandatos isentos receberão status ISENTO)`,
    rotulo: "Gerar Cotas",
    tone: "primary",
    loading: false,
    onConfirm: async () => {
      confirmState.value.loading = true
      try {
        const res = await financeiroApi.gerarCotas(periodo.id)
        toast.success(res.data.message || "Cotas geradas com sucesso.")
        confirmState.value.open = false
        await loadData()
      } catch (err) {
        toast.error(err.response?.data?.error || "Erro ao gerar cotas.")
      } finally {
        confirmState.value.loading = false
      }
    },
  }
}

onMounted(async () => {
  try {
    condominiosList.value = await condominiosApi.listAll()
  } catch (e) {
    console.error("Erro ao buscar condominios:", e)
  }
  await loadData()
})
</script>
