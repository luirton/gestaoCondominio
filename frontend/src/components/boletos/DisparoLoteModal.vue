<template>
  <BaseModal
    :model-value="modelValue"
    :title="`Disparar Boletos em Lote (${prontos.length} proprietários)`"
    :subtitle="`Competência ${mesReferencia} • Vencimento ${dataVencimentoTexto}`"
    size="xl"
    :persistent="enviando"
    @update:model-value="onUpdateModelValue"
  >
    <div class="space-y-4 text-xs">
      <!-- Barra de Progresso ao enviar -->
      <div v-if="enviando || resultado" class="space-y-3">
        <div
          class="rounded-xl border p-4"
          :class="enviando ? 'border-blue-200 bg-blue-50 text-blue-900' : 'border-emerald-200 bg-emerald-50 text-emerald-900'"
        >
          <div class="mb-1.5 flex items-center justify-between text-sm font-bold">
            <span>{{ enviando ? 'Disparando e-mails e anexando PDFs...' : 'Disparo em lote finalizado!' }}</span>
            <span class="tabular-nums-money">{{ progresso.processados }} / {{ progresso.total }}</span>
          </div>
          <div
            role="progressbar"
            :aria-valuenow="progresso.processados"
            aria-valuemin="0"
            :aria-valuemax="progresso.total"
            aria-label="Progresso do envio em lote"
            class="h-2.5 w-full overflow-hidden rounded-full border border-slate-200 bg-white/80"
          >
            <div
              class="h-full bg-emerald-600 transition-all duration-300"
              :style="{ width: `${percentual}%` }"
            ></div>
          </div>
          <div v-if="resultado" class="mt-2 flex flex-wrap gap-3 text-xs">
            <span>Enviados: <b class="tabular-nums-money">{{ resultado.enviados }}</b></span>
            <span>Falhas: <b class="tabular-nums-money">{{ resultado.falhas }}</b></span>
          </div>
        </div>

        <p v-if="erro" role="alert" class="rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs font-medium text-rose-700">
          {{ erro }}
        </p>

        <div v-if="resultado?.detalhes?.length" class="max-h-64 overflow-hidden overflow-y-auto rounded-xl border border-surface-border">
          <div class="overflow-x-auto">
            <table class="w-full border-collapse text-left text-xs">
              <caption class="sr-only">Resultado do disparo em lote por proprietário</caption>
              <thead class="sticky top-0 border-b border-surface-border bg-surface-subtle font-semibold text-ink-body">
                <tr>
                  <th scope="col" class="p-2.5">Unidade(s)</th>
                  <th scope="col" class="p-2.5">Proprietário</th>
                  <th scope="col" class="p-2.5">Anexos</th>
                  <th scope="col" class="p-2.5 text-center">Status</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-surface-border">
                <tr v-for="d in resultado.detalhes" :key="d.grupo_id">
                  <td class="p-2.5 font-bold text-ink-primary">{{ d.unidades }}</td>
                  <td class="p-2.5 text-ink-body">{{ d.responsavel }}</td>
                  <td class="p-2.5 text-ink-muted">
                    <span class="tabular-nums-money">{{ d.qtd_boletos_anexados }} boleto(s)</span>
                    <span v-if="d.qtd_avisos_inadimplencia_anexados > 0" class="font-semibold text-rose-700">
                      + {{ d.qtd_avisos_inadimplencia_anexados }} aviso(s) débito
                    </span>
                  </td>
                  <td class="p-2.5 text-center">
                    <StatusBadge v-if="d.status === 'ENVIADO'" label="Enviado" variant="success" :show-dot="false" />
                    <StatusBadge v-else label="Falha" variant="danger" :show-dot="false" :title="d.erro" />
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <!-- Configuração dos Templates do Lote antes de iniciar -->
      <div v-else class="space-y-4">
        <div class="grid grid-cols-1 gap-3 sm:grid-cols-3">
          <div class="rounded-xl border border-emerald-200 bg-emerald-50 p-3">
            <span class="text-[10px] font-bold uppercase text-emerald-700">Receberão Agora</span>
            <div class="text-lg font-bold tabular-nums-money text-emerald-800">{{ prontos.length }} e-mail(s)</div>
          </div>
          <div class="rounded-xl border border-blue-200 bg-blue-50 p-3">
            <span class="text-[10px] font-bold uppercase text-blue-700">Em Dia (Só Boleto)</span>
            <div class="text-lg font-bold tabular-nums-money text-blue-800">
              {{ prontos.filter(g => !g.possui_inadimplencia || !anexarInadimplenciaGlobal).length }}
            </div>
          </div>
          <div class="rounded-xl border border-rose-200 bg-rose-50 p-3">
            <span class="text-[10px] font-bold uppercase text-rose-700">Boleto + Aviso Débito</span>
            <div class="text-lg font-bold tabular-nums-money text-rose-800">
              {{ anexarInadimplenciaGlobal ? prontos.filter(g => g.possui_inadimplencia).length : 0 }}
            </div>
          </div>
        </div>

        <FormField
          label="Formato do Assunto"
          id="lote-assunto"
          hint="Ex: BOLETO (CASA 04 E CASA 07) - CONDOMÍNIO - SETEMBRO/2026"
        >
          <template #default="{ id, inputClass }">
            <input :id="id" v-model="templates.assunto" type="text" :class="[inputClass, 'font-medium']" />
          </template>
        </FormField>

        <FormField label="Mensagem — Proprietários em Dia (Somente Boleto)" id="lote-mensagem-adimplente">
          <template #default="{ id, inputClass }">
            <textarea
              :id="id"
              v-model="templates.mensagem_adimplente"
              rows="5"
              :class="[inputClass, 'leading-relaxed']"
            ></textarea>
          </template>
        </FormField>

        <FormField
          v-if="anexarInadimplenciaGlobal"
          label="Mensagem — Proprietários com Inadimplência (Boleto + PDF(s) de Aviso de Débito)"
          id="lote-mensagem-inadimplente"
        >
          <template #default="{ id, inputClass }">
            <textarea
              :id="id"
              v-model="templates.mensagem_inadimplente"
              rows="6"
              :class="[inputClass, 'leading-relaxed']"
            ></textarea>
          </template>
        </FormField>

        <p class="text-[11px] text-ink-muted">
          Variáveis automáticas:
          <code>{nome}</code>, <code>{unidades}</code>, <code>{unidades_inadimplentes}</code>,
          <code>{condominio}</code>, <code>{mes_referencia}</code>, <code>{data_vencimento}</code>, <code>{valor_inadimplencia}</code>.
        </p>
      </div>
    </div>

    <template #footer>
      <BaseButton variant="secondary" :disabled="enviando" @click="emit('update:modelValue', false)">
        {{ resultado ? 'Fechar' : 'Cancelar' }}
      </BaseButton>
      <BaseButton
        v-if="!resultado"
        variant="primary"
        :loading="enviando"
        :disabled="prontos.length === 0"
        @click="emit('confirmar')"
      >
        {{ enviando ? 'Enviando...' : `Confirmar e Disparar (${prontos.length})` }}
      </BaseButton>
    </template>
  </BaseModal>
</template>

<script setup>
import { computed } from "vue"
import BaseModal from "@/components/ui/BaseModal.vue"
import BaseButton from "@/components/ui/BaseButton.vue"
import FormField from "@/components/ui/FormField.vue"
import StatusBadge from "@/components/ui/StatusBadge.vue"

const props = defineProps({
  modelValue: { type: Boolean, required: true },
  prontos: { type: Array, default: () => [] },
  mesReferencia: { type: String, default: "" },
  dataVencimentoTexto: { type: String, default: "" },
  anexarInadimplenciaGlobal: { type: Boolean, default: true },
  templates: { type: Object, required: true },
  enviando: { type: Boolean, default: false },
  erro: { type: String, default: "" },
  progresso: { type: Object, default: () => ({ processados: 0, total: 0 }) },
  resultado: { type: Object, default: null },
})

const emit = defineEmits(["update:modelValue", "confirmar"])

const percentual = computed(() => {
  const total = Number(props.progresso?.total) || 0
  if (!total) return 0
  return Math.round(((Number(props.progresso?.processados) || 0) / total) * 100)
})

function onUpdateModelValue(value) {
  emit("update:modelValue", value)
}
</script>
