<template>
  <div class="space-y-6">
    <PageHeader
      title="Gestão de Despesas do Período"
      subtitle="Controle de despesas fixas e variáveis com upload e auditoria de comprovantes fiscais."
    >
      <template #actions>
        <div class="flex flex-wrap items-center gap-2">
          <label for="despesas-periodo" class="sr-only">Selecionar período</label>
          <select
            id="despesas-periodo"
            v-model="selectedPeriodoId"
            class="h-10 rounded-xl border border-white/40 bg-white px-3 text-sm font-semibold text-ink-primary shadow-sm focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
            @change="changePeriodo"
          >
            <option v-for="p in periodos" :key="p.id" :value="p.id">
              {{ p.mes_referencia_rotulo }} ({{ p.status }})
            </option>
          </select>

          <template v-if="currentPeriodo?.status === 'ABERTO'">
            <BaseButton
              variant="on-banner-secondary"
              size="sm"
              :loading="gerandoFixas"
              title="Gera automaticamente as 16 despesas fixas padrão para este período"
              @click="pedirGerarFixas"
            >
              <template #icon-left><Wand2 class="h-4 w-4" aria-hidden="true" /></template>
              Gerar Despesas Fixas
            </BaseButton>

            <BaseButton variant="on-banner" size="sm" @click="openModal()">
              <template #icon-left><Plus class="h-4 w-4" aria-hidden="true" /></template>
              Nova Despesa
            </BaseButton>
          </template>
        </div>
      </template>
    </PageHeader>

    <!-- KPIs de Totais -->
    <div class="grid grid-cols-1 gap-4 md:grid-cols-3">
      <KpiCard
        label="Despesas Fixas"
        :value="`R$ ${formatMoney(totalFixas)}`"
        :subtitle="`${despesasFixasCount} lançamentos (salários, tributos, contratos)`"
        tone="brand"
      >
        <template #icon><Wallet class="h-5 w-5" aria-hidden="true" /></template>
      </KpiCard>

      <KpiCard
        label="Despesas Variáveis"
        :value="`R$ ${formatMoney(totalVariaveis)}`"
        :subtitle="`${despesasVariaveisCount} lançamentos (materiais, reparos, extras)`"
        tone="warning"
      >
        <template #icon><Receipt class="h-5 w-5" aria-hidden="true" /></template>
      </KpiCard>

      <KpiCard
        label="Total das Despesas do Mês"
        :value="`R$ ${formatMoney(totalGeral)}`"
        :subtitle="`${despesas.length} despesas registradas no total`"
        variant="hero"
        tone="danger"
      >
        <template #icon><TrendingDown class="h-5 w-5" aria-hidden="true" /></template>
      </KpiCard>
    </div>

    <!-- Filtros e Busca -->
    <section
      class="flex flex-col gap-3 rounded-2xl border border-surface-border bg-surface-card p-4 shadow-card md:flex-row md:items-center md:justify-between"
      aria-label="Filtros de despesas"
    >
      <div class="flex w-full flex-col gap-2 sm:flex-row sm:items-center md:w-auto">
        <label for="despesas-busca" class="sr-only">Buscar por descrição, fornecedor ou documento</label>
        <input
          id="despesas-busca"
          v-model="searchQuery"
          type="search"
          placeholder="Buscar descrição, fornecedor ou documento..."
          class="w-full rounded-xl border border-surface-border bg-white px-3 py-2 text-sm text-ink-primary placeholder:text-ink-subtle focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600 sm:w-64"
        />

        <label for="despesas-tipo" class="sr-only">Filtrar por tipo de despesa</label>
        <select
          id="despesas-tipo"
          v-model="filterTipo"
          class="w-full rounded-xl border border-surface-border bg-white px-3 py-2 text-sm text-ink-primary focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600 sm:w-auto"
        >
          <option value="ALL">Todos os Tipos (Fixas + Variáveis)</option>
          <option value="FIXA">Somente Fixas</option>
          <option value="VARIAVEL">Somente Variáveis</option>
        </select>
      </div>

      <p class="text-xs font-medium text-ink-muted">
        {{ filteredDespesas.length }} de {{ despesas.length }} despesas exibidas
      </p>
    </section>

    <!-- Estados -->
    <EmptyErrorState
      v-if="loading"
      type="loading"
      title="Carregando despesas do período..."
    />

    <EmptyErrorState
      v-else-if="loadError"
      type="error"
      title="Não foi possível carregar as despesas"
      :description="loadError"
      action-label="Tentar novamente"
      @action="loadDespesas"
    />

    <EmptyErrorState
      v-else-if="filteredDespesas.length === 0"
      type="empty"
      title="Nenhuma despesa localizada"
      :description="despesas.length === 0
        ? 'Ainda não há despesas lançadas neste período. Use Nova Despesa ou Gerar Despesas Fixas para começar.'
        : 'Nenhuma despesa combina com os filtros atuais. Ajuste a busca ou o tipo selecionado.'"
    />

    <!-- Tabela de Despesas -->
    <section
      v-else
      class="overflow-hidden rounded-2xl border border-surface-border bg-surface-card shadow-card"
      aria-label="Lista de despesas do período"
    >
      <div class="overflow-x-auto">
        <table class="w-full border-collapse text-left text-sm">
          <thead class="border-b border-surface-border bg-surface-subtle text-xs uppercase tracking-wider text-ink-muted">
            <tr>
              <th scope="col" class="px-4 py-3 font-semibold">Tipo</th>
              <th scope="col" class="px-4 py-3 font-semibold">Categoria</th>
              <th scope="col" class="px-4 py-3 font-semibold">Descrição da Despesa</th>
              <th scope="col" class="px-4 py-3 font-semibold">Fornecedor / Doc</th>
              <th scope="col" class="px-4 py-3 font-semibold">Data Pagto</th>
              <th scope="col" class="px-4 py-3 font-semibold">Comprovante</th>
              <th scope="col" class="px-4 py-3 text-right font-semibold">Valor (R$)</th>
              <th v-if="currentPeriodo?.status === 'ABERTO'" scope="col" class="px-4 py-3 text-right font-semibold">Ações</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-surface-border">
            <tr v-for="d in filteredDespesas" :key="d.id" class="transition-colors hover:bg-surface-subtle/70">
              <td class="whitespace-nowrap px-4 py-3">
                <StatusBadge
                  :label="d.tipo === 'FIXA' ? 'Fixa' : 'Variável'"
                  :variant="d.tipo === 'FIXA' ? 'info' : 'warning'"
                  :show-dot="false"
                />
              </td>
              <td class="whitespace-nowrap px-4 py-3">
                <StatusBadge :label="d.categoria_display || d.categoria" variant="neutral" :show-dot="false" />
              </td>
              <td class="px-4 py-3 font-semibold text-ink-primary">{{ d.descricao }}</td>
              <td class="whitespace-nowrap px-4 py-3 text-ink-muted">
                <span v-if="d.fornecedor">{{ d.fornecedor }}</span>
                <span v-if="d.numero_documento" class="block text-xs text-ink-subtle">{{ d.numero_documento }}</span>
                <span v-if="!d.fornecedor && !d.numero_documento">-</span>
              </td>
              <td class="whitespace-nowrap px-4 py-3 text-ink-body">{{ formatDate(d.data_pagamento) }}</td>
              <td class="whitespace-nowrap px-4 py-3">
                <a
                  v-if="d.comprovante"
                  :href="d.comprovante"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="inline-flex items-center gap-1 font-medium text-brand-700 hover:text-brand-800"
                >
                  <Paperclip class="h-3.5 w-3.5" aria-hidden="true" />
                  Anexo
                </a>
                <span v-else class="text-xs text-ink-subtle">Sem anexo</span>
              </td>
              <td class="whitespace-nowrap px-4 py-3 text-right font-bold text-ink-primary tabular-nums-money">
                R$ {{ formatMoney(d.valor) }}
              </td>
              <td v-if="currentPeriodo?.status === 'ABERTO'" class="whitespace-nowrap px-4 py-3">
                <div class="flex items-center justify-end gap-1">
                  <BaseButton variant="ghost" size="xs" @click="openModal(d)">
                    <template #icon-left><Pencil class="h-3.5 w-3.5" aria-hidden="true" /></template>
                    Editar
                  </BaseButton>
                  <BaseButton variant="ghost" size="xs" class="text-rose-700 hover:text-rose-800" @click="pedirExcluir(d)">
                    <template #icon-left><Trash2 class="h-3.5 w-3.5" aria-hidden="true" /></template>
                    Excluir
                  </BaseButton>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <!-- Modal Nova / Editar Despesa -->
    <DespesaFormModal
      v-model="showModal"
      :periodo-id="selectedPeriodoId"
      :despesa="despesaEmEdicao"
      @saved="loadDespesas"
    />

    <!-- Confirmação: gerar despesas fixas -->
    <ConfirmDialog
      v-model="confirmGerar"
      title="Gerar Despesas Fixas"
      :message="gerarFixasMensagem"
      confirm-label="Gerar Despesas"
      tone="primary"
      :loading="gerandoFixas"
      @confirm="confirmarGerarFixas"
    />

    <!-- Confirmação: excluir despesa -->
    <ConfirmDialog
      v-model="confirmExcluir"
      title="Excluir Despesa"
      :message="excluirMensagem"
      confirm-label="Excluir"
      tone="danger"
      :loading="deleting"
      @confirm="confirmarExcluir"
    />
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from "vue"
import { useRoute, useRouter } from "vue-router"
import { Plus, Pencil, Trash2, Paperclip, Wallet, Receipt, TrendingDown, Wand2 } from "lucide-vue-next"
import financeiroApi from "@/api/financeiro"
import { useToast } from "@/composables/useToast"
import PageHeader from "@/components/ui/PageHeader.vue"
import KpiCard from "@/components/ui/KpiCard.vue"
import EmptyErrorState from "@/components/ui/EmptyErrorState.vue"
import StatusBadge from "@/components/ui/StatusBadge.vue"
import BaseButton from "@/components/ui/BaseButton.vue"
import ConfirmDialog from "@/components/ui/ConfirmDialog.vue"
import DespesaFormModal from "@/components/prestacao/DespesaFormModal.vue"

