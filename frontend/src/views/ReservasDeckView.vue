<template>
  <div class="space-y-6">
    <!-- Cabeçalho Principal -->
    <PageHeader
      variant="banner"
      :title="`Calendário de Reserva • ${espacoSelecionado?.nome || 'Deck'}`"
      :subtitle="espacoSelecionado?.descricao || 'Consulte a disponibilidade em tempo real, realize reservas, reagende ou cancele conforme as regras do condomínio.'"
    >
      <template #badge>
        <span class="rounded-full border border-white/20 bg-white/15 px-2.5 py-0.5 text-xs font-semibold text-blue-100">
          Áreas de Lazer &amp; Convivência
        </span>
        <span
          v-if="isGestor"
          class="rounded-full border border-amber-400/30 bg-amber-500/20 px-2.5 py-0.5 text-xs font-semibold text-amber-200"
        >
          Controle Geral (Síndico / Subsíndico)
        </span>
      </template>

      <template #actions>
        <div class="flex flex-wrap items-center gap-2.5">
          <!-- Seletor de espaço caso o condomínio tenha mais de um -->
          <div v-if="espacos.length > 1" class="min-w-[180px]">
            <label for="reservas-espaco-select" class="sr-only">Espaço reservável</label>
            <select
              id="reservas-espaco-select"
              v-model="espacoSelecionadoId"
              aria-label="Espaço reservável"
              class="w-full rounded-xl border border-white/25 bg-white px-3 py-2 text-xs font-semibold text-ink-primary focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
              @change="recarregarTudo"
            >
              <option v-for="e in espacos" :key="e.id" :value="e.id">
                {{ e.nome }}
              </option>
            </select>
          </div>

          <BaseButton v-if="podeReservar" variant="primary" @click="abrirModalNovaReserva()">
            <template #icon-left><CalendarPlus class="h-4 w-4" aria-hidden="true" /></template>
            Nova Reserva
          </BaseButton>

          <BaseButton v-if="isGestor" variant="secondary" @click="abrirModalBloqueio()">
            <template #icon-left><Lock class="h-4 w-4" aria-hidden="true" /></template>
            Bloquear Data
          </BaseButton>

          <BaseButton v-if="isGestor" variant="secondary" @click="abrirModalRegras()">
            <template #icon-left><Settings class="h-4 w-4" aria-hidden="true" /></template>
            Regras do Espaço
          </BaseButton>
        </div>
      </template>
    </PageHeader>

    <!-- Resumo rápido de regras do espaço ativo -->
    <div
      v-if="espacoSelecionado"
      class="grid grid-cols-2 gap-2.5 rounded-2xl border border-surface-border bg-surface-card p-4 text-xs shadow-card sm:grid-cols-3 lg:grid-cols-6"
    >
      <div class="rounded-xl bg-surface-subtle px-3 py-2">
        <span class="block text-[10px] uppercase tracking-wider text-ink-muted">Capacidade</span>
        <strong class="text-ink-primary">{{ espacoSelecionado.capacidade_pessoas }} pessoas</strong>
      </div>
      <div class="rounded-xl bg-surface-subtle px-3 py-2">
        <span class="block text-[10px] uppercase tracking-wider text-ink-muted">Taxa de Uso</span>
        <strong class="tabular-nums-money text-ink-primary">
          {{ Number(espacoSelecionado.taxa_reserva) > 0 ? formatarMoeda(espacoSelecionado.taxa_reserva) : "Gratuito" }}
        </strong>
      </div>
      <div class="rounded-xl bg-surface-subtle px-3 py-2">
        <span class="block text-[10px] uppercase tracking-wider text-ink-muted">Antecedência</span>
        <strong class="tabular-nums-money text-ink-primary">
          {{ espacoSelecionado.antecedencia_minima_dias }}d a {{ espacoSelecionado.antecedencia_maxima_dias }}d
        </strong>
      </div>
      <div class="rounded-xl bg-surface-subtle px-3 py-2">
        <span class="block text-[10px] uppercase tracking-wider text-ink-muted">Prazo Reagendar/Cancelar</span>
        <strong class="text-ink-primary">Até {{ espacoSelecionado.prazo_cancelamento_dias }} dia(s) antes</strong>
      </div>
      <div class="rounded-xl bg-surface-subtle px-3 py-2">
        <span class="block text-[10px] uppercase tracking-wider text-ink-muted">Limite Mensal</span>
        <strong class="tabular-nums-money text-ink-primary">
          {{ espacoSelecionado.limite_reservas_mes_unidade > 0 ? `${espacoSelecionado.limite_reservas_mes_unidade} por unidade` : "Sem limite" }}
        </strong>
      </div>
      <div class="rounded-xl bg-surface-subtle px-3 py-2">
        <span class="block text-[10px] uppercase tracking-wider text-ink-muted">Confirmação</span>
        <strong class="text-ink-primary">
          {{ espacoSelecionado.exigir_aprovacao ? "Aprovação do Síndico" : "Automática na Hora" }}
        </strong>
      </div>
    </div>

    <!-- Aviso de Reservas Pendentes de Aprovação (Síndico / Subsíndico) -->
    <div
      v-if="isGestor && reservasPendentes.length > 0"
      class="space-y-3 rounded-2xl border border-amber-200 bg-amber-50 p-4 shadow-sm"
    >
      <h3 class="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-amber-900">
        <Clock class="h-4 w-4" aria-hidden="true" />
        Solicitações Pendentes de Aprovação ({{ reservasPendentes.length }})
      </h3>

      <div class="grid grid-cols-1 gap-3 md:grid-cols-2">
        <div
          v-for="p in reservasPendentes"
          :key="p.id"
          class="flex flex-col justify-between gap-3 rounded-xl border border-amber-200 bg-white p-3.5 text-xs sm:flex-row sm:items-center"
        >
          <div class="min-w-0">
            <p class="font-bold tabular-nums-money text-ink-primary">
              {{ formatarDataBR(p.data_reserva) }} • {{ p.unidade_identificador }}
              <span v-if="p.espaco_nome" class="font-normal text-ink-muted">({{ p.espaco_nome }})</span>
            </p>
            <p class="mt-0.5 text-ink-body">
              Responsável: <strong>{{ p.responsavel_nome || "Morador" }}</strong>
              <span v-if="p.titulo_evento"> • {{ p.titulo_evento }}</span>
            </p>
          </div>

          <div class="flex shrink-0 flex-wrap items-center gap-2">
            <StatusBadge label="Pendente" variant="warning" :show-dot="false" />
            <BaseButton variant="primary" size="xs" @click="aprovarReserva(p)">
              <template #icon-left><Check class="h-3.5 w-3.5" aria-hidden="true" /></template>
              Aprovar
            </BaseButton>
            <BaseButton
              variant="ghost"
              size="xs"
              class="text-rose-700 hover:bg-rose-50 hover:text-rose-800"
              @click="abrirModalCancelar(p, 'recusar')"
            >
              Recusar
            </BaseButton>
          </div>
        </div>
      </div>
    </div>

    <!-- Calendário mensal + painel lateral -->
    <CalendarioMensal
      :titulo-mes="tituloMesAtual"
      :dias-calendario="diasCalendario"
      :dia-selecionado-iso="diaSelecionadoIso"
      :carregando="carregando"
      :is-gestor="isGestor"
      :permite-turnos="Boolean(espacoSelecionado?.permite_turnos)"
      :reservas-dia="reservasDiaSelecionado"
      :bloqueios-dia="bloqueiosDiaSelecionado"
      :minhas-reservas-ativas="minhasReservasAtivas"
      :pode-reservar-no-dia="podeReservarNoDiaSelecionado"
      @mudar-mes="mudarMes"
      @ir-hoje="irParaHoje"
      @selecionar-dia="selecionarDia"
      @nova-reserva="abrirModalNovaReserva"
      @ver-detalhes="abrirDetalhesReserva"
      @aprovar="aprovarReserva"
      @reagendar="abrirModalReagendar"
      @cancelar="abrirModalCancelar"
      @remover-bloqueio="removerBloqueio"
    />

    <!-- Lista / agenda responsiva -->
    <ListaReservasAgenda
      v-model:filtro-status="filtroStatusTabela"
      :reservas="reservasFiltradasTabela"
      :is-gestor="isGestor"
      :is-equipe-leitura="isEquipeLeitura"
      :carregando="carregando"
      @ver-detalhes="abrirDetalhesReserva"
      @aprovar="aprovarReserva"
      @reagendar="abrirModalReagendar"
      @cancelar="abrirModalCancelar"
    />

    <!-- Modais -->
    <NovaReservaModal
      v-model="modalNova.aberto"
      :espaco="espacoSelecionado"
      :unidades-disponiveis="unidadesDisponiveisSelect"
      :form="modalNova.form"
      :is-gestor="isGestor"
      :salvando="salvando"
      :erro="modalNova.erro"
      @submit="salvarNovaReserva"
    />

    <ReagendarReservaModal
      v-model="modalReagendar.aberto"
      :reserva="modalReagendar.reserva"
      :permite-turnos="Boolean(espacoSelecionado?.permite_turnos)"
      v-model:nova-data="modalReagendar.nova_data"
      v-model:turno="modalReagendar.turno"
      v-model:motivo="modalReagendar.motivo"
      :salvando="salvando"
      :erro="modalReagendar.erro"
      @submit="confirmarReagendamento"
    />

    <DetalhesReservaModal
      v-model="modalCancelar.aberto"
      :reserva="modalCancelar.reserva"
      :modo="modalCancelar.modo"
      v-model:motivo="modalCancelar.motivo"
      :is-gestor="isGestor"
      :salvando="salvando"
      :erro="modalCancelar.erro"
      @confirmar-cancelamento="confirmarCancelamentoOuRecusa"
      @aprovar="aprovarReserva"
      @reagendar="reagendarDaDetalhes"
      @mudar-modo="modalCancelar.modo = $event"
    />

    <BloqueioDataModal
      v-model="modalBloqueio.aberto"
      :permite-turnos="Boolean(espacoSelecionado?.permite_turnos)"
      v-model:data-bloqueio="modalBloqueio.data_bloqueio"
      v-model:turno="modalBloqueio.turno"
      v-model:motivo="modalBloqueio.motivo"
      :salvando="salvando"
      :erro="modalBloqueio.erro"
      @submit="salvarBloqueio"
    />

    <RegrasEspacoModal
      v-model="modalRegras.aberto"
      :form="modalRegras.form"
      :criando-novo="modalRegras.criandoNovo"
      :salvando="salvando"
      :erro="modalRegras.erro"
      @submit="salvarRegrasEspaco"
      @iniciar-novo-espaco="criarNovoEspacoAdicional"
    />
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from "vue"
import { CalendarPlus, Check, Clock, Lock, Settings } from "lucide-vue-next"
import { useAuthStore } from "@/stores/auth"
import authApi from "@/api/auth"
import unidadesApi from "@/api/unidades"
import reservasApi from "@/api/reservas"
import { extractResults } from "@/api/pagination"
import { useToast } from "@/composables/useToast"
import PageHeader from "@/components/ui/PageHeader.vue"
import BaseButton from "@/components/ui/BaseButton.vue"
import StatusBadge from "@/components/ui/StatusBadge.vue"
import CalendarioMensal from "@/components/reservas/CalendarioMensal.vue"
import ListaReservasAgenda from "@/components/reservas/ListaReservasAgenda.vue"
import NovaReservaModal from "@/components/reservas/NovaReservaModal.vue"
import ReagendarReservaModal from "@/components/reservas/ReagendarReservaModal.vue"
import DetalhesReservaModal from "@/components/reservas/DetalhesReservaModal.vue"
import BloqueioDataModal from "@/components/reservas/BloqueioDataModal.vue"
import RegrasEspacoModal from "@/components/reservas/RegrasEspacoModal.vue"

