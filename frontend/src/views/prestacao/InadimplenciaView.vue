<template>
  <div class="space-y-6">
    <!-- Cabeçalho -->
    <PageHeader
      title="Gestão de Inadimplência & Cobrança"
      subtitle="Acompanhamento de débitos, emissão de avisos de cobrança em atraso e parâmetros financeiros."
    >
      <template #badge>
        <StatusBadge label="Inadimplência &amp; Cobrança" variant="info" />
      </template>

      <template #actions>
        <div class="flex flex-wrap items-center gap-2.5">
          <BaseButton v-if="authStore.canEdit" variant="on-banner" @click="abrirModalNovoDebito">
            <template #icon-left><Plus class="h-4 w-4" aria-hidden="true" /></template>
            Lançar Débito / Multa
          </BaseButton>

          <BaseButton
            v-if="devedoresFiltrados.length > 0"
            variant="on-banner-secondary"
            :loading="baixandoPdfLote"
            @click="baixarPdfLote()"
          >
            <template #icon-left><FileDown class="h-4 w-4" aria-hidden="true" /></template>
            {{ unidadesLoteSelecionadasIds.length > 0 ? `Baixar PDFs (${unidadesLoteSelecionadasIds.length})` : "Baixar Todos (PDF)" }}
          </BaseButton>

          <BaseButton
            v-if="devedoresFiltrados.length > 0"
            variant="on-banner-secondary"
            @click="abrirModalEmailLote"
          >
            <template #icon-left><Mail class="h-4 w-4" aria-hidden="true" /></template>
            {{ unidadesLoteSelecionadasIds.length > 0 ? `Enviar Avisos (${unidadesLoteSelecionadasIds.length})` : "Enviar Todos os Avisos" }}
          </BaseButton>

          <BaseButton variant="on-banner-secondary" @click="abrirModalParametros">
            <template #icon-left><Settings class="h-4 w-4" aria-hidden="true" /></template>
            Parâmetros de Cobrança
          </BaseButton>

          <BaseButton variant="on-banner-secondary" :loading="carregando" @click="carregarDados">
            <template #icon-left><RefreshCw class="h-4 w-4" aria-hidden="true" /></template>
            Atualizar
          </BaseButton>
        </div>
      </template>
    </PageHeader>

    <!-- Cards de resumo financeiro -->
    <InadimplenciaKpis :relatorio="relatorio" />

    <!-- Filtros e barra de ações -->
    <div class="flex flex-col items-center justify-between gap-4 rounded-xl border border-surface-border bg-surface-card p-4 shadow-card md:flex-row">
      <div class="flex w-full flex-col gap-3 sm:flex-row sm:items-center md:w-auto">
        <div class="relative w-full flex-1 sm:max-w-sm">
          <label for="inadimplencia-busca" class="sr-only">Buscar por unidade ou proprietário</label>
          <Search class="pointer-events-none absolute left-3 top-3 h-4 w-4 text-ink-muted" aria-hidden="true" />
          <input
            id="inadimplencia-busca"
            v-model="filtroTexto"
            type="text"
            placeholder="Buscar por unidade ou proprietário..."
            class="w-full rounded-lg border border-surface-border py-2 pl-9 pr-4 text-sm text-ink-primary placeholder:text-ink-subtle focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
          />
        </div>

        <div>
          <label for="inadimplencia-criticidade" class="sr-only">Filtrar por criticidade</label>
          <select
            id="inadimplencia-criticidade"
            v-model="filtroCriticidade"
            class="w-full rounded-lg border border-surface-border bg-white px-3 py-2 text-sm text-ink-body focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600 sm:w-auto"
          >
            <option value="TODOS">Todas as Unidades</option>
            <option value="AJUIZAMENTO">Sujeito a Ajuizamento (6+ parcelas)</option>
            <option value="ATE_3">Até 3 parcelas</option>
          </select>
        </div>
      </div>

      <div class="flex items-center gap-3 text-xs text-ink-muted">
        <span
          v-if="unidadesLoteSelecionadasIds.length > 0"
          class="rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-1 font-semibold text-emerald-700"
        >
          {{ unidadesLoteSelecionadasIds.length }} selecionada(s)
          <button
            aria-label="Limpar seleção de unidades"
            class="ml-1 font-bold text-emerald-900 hover:underline"
            @click="unidadesLoteSelecionadasIds = []"
          >
            <X class="inline h-3 w-3" aria-hidden="true" />
          </button>
        </span>
        <span>
          Mostrando <b>{{ devedoresFiltrados.length }}</b> de
          <b>{{ relatorio?.devedores?.length || 0 }}</b> inadimplentes
        </span>
      </div>
    </div>

    <!-- Tabela de inadimplentes -->
    <div class="overflow-hidden rounded-xl border border-surface-border bg-surface-card shadow-card">
      <div v-if="carregando" class="p-12 text-center text-ink-muted">
        <Loader2 class="mx-auto mb-2 h-8 w-8 animate-spin text-brand-600" aria-hidden="true" />
        Carregando dados de inadimplência...
      </div>

      <div v-else-if="devedoresFiltrados.length === 0" class="p-12 text-center">
        <CheckCircle2 class="mx-auto mb-3 h-12 w-12 text-emerald-500" aria-hidden="true" />
        <h2 class="text-base font-semibold text-ink-primary">Nenhum débito encontrado!</h2>
        <p class="mt-1 text-sm text-ink-muted">
          Todas as unidades estão em dia com suas cotas para os critérios selecionados.
        </p>
      </div>

      <div v-else class="overflow-x-auto">
        <table class="w-full border-collapse text-left text-sm">
          <caption class="sr-only">Unidades inadimplentes com débitos em atraso</caption>
          <thead>
            <tr class="border-b border-surface-border bg-surface-subtle text-xs font-semibold uppercase tracking-wider text-ink-body">
              <th scope="col" class="w-10 p-4 text-center">
                <input
                  type="checkbox"
                  :checked="todasUnidadesFiltradasSelecionadas"
                  aria-label="Selecionar todas as unidades listadas"
                  class="cursor-pointer rounded border-slate-300 text-emerald-600 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
                  @change="toggleSelecionarTodasUnidades"
                />
              </th>
              <th scope="col" class="p-4">Unidade</th>
              <th scope="col" class="p-4">Proprietário / Morador</th>
              <th scope="col" class="p-4 text-center">Qtd. Parcelas</th>
              <th scope="col" class="p-4 text-right">Taxa Principal</th>
              <th scope="col" class="p-4 text-right">Multas + Juros</th>
              <th scope="col" class="p-4 text-right">Total Devedor</th>
              <th scope="col" class="p-4 text-center">Ações</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-surface-border">
            <tr
              v-for="dev in devedoresFiltrados"
              :key="dev.unidade.id"
              class="transition-colors hover:bg-surface-subtle/80"
              :class="{
                'bg-rose-50/20': dev.sujeito_ajuizamento && !unidadesLoteSelecionadasIds.includes(dev.unidade.id),
                'bg-emerald-50/40': unidadesLoteSelecionadasIds.includes(dev.unidade.id),
              }"
            >
              <td class="p-4 text-center">
                <input
                  type="checkbox"
                  v-model="unidadesLoteSelecionadasIds"
                  :value="dev.unidade.id"
                  :aria-label="`Selecionar unidade ${dev.unidade.identificador}`"
                  class="cursor-pointer rounded border-slate-300 text-emerald-600 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
                />
              </td>
              <td class="p-4 font-bold text-ink-primary">
                <div class="flex items-center gap-2">
                  <span>{{ dev.unidade.identificador }}</span>
                  <StatusBadge
                    v-if="dev.sujeito_ajuizamento"
                    label="Ajuizamento"
                    variant="danger"
                    :show-dot="false"
                  />
                </div>
              </td>
              <td class="p-4">
                <div class="font-medium text-ink-primary">{{ dev.responsavel.nome }}</div>
                <div class="text-xs text-ink-muted">{{ dev.responsavel.email || "Sem e-mail cadastrado" }}</div>
                <div v-if="obterTelefoneDevedor(dev)" class="mt-0.5 flex items-center gap-1 text-xs font-medium text-emerald-700">
                  <Phone class="h-3 w-3" aria-hidden="true" />
                  {{ formatarTelefoneExibicao(obterTelefoneDevedor(dev)) }}
                </div>
                <div v-else class="mt-0.5 text-[11px] text-ink-muted">
                  Sem telefone p/ WhatsApp
                </div>
              </td>
              <td class="p-4 text-center font-semibold text-ink-body">
                <span
                  class="inline-block rounded-full px-2.5 py-1 text-xs font-semibold"
                  :class="dev.qtd_titulos >= 6 ? 'bg-rose-100 text-rose-800' : 'bg-amber-100 text-amber-800'"
                >
                  {{ dev.qtd_titulos }} cotas
                </span>
              </td>
              <td class="p-4 text-right font-medium tabular-nums-money text-ink-body">
                {{ formatMoeda(dev.totais.taxa) }}
              </td>
              <td class="p-4 text-right font-medium tabular-nums-money text-amber-700">
                {{ formatMoeda(dev.totais.multa + dev.totais.juros) }}
              </td>
              <td class="p-4 text-right text-base font-bold tabular-nums-money text-rose-700">
                {{ formatMoeda(dev.totais.total_geral) }}
              </td>
              <td class="p-4 text-center">
                <div class="flex items-center justify-center gap-2">
                  <BaseButton
                    variant="primary"
                    size="xs"
                    :disabled="!devedorPossuiWhatsAppValido(dev)"
                    :title="devedorPossuiWhatsAppValido(dev) ? `Enviar Aviso de Débito via WhatsApp para ${dev.responsavel.nome}` : 'Morador não possui telefone celular/WhatsApp válido cadastrado'"
                    @click="enviarWhatsAppInadimplencia(dev)"
                  >
                    <template #icon-left>
                      <Check v-if="whatsappAbertoPorUnidade[dev.unidade.id]" class="h-3.5 w-3.5" aria-hidden="true" />
                      <MessageCircle v-else class="h-3.5 w-3.5" aria-hidden="true" />
                    </template>
                    {{ whatsappAbertoPorUnidade[dev.unidade.id] ? "WhatsApp" : "Enviar WhatsApp" }}
                  </BaseButton>

                  <BaseButton
                    variant="ghost"
                    size="xs"
                    icon-only
                    aria-label="Visualizar espelho dos débitos"
                    title="Visualizar Espelho dos Débitos"
                    @click="abrirModalDetalhes(dev)"
                  >
                    <template #icon-left><Eye class="h-4 w-4" aria-hidden="true" /></template>
                  </BaseButton>

                  <BaseButton
                    variant="ghost"
                    size="xs"
                    icon-only
                    aria-label="Baixar aviso de débito em PDF"
                    title="Baixar Aviso de Débito em PDF"
                    :loading="baixandoPdfId === dev.unidade.id"
                    @click="baixarPdf(dev)"
                  >
                    <template #icon-left><FileText class="h-4 w-4" aria-hidden="true" /></template>
                  </BaseButton>

                  <BaseButton
                    variant="ghost"
                    size="xs"
                    icon-only
                    aria-label="Enviar cobrança por e-mail"
                    title="Enviar Cobrança por E-mail"
                    @click="abrirModalEmail(dev)"
                  >
                    <template #icon-left><Mail class="h-4 w-4" aria-hidden="true" /></template>
                  </BaseButton>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Modais -->
    <UnidadeDetalheModal
      v-model="modalDetalhesAberto"
      :unidade="unidadeSelecionada"
      :cotas-selecionadas-ids="cotasSelecionadasIds"
      :baixando-pdf="baixandoPdfId === unidadeSelecionada?.unidade?.id"
      :can-edit="Boolean(authStore.canEdit)"
      :pode-whats-app="devedorPossuiWhatsAppValido(unidadeSelecionada)"
      @update:cotas-selecionadas-ids="cotasSelecionadasIds = $event"
      @enviar-whatsapp="enviarWhatsAppInadimplencia"
      @baixar-pdf="baixarPdf"
      @baixar-individual="abrirModalBaixaIndividual"
      @baixar-lote="abrirModalBaixaLote"
      @excluir-avulso="excluirDebitoAvulso"
    />

    <BaixaCotaModal
      v-model="modalBaixaAberto"
      :unidade="unidadeSelecionada"
      :cotas="cotasParaBaixa"
      :form="formBaixa"
      :salvando="salvandoBaixa"
      @submit="confirmarBaixa"
      @comprovante-change="formBaixa.comprovante = $event"
    />

    <DebitoAvulsoModal
      v-model="modalNovoDebitoAberto"
      :unidades-disponiveis="unidadesDisponiveis"
      :form="formNovoDebito"
      :salvando="salvandoNovoDebito"
      :erro="erroNovoDebito"
      @submit="salvarNovoDebito"
    />

    <CobrancaEmailModal
      v-model="modalEmailAberto"
      :unidade="unidadeSelecionada"
      :form="formEmail"
      :boletos-anexos="boletosIndividuaisAnexos"
      :enviando="enviandoEmail"
      :erro="erroEnvio"
      @submit="dispararEmailCobranca"
      @restaurar-padrao="restaurarMensagemPadrao"
      @adicionar-boletos="onSelecionarBoletoIndividualArquivos"
      @remover-boleto="boletosIndividuaisAnexos.splice($event, 1)"
    />

    <CobrancaLoteModal
      v-model="modalEmailLoteAberto"
      :alvos="alvosLote"
      :alvos-com-email="alvosLoteComEmail"
      :alvos-sem-email="alvosLoteSemEmail"
      :form="formEmailLote"
      :qtd-boletos-casados="qtdBoletosLoteCasados"
      :enviando="enviandoEmailLote"
      :baixando-pdf-lote="baixandoPdfLote"
      :erro="erroEnvioLote"
      :resultado="resultadoEnvioLote"
      @submit="dispararEmailsLote"
      @inserir-variavel="inserirVariavelLote"
      @selecionar-pasta-boletos="onSelecionarPastaBoletosLoteArquivos"
      @limpar-boletos="boletosLotePorUnidadeId = {}"
      @baixar-pdfs-sem-email="baixarPdfLote"
    />

    <ParametrosCobrancaModal
      v-model="modalParametrosAberto"
      :historico="listaHistoricoParametros"
      :form="parametrosForm"
      :criar-nova-vigencia="criarNovaVigencia"
      :nova-data-inicio="novaDataInicio"
      :salvando="salvandoParametros"
      @update:criar-nova-vigencia="criarNovaVigencia = $event"
      @update:nova-data-inicio="novaDataInicio = $event"
      @submit="salvarParametros"
    />

    <ConfirmDialog
      v-model="modalExcluirAvulso.aberto"
      title="Excluir lançamento avulso"
      :message="mensagemExclusaoAvulso"
      confirm-label="Excluir"
      tone="danger"
      :loading="excluindoAvulso"
      @confirm="confirmarExclusaoAvulso"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue"
