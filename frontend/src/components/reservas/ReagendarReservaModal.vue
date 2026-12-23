<template>
  <BaseModal
    :model-value="modelValue"
    title="Reagendar Reserva"
    :subtitle="`${reserva?.unidade_identificador || ''} • Atual: ${formatarDataBR(reserva?.data_reserva)}`"
    size="md"
    :persistent="salvando"
    @update:model-value="onUpdateModelValue"
  >
    <form id="reagendar-reserva-form" class="space-y-4 text-xs" @submit.prevent="emit('submit')">
      <p v-if="erro" role="alert" class="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3 font-medium text-rose-700">
        <AlertTriangle class="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
        <span>{{ erro }}</span>
      </p>

      <p class="rounded-xl border border-indigo-200 bg-indigo-50 p-3 text-[11px] leading-relaxed text-indigo-900">
        Ao confirmar o reagendamento, a data atual
        <strong>({{ formatarDataBR(reserva?.data_reserva) }})</strong> será automaticamente liberada no calendário para outros moradores.
      </p>

      <FormField label="Nova Data Desejada" id="reagendar-nova-data" required>
        <template #default="{ id, inputClass, describedBy, invalid }">
          <input
            :id="id"
            :value="novaData"
            type="date"
            required
            :class="inputClass"
            :aria-describedby="describedBy"
            :aria-invalid="invalid || undefined"
            @input="emit('update:novaData', $event.target.value)"
          />
        </template>
      </FormField>

      <FormField v-if="permiteTurnos" label="Turno" id="reagendar-turno" required>
        <template #default="{ id, inputClass, describedBy }">
          <select
            :id="id"
            :value="turno"
            :class="inputClass"
            :aria-describedby="describedBy"
            @change="emit('update:turno', $event.target.value)"
          >
            <option value="DIA_INTEIRO">Dia Inteiro</option>
            <option value="DIURNO">Diurno (Manhã / Tarde)</option>
            <option value="NOTURNO">Noturno</option>
          </select>
        </template>
      </FormField>

      <FormField label="Motivo / Observação (Opcional)" id="reagendar-motivo">
        <template #default="{ id, inputClass, describedBy }">
          <input
            :id="id"
            :value="motivo"
            type="text"
            placeholder="Ex: Mudança na data da comemoração"
            :class="inputClass"
            :aria-describedby="describedBy"
            @input="emit('update:motivo', $event.target.value)"
          />
        </template>
      </FormField>
    </form>

    <template #footer>
      <BaseButton variant="secondary" :disabled="salvando" @click="emit('update:modelValue', false)">
        Voltar
      </BaseButton>
      <BaseButton variant="primary" type="submit" form="reagendar-reserva-form" :loading="salvando">
        {{ salvando ? 'Reagendando...' : 'Confirmar Nova Data' }}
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
  reserva: { type: Object, default: null },
  permiteTurnos: { type: Boolean, default: false },
  novaData: { type: String, default: "" },
  turno: { type: String, default: "DIA_INTEIRO" },
  motivo: { type: String, default: "" },
  salvando: { type: Boolean, default: false },
  erro: { type: String, default: "" },
})

const emit = defineEmits([
  "update:modelValue",
  "update:novaData",
  "update:turno",
  "update:motivo",
  "submit",
])

function onUpdateModelValue(value) {
  emit("update:modelValue", value)
}

function formatarDataBR(iso) {
  if (!iso) return "—"
  const [y, m, d] = String(iso).split("-")
  return `${d}/${m}/${y}`
}
</script>