const authStore = useAuthStore()
const toast = useToast()

const hojeDate = new Date()
const pad2 = (n) => String(n).padStart(2, "0")
const toIsoDate = (d) => `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`
const hojeIso = toIsoDate(hojeDate)

const anoAtual = ref(hojeDate.getFullYear())
const mesAtual = ref(hojeDate.getMonth()) // 0-11
const diaSelecionadoIso = ref(hojeIso)

const carregando = ref(false)
const salvando = ref(false)

const espacos = ref([])
const espacoSelecionadoId = ref(null)
const reservasMes = ref([])
const minhasReservasFuturas = ref([])
const bloqueiosMes = ref([])
const todasUnidadesCondominio = ref([])
const minhasUnidades = ref([])

const filtroStatusTabela = ref("ATIVAS")

const isGestor = computed(() => {
  if (authStore.user?.is_superuser) return true
  return ["SINDICO", "SUBSINDICO"].includes(authStore.currentRole)
})

const isEquipeLeitura = computed(() => {
  return ["CONSELHEIRO", "FUNCIONARIO"].includes(authStore.currentRole)
})

const podeReservar = computed(() => {
  if (isGestor.value) return true
  return ["CONDOMINO", "INQUILINO"].includes(authStore.currentRole) && minhasUnidades.value.length > 0
})

