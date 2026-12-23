<template>
  <BaseModal
    :model-value="modelValue"
    :title="editing ? 'Editar Despesa' : 'Nova Despesa'"
    subtitle="Despesas fixas e variáveis com comprovante fiscal."
    size="lg"
    :persistent="saving"
    @update:model-value="onClose"
  >
    <form id="despesa-form" class="space-y-4" novalidate @submit.prevent="salvar">
      <p
        v-if="formError"
        role="alert"
        class="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-sm font-medium text-rose-800"
      >
        {{ formError }}
      </p>

      <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <FormField label="Tipo de Despesa" id="despesa-tipo" required>
          <template #default="{ id, inputClass, describedBy, invalid }">
            <select
              :id="id"
              v-model="form.tipo"
              :class="inputClass"
              :aria-describedby="describedBy"
              :aria-invalid="invalid || undefined"
              required
            >
              <option value="FIXA">Despesa Fixa</option>
              <option value="VARIAVEL">Despesa Variável</option>
            </select>
          </template>
        </FormField>

        <FormField label="Categoria" id="despesa-categoria" required>
          <template #default="{ id, inputClass, describedBy, invalid }">
            <select
              :id="id"
              v-model="form.categoria"
              :class="inputClass"
              :aria-describedby="describedBy"
              :aria-invalid="invalid || undefined"
              required
            >
              <option v-for="c in categorias" :key="c.value" :value="c.value">{{ c.label }}</option>
            </select>
          </template>
        </FormField>
      </div>

      <FormField label="Descrição" id="despesa-descricao" required>
        <template #default="{ id, inputClass, describedBy, invalid }">
          <input
            :id="id"
            v-model="form.descricao"
            type="text"
            :class="inputClass"
            :aria-describedby="describedBy"
            :aria-invalid="invalid || undefined"
            placeholder="Ex: REF. 10/2026 - ENEL"
            required
          />
        </template>
      </FormField>

      <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <FormField label="Fornecedor / Beneficiário" id="despesa-fornecedor">
          <template #default="{ id, inputClass, describedBy }">
            <input
              :id="id"
              v-model="form.fornecedor"
              type="text"
              :class="inputClass"
              :aria-describedby="describedBy"
              placeholder="Ex: Enel Ceará"
            />
          </template>
        </FormField>

        <FormField label="Nº NF / Recibo / Cupom" id="despesa-documento">
          <template #default="{ id, inputClass, describedBy }">
            <input
              :id="id"
              v-model="form.numero_documento"
              type="text"
              :class="inputClass"
              :aria-describedby="describedBy"
              placeholder="Ex: NF 4543"
            />
          </template>
        </FormField>
      </div>

      <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <FormField label="Valor (R$)" id="despesa-valor" required>
          <template #default="{ id, inputClass, describedBy, invalid }">
            <div class="relative">
              <span class="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-xs font-semibold text-ink-muted">R$</span>
              <input
                :id="id"
                type="text"
                inputmode="numeric"
                :value="formatMoney(form.valor)"
                :class="[inputClass, 'pl-9 font-semibold tabular-nums-money']"
                :aria-describedby="describedBy"
                :aria-invalid="invalid || undefined"
                placeholder="0,00"
                required
                @input="onMoneyInput"
              />
            </div>
          </template>
        </FormField>

        <FormField label="Data de Pagamento" id="despesa-data" required>
          <template #default="{ id, inputClass, describedBy, invalid }">
            <input
              :id="id"
              v-model="form.data_pagamento"
              type="date"
              :class="inputClass"
              :aria-describedby="describedBy"
              :aria-invalid="invalid || undefined"
              required
            />
          </template>
        </FormField>
      </div>

      <FormField
        label="Comprovante (PDF ou Imagem)"
        id="despesa-comprovante"
        hint="Formatos aceitos: PDF ou imagem. O arquivo é opcional."
      >
        <template #default="{ id, inputClass, describedBy }">
          <input
            :id="id"
            type="file"
            accept=".pdf,image/*"
            :class="[inputClass, 'file:mr-3 file:rounded-lg file:border-0 file:bg-brand-50 file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-brand-700']"
            :aria-describedby="describedBy"
            @change="onFileChange"
          />
        </template>
      </FormField>
      <p v-if="arquivoNome" class="text-xs text-ink-muted">Arquivo selecionado: {{ arquivoNome }}</p>
    </form>

    <template #footer>
      <BaseButton variant="secondary" :disabled="saving" @click="onClose(false)">Cancelar</BaseButton>
      <BaseButton variant="primary" type="submit" form="despesa-form" :loading="saving">Salvar</BaseButton>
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
  despesa: { type: Object, default: null },
})
const emit = defineEmits(["update:modelValue", "saved"])

