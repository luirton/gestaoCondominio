<template>
  <BaseModal
    :model-value="modelValue"
    :title="titulo"
    :subtitle="grupo?.responsavel?.nome || ''"
    size="lg"
    :persistent="enviando"
    @update:model-value="onUpdateModelValue"
  >
    <form id="boleto-individual-form" class="space-y-4" @submit.prevent="emit('submit')">
      <FormField label="Destinatário(s)" id="individual-email" required>
        <template #default="{ id, inputClass, describedBy, invalid }">
          <input
            :id="id"
            v-model="form.email"
            required
            type="text"
            placeholder="morador@email.com (separe múltiplos por vírgula)"
            :class="inputClass"
            :aria-describedby="describedBy"
            :aria-invalid="invalid || undefined"
          />
        </template>
      </FormField>

      <FormField label="Assunto do E-mail" id="individual-assunto" required>
        <template #default="{ id, inputClass, describedBy, invalid }">
          <input
            :id="id"
            v-model="form.assunto"
            required
            type="text"
            :class="[inputClass, 'font-medium']"
            :aria-describedby="describedBy"
            :aria-invalid="invalid || undefined"
          />
        </template>
      </FormField>

      <FormField label="Mensagem do E-mail" id="individual-mensagem" required>
        <template #default="{ id, inputClass, describedBy, invalid }">
          <textarea
            :id="id"
            v-model="form.mensagem"
            rows="7"
            required
            :class="[inputClass, 'leading-relaxed']"
            :aria-describedby="describedBy"
            :aria-invalid="invalid || undefined"
          ></textarea>
        </template>
      </FormField>

      <!-- Resumo dos Boletos e Upload Avulso Extra -->
      <div class="space-y-2.5 rounded-xl border border-surface-border bg-surface-subtle p-3.5">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <span class="text-xs font-bold text-ink-primary">Anexos de Boleto ({{ boletos.length }})</span>
          <input
            ref="inputExtraRef"
            type="file"
            multiple
            accept=".pdf,application/pdf"
            class="hidden"
            aria-hidden="true"
            tabindex="-1"
            @change="onExtrasChange"
          />
          <BaseButton variant="ghost" size="xs" @click="abrirExtras">
            <template #icon-left><Paperclip class="h-3.5 w-3.5" aria-hidden="true" /></template>
            Adicionar PDF avulso
          </BaseButton>
        </div>

        <div v-if="boletos.length > 0" class="flex flex-wrap gap-1.5">
          <span
            v-for="(arq, idx) in boletos"
            :key="idx"
            class="inline-flex items-center gap-1.5 rounded-lg border border-blue-200 bg-blue-50 px-2.5 py-1 text-xs font-medium text-blue-800"
          >
            <Paperclip class="h-3 w-3 shrink-0" aria-hidden="true" />
            <span class="max-w-[260px] truncate">{{ arq.name }}</span>
            <button
              v-if="arq._extra"
              type="button"
              :aria-label="`Remover anexo ${arq.name}`"
              class="font-bold text-rose-600 hover:text-rose-800 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
              @click="emit('remover-extra', arq._extraIndex)"
            >
              <X class="h-3.5 w-3.5" aria-hidden="true" />
            </button>
          </span>
        </div>
        <p v-else class="text-xs text-amber-700">
          Nenhum boleto vinculado da pasta para {{ grupo?.unidades_rotulo }}. Use "Adicionar PDF avulso" para anexar o boleto.
        </p>
      </div>

      <!-- Opção de anexar Aviso(s) de Débito separado(s) por unidade em atraso -->
      <div v-if="grupo?.possui_inadimplencia" class="rounded-xl border border-rose-200 bg-rose-50/70 p-3.5">
        <div class="flex items-start gap-2.5">
          <input
            id="individual-anexar-inadimplencia"
            type="checkbox"
            :checked="form.anexar_inadimplencia"
            class="mt-0.5 h-4 w-4 rounded border-rose-300 text-rose-600 focus-visible:outline focus-visible:outline-2 focus-visible:outline-rose-600"
            @change="emit('toggle-inadimplencia', $event.target.checked)"
          />
          <label for="individual-anexar-inadimplencia" class="cursor-pointer text-xs leading-snug text-rose-900">
            <span class="font-bold">Anexar PDF(s) de Aviso de Débito ({{ grupo.unidades_inadimplentes_rotulo }})</span>
            <span class="mt-0.5 block text-[11px] text-rose-700">
              Será anexado 1 PDF separado de Aviso de Débito para cada unidade inadimplente deste proprietário (Total: {{ formatMoeda(grupo.total_inadimplencia) }}).
            </span>
          </label>
        </div>
      </div>

      <p v-if="erro" role="alert" class="rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs font-medium text-rose-700">
        {{ erro }}
      </p>
    </form>

    <template #footer>
      <BaseButton variant="secondary" :disabled="enviando" @click="emit('update:modelValue', false)">
        Cancelar
      </BaseButton>
      <BaseButton
        variant="primary"
        type="submit"
        form="boleto-individual-form"
        :loading="enviando"
        :disabled="boletos.length === 0 && !form.anexar_inadimplencia"
      >
        {{ enviando ? 'Enviando E-mail...' : 'Confirmar e Enviar' }}
      </BaseButton>
    </template>
  </BaseModal>
</template>

<script setup>
import { computed, ref } from "vue"
import { Paperclip, X } from "lucide-vue-next"
import BaseModal from "@/components/ui/BaseModal.vue"
import BaseButton from "@/components/ui/BaseButton.vue"
import FormField from "@/components/ui/FormField.vue"

const props = defineProps({
  modelValue: { type: Boolean, required: true },
  grupo: { type: Object, default: null },
  form: { type: Object, required: true },
  boletos: { type: Array, default: () => [] },
  arquivosExtras: { type: Array, default: () => [] },
  enviando: { type: Boolean, default: false },
  erro: { type: String, default: "" },
  formatMoeda: { type: Function, required: true },
})

const emit = defineEmits([
  "update:modelValue",
  "submit",
  "toggle-inadimplencia",
  "adicionar-extras",
  "remover-extra",
])

const inputExtraRef = ref(null)

const titulo = computed(() =>
  props.grupo ? `Enviar Boleto — ${props.grupo.unidades_rotulo}` : "Enviar Boleto"
)

function onUpdateModelValue(value) {
  emit("update:modelValue", value)
}

function abrirExtras() {
  if (!inputExtraRef.value) return
  inputExtraRef.value.value = ""
  inputExtraRef.value.click()
}

function onExtrasChange(event) {
  const files = Array.from(event.target.files || [])
  if (files.length > 0) emit("adicionar-extras", files)
  event.target.value = ""
}
</script>