const espacoSelecionado = computed(() => {
  return espacos.value.find((e) => e.id === espacoSelecionadoId.value) || espacos.value[0] || null
})

const mesQueryParam = computed(() => `${anoAtual.value}-${pad2(mesAtual.value + 1)}`)

const tituloMesAtual = computed(() => {
  const dataRef = new Date(anoAtual.value, mesAtual.value, 1)
  return dataRef.toLocaleDateString("pt-BR", { month: "long", year: "numeric" })
})

const unidadesDisponiveisSelect = computed(() => {
  if (isGestor.value) {
    return todasUnidadesCondominio.value
  }
  return minhasUnidades.value
})

// Montagem das 42 células do calendário mensal
const diasCalendario = computed(() => {
  const primeiroDiaMes = new Date(anoAtual.value, mesAtual.value, 1)
  const ultimoDiaMes = new Date(anoAtual.value, mesAtual.value + 1, 0)
  const diaSemanaInicio = primeiroDiaMes.getDay() // 0 = Domingo
  const totalDiasMes = ultimoDiaMes.getDate()

  const mapaReservas = {}
  for (const r of reservasMes.value) {
    if (!["CONFIRMADA", "PENDENTE"].includes(r.status)) continue
    if (!mapaReservas[r.data_reserva]) mapaReservas[r.data_reserva] = []
    mapaReservas[r.data_reserva].push(r)
  }

  const mapaBloqueios = {}
  for (const b of bloqueiosMes.value) {
    if (!mapaBloqueios[b.data_bloqueio]) mapaBloqueios[b.data_bloqueio] = []
    mapaBloqueios[b.data_bloqueio].push(b)
  }

  const celulas = []

  // Dias do mês anterior para completar a primeira semana
  const ultimoDiaMesAnterior = new Date(anoAtual.value, mesAtual.value, 0).getDate()
  for (let i = diaSemanaInicio - 1; i >= 0; i--) {
    const d = new Date(anoAtual.value, mesAtual.value - 1, ultimoDiaMesAnterior - i)
    const iso = toIsoDate(d)
    celulas.push({
      chave: `prev-${iso}`,
      iso,
      dia: d.getDate(),
      mesAtual: false,
      ehHoje: iso === hojeIso,
      passado: iso < hojeIso,
      interativo: false,
      reservasAtivas: [],
      bloqueios: [],
    })
  }

  // Dias do mês atual
  for (let dia = 1; dia <= totalDiasMes; dia++) {
    const d = new Date(anoAtual.value, mesAtual.value, dia)
    const iso = toIsoDate(d)
    celulas.push({
      chave: `cur-${iso}`,
      iso,
      dia,
      mesAtual: true,
      ehHoje: iso === hojeIso,
      passado: iso < hojeIso,
      interativo: true,
      reservasAtivas: mapaReservas[iso] || [],
      bloqueios: mapaBloqueios[iso] || [],
    })
  }

  // Dias do próximo mês até fechar múltiplo de 7
  const restante = (7 - (celulas.length % 7)) % 7
  for (let dia = 1; dia <= restante; dia++) {
    const d = new Date(anoAtual.value, mesAtual.value + 1, dia)
    const iso = toIsoDate(d)
    celulas.push({
      chave: `next-${iso}`,
      iso,
      dia,
      mesAtual: false,
      ehHoje: iso === hojeIso,
      passado: iso < hojeIso,
      interativo: false,
      reservasAtivas: [],
      bloqueios: [],
    })
  }

  return celulas
})

