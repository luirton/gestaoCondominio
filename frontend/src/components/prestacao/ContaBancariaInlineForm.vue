<template>
  <section
    v-if="modelValue"
    id="conta-bancaria-inline"
    class="rounded-xl border border-emerald-200 bg-emerald-50/50 p-3.5"
    aria-label="Cadastro de conta bancária do condomínio"
  >
    <div class="mb-3 flex items-center justify-between border-b border-emerald-200 pb-2">
      <h5 class="text-xs font-bold uppercase tracking-wider text-emerald-800">
        Cadastrar Conta Bancária do Condomínio
      </h5>
      <BaseButton
        variant="ghost"
        size="xs"
        icon-only
        aria-label="Recolher cadastro de conta bancária"
        @click="fechar"
      >
        <template #icon-left><X class="h-3.5 w-3.5" aria-hidden="true" /></template>
      </BaseButton>
    </div>

    <form class="space-y-3" novalidate @submit.prevent="salvar">
      <p
        v-if="error"
        role="alert"
        class="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-medium text-rose-800"
      >
        {{ error }}
      </p>

      <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <FormField label="Banco / Instituição" id="conta-banco" required>
          <template #default="{ id, inputClass, describedBy, invalid }">
            <input
              :id="id"
              v-model="formConta.banco_nome"
              type="text"
              :class="inputClass"
              :aria-describedby="describedBy"
              :aria-invalid="invalid || undefined"
              placeholder="Ex: Banco Inter, Caixa, Nubank"
              required
            />
          </template>
        </FormField>

        <FormField label="Tipo de Conta" id="conta-tipo" required>
          <template #default="{ id, inputClass, describedBy, invalid }">
            <select
              :id="id"
              v-model="formConta.tipo_conta"
              :class="inputClass"
              :aria-describedby="describedBy"
              :aria-invalid="invalid || undefined"
              required
            >
              <option value="CORRENTE">Conta Corrente</option>
              <option value="APLICACAO">Aplicação Financeira / CDB</option>
              <option value="POUPANCA">Conta Poupança</option>
              <option value="RESERVA">Reserva / Férias e 13º</option>
              <option value="OUTRO">Outro Tipo</option>
            </select>
          </template>
        </FormField>
      </div>

      <FormField label="Descrição / Identificação" id="conta-descricao" required>
        <template #default="{ id, inputClass, describedBy, invalid }">
          <input
            :id="id"
            v-model="formConta.descricao"
            type="text"
            :class="inputClass"
            :aria-describedby="describedBy"
            :aria-invalid="invalid || undefined"
            placeholder="Ex: Conta Corrente Operacional"
            required
          />
        </template>
      </FormField>

      <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <FormField label="Agência" id="conta-agencia">
          <template #default="{ id, inputClass, describedBy }">
            <input
              :id="id"
              v-model="formConta.agencia"
              type="text"
              :class="inputClass"
              :aria-describedby="describedBy"
              placeholder="0001"
            />
          </template>
        </FormField>

        <FormField label="Número da Conta" id="conta-numero">
          <template #default="{ id, inputClass, describedBy }">
            <input
              :id="id"
              v-model="formConta.conta"
              type="text"
              :class="inputClass"
              :aria-describedby="describedBy"
              placeholder="1234567-8"
            />
          </template>
        </FormField>
      </div>

      <div class="flex justify-end gap-2 border-t border-emerald-200 pt-3">
        <BaseButton variant="secondary" size="sm" :disabled="saving" @click="fechar">
          Cancelar
        </BaseButton>
        <BaseButton variant="primary" size="sm" type="submit" :loading="saving">
          Salvar Conta
        </BaseButton>
      </div>
    </form>
  </section>
</template>

<script setup>
import { ref, watch } from "vue"
import { X } from "lucide-vue-next"
import BaseButton from "@/components/ui/BaseButton.vue"
import FormField from "@/components/ui/FormField.vue"

const props = defineProps({
  modelValue: { type: Boolean, required: true },
  condominioId: { type: [Number, String], default: null },
  saving: { type: Boolean, default: false },
  error: { type: String, default: "" },
})
const emit = defineEmits(["update:modelValue", "submit"])

function emptyForm() {
  return {
    banco_nome: "Banco Inter",
    tipo_conta: "CORRENTE",
    descricao: "",
    agencia: "",
    conta: "",
  }
}

const formConta = ref(emptyForm())

watch(
  () => props.modelValue,
  (aberto) => {
    if (aberto) formConta.value = emptyForm()
  }
)

function fechar() {
  if (props.saving) return
  emit("update:modelValue", false)
}

function salvar() {
  const payload = { ...formConta.value }
  if (props.condominioId !== null && props.condominioId !== undefined && props.condominioId !== "") {
    payload.condominio = props.condominioId
  }
  emit("submit", payload)
}
</script>
