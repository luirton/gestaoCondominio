<template>
  <BaseModal
    :model-value="modelValue"
    :title="editing ? 'Editar Receita Extra' : 'Nova Receita Extra'"
    subtitle="Registre aluguéis de vaga, juros de atraso, rendimento CDB ou outras entradas."
    size="md"
    :persistent="saving"
    @update:model-value="onClose"
  >
    <form id="receita-extra-form" class="space-y-4" novalidate @submit.prevent="salvar">
      <p
        v-if="formError"
        role="alert"
        class="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-sm font-medium text-rose-800"
      >
        {{ formError }}
      </p>

      <FormField label="Descrição" id="receita-descricao" required>
        <template #default="{ id, inputClass, describedBy, invalid }">
          <input
            :id="id"
            v-model="form.descricao"
            type="text"
            :class="inputClass"
            :aria-describedby="describedBy"
            :aria-invalid="invalid || undefined"
            placeholder="Ex: COTA REF. ALUGUEL - CASA 23"
            required
          />
        </template>
      </FormField>

      <FormField label="Tipo de Receita" id="receita-tipo" required>
        <template #default="{ id, inputClass, describedBy, invalid }">
          <select
            :id="id"
            v-model="form.tipo"
            :class="inputClass"
            :aria-describedby="describedBy"
            :aria-invalid="invalid || undefined"
            required
          >
            <option value="ALUGUEL_VAGA">Aluguel de Vaga de Estacionamento</option>
            <option value="JUROS_MULTA">Juros e Multa de Atraso</option>
            <option value="COTA_ATRASADA">Cota Atrasada de Mês Anterior</option>
            <option value="RENDIMENTO_CDB">Rendimento Investimento CDB</option>
            <option value="OUTRO">Outra Receita Extra</option>
          </select>
        </template>
      </FormField>

      <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <FormField label="Valor (R$)" id="receita-valor" required>
          <template #default="{ id, inputClass, describedBy, invalid }">
            <div class="relative">
              <span class="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-xs font-semibold text-ink-muted">R$</span>
              <input
                :id="id"
                type="text"
                inputmode="numeric"
                :value="formatMoney(form.valor)"
                :class="[inputClass, 'pl-9 font-bold tabular-nums-money']"
                :aria-describedby="describedBy"
                :aria-invalid="invalid || undefined"
                placeholder="0,00"
                required
                @input="onMoneyInput"
              />
            </div>
          </template>
        </FormField>

        <FormField label="Data do Recebimento" id="receita-data" required>
          <template #default="{ id, inputClass, describedBy, invalid }">
            <input
              :id="id"
              v-model="form.data"
              type="date"
              :class="inputClass"
              :aria-describedby="describedBy"
              :aria-invalid="invalid || undefined"
              required
            />
          </template>
        </FormField>
      </div>
    </form>

    <template #footer>
      <BaseButton variant="secondary" :disabled="saving" @click="onClose(false)">Cancelar</BaseButton>
      <BaseButton variant="primary" type="submit" form="receita-extra-form" :loading="saving">Salvar</BaseButton>
    </template>
  </BaseModal>
</template>

<script setup>
import { computed, ref, watch } from "vue"
import financeiroApi from "@/api/financeiro"
import { useToast } from "@/composables/useToast"
import BaseModal from "@/components/ui/BaseModal.vue"
import BaseButton from "@/components/ui/BaseButton.vue"
import FormField from "@/components/ui/FormField.vue"

const props = defineProps({
  modelValue: { type: Boolean, required: true },
  periodoId: { type: [Number, String], default: null },
  receita: { type: Object, default: null },
})
const emit = defineEmits(["update:modelValue", "saved"])

const toast = useToast()
const saving = ref(false)
const formError = ref("")

const editing = computed(() => Boolean(props.receita?.id))

function today() {
  return new Date().toISOString().substring(0, 10)
}

function emptyForm() {
  return {
    periodo: props.periodoId,
    descricao: "",
    tipo: "ALUGUEL_VAGA",
    valor: 100.00,
    data: today(),
    unidade: null,
  }
}

const form = ref(emptyForm())

function formatMoney(val) {
  if (val === undefined || val === null || val === "") return "0,00"
  return Number(val).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

function onMoneyInput(event) {
  const digits = event.target.value.replace(/\D/g, "")
  if (!digits) {
    form.value.valor = 0
    event.target.value = "0,00"
    return
  }
  const num = parseInt(digits, 10) / 100
  form.value.valor = num
  event.target.value = num.toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

function initForm() {
  formError.value = ""
  if (props.receita) {
    const valor = typeof props.receita.valor === "string"
      ? parseFloat(props.receita.valor) || 0
      : Number(props.receita.valor) || 0
    form.value = { ...props.receita, valor }
  } else {
    form.value = emptyForm()
  }
}

watch(() => props.modelValue, open => {
  if (open) initForm()
})

function onClose(value) {
  if (saving.value) return
  emit("update:modelValue", value)
}

function extractErrorMessage(err) {
  const errData = err.response?.data
  if (typeof errData === "string" && errData) return errData
  if (errData && typeof errData === "object") {
    if (errData.detail) return errData.detail
    if (errData.error) return errData.error
    const entries = Object.entries(errData)
      .map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join(" ") : value}`)
      .filter(Boolean)
    if (entries.length) return entries.join(" | ")
  }
  return "Erro ao salvar receita extra."
}

async function salvar() {
  if (!props.periodoId) {
    formError.value = "Selecione um período antes de salvar a receita extra."
    return
  }
  saving.value = true
  formError.value = ""
  try {
    const payload = { ...form.value, periodo: props.periodoId }
    if (editing.value) {
      await financeiroApi.updateReceitaExtra(props.receita.id, payload)
    } else {
      await financeiroApi.createReceitaExtra(payload)
    }
    toast.success(editing.value ? "Receita extra atualizada com sucesso." : "Receita extra cadastrada com sucesso.")
    emit("saved")
    emit("update:modelValue", false)
  } catch (err) {
    console.error("Erro ao salvar receita extra:", err)
    const msg = extractErrorMessage(err)
    formError.value = msg
    toast.error(msg)
  } finally {
    saving.value = false
  }
}
</script>