const reservasDiaSelecionado = computed(() => {
  if (!diaSelecionadoIso.value) return []
  return reservasMes.value.filter(
    (r) => r.data_reserva === diaSelecionadoIso.value && ["CONFIRMADA", "PENDENTE"].includes(r.status)
  )
})

const bloqueiosDiaSelecionado = computed(() => {
  if (!diaSelecionadoIso.value) return []
  return bloqueiosMes.value.filter((b) => b.data_bloqueio === diaSelecionadoIso.value)
})

const podeReservarNoDiaSelecionado = computed(() => {
  if (!podeReservar.value || !diaSelecionadoIso.value) return false
  if (diaSelecionadoIso.value < hojeIso && !isGestor.value) return false
  // Verifica se há bloqueio de dia inteiro
  if (bloqueiosDiaSelecionado.value.some((b) => b.turno === "DIA_INTEIRO" || !espacoSelecionado.value?.permite_turnos)) {
    return false
  }
  if (!espacoSelecionado.value?.permite_turnos) {
    return reservasDiaSelecionado.value.length === 0
  }
  if (reservasDiaSelecionado.value.some((r) => r.turno === "DIA_INTEIRO")) return false
  return reservasDiaSelecionado.value.length < 2
})

const reservasPendentes = computed(() => {
  return reservasMes.value.filter((r) => r.status === "PENDENTE")
})

