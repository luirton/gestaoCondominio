<template>
  <BaseModal
    :model-value="modelValue"
    title="Aviso de Débito em Atraso"
    :subtitle="subtituloUnidade"
    size="xl"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <div v-if="unidade" class="space-y-4 text-xs">
      <!-- Ações no topo: WhatsApp e PDF oficial -->
      <div class="flex flex-wrap items-center justify-between gap-2">
        <div class="flex flex-wrap items-center gap-2">
          <BaseButton
            v-if="podeWhatsApp"
            variant="primary"
            size="sm"
            @click="emit('enviar-whatsapp', unidade)"
          >
            <template #icon-left><MessageCircle class="h-4 w-4" aria-hidden="true" /></template>
            Enviar WhatsApp
          </BaseButton>

          <BaseButton
            variant="danger"
            size="sm"
            :loading="baixandoPdf"
            @click="emit('baixar-pdf', unidade)"
          >
            <template #icon-left><FileText class="h-4 w-4" aria-hidden="true" /></template>
            Baixar PDF Oficial
          </BaseButton>
        </div>

        <p class="text-ink-muted">
          Cálculo atualizado até: <b class="tabular-nums-money">{{ formatData(unidade.data_atualizacao) }}</b>
        </p>
      </div>

      <!-- Regra de juros/multa vigente -->
      <p class="rounded-xl border border-surface-border bg-surface-subtle px-3 py-2 text-ink-body">
        Regra de Juros: <b class="tabular-nums-money">{{ jurosDiaTexto }}</b> |
        Multa: <b class="tabular-nums-money">{{ multaTexto }}</b>
      </p>

      <!-- Barra de ações em lote -->
      <div
        v-if="cotasSelecionadasIds.length > 0"
        class="flex flex-col justify-between gap-2 rounded-xl border border-blue-200 bg-blue-50 p-3 sm:flex-row sm:items-center"
      >
        <span class="text-blue-900">
          <b>{{ cotasSelecionadasIds.length }}</b> cota(s) selecionada(s)
          (Total: <b class="tabular-nums-money">{{ formatMoeda(totalSelecionadasCalculado) }}</b>)
        </span>
        <BaseButton variant="primary" size="sm" @click="emit('baixar-lote')">
          <template #icon-left><Check class="h-4 w-4" aria-hidden="true" /></template>
          Baixar Cotas Selecionadas
        </BaseButton>
      </div>

      <!-- Tabela de débitos -->
      <div class="overflow-x-auto rounded-xl border border-surface-border">
        <table class="w-full border-collapse text-left text-xs">
          <caption class="sr-only">Débitos em atraso da unidade</caption>
          <thead>
            <tr class="bg-shell-900 font-bold text-white">
              <th scope="col" class="w-8 p-2.5 text-center">
                <input
                  type="checkbox"
                  :checked="todosSelecionados"
                  aria-label="Selecionar todas as cotas"
                  class="cursor-pointer rounded text-blue-600 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
                  @change="toggleSelecionarTodos($event.target.checked)"
                />
              </th>
              <th scope="col" class="p-2.5 text-center">#</th>
              <th scope="col" class="p-2.5">Vencimento</th>
              <th scope="col" class="p-2.5 text-center">Dias Atraso</th>
              <th scope="col" class="p-2.5 text-right">Taxa (R$)</th>
              <th scope="col" class="p-2.5 text-right">Multa (R$)</th>
              <th scope="col" class="p-2.5 text-right">Juros (R$)</th>
              <th scope="col" class="p-2.5 text-right">Total a Pagar</th>
              <th scope="col" class="p-2.5">Observação</th>
              <th scope="col" class="p-2.5 text-center">Ação</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-surface-border">
            <tr v-if="!unidade.itens || unidade.itens.length === 0">
              <td colspan="10" class="p-4 text-center text-ink-muted">
                Nenhum débito em atraso para esta unidade.
              </td>
            </tr>
            <tr
              v-for="it in unidade.itens"
              :key="it.cota_id"
              class="transition-colors hover:bg-surface-subtle"
              :class="{ 'bg-blue-50/50': cotasSelecionadasIds.includes(it.cota_id) }"
            >
              <td class="p-2.5 text-center">
                <input
                  type="checkbox"
                  :checked="cotasSelecionadasIds.includes(it.cota_id)"
                  :aria-label="`Selecionar cota da competência ${it.periodo_rotulo || formatData(it.vencimento)}`"
                  class="cursor-pointer rounded text-blue-600 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
                  @change="toggleCota(it.cota_id, $event.target.checked)"
                />
              </td>
              <td class="p-2.5 text-center font-bold text-ink-body">{{ it.item }}</td>
              <td class="p-2.5 font-medium text-ink-primary">
                <div class="tabular-nums-money">{{ formatData(it.vencimento) }}</div>
                <div class="mt-0.5 flex flex-wrap items-center gap-1">
                  <span
                    v-if="it.tipo_lancamento && it.tipo_lancamento !== 'COTA'"
                    class="inline-block rounded px-1.5 py-0.5 text-[10px] font-semibold"
                    :class="it.tipo_lancamento === 'MULTA' ? 'bg-rose-100 text-rose-700' : 'bg-indigo-100 text-indigo-700'"
                  >
                    {{ it.tipo_lancamento_display || it.tipo_lancamento }}
                  </span>
                  <span v-if="it.periodo_rotulo" class="text-[11px] text-ink-muted">
                    {{ it.periodo_rotulo }}
                  </span>
                </div>
              </td>
              <td class="p-2.5 text-center tabular-nums-money text-ink-body">{{ it.dias_atraso }}</td>
              <td class="p-2.5 text-right tabular-nums-money text-ink-body">{{ formatMoeda(it.taxa) }}</td>
              <td class="p-2.5 text-right tabular-nums-money text-ink-body">{{ formatMoeda(it.multa) }}</td>
              <td class="p-2.5 text-right tabular-nums-money text-ink-body">{{ formatMoeda(it.juros) }}</td>
              <td class="p-2.5 text-right font-bold tabular-nums-money text-ink-primary">{{ formatMoeda(it.total) }}</td>
              <td class="p-2.5 italic text-ink-muted">{{ it.observacao || "-" }}</td>
              <td class="p-2.5 text-center">
                <div class="inline-flex items-center gap-1.5">
                  <BaseButton variant="primary" size="xs" @click="emit('baixar-individual', it)">
                    <template #icon-left><Check class="h-3.5 w-3.5" aria-hidden="true" /></template>
                    Baixar
                  </BaseButton>
                  <BaseButton
                    v-if="canEdit && it.avulso"
                    variant="ghost"
                    size="xs"
                    icon-only
                    :aria-label="`Excluir débito avulso ${it.periodo_rotulo || formatData(it.vencimento)}`"
                    class="text-rose-600 hover:bg-rose-50"
                    @click="emit('excluir-avulso', it)"
                  >
                    <template #icon-left><Trash2 class="h-4 w-4" aria-hidden="true" /></template>
                  </BaseButton>
                </div>
              </td>
            </tr>
          </tbody>
          <tfoot v-if="unidade.itens && unidade.itens.length > 0">
            <tr class="bg-rose-700 text-sm font-bold text-white">
              <td colspan="4" class="p-3 text-left">SALDO DEVEDOR CONSOLIDADO</td>
              <td class="p-3 text-right tabular-nums-money">{{ formatMoeda(unidade.totais?.taxa) }}</td>
              <td class="p-3 text-right tabular-nums-money">{{ formatMoeda(unidade.totais?.multa) }}</td>
              <td class="p-3 text-right tabular-nums-money">{{ formatMoeda(unidade.totais?.juros) }}</td>
              <td class="p-3 text-right text-base tabular-nums-money">{{ formatMoeda(unidade.totais?.total_geral) }}</td>
              <td colspan="2"></td>
            </tr>
          </tfoot>
        </table>
      </div>

      <!-- Observações dos parâmetros de cobrança -->
      <div
        v-if="unidade.parametro && (unidade.parametro.prazo_negociacao_info || unidade.parametro.aviso_protesto_info || unidade.parametro.aviso_ajuizamento_info)"
        class="space-y-1 rounded-xl border border-amber-200 bg-amber-50 p-4 text-amber-900"
      >
        <p v-if="unidade.parametro.prazo_negociacao_info">
          <b>OBS.:</b> {{ unidade.parametro.prazo_negociacao_info }}
        </p>
        <p v-if="unidade.parametro.aviso_protesto_info">
          <b>OBS.:</b> {{ unidade.parametro.aviso_protesto_info }}
        </p>
        <p v-if="unidade.parametro.aviso_ajuizamento_info">
          <b>OBS.:</b> {{ unidade.parametro.aviso_ajuizamento_info }}
        </p>
      </div>
    </div>

    <template #footer>
      <BaseButton variant="secondary" @click="emit('update:modelValue', false)">
        Fechar
      </BaseButton>
    </template>
  </BaseModal>