const toast = useToast()
const saving = ref(false)
const formError = ref("")
const arquivo = ref(null)
const arquivoNome = ref("")

const categorias = [
  { value: "SALARIO", label: "Salário Funcionários" },
  { value: "ANTECIPACAO_SALARIO", label: "Antecipação de Salário" },
  { value: "FERIAS", label: "Férias" },
  { value: "DECIMO_TERCEIRO", label: "13º Salário" },
  { value: "GPS", label: "GPS / Previdência" },
  { value: "FGTS", label: "FGTS" },
  { value: "ZELADOR_DIARISTA", label: "Zelador Diarista" },
  { value: "TRANSPORTE", label: "Transporte Funcionários" },
  { value: "REFEICAO", label: "Refeições Funcionários" },
  { value: "SINDICO", label: "Pró-Labore Síndico" },
  { value: "ENEL", label: "Energia (Enel)" },
  { value: "AGUA_CAGECE", label: "Água / Cagece" },
  { value: "CONTABILIDADE", label: "Contador / Assessoria" },
  { value: "DEDETIZACAO", label: "Dedetização" },
  { value: "COLETA_RESIDUOS", label: "Coleta de Resíduos" },
  { value: "MATERIAL_LIMPEZA", label: "Material de Limpeza" },
  { value: "MANUTENCAO", label: "Manutenção / Obras" },
  { value: "EXTRA_PORTARIA", label: "Serviço Extra Portaria" },
  { value: "CERTIFICADO_DIGITAL", label: "Certificado Digital" },
  { value: "EQUIPAMENTOS", label: "Equipamentos e Insumos" },
  { value: "OUTRO", label: "Outros" },
]

const editing = computed(() => Boolean(props.despesa?.id))

function emptyForm() {
  return {
    tipo: "FIXA",
    categoria: "SALARIO",
    descricao: "",
    fornecedor: "",
    numero_documento: "",
    valor: 0,
    data_pagamento: new Date().toISOString().substring(0, 10),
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

function onFileChange(event) {
  const file = event.target.files?.[0] || null
  arquivo.value = file
  arquivoNome.value = file?.name || ""
}

function initForm() {
  formError.value = ""
  arquivo.value = null
  arquivoNome.value = ""
  if (props.despesa) {
    const valor = typeof props.despesa.valor === "string"
      ? parseFloat(props.despesa.valor) || 0
      : Number(props.despesa.valor) || 0
    form.value = { ...props.despesa, valor }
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

async function salvar() {
  if (!props.periodoId) {
    formError.value = "Selecione um período antes de salvar a despesa."
    return
  }
  saving.value = true
  formError.value = ""
  try {
    const formData = new FormData()
    formData.append("periodo", props.periodoId)
    formData.append("tipo", form.value.tipo)
    formData.append("categoria", form.value.categoria)
    formData.append("descricao", form.value.descricao)
    formData.append("fornecedor", form.value.fornecedor || "")
    formData.append("numero_documento", form.value.numero_documento || "")
    const valNumerico = typeof form.value.valor === "number"
      ? form.value.valor
      : parseFloat(String(form.value.valor).replace(/\./g, "").replace(",", ".")) || 0
    formData.append("valor", valNumerico.toFixed(2))
    formData.append("data_pagamento", form.value.data_pagamento)
    if (arquivo.value) formData.append("comprovante", arquivo.value)

    if (editing.value) {
      await financeiroApi.updateDespesa(props.despesa.id, formData)
    } else {
      await financeiroApi.createDespesa(formData)
    }
    toast.success(editing.value ? "Despesa atualizada com sucesso." : "Despesa cadastrada com sucesso.")
    emit("saved")
    emit("update:modelValue", false)
  } catch (err) {
    console.error("Erro ao salvar despesa:", err)
    const errData = err.response?.data
    let msg = "Erro ao salvar despesa."
    if (typeof errData === "string" && errData) {
      msg = errData
    } else if (errData && typeof errData === "object") {
      msg = Object.entries(errData)
        .map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join(" ") : value}`)
        .join(" | ")
    }
    formError.value = msg
    toast.error(msg)
  } finally {
    saving.value = false
  }
}
</script>