const minhasReservasAtivas = computed(() => {
  return minhasReservasFuturas.value.filter(
    (r) => ["CONFIRMADA", "PENDENTE"].includes(r.status) && r.data_reserva >= hojeIso
  )
})

const reservasFiltradasTabela = computed(() => {
  if (filtroStatusTabela.value === "MINHAS") {
    return reservasMes.value.filter((r) => r.minha_reserva)
  }
  if (filtroStatusTabela.value === "ATIVAS") {
    return reservasMes.value.filter((r) => ["CONFIRMADA", "PENDENTE"].includes(r.status))
  }
  return reservasMes.value
})

// Modais State
const modalNova = reactive({
  aberto: false,
  erro: "",
  form: {
    unidade: "",
    data_reserva: "",
    turno: "DIA_INTEIRO",
    titulo_evento: "",
    quantidade_convidados: 0,
    observacoes: "",
    aceitou_termo: true,
  },
})

const modalReagendar = reactive({
  aberto: false,
  erro: "",
  reserva: null,
  nova_data: "",
  turno: "DIA_INTEIRO",
  motivo: "",
})

const modalCancelar = reactive({
  aberto: false,
  erro: "",
  modo: "detalhes",
  reserva: null,
  motivo: "",
})

const modalBloqueio = reactive({
  aberto: false,
  erro: "",
  data_bloqueio: "",
  turno: "DIA_INTEIRO",
  motivo: "Manutenção / Limpeza",
})

const modalRegras = reactive({
  aberto: false,
  erro: "",
  criandoNovo: false,
  form: {
    nome: "",
    descricao: "",
    capacidade_pessoas: 40,
    taxa_reserva: 0,
    antecedencia_minima_dias: 1,
    antecedencia_maxima_dias: 90,
    prazo_cancelamento_dias: 2,
    limite_reservas_mes_unidade: 2,
    exigir_aprovacao: false,
    bloquear_inadimplentes: true,
    permite_turnos: false,
    termo_uso: "",
  },
})

// Utilitários de Formatação e Erro
const formatarDataBR = (iso) => {
  if (!iso) return ""
  const [y, m, d] = String(iso).split("-")
  return `${d}/${m}/${y}`
}

