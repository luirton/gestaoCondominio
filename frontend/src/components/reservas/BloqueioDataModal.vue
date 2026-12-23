<template>
  <BaseModal
    :model-value="modelValue"
    title="Bloquear Data no Calendário"
    subtitle="Interdição para manutenção, limpeza ou evento do condomínio"
    size="md"
    :persistent="salvando"
    @update:model-value="onUpdateModelValue"
  >
    <form id="bloqueio-data-form" class="space-y-4 text-xs" @submit.prevent="emit('submit')">
      <p v-if="erro" role="alert" class="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3 font-medium text-rose-700">
        <AlertTriangle class="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
        <span>{{ erro }}</span>
      </p>

      <FormField label="Data a Bloquear" id="bloqueio-data" required>
        <template #default="{ id, inputClass, describedBy, invalid }">
          <input
            :id="id"
            :value="dataBloqueio"
            type="date"
            required
            :class="inputClass"
            :aria-describedby="describedBy"
            :aria-invalid="invalid || undefined"
            @input="emit('update:dataBloqueio', $event.target.value)"
          />
        </template>
      </FormField>

      <FormField v-if="permiteTurnos" label="Turno" id="bloqueio-turno" required>
        <template #default="{ id, inputClass, describedBy }">
          <select
            :id="id"
            :value="turno"
            :class="inputClass"
            :aria-describedby="describedBy"
            @change="emit('update:turno', $event.target.value)"
          >
            <option value="DIA_INTEIRO">Dia Inteiro</option>
            <option value="DIURNO">Diurno</option>
            <option value="NOTURNO">Noturno</option>
          </select>
        </template>
      </FormField>

      <FormField label="Motivo Exibido no Calendário" id="bloqueio-motivo" required>
        <template #default="{ id, inputClass, describedBy, invalid }">
          <input
            :id="id"
            :value="motivo"
            type="text"
            required
            placeholder="Ex: Manutenção da Churrasqueira / Assembleia Geral"
            :class="inputClass"
            :aria-describedby="describedBy"
            :aria-invalid="invalid || undefined"
            @input="emit('update:motivo', $event.target.value)"
          />
        </template>
      </FormField>
    </form>

    <template #footer>
      <BaseButton variant="secondary" :disabled="salvando" @click="emit('update:modelValue', false)">
        Cancelar
      </BaseButton>
      <BaseButton variant="dark" type="submit" form="bloqueio-data-form" :loading="salvando">
        {{ salvando ? 'Salvando...' : 'Bloquear Data' }}
      </BaseButton>
    </template>
  </BaseModal>
</template>

<script setup>
import { AlertTriangle } from "lucide-vue-next"
import BaseModal from "@/components/ui/BaseModal.vue"
import BaseButton from "@/components/ui/BaseButton.vue"
import FormField from "@/components/ui/FormField.vue"

defineProps({
  modelValue: { type: Boolean, required: true },
  permiteTurnos: { type: Boolean, default: false },
  dataBloqueio: { type: String, default: "" },
  turno: { type: String, default: "DIA_INTEIRO" },
  motivo: { type: String, default: "" },
  salvando: { type: Boolean, default: false },
  erro: { type: String, default: "" },
})

const emit = defineEmits([
  "update:modelValue",
  "update:dataBloqueio",
  "update:turno",
  "update:motivo",
  "submit",
])

function onUpdateModelValue(value) {
  emit("update:modelValue", value)
}
</script>
