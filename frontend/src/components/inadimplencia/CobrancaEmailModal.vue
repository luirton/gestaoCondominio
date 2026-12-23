<template>
  <BaseModal
    :model-value="modelValue"
    title="Enviar Cobrança por E-mail"
    :subtitle="subtituloUnidade"
    size="lg"
    :persistent="enviando"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <form id="cobranca-email-form" class="space-y-4 text-xs" @submit.prevent="emit('submit')">
      <FormField
        label="Destinatário(s)"
        id="cobranca-email-destinatario"
        required
        hint="Você pode separar múltiplos e-mails com vírgula."
      >
        <template #default="{ id, inputClass, describedBy, invalid }">
          <input
            :id="id"
            v-model="form.destinatario"
            type="text"
            required
            placeholder="ex: morador@email.com, proprietario@email.com"
            :class="inputClass"
            :aria-describedby="describedBy"
            :aria-invalid="invalid || undefined"
          />
        </template>
      </FormField>

      <FormField label="Assunto do E-mail" id="cobranca-email-assunto" required>
        <template #default="{ id, inputClass, describedBy, invalid }">
          <input
            :id="id"
            v-model="form.assunto"
            type="text"
            required
            :class="inputClass"
            :aria-describedby="describedBy"
            :aria-invalid="invalid || undefined"
          />
        </template>
      </FormField>

      <FormField label="Mensagem do E-mail (Edição Livre)" id="cobranca-email-mensagem" required>
        <template #default="{ id, inputClass, describedBy, invalid }">
          <textarea
            :id="id"
            v-model="form.mensagem"
            rows="8"
            required
            placeholder="Digite a mensagem que o condômino irá receber..."
            :class="[inputClass, 'leading-relaxed']"
            :aria-describedby="describedBy"
            :aria-invalid="invalid || undefined"
          ></textarea>
        </template>
      </FormField>
      <div class="flex justify-end">
        <BaseButton type="button" variant="ghost" size="xs" @click="emit('restaurar-padrao')">
          Restaurar padrão
        </BaseButton>
      </div>

      <div class="flex items-center gap-3 rounded-xl border border-surface-border bg-surface-subtle p-3">
        <FileText class="h-6 w-6 shrink-0 text-rose-600" aria-hidden="true" />
        <div class="text-ink-body">
          <span class="font-semibold text-ink-primary">Anexo Automático:</span>
          O PDF oficial do <b>Aviso de Débito em Atraso</b> será gerado com os cálculos do dia e
          anexado automaticamente ao e-mail.
        </div>
      </div>

      <!-- Anexo opcional de boletos PDF -->
      <div class="space-y-2 rounded-xl border border-blue-200 bg-blue-50/50 p-3">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <span class="font-semibold text-blue-900">Anexar Boleto(s) PDF junto ao Aviso (Opcional)</span>
          <BaseButton type="button" variant="primary" size="xs" @click="inputBoletoRef?.click()">
            <template #icon-left><Paperclip class="h-3.5 w-3.5" aria-hidden="true" /></template>
            Selecionar Boleto PDF
          </BaseButton>
          <input
            ref="inputBoletoRef"
            type="file"
            multiple
            accept=".pdf,application/pdf"
            class="hidden"
            aria-label="Selecionar boletos PDF para anexar"
            @change="onBoletoChange"
          />
        </div>

        <div v-if="boletosAnexos.length > 0" class="flex flex-wrap gap-1.5">
          <span
            v-for="(arq, idx) in boletosAnexos"
            :key="`${arq.name}-${idx}`"
            class="inline-flex items-center gap-1.5 rounded border border-blue-200 bg-white px-2 py-0.5 font-medium text-blue-800"
          >
            <Paperclip class="h-3 w-3" aria-hidden="true" />
            <span>{{ arq.name }}</span>
            <button
              type="button"
              :aria-label="`Remover anexo ${arq.name}`"
              class="font-bold text-rose-600 hover:text-rose-800"
              @click="emit('remover-boleto', idx)"
            >
              <X class="h-3.5 w-3.5" aria-hidden="true" />
            </button>
          </span>
        </div>
      </div>

      <p
        v-if="erro"
        role="alert"
        class="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3 font-medium text-rose-700"
      >
        <AlertTriangle class="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
        <span>{{ erro }}</span>
      </p>
    </form>

    <template #footer>
      <BaseButton variant="secondary" :disabled="enviando" @click="emit('update:modelValue', false)">
        Cancelar
      </BaseButton>
      <BaseButton variant="primary" type="submit" form="cobranca-email-form" :loading="enviando">
        {{ enviando ? "Disparando..." : "Confirmar e Enviar E-mail" }}
      </BaseButton>
    </template>
  </BaseModal>
</template>

<script setup>
import { computed, ref } from "vue"
import { AlertTriangle, FileText, Paperclip, X } from "lucide-vue-next"
import BaseModal from "@/components/ui/BaseModal.vue"
import BaseButton from "@/components/ui/BaseButton.vue"
import FormField from "@/components/ui/FormField.vue"

const props = defineProps({
  modelValue: { type: Boolean, required: true },
  unidade: { type: Object, default: null },
  form: { type: Object, required: true },
  boletosAnexos: { type: Array, default: () => [] },
  enviando: { type: Boolean, default: false },
  erro: { type: String, default: "" },
})

const emit = defineEmits([
  "update:modelValue",
  "submit",
  "restaurar-padrao",
  "adicionar-boletos",
  "remover-boleto",
])

const inputBoletoRef = ref(null)

const subtituloUnidade = computed(() => {
  if (!props.unidade) return ""
  const identificador = props.unidade.unidade?.identificador || ""
  return identificador ? `Unidade: ${identificador}` : ""
})

const onBoletoChange = (event) => {
  const arquivos = Array.from(event.target.files || [])
  if (arquivos.length) emit("adicionar-boletos", arquivos)
  event.target.value = ""
}
</script>