const formatarMoeda = (val) => {
  return Number(val || 0).toLocaleString("pt-BR", { style: "currency", currency: "BRL" })
}

const extrairMensagemErro = (err) => {
  const data = err.response?.data
  if (!data) return "Não foi possível concluir a operação. Tente novamente."
  if (typeof data === "string") return data
  if (data.detail) return data.detail
  return Object.entries(data)
    .map(([, val]) => (Array.isArray(val) ? val.join(" ") : String(val)))
    .join(" | ")
}

const mostrarFeedback = (mensagem, tipo = "sucesso") => {
  if (tipo === "erro") toast.error(mensagem)
  else if (tipo === "aviso") toast.warning(mensagem)
  else toast.success(mensagem)
}

// Carregamento de Dados
const carregarEspacosEUnidades = async () => {
  try {
    const [resEspacos, resMe] = await Promise.all([
      reservasApi.listEspacos(),
      authApi.getMe(),
    ])
    espacos.value = extractResults(resEspacos.data)
    if (espacos.value.length > 0 && !espacoSelecionadoId.value) {
      espacoSelecionadoId.value = espacos.value[0].id
    }

    const vinculos = resMe.data?.unidades_vinculadas || []
    const condAtivo = String(authStore.activeCondominioId || "")
    minhasUnidades.value = vinculos
      .filter((v) => !condAtivo || String(v.condominio_id) === condAtivo)
      .map((v) => ({
        id: v.unidade_id,
        identificador: v.identificador,
        bloco_torre: v.bloco || "",
      }))

    if (isGestor.value) {
      todasUnidadesCondominio.value = await unidadesApi.listAll()
    }
  } catch (err) {
    console.error("Erro ao carregar espaços/unidades:", err)
  }
}

const carregarCalendarioMes = async () => {
  if (!espacoSelecionadoId.value) return
  carregando.value = true
  try {
    const params = {
      espaco: espacoSelecionadoId.value,
      mes: mesQueryParam.value,
    }
    const [resReservas, resBloqueios, resMinhas] = await Promise.all([
      reservasApi.listReservas(params),
      reservasApi.listBloqueios(params),
      reservasApi.listReservas({ minhas: "1", ativas: "1" }),
    ])
    reservasMes.value = extractResults(resReservas.data)
    bloqueiosMes.value = extractResults(resBloqueios.data)
    minhasReservasFuturas.value = extractResults(resMinhas.data)
  } catch (err) {
    console.error("Erro ao carregar calendário:", err)
  } finally {
    carregando.value = false
  }
}

const recarregarTudo = async () => {
  await carregarCalendarioMes()
}

// Navegação do Calendário
const mudarMes = (delta) => {
  const novaData = new Date(anoAtual.value, mesAtual.value + delta, 1)
  anoAtual.value = novaData.getFullYear()
  mesAtual.value = novaData.getMonth()
  diaSelecionadoIso.value = toIsoDate(novaData)
  carregarCalendarioMes()
}

const irParaHoje = () => {
  anoAtual.value = hojeDate.getFullYear()
  mesAtual.value = hojeDate.getMonth()
  diaSelecionadoIso.value = hojeIso
  carregarCalendarioMes()
}

const selecionarDia = (iso) => {
  diaSelecionadoIso.value = iso
}

// Ações de Reserva
const abrirModalNovaReserva = (dataIso = null) => {
  modalNova.erro = ""
  const padraoUnidade = unidadesDisponiveisSelect.value[0]?.id || ""
  const amanha = new Date()
  amanha.setDate(amanha.getDate() + (espacoSelecionado.value?.antecedencia_minima_dias || 1))
  const dataSugerida = dataIso && dataIso >= hojeIso ? dataIso : toIsoDate(amanha)

  modalNova.form = {
    unidade: padraoUnidade,
    data_reserva: dataSugerida,
    turno: "DIA_INTEIRO",
    titulo_evento: "",
    quantidade_convidados: 0,
    observacoes: "",
    aceitou_termo: true,
  }
  modalNova.aberto = true
}

