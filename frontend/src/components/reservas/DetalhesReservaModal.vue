<template>
  <BaseModal
    :model-value="modelValue"
    :title="titulo"
    :subtitle="subtitulo"
    size="md"
    :persistent="salvando"
    @update:model-value="onUpdateModelValue"
  >
    <div class="space-y-4 text-xs">
      <p v-if="erro" role="alert" class="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3 font-medium text-rose-700">
        <AlertTriangle class="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
        <span>{{ erro }}</span>
      </p>

      <!-- Resumo da reserva -->
      <div class="rounded-xl border border-surface-border bg-surface-subtle p-3.5">
        <div class="flex items-center justify-between gap-2">
          <span class="text-sm font-extrabold text-ink-primary">
            {{ reserva?.unidade_identificador || 'Reserva' }}
            <span v-if="reserva?.unidade_bloco" class="text-xs font-normal text-ink-muted">({{ reserva.unidade_bloco }})</span>
          </span>
          <StatusBadge
            v-if="reserva"
            :label="reserva.status_display || reserva.status"
            :variant="statusVariant(reserva.status)"
            :show-dot="false"
          />
        </div>

        <dl class="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-2">
          <div>
            <dt class="font-bold text-ink-muted">Data</dt>
            <dd class="tabular-nums-money text-ink-primary">{{ formatarDataBR(reserva?.data_reserva) }}</dd>
          </div>
          <div>
            <dt class="font-bold text-ink-muted">Turno</dt>
            <dd class="text-ink-primary">{{ reserva?.turno_display || '—' }}</dd>
          </div>
          <div v-if="reserva?.espaco_nome">
            <dt class="font-bold text-ink-muted">Espaço</dt>
            <dd class="text-ink-primary">{{ reserva.espaco_nome }}</dd>
          </div>
          <div>
            <dt class="font-bold text-ink-muted">Responsável</dt>
            <dd class="text-ink-primary">{{ reserva?.responsavel_nome || '—' }}</dd>
          </div>
          <div v-if="isGestor && reserva?.responsavel_telefone">
            <dt class="font-bold text-ink-muted">Contato</dt>
            <dd class="tabular-nums-money text-ink-primary">{{ reserva.responsavel_telefone }}</dd>
          </div>
          <div v-if="reserva?.titulo_evento">
            <dt class="font-bold text-ink-muted">Evento</dt>
            <dd class="text-ink-primary">{{ reserva.titulo_evento }}</dd>
          </div>
          <div v-if="reserva?.quantidade_convidados > 0">
            <dt class="font-bold text-ink-muted">Convidados estimados</dt>
            <dd class="tabular-nums-money text-ink-primary">{{ reserva.quantidade_convidados }}</dd>
          </div>
        </dl>

        <div v-if="reserva?.observacoes" class="mt-2 border-t border-surface-border pt-2 text-[11px] text-ink-body">
          <strong class="text-ink-primary">Observações:</strong> {{ reserva.observacoes }}
        </div>

        <div v-if="reserva?.data_anterior || reserva?.motivo_cancelamento" class="mt-2 space-y-1 border-t border-surface-border pt-2 text-[11px]">
          <p v-if="reserva?.data_anterior" class="text-indigo-700">
            Reagendada de {{ formatarDataBR(reserva.data_anterior) }} ({{ reserva.total_reagendamentos || 0 }}x)
          </p>
          <p v-if="reserva?.motivo_cancelamento" class="text-rose-700">
            Motivo registrado: {{ reserva.motivo_cancelamento }}
          </p>
        </div>
      </div>

      <!-- Confirmação de cancelamento / recusa -->
      <template v-if="modo !== 'detalhes'">
        <p class="leading-relaxed text-ink-body">
          Tem certeza que deseja
          <strong>{{ modo === 'recusar' ? 'recusar' : 'cancelar' }}</strong>
          a reserva da unidade <strong>{{ reserva?.unidade_identificador }}</strong> para o dia
          <strong>{{ formatarDataBR(reserva?.data_reserva) }}</strong>? A data ficará livre imediatamente no calendário.
        </p>

        <FormField
          :label="`Motivo ${motivoObrigatorio ? '*' : '(Opcional)'}`"
          id="detalhes-reserva-motivo"
          :required="motivoObrigatorio"
        >
          <template #default="{ id, inputClass, describedBy, invalid }">
            <textarea
              :id="id"
              :value="motivo"
              rows="2"
              :required="motivoObrigatorio"
              placeholder="Informe o motivo (será registrado e enviado ao morador)..."
              :class="inputClass"
              :aria-describedby="describedBy"
              :aria-invalid="invalid || undefined"
              @input="emit('update:motivo', $event.target.value)"
            ></textarea>
          </template>
        </FormField>
      </template>
    </div>

    <template #footer>
      <template v-if="modo === 'detalhes'">
        <BaseButton variant="secondary" :disabled="salvando" @click="emit('update:modelValue', false)">
          Fechar
        </BaseButton>

        <template v-if="podeGerenciar">
          <BaseButton
            v-if="isGestor && reserva?.status === 'PENDENTE'"
            variant="primary"
            size="sm"
            :disabled="salvando"
            @click="emit('aprovar', reserva)"
          >
            <template #icon-left><Check class="h-3.5 w-3.5" aria-hidden="true" /></template>
            Aprovar
          </BaseButton>
          <BaseButton
            v-if="isGestor && reserva?.status === 'PENDENTE'"
            variant="ghost"
            size="sm"
            class="text-rose-700 hover:bg-rose-50 hover:text-rose-800"
            :disabled="salvando"
            @click="emit('mudar-modo', 'recusar')"
          >
            Recusar
          </BaseButton>
          <BaseButton variant="secondary" size="sm" :disabled="salvando" @click="emit('reagendar', reserva)">
            <template #icon-left><RefreshCw class="h-3.5 w-3.5" aria-hidden="true" /></template>
            Reagendar
          </BaseButton>
          <BaseButton
            variant="ghost"
            size="sm"
            class="text-rose-700 hover:bg-rose-50 hover:text-rose-800"
            :disabled="salvando"
            @click="emit('mudar-modo', 'cancelar')"
          >
            Cancelar
          </BaseButton>
        </template>
      </template>

      <template v-else>
        <BaseButton variant="secondary" :disabled="salvando" @click="emit('mudar-modo', 'detalhes')">
          Voltar
        </BaseButton>
        <BaseButton
          variant="danger"
          :loading="salvando"
          :disabled="motivoObrigatorio && !motivo.trim()"
          @click="emit('confirmar-cancelamento')"
        >
          {{ salvando ? 'Processando...' : (modo === 'recusar' ? 'Confirmar Recusa' : 'Confirmar Cancelamento') }}
        </BaseButton>
      </template>
    </template>
  </BaseModal>
