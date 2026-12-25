<template>
  <BaseModal
    :model-value="modelValue"
    title="Dar Baixa em Cota em Atraso"
    :subtitle="subtituloUnidade"
    size="md"
    :persistent="salvando"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <form id="baixa-cota-form" class="space-y-4 text-xs" @submit.prevent="emit('submit')">
      <!-- Resumo das cotas que serão baixadas -->
      <div class="space-y-2 rounded-xl border border-surface-border bg-surface-subtle p-3.5">
        <div class="flex justify-between font-semibold text-ink-body">
          <span>Cotas a liquidar:</span>
          <span class="font-bold text-brand-700">{{ cotas.length }} parcela(s)</span>
        </div>
        <div class="max-h-28 space-y-1 overflow-y-auto pr-1 text-ink-muted divide-y divide-surface-border">
          <div v-for="c in cotas" :key="c.cota_id" class="flex justify-between gap-3 pt-1">
            <span>
              Ref. {{ c.periodo_rotulo || formatData(c.vencimento) }}
              (Principal: <span class="tabular-nums-money">{{ formatMoeda(c.taxa) }}</span>)
            </span>
            <span class="shrink-0 font-bold tabular-nums-money text-ink-primary">{{ formatMoeda(c.total) }}</span>
          </div>
        </div>
        <div class="flex justify-between border-t border-surface-border pt-2 font-bold text-ink-primary">
          <span>Total Calculado (com Encargos):</span>
          <span class="tabular-nums-money text-sm font-extrabold text-emerald-700">{{ formatMoeda(totalCotasParaBaixa) }}</span>
        </div>
      </div>

      <FormField label="Data do Pagamento" id="baixa-data-pagamento" required>
        <template #default="{ id, inputClass, describedBy, invalid }">
          <input
            :id="id"
            v-model="form.data_pagamento"
            type="date"
            required
            :class="inputClass"
            :aria-describedby="describedBy"
            :aria-invalid="invalid || undefined"
          />
        </template>
      </FormField>

      <FormField
        label="Valor Efetivamente Pago (R$)"
        id="baixa-valor-pago"
        required
        hint="Editável se houver desconto."
      >
        <template #default="{ id, describedBy, invalid }">
          <CurrencyInput
            v-model="form.valor_pago"
            :id="id"
            :aria-describedby="describedBy"
            :invalid="invalid"
            size="md"
            :nullable="false"
            required
            :allow-zero="true"
            :min="0"
            placeholder="0,00"
          />
        </template>
      </FormField>
      <p
        v-if="haDesconto"
        role="status"
        class="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 p-3 font-medium text-amber-800"
      >
        <AlertTriangle class="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
        <span>
          O valor informado é menor que o total com encargos. O desconto de juros/multa será
          registrado automaticamente.
        </span>
      </p>

      <FormField label="Observação / Justificativa" id="baixa-observacao">
        <template #default="{ id, inputClass, describedBy }">
          <textarea
            :id="id"
            v-model="form.observacao"
            rows="2"
            placeholder="Ex: Pago via PIX conforme acordo com o síndico..."
            :class="inputClass"
            :aria-describedby="describedBy"
          ></textarea>
        </template>
      </FormField>

      <FormField label="Comprovante de Pagamento (Opcional)" id="baixa-comprovante">
        <template #default="{ id, describedBy }">
          <input
            :id="id"
            type="file"
            accept="image/*,application/pdf"
            :aria-describedby="describedBy"
            class="w-full cursor-pointer text-xs text-ink-muted file:mr-3 file:rounded-lg file:border-0 file:bg-blue-50 file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-blue-700 hover:file:bg-blue-100"
            @change="onComprovanteChange"
          />
        </template>
      </FormField>

      <!-- Informação contábil / Regime de Caixa -->
      <div class="space-y-1 rounded-xl border border-emerald-200 bg-emerald-50/70 p-3 text-[11px] text-emerald-900">
        <p class="flex items-center gap-1.5 font-bold">
          <Landmark class="h-3.5 w-3.5" aria-hidden="true" />
          Regime de Caixa Automático (Abordagem A):
        </p>
        <p>
          Ao confirmar a baixa, a cota sairá imediatamente da inadimplência e a unidade estará
          liberada para emissão de certidão de Nada Consta. Caso a cota pertença a um período
          anterior já fechado, a entrada financeira será computada automaticamente na prestação em
          aberto atual.
        </p>
      </div>
    </form>

    <template #footer>
      <BaseButton variant="secondary" :disabled="salvando" @click="emit('update:modelValue', false)">
        Cancelar
      </BaseButton>
      <BaseButton variant="primary" type="submit" form="baixa-cota-form" :loading="salvando">
        {{ salvando ? "Processando baixa..." : "Confirmar Baixa" }}
      </BaseButton>
    </template>
  </BaseModal>
</template>

<script setup>
import { computed } from "vue"
import { AlertTriangle, Landmark } from "lucide-vue-next"
import BaseModal from "@/components/ui/BaseModal.vue"
import BaseButton from "@/components/ui/BaseButton.vue"
import FormField from "@/components/ui/FormField.vue"
import CurrencyInput from "@/components/ui/CurrencyInput.vue"

const props = defineProps({
  modelValue: { type: Boolean, required: true },
  unidade: { type: Object, default: null },
  cotas: { type: Array, default: () => [] },
  form: { type: Object, required: true },
  salvando: { type: Boolean, default: false },
})

const emit = defineEmits(["update:modelValue", "submit", "comprovante-change"])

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

const totalCotasParaBaixa = computed(() => {
  return props.cotas.reduce((acc, c) => {
    const valor = parseFloat(c.saldo_devedor ?? c.total) || 0
    return acc + valor
  }, 0)
})

const haDesconto = computed(() => {
  return parseFloat(props.form?.valor_pago) < parseFloat(totalCotasParaBaixa.value)
})

const onComprovanteChange = (event) => {
  emit("comprovante-change", event.target.files?.[0] || null)
}
</script>