</template>

<script setup>
import { computed } from "vue"
import { Check, FileText, MessageCircle, Trash2 } from "lucide-vue-next"
import BaseModal from "@/components/ui/BaseModal.vue"
import BaseButton from "@/components/ui/BaseButton.vue"

const props = defineProps({
  modelValue: { type: Boolean, required: true },
  unidade: { type: Object, default: null },
  cotasSelecionadasIds: { type: Array, default: () => [] },
  baixandoPdf: { type: Boolean, default: false },
  canEdit: { type: Boolean, default: false },
  podeWhatsApp: { type: Boolean, default: false },
})

const emit = defineEmits([
  "update:modelValue",
  "update:cotasSelecionadasIds",
  "enviar-whatsapp",
  "baixar-pdf",
  "baixar-individual",
  "baixar-lote",
  "excluir-avulso",
])

const formatMoeda = (val) => {
  if (val === undefined || val === null) return "R$ 0,00"
  const n = typeof val === "string" ? parseFloat(val) : val
  return Number(n).toLocaleString("pt-BR", { style: "currency", currency: "BRL" })
}

const formatData = (d) => {
  if (!d) return ""
  if (typeof d === "string" && d.includes("-")) {
    const [y, m, dia] = d.split("-")
    return `${dia}/${m}/${y}`
  }
  return d
}