import {
  Check,
  CheckCircle2,
  Eye,
  FileDown,
  FileText,
  Loader2,
  Mail,
  MessageCircle,
  Phone,
  Plus,
  RefreshCw,
  Search,
  Settings,
  X,
} from "lucide-vue-next"
import unidadesApi from "@/api/unidades"
import { financeiroApi } from "@/api/financeiro"
import { useAuthStore } from "@/stores/auth"
import { useToast } from "@/composables/useToast"
import {
  normalizarTelefoneWhatsApp,
  formatarTelefoneExibicao,
  primeiroNome,
  montarUrlWaMe,
} from "@/utils/whatsapp"
import PageHeader from "@/components/ui/PageHeader.vue"
import BaseButton from "@/components/ui/BaseButton.vue"
import StatusBadge from "@/components/ui/StatusBadge.vue"
import ConfirmDialog from "@/components/ui/ConfirmDialog.vue"
import InadimplenciaKpis from "@/components/inadimplencia/InadimplenciaKpis.vue"
import UnidadeDetalheModal from "@/components/inadimplencia/UnidadeDetalheModal.vue"
import BaixaCotaModal from "@/components/inadimplencia/BaixaCotaModal.vue"
import DebitoAvulsoModal from "@/components/inadimplencia/DebitoAvulsoModal.vue"
import CobrancaEmailModal from "@/components/inadimplencia/CobrancaEmailModal.vue"
import CobrancaLoteModal from "@/components/inadimplencia/CobrancaLoteModal.vue"
import ParametrosCobrancaModal from "@/components/inadimplencia/ParametrosCobrancaModal.vue"