</template>

<script setup>
import { computed } from "vue"
import { AlertTriangle, Check, RefreshCw } from "lucide-vue-next"
import BaseModal from "@/components/ui/BaseModal.vue"
import BaseButton from "@/components/ui/BaseButton.vue"
import FormField from "@/components/ui/FormField.vue"
import StatusBadge from "@/components/ui/StatusBadge.vue"

const props = defineProps({
  modelValue: { type: Boolean, required: true },
  reserva: { type: Object, default: null },
  modo: { type: String, default: "detalhes" },
  motivo: { type: String, default: "" },
  isGestor: { type: Boolean, default: false },
  salvando: { type: Boolean, default: false },
  erro: { type: String, default: "" },
})

const emit = defineEmits([
  "update:modelValue",
  "update:motivo",
  "confirmar-cancelamento",
  "aprovar",
  "reagendar",
  "mudar-modo",
])

const titulo = computed(() => {
  if (props.modo === "recusar") return "Recusar Solicitação de Reserva"
  if (props.modo === "cancelar") return "Cancelar Reserva"
  return "Detalhes da Reserva"
})

const subtitulo = computed(() => {
  const unidade = props.reserva?.unidade_identificador || ""
  const data = formatarDataBR(props.reserva?.data_reserva)
  return `${unidade} • ${data}`
})

const motivoObrigatorio = computed(() => props.isGestor && !props.reserva?.minha_reserva)

const podeGerenciar = computed(() => {
  const r = props.reserva
  return Boolean(r?.pode_gerenciar) && ["CONFIRMADA", "PENDENTE"].includes(r?.status)
})

function onUpdateModelValue(value) {
  emit("update:modelValue", value)
}

function formatarDataBR(iso) {
  if (!iso) return "—"
  const [y, m, d] = String(iso).split("-")
  return `${d}/${m}/${y}`
}

function statusVariant(status) {
  if (status === "CONFIRMADA") return "success"
  if (status === "PENDENTE") return "warning"
  if (status === "RECUSADA") return "danger"
  return "neutral"
}
</script>