const route = useRoute()
const router = useRouter()
const toast = useToast()

const loading = ref(true)
const loadError = ref("")
const gerandoFixas = ref(false)
const deleting = ref(false)
const periodos = ref([])
const selectedPeriodoId = ref(null)
const currentPeriodo = ref(null)
const despesas = ref([])

const searchQuery = ref("")
const filterTipo = ref("ALL")

const showModal = ref(false)
const despesaEmEdicao = ref(null)
const confirmGerar = ref(false)
const confirmExcluir = ref(false)
const despesaParaExcluir = ref(null)

function formatDate(val) {
  if (!val) return "-"
  const d = new Date(val + "T00:00:00")
  return d.toLocaleDateString("pt-BR")
}

function formatMoney(val) {
  if (val === undefined || val === null || val === "") return "0,00"
  return Number(val).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

const filteredDespesas = computed(() => {
  return despesas.value.filter(d => {
    if (filterTipo.value !== "ALL" && d.tipo !== filterTipo.value) return false
    if (searchQuery.value) {
      const q = searchQuery.value.toLowerCase()
      const desc = (d.descricao || "").toLowerCase()
      const forn = (d.fornecedor || "").toLowerCase()
      const doc = (d.numero_documento || "").toLowerCase()
      return desc.includes(q) || forn.includes(q) || doc.includes(q)
    }
    return true
  })
})

const totalFixas = computed(() => {
  return despesas.value.filter(d => d.tipo === "FIXA").reduce((acc, d) => acc + Number(d.valor || 0), 0)
})

const totalVariaveis = computed(() => {
  return despesas.value.filter(d => d.tipo === "VARIAVEL").reduce((acc, d) => acc + Number(d.valor || 0), 0)
})

const totalGeral = computed(() => totalFixas.value + totalVariaveis.value)
const despesasFixasCount = computed(() => despesas.value.filter(d => d.tipo === "FIXA").length)
const despesasVariaveisCount = computed(() => despesas.value.filter(d => d.tipo === "VARIAVEL").length)

const gerarFixasMensagem = computed(() => {
  const periodoNome = currentPeriodo.value?.mes_referencia_rotulo || "selecionado"
  return `Deseja gerar automaticamente as 16 despesas fixas padrão para a prestação "${periodoNome}"?\n\n(Salários, Antecipação, Férias, Zelador, Transporte, Refeições, 1ª e 2ª parc. 13º, Síndico, GPS, FGTS, Enel, Contador, Coleta e Dedetização)\n\nDespesas com a mesma descrição já existentes não serão duplicadas.`
})

const excluirMensagem = computed(() => {
  const d = despesaParaExcluir.value
  return d ? `Deseja remover a despesa "${d.descricao}"?\n\nEsta ação não pode ser desfeita.` : ""
})

async function loadPeriodos() {
  try {
    const res = await financeiroApi.getPeriodos()
    periodos.value = res.data.results || res.data
    const pIdParam = route.params.periodoId
    if (pIdParam) {
      selectedPeriodoId.value = Number(pIdParam)
    } else if (periodos.value.length > 0) {
      selectedPeriodoId.value = periodos.value[0].id
    }
  } catch (err) {
    loadError.value = err.response?.data?.detail || "Não foi possível carregar os períodos."
    console.error("Erro ao carregar períodos:", err)
  }
}

async function loadDespesas() {
  if (!selectedPeriodoId.value) {
    loading.value = false
    return
  }
  loading.value = true
  loadError.value = ""
  try {
    currentPeriodo.value = periodos.value.find(p => p.id === selectedPeriodoId.value)
    const res = await financeiroApi.getDespesas({ periodo: selectedPeriodoId.value })
    despesas.value = res.data.results || res.data
  } catch (err) {
    console.error("Erro ao carregar despesas:", err)
    loadError.value = err.response?.data?.detail || err.response?.data?.error || "Não foi possível carregar as despesas do período."
  } finally {
    loading.value = false
  }
}

function changePeriodo() {
  router.push(`/prestacao/despesas/${selectedPeriodoId.value}`)
  loadDespesas()
}

function openModal(despesa = null) {
  despesaEmEdicao.value = despesa
  showModal.value = true
}

function pedirGerarFixas() {
  if (!selectedPeriodoId.value) return
  confirmGerar.value = true
}

async function confirmarGerarFixas() {
  if (!selectedPeriodoId.value) return
  gerandoFixas.value = true
  try {
    const res = await financeiroApi.gerarDespesasFixas(selectedPeriodoId.value)
    toast.success(res.data?.message || "Despesas fixas geradas com sucesso!")
    confirmGerar.value = false
    await loadDespesas()
  } catch (err) {
    console.error("Erro ao gerar despesas fixas:", err)
    toast.error(err.response?.data?.error || "Erro ao gerar despesas fixas.")
  } finally {
    gerandoFixas.value = false
  }
}

function pedirExcluir(d) {
  despesaParaExcluir.value = d
  confirmExcluir.value = true
}

async function confirmarExcluir() {
  const d = despesaParaExcluir.value
  if (!d) return
  deleting.value = true
  try {
    await financeiroApi.deleteDespesa(d.id)
    toast.success("Despesa excluída com sucesso.")
    confirmExcluir.value = false
    despesaParaExcluir.value = null
    await loadDespesas()
  } catch (err) {
    console.error("Erro ao excluir despesa:", err)
    toast.error(err.response?.data?.detail || "Erro ao excluir despesa.")
  } finally {
    deleting.value = false
  }
}

onMounted(async () => {
  await loadPeriodos()
  await loadDespesas()
})
</script>