const authStore = useAuthStore()
const toast = useToast()

const relatorio = ref(null)
const whatsappAbertoPorUnidade = ref({})
const carregando = ref(false)
const filtroTexto = ref("")
const filtroCriticidade = ref("TODOS")

// Modais
const modalDetalhesAberto = ref(false)
const modalEmailAberto = ref(false)
const modalParametrosAberto = ref(false)
const modalBaixaAberto = ref(false)
const modalNovoDebitoAberto = ref(false)
const unidadeSelecionada = ref(null)

// Lançamento de Débito / Multa Avulsa
const unidadesDisponiveis = ref([])
const salvandoNovoDebito = ref(false)
const erroNovoDebito = ref("")
const formNovoDebito = ref({
  unidade: "",
  tipo_lancamento: "COTA",
  data_vencimento: "",
  valor_titulo: null,
  descricao: "",
  observacao: "",
})

const abrirModalNovoDebito = async () => {
  erroNovoDebito.value = ""
  formNovoDebito.value = {
    unidade: "",
    tipo_lancamento: "COTA",
    data_vencimento: "",
    valor_titulo: null,
    descricao: "",
    observacao: "",
  }
  modalNovoDebitoAberto.value = true
  if (unidadesDisponiveis.value.length === 0) {
    try {
      unidadesDisponiveis.value = await unidadesApi.listAll()
    } catch (e) {
      erroNovoDebito.value = "Não foi possível carregar a lista de unidades."
    }
  }
}

