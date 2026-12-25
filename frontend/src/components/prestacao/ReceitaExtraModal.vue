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
            <option value="ALUGUEL_VAGA_ANTECIPADA">Aluguel de Vagas Antecipadas</option>
            <option value="COTA_ANTECIPADA">Cotas Antecipadas</option>
            <option value="OUTRO">Outra Receita Extra</option>
          </select>
        </template>
      </FormField>

      <FormField label="Unidade Relacionada" id="receita-unidade" :required="isTipoAntecipacao">
        <template #default="{ id, inputClass, describedBy, invalid }">
          <select
            :id="id"
            v-model="form.unidade"
            :class="inputClass"
            :aria-describedby="describedBy"
            :aria-invalid="invalid || undefined"
            :required="isTipoAntecipacao"
          >
            <option v-if="!isTipoAntecipacao" :value="null">Nenhuma (Geral)</option>
            <option v-else :value="null" disabled>Selecione a unidade...</option>
            <option v-for="u in unidades" :key="u.id" :value="u.id">{{ formatUnidadeOption(u) }}</option>
          </select>
        </template>
      </FormField>

      <p
        v-if="isTipoAntecipacao"
        role="note"
        class="rounded-xl border border-brand-200 bg-brand-50 px-3 py-2 text-xs text-brand-900"
      >
        Lançamento individual por unidade e valor (R$). Não entra nas receitas do mês; será somado ao Saldo Contábil do Mês na conciliação bancária.
      </p>

      <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <FormField label="Valor (R$)" id="receita-valor" required>
          <template #default="{ id, describedBy, invalid }">
            <CurrencyInput
              v-model="form.valor"
              :id="id"
              :aria-describedby="describedBy"
              :invalid="invalid"
              size="md"
              :nullable="false"
              required
              :allow-zero="!isTipoAntecipacao"
              :min="isTipoAntecipacao ? 0.01 : 0"
              placeholder="0,00"
            />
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
import CurrencyInput from "@/components/ui/CurrencyInput.vue"

const TIPOS_ANTECIPACAO = ["ALUGUEL_VAGA_ANTECIPADA", "COTA_ANTECIPADA"]

const props = defineProps({
  modelValue: { type: Boolean, required: true },
  periodoId: { type: [Number, String], default: null },
  receita: { type: Object, default: null },
  unidades: { type: Array, default: () => [] },
})
const emit = defineEmits(["update:modelValue", "saved"])

const toast = useToast()
const saving = ref(false)
const formError = ref("")

const editing = computed(() => Boolean(props.receita?.id))

function formatUnidadeOption(u) {
  return u.bloco_torre ? `${u.bloco_torre} - ${u.identificador}` : u.identificador
}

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
const isTipoAntecipacao = computed(() => TIPOS_ANTECIPACAO.includes(form.value.tipo))

function initForm() {
  formError.value = ""
  if (props.receita) {
    const valor = typeof props.receita.valor === "string"
      ? parseFloat(props.receita.valor) || 0
      : Number(props.receita.valor) || 0
    form.value = {
      ...props.receita,
      valor,
      unidade: props.receita.unidade ?? null,
    }
  } else {
    form.value = emptyForm()
  }
}

watch(() => props.modelValue, open => {
  if (open) initForm()
}, { immediate: true })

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
  if (isTipoAntecipacao.value && !form.value.unidade) {
    formError.value = "Selecione a unidade relacionada para lançamentos antecipados."
    return
  }
  if (isTipoAntecipacao.value && Number(form.value.valor || 0) <= 0) {
    formError.value = "Informe um valor maior que zero para lançamentos antecipados."
    return
  }
  saving.value = true
  formError.value = ""
  try {
    const payload = {
      ...form.value,
      valor: Number(Number(form.value.valor || 0).toFixed(2)),
      unidade: form.value.unidade ? Number(form.value.unidade) : null,
      periodo: props.periodoId,
    }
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
