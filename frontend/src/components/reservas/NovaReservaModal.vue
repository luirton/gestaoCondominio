<template>
  <BaseModal
    :model-value="modelValue"
    :title="`Nova Reserva • ${espaco?.nome || ''}`"
    :subtitle="isGestor ? 'Agendamento pela Administração ou Morador' : 'Agendamento para sua unidade'"
    size="md"
    :persistent="salvando"
    @update:model-value="onUpdateModelValue"
  >
    <form id="nova-reserva-form" class="space-y-4 text-xs" @submit.prevent="emit('submit')">
      <p v-if="erro" role="alert" class="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3 font-medium text-rose-700">
        <AlertTriangle class="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
        <span>{{ erro }}</span>
      </p>

      <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <FormField label="Unidade" id="nova-reserva-unidade" required>
          <template #default="{ id, inputClass, describedBy, invalid }">
            <select
              :id="id"
              v-model="form.unidade"
              required
              :class="inputClass"
              :aria-describedby="describedBy"
              :aria-invalid="invalid || undefined"
            >
              <option value="" disabled>Selecione a unidade...</option>
              <option v-for="u in unidadesDisponiveis" :key="u.id" :value="u.id">
                {{ u.identificador }}{{ u.bloco_torre ? ` (${u.bloco_torre})` : "" }}
              </option>
            </select>
          </template>
        </FormField>

        <FormField label="Data da Reserva" id="nova-reserva-data" required>
          <template #default="{ id, inputClass, describedBy, invalid }">
            <input
              :id="id"
              v-model="form.data_reserva"
              type="date"
              required
              :class="inputClass"
              :aria-describedby="describedBy"
              :aria-invalid="invalid || undefined"
            />
          </template>
        </FormField>
      </div>

      <FormField v-if="espaco?.permite_turnos" label="Turno" id="nova-reserva-turno" required>
        <template #default="{ id, inputClass, describedBy, invalid }">
          <select
            :id="id"
            v-model="form.turno"
            :class="inputClass"
            :aria-describedby="describedBy"
            :aria-invalid="invalid || undefined"
          >
            <option value="DIA_INTEIRO">Dia Inteiro</option>
            <option value="DIURNO">Diurno (Manhã / Tarde)</option>
            <option value="NOTURNO">Noturno</option>
          </select>
        </template>
      </FormField>

      <div class="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <div class="sm:col-span-2">
          <FormField label="Ocasião / Evento (Opcional)" id="nova-reserva-evento">
            <template #default="{ id, inputClass, describedBy }">
              <input
                :id="id"
                v-model="form.titulo_evento"
                type="text"
                placeholder="Ex: Aniversário, Confraternização em família"
                :class="inputClass"
                :aria-describedby="describedBy"
              />
            </template>
          </FormField>
        </div>

        <FormField label="Convidados" id="nova-reserva-convidados">
          <template #default="{ id, inputClass, describedBy }">
            <input
              :id="id"
              v-model.number="form.quantidade_convidados"
              type="number"
              min="0"
              :max="isGestor ? 999 : (espaco?.capacidade_pessoas || 200)"
              :class="inputClass"
              :aria-describedby="describedBy"
            />
          </template>
        </FormField>
      </div>

      <FormField label="Observações (Opcional)" id="nova-reserva-observacoes">
        <template #default="{ id, inputClass, describedBy }">
          <textarea
            :id="id"
            v-model="form.observacoes"
            rows="2"
            placeholder="Alguma observação para a portaria ou administração..."
            :class="inputClass"
            :aria-describedby="describedBy"
          ></textarea>
        </template>
      </FormField>

      <!-- Termo de Uso -->
      <div v-if="espaco?.termo_uso" class="space-y-2 rounded-xl border border-surface-border bg-surface-subtle p-3">
        <span class="block text-[11px] font-bold uppercase tracking-wider text-ink-body">
          Termo de Responsabilidade &amp; Uso
        </span>
        <p class="max-h-28 overflow-y-auto whitespace-pre-line text-[11px] leading-relaxed text-ink-body">
          {{ espaco.termo_uso }}
        </p>
        <div class="flex items-start gap-2 pt-1">
          <input
            id="nova-reserva-termo"
            v-model="form.aceitou_termo"
            type="checkbox"
            required
            class="mt-0.5 rounded border-slate-300 text-blue-600 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
          />
          <label for="nova-reserva-termo" class="cursor-pointer text-xs font-semibold text-ink-body">
            Declaro ciência e concordo com as normas de uso do {{ espaco.nome }}.
          </label>
        </div>
      </div>
    </form>

    <template #footer>
      <BaseButton variant="secondary" :disabled="salvando" @click="emit('update:modelValue', false)">
        Cancelar
      </BaseButton>
      <BaseButton variant="primary" type="submit" form="nova-reserva-form" :loading="salvando">
        {{ salvando ? 'Confirmando...' : 'Confirmar Reserva' }}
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
  espaco: { type: Object, default: null },
  unidadesDisponiveis: { type: Array, default: () => [] },
  form: { type: Object, required: true },
  isGestor: { type: Boolean, default: false },
  salvando: { type: Boolean, default: false },
  erro: { type: String, default: "" },
})

const emit = defineEmits(["update:modelValue", "submit"])

function onUpdateModelValue(value) {
  emit("update:modelValue", value)
}
</script>
