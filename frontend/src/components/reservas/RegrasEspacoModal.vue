<template>
  <BaseModal
    :model-value="modelValue"
    :title="criandoNovo ? 'Novo Espaço Reservável' : 'Configurações & Regras do Espaço'"
    subtitle="Defina prazos, limites, inadimplência e termos do espaço reservável"
    size="lg"
    :persistent="salvando"
    @update:model-value="onUpdateModelValue"
  >
    <form id="regras-espaco-form" class="space-y-4 text-xs" @submit.prevent="emit('submit')">
      <p v-if="erro" role="alert" class="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3 font-medium text-rose-700">
        <AlertTriangle class="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
        <span>{{ erro }}</span>
      </p>

      <div class="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <div class="sm:col-span-2">
          <FormField label="Nome do Espaço" id="regras-nome" required>
            <template #default="{ id, inputClass, describedBy, invalid }">
              <input
                :id="id"
                v-model="form.nome"
                type="text"
                required
                :class="inputClass"
                :aria-describedby="describedBy"
                :aria-invalid="invalid || undefined"
              />
            </template>
          </FormField>
        </div>

        <FormField label="Capacidade (Pessoas)" id="regras-capacidade">
          <template #default="{ id, inputClass, describedBy }">
            <input
              :id="id"
              v-model.number="form.capacidade_pessoas"
              type="number"
              min="1"
              :class="inputClass"
              :aria-describedby="describedBy"
            />
          </template>
        </FormField>
      </div>

      <FormField label="Descrição Curta" id="regras-descricao">
        <template #default="{ id, inputClass, describedBy }">
          <input
            :id="id"
            v-model="form.descricao"
            type="text"
            :class="inputClass"
            :aria-describedby="describedBy"
          />
        </template>
      </FormField>

      <div class="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <FormField label="Taxa de Uso (R$)" id="regras-taxa">
          <template #default="{ id, describedBy, invalid }">
            <CurrencyInput
              v-model="form.taxa_reserva"
              :id="id"
              :aria-describedby="describedBy"
              :invalid="invalid"
              size="md"
              :nullable="false"
              :allow-zero="true"
              :min="0"
              placeholder="0,00"
            />
          </template>
        </FormField>

        <FormField label="Antecedência Mín. (dias)" id="regras-ante-min">
          <template #default="{ id, inputClass, describedBy }">
            <input
              :id="id"
              v-model.number="form.antecedencia_minima_dias"
              type="number"
              min="0"
              :class="inputClass"
              :aria-describedby="describedBy"
            />
          </template>
        </FormField>

        <FormField label="Antecedência Máx. (dias)" id="regras-ante-max">
          <template #default="{ id, inputClass, describedBy }">
            <input
              :id="id"
              v-model.number="form.antecedencia_maxima_dias"
              type="number"
              min="1"
              :class="inputClass"
              :aria-describedby="describedBy"
            />
          </template>
        </FormField>

        <FormField label="Prazo Cancel./Reag. (dias)" id="regras-prazo-cancel">
          <template #default="{ id, inputClass, describedBy }">
            <input
              :id="id"
              v-model.number="form.prazo_cancelamento_dias"
              type="number"
              min="0"
              :class="inputClass"
              :aria-describedby="describedBy"
            />
          </template>
        </FormField>
      </div>

      <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <FormField label="Limite de Reservas / Mês por Unidade (0 = livre)" id="regras-limite-mes">
          <template #default="{ id, inputClass, describedBy }">
            <input
              :id="id"
              v-model.number="form.limite_reservas_mes_unidade"
              type="number"
              min="0"
              :class="inputClass"
              :aria-describedby="describedBy"
            />
          </template>
        </FormField>

        <div class="flex flex-col justify-center space-y-2 pt-2">
          <div class="flex items-center gap-2">
            <input
              id="regras-bloquear-inadimplentes"
              v-model="form.bloquear_inadimplentes"
              type="checkbox"
              class="rounded border-slate-300 text-blue-600 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
            />
            <label for="regras-bloquear-inadimplentes" class="cursor-pointer font-semibold text-ink-body">
              Bloquear unidades inadimplentes
            </label>
          </div>

          <div class="flex items-center gap-2">
            <input
              id="regras-exigir-aprovacao"
              v-model="form.exigir_aprovacao"
              type="checkbox"
              class="rounded border-slate-300 text-blue-600 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
            />
            <label for="regras-exigir-aprovacao" class="cursor-pointer font-semibold text-ink-body">
              Exigir aprovação prévia do Síndico/Subsíndico
            </label>
          </div>

          <div class="flex items-center gap-2">
            <input
              id="regras-permite-turnos"
              v-model="form.permite_turnos"
              type="checkbox"
              class="rounded border-slate-300 text-blue-600 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
            />
            <label for="regras-permite-turnos" class="cursor-pointer font-semibold text-ink-body">
              Habilitar reserva por turnos (Diurno / Noturno)
            </label>
          </div>
        </div>
      </div>

      <FormField label="Termo de Uso / Regimento do Espaço" id="regras-termo-uso">
        <template #default="{ id, inputClass, describedBy }">
          <textarea
            :id="id"
            v-model="form.termo_uso"
            rows="4"
            :class="inputClass"
            :aria-describedby="describedBy"
          ></textarea>
        </template>
      </FormField>
    </form>

    <template #footer>
      <BaseButton
        v-if="!criandoNovo"
        variant="secondary"
        class="mr-auto"
        :disabled="salvando"
        @click="emit('iniciar-novo-espaco')"
      >
        <template #icon-left><Plus class="h-3.5 w-3.5" aria-hidden="true" /></template>
        Criar novo espaço
      </BaseButton>
      <BaseButton variant="secondary" :disabled="salvando" @click="emit('update:modelValue', false)">
        Cancelar
      </BaseButton>
      <BaseButton variant="primary" type="submit" form="regras-espaco-form" :loading="salvando">
        {{ salvando ? 'Salvando...' : 'Salvar Regras' }}
      </BaseButton>
    </template>
  </BaseModal>
</template>

<script setup>
import { AlertTriangle, Plus } from "lucide-vue-next"
import BaseModal from "@/components/ui/BaseModal.vue"
import BaseButton from "@/components/ui/BaseButton.vue"
import FormField from "@/components/ui/FormField.vue"
import CurrencyInput from "@/components/ui/CurrencyInput.vue"

defineProps({
  modelValue: { type: Boolean, required: true },
  form: { type: Object, required: true },
  criandoNovo: { type: Boolean, default: false },
  salvando: { type: Boolean, default: false },
  erro: { type: String, default: "" },
})

const emit = defineEmits(["update:modelValue", "submit", "iniciar-novo-espaco"])

function onUpdateModelValue(value) {
  emit("update:modelValue", value)
}
</script>