const subtituloUnidade = computed(() => {
  if (!props.unidade) return ""
  const identificador = props.unidade.unidade?.identificador || ""
  const responsavel = props.unidade.responsavel?.nome || ""
  return `${identificador}${responsavel ? ` - ${responsavel}` : ""}`
})

const jurosDiaTexto = computed(() => {
  const percentual = props.unidade?.parametro?.percentual_juros_dia
  if (percentual === undefined || percentual === null) return "0,24% ao dia"
  return `${(Number(percentual) * 100).toLocaleString("pt-BR", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}% ao dia`
})

const multaTexto = computed(() => {
  const parametro = props.unidade?.parametro
  const parametroUtilizado = (props.unidade?.itens || []).find(
    (it) => it?.parametro_utilizado
  )?.parametro_utilizado
  const fonte =
    parametro?.valor_multa !== undefined && parametro?.valor_multa !== null
      ? parametro
      : parametroUtilizado
  const valor = fonte?.valor_multa
  if (valor === undefined || valor === null) return "R$ 10,00"
  if (fonte?.tipo_multa === "PERCENTUAL") {
    const numero = typeof valor === "string" ? parseFloat(valor) : Number(valor)
    if (!Number.isFinite(numero)) return "R$ 10,00"
    return `${numero.toLocaleString("pt-BR", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    })}%`
  }
  return formatMoeda(valor)
})

const todosSelecionados = computed(() => {
  const itens = props.unidade?.itens
  return Boolean(
    itens && itens.length > 0 && props.cotasSelecionadasIds.length === itens.length
  )
})

const totalSelecionadasCalculado = computed(() => {
  if (!props.unidade?.itens) return 0
  return props.unidade.itens
    .filter((it) => props.cotasSelecionadasIds.includes(it.cota_id))
    .reduce((acc, it) => acc + (parseFloat(it.total) || 0), 0)
})

const toggleCota = (cotaId, checked) => {
  const atuais = props.cotasSelecionadasIds
  const proximas = checked
    ? [...atuais.filter((id) => id !== cotaId), cotaId]
    : atuais.filter((id) => id !== cotaId)
  emit("update:cotasSelecionadasIds", proximas)
}

const toggleSelecionarTodos = (checked) => {
  emit(
    "update:cotasSelecionadasIds",
    checked ? (props.unidade?.itens || []).map((it) => it.cota_id) : []
  )
}
</script>