const salvarNovaReserva = async () => {
  modalNova.erro = ""
  salvando.value = true
  try {
    const res = await reservasApi.createReserva({
      espaco: espacoSelecionadoId.value,
      ...modalNova.form,
    })
    modalNova.aberto = false
    diaSelecionadoIso.value = res.data.data_reserva
    const [y, m] = res.data.data_reserva.split("-").map(Number)
    anoAtual.value = y
    mesAtual.value = m - 1
    await carregarCalendarioMes()
    mostrarFeedback(
      res.data.status === "PENDENTE"
        ? "Solicitação de reserva registrada! Aguardando aprovação da administração."
        : `Reserva confirmada com sucesso para ${formatarDataBR(res.data.data_reserva)}!`
    )
  } catch (err) {
    modalNova.erro = extrairMensagemErro(err)
  } finally {
    salvando.value = false
  }
}

const abrirModalReagendar = (reserva) => {
  modalReagendar.erro = ""
  modalReagendar.reserva = reserva
  modalReagendar.nova_data = reserva.data_reserva
  modalReagendar.turno = reserva.turno || "DIA_INTEIRO"
  modalReagendar.motivo = ""
  modalReagendar.aberto = true
}

const confirmarReagendamento = async () => {
  modalReagendar.erro = ""
  salvando.value = true
  try {
    const res = await reservasApi.reagendarReserva(modalReagendar.reserva.id, {
      nova_data: modalReagendar.nova_data,
      turno: modalReagendar.turno,
      motivo: modalReagendar.motivo,
    })
    modalReagendar.aberto = false
    diaSelecionadoIso.value = res.data.data_reserva
    const [y, m] = res.data.data_reserva.split("-").map(Number)
    anoAtual.value = y
    mesAtual.value = m - 1
    await carregarCalendarioMes()
    mostrarFeedback(`Reserva reagendada com sucesso para ${formatarDataBR(res.data.data_reserva)}!`)
  } catch (err) {
    modalReagendar.erro = extrairMensagemErro(err)
  } finally {
    salvando.value = false
  }
}

const abrirModalCancelar = (reserva, modo = "cancelar") => {
  modalCancelar.erro = ""
  modalCancelar.reserva = reserva
  modalCancelar.modo = modo
  modalCancelar.motivo = ""
  modalCancelar.aberto = true
}

const abrirDetalhesReserva = (reserva) => {
  abrirModalCancelar(reserva, "detalhes")
}

const reagendarDaDetalhes = (reserva) => {
  modalCancelar.aberto = false
  abrirModalReagendar(reserva)
}

const confirmarCancelamentoOuRecusa = async () => {
  modalCancelar.erro = ""
  salvando.value = true
  const endpoint = modalCancelar.modo === "recusar" ? "recusar" : "cancelar"
  try {
    await reservasApi.cancelarOuRecusarReserva(modalCancelar.reserva.id, endpoint, {
      motivo: modalCancelar.motivo,
    })
    modalCancelar.aberto = false
    await carregarCalendarioMes()
    mostrarFeedback(
      modalCancelar.modo === "recusar"
        ? "Solicitação recusada e data liberada no calendário."
        : "Reserva cancelada com sucesso. A data já está disponível no calendário."
    )
  } catch (err) {
    modalCancelar.erro = extrairMensagemErro(err)
  } finally {
    salvando.value = false
  }
}

const aprovarReserva = async (reserva) => {
  salvando.value = true
  try {
    await reservasApi.aprovarReserva(reserva.id)
    await carregarCalendarioMes()
    mostrarFeedback(`Reserva da unidade ${reserva.unidade_identificador} aprovada com sucesso!`)
    modalCancelar.aberto = false
  } catch (err) {
    mostrarFeedback(extrairMensagemErro(err), "erro")
  } finally {
    salvando.value = false
  }
}

// Bloqueio de Datas
const abrirModalBloqueio = () => {
  modalBloqueio.erro = ""
  modalBloqueio.data_bloqueio = diaSelecionadoIso.value || hojeIso
  modalBloqueio.turno = "DIA_INTEIRO"
  modalBloqueio.motivo = "Manutenção / Limpeza"
  modalBloqueio.aberto = true
}