const salvarNovoDebito = async () => {
  const valorTitulo = formNovoDebito.value.valor_titulo
  if (!formNovoDebito.value.unidade || !formNovoDebito.value.data_vencimento) {
    erroNovoDebito.value = "Preencha unidade, data de vencimento e valor."
    return
  }
  if (valorTitulo == null || !Number.isFinite(Number(valorTitulo)) || Number(valorTitulo) <= 0) {
    erroNovoDebito.value = "Informe um valor maior que zero para o título."
    return
  }
  salvandoNovoDebito.value = true
  erroNovoDebito.value = ""
  try {
    const mesRef = `${formNovoDebito.value.data_vencimento.slice(0, 7)}-01`
    await financeiroApi.createCota({
      periodo: null,
      unidade: formNovoDebito.value.unidade,
      tipo_lancamento: formNovoDebito.value.tipo_lancamento,
      mes_referencia: mesRef,
      data_vencimento: formNovoDebito.value.data_vencimento,
      valor_titulo: Number(Number(valorTitulo).toFixed(2)),
      descricao: formNovoDebito.value.descricao?.trim() || "",
      observacao: formNovoDebito.value.observacao?.trim() || "",
      status: "PENDENTE",
    })
    modalNovoDebitoAberto.value = false
    toast.success("Débito avulso lançado com sucesso.")
    await carregarDados()
  } catch (e) {
    erroNovoDebito.value =
      e.response?.data?.detail ||
      e.response?.data?.error ||
      "Erro ao salvar lançamento avulso."
  } finally {
    salvandoNovoDebito.value = false
  }
}

// Exclusão de lançamento avulso (confirmação acessível)
const modalExcluirAvulso = ref({ aberto: false, item: null })
const excluindoAvulso = ref(false)

const mensagemExclusaoAvulso = computed(() => {
  const item = modalExcluirAvulso.value.item
  if (!item) return ""
  return `Deseja excluir o lançamento avulso "${item.periodo_rotulo || formatData(item.vencimento)}"?`
})

const excluirDebitoAvulso = (item) => {
  modalExcluirAvulso.value = { aberto: true, item }
}

