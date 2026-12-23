<template>
  <BaseModal
    :model-value="modelValue"
    title="Enviar Avisos de Débito em Lote"
    subtitle="Disparo simultâneo com o PDF individual atualizado anexado para cada unidade inadimplente"
    size="xl"
    :persistent="enviando"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <div class="space-y-4 text-xs">
      <!-- Resumo de destinatários -->
      <div class="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <div class="rounded-xl border border-surface-border bg-surface-subtle p-3.5">
          <span class="text-[11px] font-semibold uppercase text-ink-muted">Unidades no Lote</span>
          <div class="mt-0.5 text-xl font-bold tabular-nums-money text-ink-primary">{{ alvos.length }}</div>
        </div>
        <div class="rounded-xl border border-emerald-200 bg-emerald-50 p-3.5">
          <span class="text-[11px] font-semibold uppercase text-emerald-700">Com E-mail (Prontas)</span>
          <div class="mt-0.5 text-xl font-bold tabular-nums-money text-emerald-700">{{ alvosComEmail.length }}</div>
        </div>
        <div class="rounded-xl border p-3.5" :class="alvosSemEmail.length > 0 ? 'border-amber-200 bg-amber-50' : 'border-surface-border bg-surface-subtle'">
          <span class="text-[11px] font-semibold uppercase" :class="alvosSemEmail.length > 0 ? 'text-amber-700' : 'text-ink-muted'">Sem E-mail Cadastrado</span>
          <div class="mt-0.5 text-xl font-bold tabular-nums-money" :class="alvosSemEmail.length > 0 ? 'text-amber-700' : 'text-ink-muted'">{{ alvosSemEmail.length }}</div>
        </div>
      </div>

      <!-- Aviso sobre unidades sem e-mail -->
      <div
        v-if="alvosSemEmail.length > 0"
        class="flex flex-col justify-between gap-3 rounded-xl border border-amber-200 bg-amber-50 p-3.5 text-amber-900 sm:flex-row sm:items-center"
      >
        <div>
          <span class="flex items-center gap-1.5 font-bold">
            <AlertTriangle class="h-4 w-4" aria-hidden="true" />
            {{ alvosSemEmail.length }} unidade(s) sem e-mail cadastrado
          </span>
          <span class="mt-0.5 block text-[11px] text-amber-800">
            Ignoradas no disparo por e-mail:
            <b>{{ alvosSemEmail.map((d) => d.unidade?.identificador).filter(Boolean).join(", ") }}</b>
          </span>
        </div>
        <BaseButton
          variant="danger"
          size="xs"
          class="shrink-0"
          :loading="baixandoPdfLote"
          @click="emit('baixar-pdfs-sem-email', alvosSemEmail.map((d) => d.unidade?.id).filter(Boolean))"
        >
          Baixar PDFs p/ Impressão
        </BaseButton>
      </div>

      <!-- Resultado após disparo em lote -->
      <div v-if="resultado" class="space-y-3">
        <div
          class="space-y-1 rounded-xl border p-4"
          :class="resultado.falhas === 0 && resultado.enviados > 0 ? 'border-emerald-200 bg-emerald-50 text-emerald-900' : 'border-amber-200 bg-amber-50 text-amber-900'"
        >
          <div class="text-sm font-bold">Processamento do lote concluído!</div>
          <div>
            Enviados com sucesso: <b class="tabular-nums-money">{{ resultado.enviados }}</b> |
            Falhas: <b class="tabular-nums-money">{{ resultado.falhas }}</b> |
            Sem e-mail: <b class="tabular-nums-money">{{ resultado.sem_email }}</b>
          </div>
        </div>

        <div v-if="resultado.detalhes?.length" class="max-h-60 overflow-hidden rounded-xl border border-surface-border">
          <div class="overflow-x-auto">
            <table class="w-full border-collapse text-left text-xs">
              <caption class="sr-only">Resultado do envio dos avisos em lote</caption>
              <thead class="sticky top-0 border-b bg-surface-subtle font-semibold text-ink-body">
                <tr>
                  <th scope="col" class="p-2.5">Unidade</th>
                  <th scope="col" class="p-2.5">Responsável</th>
                  <th scope="col" class="p-2.5">E-mail</th>
                  <th scope="col" class="p-2.5 text-center">Resultado</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-surface-border">
                <tr v-for="det in resultado.detalhes" :key="det.unidade_id">
                  <td class="p-2.5 font-bold text-ink-primary">{{ det.unidade }}</td>
                  <td class="p-2.5 text-ink-body">{{ det.responsavel }}</td>
                  <td class="p-2.5 text-ink-muted">{{ det.email || "-" }}</td>
                  <td class="p-2.5 text-center">
                    <span :title="det.status === 'FALHA' ? det.erro : undefined">
                      <StatusBadge
                        :label="statusLabel(det.status)"
                        :variant="statusVariant(det.status)"
                        :show-dot="false"
                      />
                    </span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <!-- Formulário do template do lote -->
      <form v-else id="cobranca-lote-form" class="space-y-4" @submit.prevent="emit('submit')">
        <FormField label="Assunto Padrão dos E-mails" id="lote-assunto" required>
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

        <FormField label="Mensagem Padrão (Personalizada Automaticamente)" id="lote-mensagem" required>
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

        <div class="flex flex-wrap items-center gap-1 text-[11px]">
          <span class="mr-1 text-ink-muted">Variáveis:</span>
          <BaseButton
            v-for="tag in variaveis"
            :key="tag"
            type="button"
            variant="secondary"
            size="xs"
            class="font-mono"
            @click="emit('inserir-variavel', tag)"
          >
            {{ tag }}
          </BaseButton>
        </div>

        <div class="flex items-center gap-3 rounded-xl border border-surface-border bg-surface-subtle p-3 text-ink-body">
          <FileText class="h-6 w-6 shrink-0 text-rose-600" aria-hidden="true" />
          <div>
            Cada morador receberá individualmente apenas o <b>PDF oficial da sua própria unidade</b>
            com os valores e encargos atualizados.
          </div>
        </div>

        <!-- Pasta opcional de boletos -->
        <div class="space-y-2 rounded-xl border border-blue-200 bg-blue-50/50 p-3.5">
          <div class="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
            <div>
              <span class="flex items-center gap-1.5 font-bold text-blue-900">
                <Folder class="h-4 w-4" aria-hidden="true" />
                Anexar Boletos de uma Pasta (Opcional)
              </span>
              <span class="block text-[11px] text-blue-700">
                Reconhece pelo número inicial do PDF (ex: <code>42_NOME.pdf</code> &rarr; <code>CASA 42</code>)
                e envia junto se encontrar.
              </span>
            </div>
            <div class="flex shrink-0 items-center gap-2">
              <BaseButton type="button" variant="primary" size="xs" @click="inputPastaRef?.click()">
                Selecionar Pasta
              </BaseButton>
              <BaseButton
                v-if="qtdBoletosCasados > 0"
                type="button"
                variant="secondary"
                size="xs"
                @click="emit('limpar-boletos')"
              >
                Limpar
              </BaseButton>
              <input
                ref="inputPastaRef"
                type="file"
                webkitdirectory
                directory
                multiple
                accept=".pdf,application/pdf"
                class="hidden"
                aria-label="Selecionar pasta com boletos PDF"
                @change="onPastaChange"
              />
            </div>
          </div>
          <div v-if="qtdBoletosCasados > 0" class="flex items-center gap-1.5 text-[11px] font-semibold text-emerald-700">
            <Check class="h-3.5 w-3.5" aria-hidden="true" />
            {{ qtdBoletosCasados }} boleto(s) PDF vinculado(s) automaticamente às unidades inadimplentes deste lote.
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
    </div>

    <template #footer>
      <BaseButton variant="secondary" :disabled="enviando" @click="emit('update:modelValue', false)">
        {{ resultado ? "Fechar" : "Cancelar" }}
      </BaseButton>
      <BaseButton
        v-if="!resultado"
        variant="primary"
        type="submit"
        form="cobranca-lote-form"
        :loading="enviando"
        :disabled="alvosComEmail.length === 0"
      >
        {{ enviando ? `Enviando ${alvosComEmail.length} avisos...` : `Disparar Todos os Avisos (${alvosComEmail.length})` }}
      </BaseButton>
    </template>
  </BaseModal>
