<template>
  <BaseModal
    :model-value="modelValue"
    title="Enviar Prestação para Todos os Condôminos"
    :subtitle="`${currentPeriodo?.condominio_nome || 'Condomínio'} • Ref. ${emailMeta.mesAnoBarra}`"
    size="lg"
    :persistent="sendingEmail"
    @update:model-value="onUpdateModelValue"
  >
    <form id="email-prestacao-form" class="space-y-4" @submit.prevent="emit('submit')">
      <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <div class="flex items-center gap-3 rounded-xl border border-indigo-200 bg-indigo-50/70 p-3">
          <div class="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-indigo-100 text-indigo-700">
            <Users class="h-4 w-4" aria-hidden="true" />
          </div>
          <div class="min-w-0">
            <span class="block text-[11px] font-bold uppercase tracking-wider text-indigo-800">Destinatários</span>
            <p v-if="loadingEmailPreview" class="text-xs text-indigo-700">Consultando condôminos...</p>
            <p v-else class="truncate text-xs font-semibold text-ink-primary">
              {{ emailPreview.total_destinatarios }} condômino{{ emailPreview.total_destinatarios !== 1 ? 's' : '' }} com e-mail
              <span v-if="emailPreview.total_sem_email > 0" class="text-[11px] font-normal text-amber-700">
                ({{ emailPreview.total_sem_email }} sem e-mail)
              </span>
            </p>
          </div>
        </div>

        <div class="flex items-center justify-between gap-2 rounded-xl border border-rose-200 bg-rose-50/70 p-3">
          <div class="flex min-w-0 items-center gap-2.5">
            <div class="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-rose-100 text-rose-700">
              <FileText class="h-4 w-4" aria-hidden="true" />
            </div>
            <div class="min-w-0">
              <span class="block text-[11px] font-bold uppercase tracking-wider text-rose-800">Anexo Automático</span>
              <p class="truncate text-xs font-semibold text-ink-primary" :title="emailPreview.nome_arquivo">{{ emailPreview.nome_arquivo }}</p>
            </div>
          </div>
          <BaseButton variant="secondary" size="xs" :loading="exportingPdf" @click="emit('export-pdf')">
            <template #icon-left><FileDown class="h-3.5 w-3.5" aria-hidden="true" /></template>
            Baixar
          </BaseButton>
        </div>
      </div>

      <FormField label="Título do E-mail (Assunto)" id="email-assunto" required v-slot="{ id, describedBy, inputClass }">
        <input
          :id="id"
          v-model="emailForm.assunto"
          type="text"
          required
          :disabled="sendingEmail"
          placeholder="Ex: PRESTAÇÃO DE CONTAS RESUMIDA - OUTUBRO/2026"
          :aria-describedby="describedBy"
          :class="inputClass"
        />
      </FormField>

      <FormField label="Mensagem (Corpo do E-mail)" id="email-mensagem" required v-slot="{ id }">
        <div class="mb-1 flex justify-end">
          <BaseButton variant="ghost" size="xs" :disabled="sendingEmail" @click="emit('restaurar-padrao')">
            Restaurar texto padrão
          </BaseButton>
        </div>
        <RichTextEditor
          :id="id"
          role="group"
          aria-label="Mensagem (Corpo do E-mail)"
          v-model="emailForm.mensagem_html"
          @update:plainText="emailForm.mensagem = $event"
          :disabled="sendingEmail"
          placeholder="Escreva e formate a mensagem que será enviada aos condôminos..."
        />
      </FormField>

      <div
        v-if="emailResult"
        :role="emailResult.sucesso ? 'status' : 'alert'"
        class="space-y-1 rounded-xl border p-3.5 text-xs"
        :class="emailResult.sucesso ? 'border-emerald-200 bg-emerald-50 text-emerald-900' : 'border-rose-200 bg-rose-50 text-rose-900'"
      >
        <p class="flex items-start gap-2 font-bold">
          <CheckCircle2 v-if="emailResult.sucesso" class="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <AlertCircle v-else class="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <span>
            {{ emailResult.sucesso
              ? `Prestação enviada com sucesso para ${emailResult.enviados} condômino(s)!`
              : `Não foi possível concluir o envio: ${emailResult.erro || 'Verifique as configurações de E-mail / SMTP.'}`
            }}
          </span>
        </p>
        <p v-if="emailResult.falhas > 0" class="text-[11px] text-rose-700">
          Falhas registradas: {{ emailResult.falhas }} destinatário(s).
        </p>
      </div>
    </form>

    <template #footer>
      <BaseButton variant="secondary" :disabled="sendingEmail" @click="emit('close')">
        {{ emailResult?.sucesso ? 'Fechar' : 'Cancelar' }}
      </BaseButton>
      <BaseButton
        v-if="!emailResult?.sucesso"
        variant="primary"
        type="submit"
        form="email-prestacao-form"
        :loading="sendingEmail"
        :disabled="loadingEmailPreview || emailPreview.total_destinatarios === 0"
      >
        Enviar Prestação com Anexo
      </BaseButton>
    </template>
  </BaseModal>
</template>

<script setup>
import { AlertCircle, CheckCircle2, FileDown, FileText, Users } from "lucide-vue-next"
import BaseModal from "@/components/ui/BaseModal.vue"
import BaseButton from "@/components/ui/BaseButton.vue"
import FormField from "@/components/ui/FormField.vue"
import RichTextEditor from "@/components/RichTextEditor.vue"

defineProps({
  modelValue: { type: Boolean, required: true },
  currentPeriodo: { type: Object, default: null },
  emailMeta: { type: Object, required: true },
  emailPreview: { type: Object, required: true },
  loadingEmailPreview: { type: Boolean, default: false },
  emailForm: { type: Object, required: true },
  sendingEmail: { type: Boolean, default: false },
  exportingPdf: { type: Boolean, default: false },
  emailResult: { type: Object, default: null },
})
const emit = defineEmits(["update:modelValue", "export-pdf", "restaurar-padrao", "submit", "close"])

function onUpdateModelValue(value) {
  emit("update:modelValue", value)
  if (!value) emit("close")
}
</script>