const confirmarExclusaoAvulso = async () => {
  const item = modalExcluirAvulso.value.item
  if (!item) return
  excluindoAvulso.value = true
  try {
    await financeiroApi.deleteCota(item.cota_id)
    modalExcluirAvulso.value = { aberto: false, item: null }
    await carregarDados()
    if (unidadeSelecionada.value) {
      const atualizada = relatorio.value?.devedores?.find(
        (d) => d.unidade.id === unidadeSelecionada.value.unidade.id
      )
      if (atualizada) {
        unidadeSelecionada.value = atualizada
      } else {
        modalDetalhesAberto.value = false
        unidadeSelecionada.value = null
      }
    }
    toast.success("Lançamento avulso excluído.")
  } catch (e) {
    toast.error(e.response?.data?.detail || "Não foi possível excluir o lançamento.")
  } finally {
    excluindoAvulso.value = false
  }
}

// Baixa de Cotas em Atraso
const cotasSelecionadasIds = ref([])
const cotasParaBaixa = ref([])
const salvandoBaixa = ref(false)
const formBaixa = ref({
  data_pagamento: "",
  valor_pago: 0,
  observacao: "",
  comprovante: null,
})

// Envio de E-mail Individual
const formEmail = ref({
  destinatario: "",
  assunto: "",
  mensagem: "",
})
const enviandoEmail = ref(false)
const erroEnvio = ref("")
const boletosIndividuaisAnexos = ref([])
const boletosLotePorUnidadeId = ref({})

// Seleção e Envio de Avisos em Lote (Todos de uma só vez)
const unidadesLoteSelecionadasIds = ref([])
const modalEmailLoteAberto = ref(false)
const enviandoEmailLote = ref(false)
const baixandoPdfLote = ref(false)
const erroEnvioLote = ref("")
const resultadoEnvioLote = ref(null)
const formEmailLote = ref({
  assunto: "[{condominio}] Aviso de Débito em Atraso - {unidade}",
  mensagem: "",
})

// Parâmetros de Cobrança
const parametrosForm = ref({
  tipo_multa: "FIXO",
  valor_multa: 10.00,
  percentual_juros_dia: 0.0024,
  qtd_parcelas_ajuizamento: 6,
  email_cobranca: "",
  prazo_negociacao_info: "O PRAZO PARA NEGOCIAÇÃO OU RENEGOCIAÇÃO DE DÍVIDAS ENCERRA-SE NO FINAL DESTE MÊS.",
})
const salvandoParametros = ref(false)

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

const devedoresFiltrados = computed(() => {
  if (!relatorio.value?.devedores) return []
  return relatorio.value.devedores.filter((dev) => {
    // Filtro de texto
    const busca = filtroTexto.value.toLowerCase().trim()
    const matchTexto =
      !busca ||
      dev.unidade.identificador.toLowerCase().includes(busca) ||
      dev.responsavel.nome.toLowerCase().includes(busca)

    // Filtro de criticidade
    let matchCrit = true
    if (filtroCriticidade.value === "AJUIZAMENTO") {
      matchCrit = dev.sujeito_ajuizamento
    } else if (filtroCriticidade.value === "ATE_3") {
      matchCrit = dev.qtd_titulos <= 3
    }

    return matchTexto && matchCrit
  })
})

const baixandoPdfId = ref(null)

const todasUnidadesFiltradasSelecionadas = computed(() => {
  return (
    devedoresFiltrados.value.length > 0 &&
    devedoresFiltrados.value.every((d) => unidadesLoteSelecionadasIds.value.includes(d.unidade.id))
  )
})

const toggleSelecionarTodasUnidades = () => {
  if (todasUnidadesFiltradasSelecionadas.value) {
    const idsFiltrados = new Set(devedoresFiltrados.value.map((d) => d.unidade.id))
    unidadesLoteSelecionadasIds.value = unidadesLoteSelecionadasIds.value.filter((id) => !idsFiltrados.has(id))
  } else {
    const conjunto = new Set(unidadesLoteSelecionadasIds.value)
    devedoresFiltrados.value.forEach((d) => conjunto.add(d.unidade.id))
    unidadesLoteSelecionadasIds.value = Array.from(conjunto)
  }
}

const alvosLote = computed(() => {
  if (unidadesLoteSelecionadasIds.value.length > 0) {
    return (relatorio.value?.devedores || []).filter((d) =>
      unidadesLoteSelecionadasIds.value.includes(d.unidade.id)
    )
  }
  return devedoresFiltrados.value
})

const unidadePossuiEmail = (dev) => {
  const todos = (dev.responsavel?.emails_todos || []).filter((e) => e && e.trim())
  return todos.length > 0 || !!(dev.responsavel?.email && dev.responsavel.email.trim())
}

const obterTelefoneDevedor = (dev) => {
  const tel = (dev?.responsavel?.telefone || "").trim()
  if (tel) return tel
  const todos = (dev?.responsavel?.telefones_todos || []).filter((t) => t && t.trim())
  return todos[0] || ""
}

const devedorPossuiWhatsAppValido = (dev) => {
  return !!normalizarTelefoneWhatsApp(obterTelefoneDevedor(dev))
}