</template>

<script setup>
import { ref } from "vue"
import { AlertTriangle, Check, FileText, Folder } from "lucide-vue-next"
import BaseModal from "@/components/ui/BaseModal.vue"
import BaseButton from "@/components/ui/BaseButton.vue"
import FormField from "@/components/ui/FormField.vue"
import StatusBadge from "@/components/ui/StatusBadge.vue"

defineProps({
  modelValue: { type: Boolean, required: true },
  alvos: { type: Array, default: () => [] },
  alvosComEmail: { type: Array, default: () => [] },
  alvosSemEmail: { type: Array, default: () => [] },
  form: { type: Object, required: true },
  qtdBoletosCasados: { type: Number, default: 0 },
  enviando: { type: Boolean, default: false },
  baixandoPdfLote: { type: Boolean, default: false },
  erro: { type: String, default: "" },
  resultado: { type: Object, default: null },
})

const emit = defineEmits([
  "update:modelValue",
  "submit",
  "inserir-variavel",
  "selecionar-pasta-boletos",
  "limpar-boletos",
  "baixar-pdfs-sem-email",
])

const inputPastaRef = ref(null)

const variaveis = ["{nome}", "{unidade}", "{condominio}", "{qtd_titulos}", "{valor_total}"]

const statusLabel = (status) => {
  if (status === "ENVIADO") return "Enviado"
  if (status === "SEM_EMAIL") return "Sem E-mail"
  return "Falha"
}

const statusVariant = (status) => {
  if (status === "ENVIADO") return "success"
  if (status === "SEM_EMAIL") return "warning"
  return "danger"
}

const onPastaChange = (event) => {
  const arquivos = Array.from(event.target.files || [])
  emit("selecionar-pasta-boletos", arquivos)
  event.target.value = ""
}
</script>