const salvarBloqueio = async () => {
  modalBloqueio.erro = ""
  salvando.value = true
  try {
    await reservasApi.createBloqueio({
      espaco: espacoSelecionadoId.value,
      data_bloqueio: modalBloqueio.data_bloqueio,
      turno: modalBloqueio.turno,
      motivo: modalBloqueio.motivo,
    })
    modalBloqueio.aberto = false
    await carregarCalendarioMes()
    mostrarFeedback(`Data ${formatarDataBR(modalBloqueio.data_bloqueio)} bloqueada no calendário.`)
  } catch (err) {
    modalBloqueio.erro = extrairMensagemErro(err)
  } finally {
    salvando.value = false
  }
}

const removerBloqueio = async (bloqueio) => {
  try {
    await reservasApi.removeBloqueio(bloqueio.id)
    await carregarCalendarioMes()
    mostrarFeedback(`Bloqueio de ${formatarDataBR(bloqueio.data_bloqueio)} removido.`)
  } catch (err) {
    mostrarFeedback(extrairMensagemErro(err), "erro")
  }
}

// Regras do Espaço
const abrirModalRegras = () => {
  if (!espacoSelecionado.value) return
  modalRegras.erro = ""
  modalRegras.criandoNovo = false
  const e = espacoSelecionado.value
  modalRegras.form = {
    nome: e.nome,
    descricao: e.descricao || "",
    capacidade_pessoas: e.capacidade_pessoas,
    taxa_reserva: Number(e.taxa_reserva || 0),
    antecedencia_minima_dias: e.antecedencia_minima_dias,
    antecedencia_maxima_dias: e.antecedencia_maxima_dias,
    prazo_cancelamento_dias: e.prazo_cancelamento_dias,
    limite_reservas_mes_unidade: e.limite_reservas_mes_unidade,
    exigir_aprovacao: e.exigir_aprovacao,
    bloquear_inadimplentes: e.bloquear_inadimplentes,
    permite_turnos: e.permite_turnos,
    termo_uso: e.termo_uso || "",
  }
  modalRegras.aberto = true
}

const criarNovoEspacoAdicional = () => {
  modalRegras.erro = ""
  modalRegras.criandoNovo = true
  modalRegras.form = {
    nome: "Salão de Festas / Deck 2",
    descricao: "Espaço reservável para moradores.",
    capacidade_pessoas: 50,
    taxa_reserva: 0,
    antecedencia_minima_dias: 1,
    antecedencia_maxima_dias: 90,
    prazo_cancelamento_dias: 2,
    limite_reservas_mes_unidade: 2,
    exigir_aprovacao: false,
    bloquear_inadimplentes: true,
    permite_turnos: false,
    termo_uso: espacoSelecionado.value?.termo_uso || "",
  }
}

const salvarRegrasEspaco = async () => {
  modalRegras.erro = ""
  salvando.value = true
  try {
    if (modalRegras.criandoNovo) {
      const condId = espacoSelecionado.value?.condominio || Number(authStore.activeCondominioId)
      const res = await reservasApi.createEspaco({
        condominio: condId,
        ...modalRegras.form,
      })
      espacos.value.push(res.data)
      espacoSelecionadoId.value = res.data.id
      mostrarFeedback(`Novo espaço "${res.data.nome}" criado com sucesso!`)
    } else {
      const res = await reservasApi.updateEspaco(espacoSelecionado.value.id, modalRegras.form)
      const idx = espacos.value.findIndex((item) => item.id === res.data.id)
      if (idx !== -1) espacos.value[idx] = res.data
      mostrarFeedback("Regras do espaço atualizadas com sucesso!")
    }
    modalRegras.aberto = false
    await carregarCalendarioMes()
  } catch (err) {
    modalRegras.erro = extrairMensagemErro(err)
  } finally {
    salvando.value = false
  }
}

onMounted(async () => {
  await carregarEspacosEUnidades()
  await carregarCalendarioMes()
})
</script>