const enviarWhatsAppInadimplencia = (dev) => {
  if (!dev || !devedorPossuiWhatsAppValido(dev)) return
  const foneRaw = obterTelefoneDevedor(dev)
  const nomeCurto = primeiroNome(dev.responsavel?.nome)
  const urlAviso = dev.aviso_debito_public_url || ""
  const totalFormatado = formatMoeda(dev.totais?.total_geral)
  const condNome = dev.condominio?.nome || relatorio.value?.condominio?.nome || "Condomínio"

  const linhas = [
    `Olá, ${nomeCurto}! Constatamos em nosso sistema ${dev.qtd_titulos} cota(s) condominial(is) pendente(s) referente(s) à ${dev.unidade.identificador} (${condNome}), com saldo atualizado de ${totalFormatado}.`,
  ]
  if (urlAviso) {
    linhas.push(`⚠️ Demonstrativo de débitos em aberto: ${urlAviso}`)
  }
  linhas.push(
    "Caso o pagamento já tenha sido efetuado recentemente, por favor nos envie o comprovante para regularização cadastral."
  )

  const waUrl = montarUrlWaMe(foneRaw, linhas.join("\n\n"))
  if (!waUrl) return

  whatsappAbertoPorUnidade.value[dev.unidade.id] = true
  window.open(waUrl, "_blank", "noopener,noreferrer")
}

const alvosLoteComEmail = computed(() => alvosLote.value.filter(unidadePossuiEmail))
const alvosLoteSemEmail = computed(() => alvosLote.value.filter((d) => !unidadePossuiEmail(d)))

const abrirModalEmailLote = () => {
  erroEnvioLote.value = ""
  resultadoEnvioLote.value = null
  boletosLotePorUnidadeId.value = {}
  const primeiro = alvosLote.value[0] || relatorio.value?.devedores?.[0]
  const msgPadrao =
    primeiro?.parametro?.mensagem_email_padrao ||
    "Prezado(a) {nome},\n\n" +
      "Constatamos em nosso sistema {qtd_titulos} título(s) pendente(s) referentes à unidade {unidade} no {condominio}, totalizando {valor_total}.\n" +
      "Em anexo enviamos o demonstrativo atualizado de débitos com os cálculos detalhados.\n\n" +
      "Caso já tenha efetuado a quitação, pedimos a gentileza de nos encaminhar o comprovante.\n\n" +
      "Atenciosamente,\nAdministração do Condomínio"

  formEmailLote.value = {
    assunto: "[{condominio}] Aviso de Débito em Atraso - {unidade}",
    mensagem: msgPadrao,
  }
  modalEmailLoteAberto.value = true
}

const inserirVariavelLote = (tag) => {
  formEmailLote.value.mensagem = (formEmailLote.value.mensagem || "") + tag
}

const extrairNumeroInicialPdf = (nomeArquivo) => {
  if (!nomeArquivo) return null
  const base = nomeArquivo.split("/").pop().split("\\").pop().trim()
  if (!base.toLowerCase().endsWith(".pdf")) return null
  const m = base.match(/^\s*0*(\d+)(?:[\s_\-.]|$)/)
  if (m) return parseInt(m[1], 10)
  const mZero = base.match(/^\s*(0+)(?:[\s_\-.]|$)/)
  return mZero ? 0 : null
}

const extrairNumeroIdentificadorUnidade = (ident) => {
  const m = String(ident || "").match(/(\d+)/)
  return m ? parseInt(m[1], 10) : null
}

const onSelecionarBoletoIndividualArquivos = (files) => {
  boletosIndividuaisAnexos.value.push(...files)
}

const onSelecionarPastaBoletosLoteArquivos = (files) => {
  const pdfs = files.filter((f) => f.name.toLowerCase().endsWith(".pdf"))
  const mapaUnidadePorNum = {}
  alvosLote.value.forEach((d) => {
    const num = extrairNumeroIdentificadorUnidade(d.unidade.identificador)
    if (num !== null) mapaUnidadePorNum[num] = d.unidade.id
  })

  const resultado = {}
  pdfs.forEach((f) => {
    const numArq = extrairNumeroInicialPdf(f.name)
    if (numArq !== null && mapaUnidadePorNum[numArq]) {
      const uid = mapaUnidadePorNum[numArq]
      if (!resultado[uid]) resultado[uid] = []
      resultado[uid].push(f)
    }
  })
  boletosLotePorUnidadeId.value = resultado
}

const qtdBoletosLoteCasados = computed(() => {
  return Object.values(boletosLotePorUnidadeId.value).reduce((acc, arr) => acc + arr.length, 0)
})

const dispararEmailsLote = async () => {
  if (alvosLoteComEmail.value.length === 0) return
  enviandoEmailLote.value = true
  erroEnvioLote.value = ""
  try {
    let payload
    if (qtdBoletosLoteCasados.value > 0) {
      const fd = new FormData()
      fd.append("unidades_ids", JSON.stringify(alvosLote.value.map((d) => d.unidade.id)))
      fd.append("assunto", formEmailLote.value.assunto)
      fd.append("mensagem", formEmailLote.value.mensagem)
      Object.entries(boletosLotePorUnidadeId.value).forEach(([uid, arquivos]) => {
        arquivos.forEach((file) => fd.append(`boleto_${uid}`, file, file.name))
      })
      payload = fd
    } else {
      payload = {
        unidades_ids: alvosLote.value.map((d) => d.unidade.id),
        assunto: formEmailLote.value.assunto,
        mensagem: formEmailLote.value.mensagem,
      }
    }
    const res = await financeiroApi.enviarEmailsCobrancaLote(payload)
    resultadoEnvioLote.value = res.data
  } catch (err) {
    console.error("Erro ao disparar avisos em lote:", err)
    erroEnvioLote.value =
      err.response?.data?.erro ||
      err.response?.data?.detail ||
      "Falha ao processar o envio em lote de avisos de débito."
  } finally {
    enviandoEmailLote.value = false
  }
}

const baixarPdfLote = async (idsCustom = null) => {
  const ids = Array.isArray(idsCustom)
    ? idsCustom
    : unidadesLoteSelecionadasIds.value.length > 0
      ? unidadesLoteSelecionadasIds.value
      : devedoresFiltrados.value.map((d) => d.unidade.id)

  if (!ids || ids.length === 0) return
  baixandoPdfLote.value = true
  try {
    const res = await financeiroApi.getAvisosDebitoLotePdf(ids)
    const blob = new Blob([res.data], { type: "application/pdf" })
    const url = URL.createObjectURL(blob)
    const link = document.createElement("a")
    link.href = url
    link.download = `avisos_debito_lote_${ids.length}_unidades.pdf`
    link.click()
    setTimeout(() => URL.revokeObjectURL(url), 10000)
  } catch (err) {
    console.error("Erro ao baixar PDFs em lote:", err)
    toast.error("Erro ao gerar o PDF consolidado com todos os avisos de débito.")
  } finally {
    baixandoPdfLote.value = false
  }
}

const baixarPdf = async (dev) => {
  if (!dev) return
  baixandoPdfId.value = dev.unidade.id
  try {
    const res = await financeiroApi.getAvisoDebitoPdf(dev.unidade.id)
    const blob = new Blob([res.data], { type: "application/pdf" })
    const url = URL.createObjectURL(blob)
    const link = document.createElement("a")
    link.href = url
    link.download = `aviso_debito_${dev.unidade.identificador.replace(/\s+/g, '_').toLowerCase()}.pdf`
    link.click()
    setTimeout(() => URL.revokeObjectURL(url), 10000)
  } catch (err) {
    console.error("Erro ao baixar PDF:", err)
    toast.error("Erro ao gerar o PDF de aviso de débito.")
  } finally {
    baixandoPdfId.value = null
  }
}

const carregarDados = async () => {
  carregando.value = true
  try {
    const res = await financeiroApi.getInadimplenciaGeral()
    relatorio.value = res.data
  } catch (err) {
    console.error("Erro ao carregar inadimplência:", err)
  } finally {
    carregando.value = false
  }
}

const abrirModalDetalhes = (dev) => {
  unidadeSelecionada.value = dev
  cotasSelecionadasIds.value = []
  modalDetalhesAberto.value = true
}

const abrirModalBaixaIndividual = (it) => {
  cotasParaBaixa.value = [it]
  formBaixa.value = {
    data_pagamento: new Date().toISOString().split("T")[0],
    valor_pago: Number(parseFloat(it.total) || 0),
    observacao: "",
    comprovante: null,
  }
  modalBaixaAberto.value = true
}

const abrirModalBaixaLote = () => {
  if (cotasSelecionadasIds.value.length === 0) return
  const itens = (unidadeSelecionada.value?.itens || []).filter((it) =>
    cotasSelecionadasIds.value.includes(it.cota_id)
  )
  cotasParaBaixa.value = itens
  const total = itens.reduce((acc, it) => acc + (parseFloat(it.total) || 0), 0)
  formBaixa.value = {
    data_pagamento: new Date().toISOString().split("T")[0],
    valor_pago: Number(total.toFixed(2)),
    observacao: "",
    comprovante: null,
  }
  modalBaixaAberto.value = true
}

const confirmarBaixa = async () => {
  if (cotasParaBaixa.value.length === 0) return
  salvandoBaixa.value = true

  try {
    if (cotasParaBaixa.value.length === 1) {
      // Baixa Individual
      const cota = cotasParaBaixa.value[0]
      let payload
      if (formBaixa.value.comprovante) {
        payload = new FormData()
        payload.append("data_pagamento", formBaixa.value.data_pagamento)
        payload.append("valor_pago", Number(formBaixa.value.valor_pago || 0).toFixed(2))
        payload.append("observacao", formBaixa.value.observacao || "")
        payload.append("comprovante", formBaixa.value.comprovante)
      } else {
        payload = {
          data_pagamento: formBaixa.value.data_pagamento,
          valor_pago: Number(Number(formBaixa.value.valor_pago || 0).toFixed(2)),
          observacao: formBaixa.value.observacao,
        }
      }

      await financeiroApi.darBaixaCotaAtrasada(cota.cota_id, payload)
    } else {
      // Baixa em Lote
      const payloadLote = {
        cota_ids: cotasParaBaixa.value.map((c) => c.cota_id),
        data_pagamento: formBaixa.value.data_pagamento,
        observacao: formBaixa.value.observacao,
      }
      await financeiroApi.darBaixaCotasAtrasadasLote(payloadLote)
    }

    modalBaixaAberto.value = false
    cotasSelecionadasIds.value = []
    toast.success("Baixa registrada com sucesso! Cota liquidada no sistema.")

    // Atualiza dados
    const unidadeIdAtual = unidadeSelecionada.value?.unidade?.id
    await carregarDados()

    if (unidadeIdAtual) {
      const devedorAtualizado = (relatorio.value?.devedores || []).find(
        (dev) => dev.unidade.id === unidadeIdAtual
      )
      if (devedorAtualizado) {
        unidadeSelecionada.value = devedorAtualizado
      } else {
        modalDetalhesAberto.value = false
        toast.success("Todas as pendências desta unidade foram quitadas. A unidade está 100% adimplente!")
      }
    }
  } catch (err) {
    if (err.response?.status === 409) {
      const detail = err.response?.data?.detail || err.response?.data?.error || "Esta cota já foi alterada por outra requisição."
      toast.warning(detail)
      modalBaixaAberto.value = false
      cotasSelecionadasIds.value = []
      await carregarDados()
      return
    }
    console.error("Erro ao registrar baixa:", err)
    const msg = err.response?.data?.error || err.response?.data?.detail || "Erro ao processar baixa da cota."
    toast.error(`Erro ao dar baixa: ${msg}`)
  } finally {
    salvandoBaixa.value = false
  }
}

const abrirModalEmail = (dev) => {
  unidadeSelecionada.value = dev
  erroEnvio.value = ""
  boletosIndividuaisAnexos.value = []

  // Pré-preenche os dados com liberdade de edição
  const emails = dev.responsavel.emails_todos?.length
    ? dev.responsavel.emails_todos.join(", ")
    : dev.responsavel.email || ""

  formEmail.value = {
    destinatario: emails,
    assunto: `[${dev.condominio.nome}] Aviso de Débito em Atraso - ${dev.unidade.identificador}`,
    mensagem: dev.parametro?.mensagem_email_padrao || (
      `Prezado(a) ${dev.responsavel.nome},\n\n` +
      `Constatamos títulos pendentes referentes à ${dev.unidade.identificador}.\n` +
      `Encaminhamos anexo o demonstrativo com os cálculos de encargos.\n\n` +
      `Atenciosamente,\nAdministração do Condomínio`
    ),
  }
  modalEmailAberto.value = true
}

const restaurarMensagemPadrao = () => {
  if (unidadeSelecionada.value?.parametro?.mensagem_email_padrao) {
    formEmail.value.mensagem = unidadeSelecionada.value.parametro.mensagem_email_padrao
  }
}

const dispararEmailCobranca = async () => {
  if (!unidadeSelecionada.value) return
  enviandoEmail.value = true
  erroEnvio.value = ""

  try {
    let payload
    if (boletosIndividuaisAnexos.value.length > 0) {
      const fd = new FormData()
      fd.append("destinatario_email", formEmail.value.destinatario)
      fd.append("assunto", formEmail.value.assunto)
      fd.append("mensagem", formEmail.value.mensagem)
      boletosIndividuaisAnexos.value.forEach((file) => fd.append("boletos", file, file.name))
      payload = fd
    } else {
      payload = {
        destinatario_email: formEmail.value.destinatario,
        assunto: formEmail.value.assunto,
        mensagem: formEmail.value.mensagem,
      }
    }
    await financeiroApi.enviarEmailCobranca(unidadeSelecionada.value.unidade.id, payload)
    modalEmailAberto.value = false
    toast.success("E-mail de cobrança enviado com sucesso acompanhado do PDF em anexo!")
  } catch (err) {
    console.error("Erro ao enviar e-mail:", err)
    erroEnvio.value = err.response?.data?.erro || err.response?.data?.detail || "Falha ao enviar e-mail de cobrança."
  } finally {
    enviandoEmail.value = false
  }
}

const listaHistoricoParametros = ref([])
const criarNovaVigencia = ref(false)
const novaDataInicio = ref("")

const abrirModalParametros = async () => {
  modalParametrosAberto.value = true
  criarNovaVigencia.value = false
  novaDataInicio.value = ""
  try {
    const [resAtual, resHist] = await Promise.all([
      financeiroApi.getParametrosCobranca(),
      financeiroApi.getHistoricoParametrosCobranca(),
    ])
    parametrosForm.value = resAtual.data
    listaHistoricoParametros.value = resHist.data
  } catch (err) {
    console.error("Erro ao carregar parâmetros:", err)
  }
}

const salvarParametros = async () => {
  salvandoParametros.value = true
  try {
    const payload = { ...parametrosForm.value }
    if (criarNovaVigencia.value && novaDataInicio.value) {
      payload.nova_data_inicio = novaDataInicio.value
    }
    await financeiroApi.salvarParametrosCobranca(payload)
    modalParametrosAberto.value = false
    toast.success(criarNovaVigencia.value ? "Nova vigência de cobrança criada com sucesso!" : "Parâmetros atualizados com sucesso!")
    carregarDados()
  } catch (err) {
    console.error("Erro ao salvar parâmetros:", err)
    toast.error("Erro ao salvar parâmetros de cobrança.")
  } finally {
    salvandoParametros.value = false
  }
}

onMounted(() => {
  carregarDados()
})
</script>
