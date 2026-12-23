<template>
  <div class="grid grid-cols-1 gap-6 xl:grid-cols-3">
    <!-- Calendário mensal -->
    <section
      class="overflow-hidden rounded-2xl border border-surface-border bg-surface-card shadow-card xl:col-span-2"
      aria-label="Calendário mensal de reservas"
    >
      <!-- Barra superior -->
      <div class="flex flex-wrap items-center justify-between gap-3 border-b border-surface-border bg-surface-subtle/70 p-4 sm:p-5">
        <div class="flex items-center gap-2">
          <BaseButton variant="secondary" size="xs" icon-only aria-label="Mês anterior" @click="emit('mudar-mes', -1)">
            <template #icon-left><ChevronLeft class="h-4 w-4" aria-hidden="true" /></template>
          </BaseButton>
          <h2 class="min-w-[170px] text-center text-sm font-extrabold capitalize text-ink-primary sm:text-base">
            {{ tituloMes }}
          </h2>
          <BaseButton variant="secondary" size="xs" icon-only aria-label="Próximo mês" @click="emit('mudar-mes', 1)">
            <template #icon-left><ChevronRight class="h-4 w-4" aria-hidden="true" /></template>
          </BaseButton>
          <BaseButton variant="secondary" size="xs" @click="emit('ir-hoje')">
            Hoje
          </BaseButton>
        </div>

        <!-- Legenda -->
        <div class="flex flex-wrap items-center gap-3 text-[11px] font-medium text-ink-muted" aria-label="Legenda do calendário">
          <span v-for="item in legenda" :key="item.label" class="inline-flex items-center gap-1.5">
            <span class="h-2.5 w-2.5 rounded-full" :class="item.cor" aria-hidden="true"></span>
            {{ item.label }}
          </span>
        </div>
      </div>

      <!-- Cabeçalho dias da semana -->
      <div class="grid grid-cols-7 border-b border-surface-border bg-surface-subtle text-center text-[11px] font-bold uppercase tracking-wider text-ink-muted">
        <span v-for="diaSemana in diasSemana" :key="diaSemana" class="py-2.5">{{ diaSemana }}</span>
      </div>

      <EmptyErrorState v-if="carregando" type="loading" title="Carregando calendário de reservas..." />

      <!-- Grade de dias: cada célula é um botão -->
      <div v-else class="grid auto-rows-fr grid-cols-7">
        <button
          v-for="celula in diasCalendario"
          :key="celula.chave"
          type="button"
          :disabled="!celula.mesAtual"
          :aria-pressed="diaSelecionadoIso === celula.iso"
          :aria-label="ariaLabelCelula(celula)"
          class="flex min-h-[92px] flex-col justify-between border-b border-r border-surface-border p-1.5 text-left transition disabled:cursor-not-allowed sm:min-h-[112px] sm:p-2"
          :class="[
            celula.mesAtual ? 'bg-white hover:bg-brand-50/40' : 'bg-surface-subtle/70',
            diaSelecionadoIso === celula.iso ? 'bg-brand-50/60 ring-2 ring-inset ring-brand-500' : '',
          ]"
          @click="emit('selecionar-dia', celula.iso)"
        >
          <span class="flex items-center justify-between gap-1">
            <span
              class="flex h-6 w-6 items-center justify-center rounded-full text-xs tabular-nums-money"
              :class="
                celula.ehHoje
                  ? 'bg-brand-600 font-extrabold text-white shadow-sm'
                  : celula.mesAtual
                    ? celula.passado
                      ? 'font-medium text-ink-muted'
                      : 'font-bold text-ink-primary'
                    : 'text-ink-subtle'
              "
            >
              {{ celula.dia }}
            </span>

            <span
              v-if="celula.mesAtual && !celula.passado && celula.reservasAtivas.length === 0 && celula.bloqueios.length === 0"
              class="hidden rounded-md border border-emerald-200 bg-emerald-50 px-1.5 py-0.5 text-[10px] font-semibold text-emerald-700 sm:inline-block"
            >
              Livre
            </span>
          </span>

          <span v-if="celula.mesAtual" class="mt-1.5 block space-y-1">
            <span
              v-for="b in celula.bloqueios"
              :key="'b-' + b.id"
              class="block truncate rounded-lg bg-shell-700 px-1.5 py-1 text-[10px] font-semibold text-white"
              :title="`Bloqueado: ${b.motivo} (${b.turno_display})`"
            >
              <Lock class="mr-0.5 inline h-2.5 w-2.5" aria-hidden="true" />{{ b.motivo }}
            </span>

            <span
              v-for="r in celula.reservasAtivas"
              :key="'r-' + r.id"
              class="block truncate rounded-lg px-1.5 py-1 text-[10px] font-bold leading-tight"
              :class="corReservaCalendario(r)"
              :title="descricaoReserva(r)"
            >
              <Star v-if="r.minha_reserva" class="mr-0.5 inline h-2.5 w-2.5" aria-hidden="true" />
              {{ r.unidade_identificador }}
              <template v-if="permiteTurnos && r.turno !== 'DIA_INTEIRO'"> • {{ r.turno === 'DIURNO' ? 'Diurno' : 'Noturno' }}</template>
              <span v-if="isGestor && r.responsavel_nome" class="block truncate font-normal opacity-90">
                {{ r.responsavel_nome.split(' ')[0] }}
              </span>
            </span>
          </span>
        </button>
      </div>
    </section>

    <!-- Painel lateral -->
    <div class="space-y-6">
      <!-- Detalhes do dia selecionado -->
      <section
        class="space-y-4 rounded-2xl border border-surface-border bg-surface-card p-5 shadow-card"
        aria-label="Detalhes do dia selecionado"
      >
        <div class="flex items-center justify-between gap-2 border-b border-surface-border pb-3">
          <div class="min-w-0">
            <span class="text-[10px] font-bold uppercase tracking-wider text-ink-muted">Data Selecionada</span>
            <h3 class="truncate text-sm font-extrabold text-ink-primary">
              {{ diaSelecionadoIso ? formatarDataExtenso(diaSelecionadoIso) : 'Selecione um dia no calendário' }}
            </h3>
          </div>
          <BaseButton
            v-if="diaSelecionadoIso && podeReservarNoDia"
            variant="primary"
            size="xs"
            class="shrink-0"
            @click="emit('nova-reserva', diaSelecionadoIso)"
          >
            <template #icon-left><CalendarPlus class="h-3.5 w-3.5" aria-hidden="true" /></template>
            Nova Reserva
          </BaseButton>
        </div>

        <!-- Bloqueios na data selecionada -->
        <div v-if="bloqueiosDia.length > 0" class="space-y-2">
          <div
            v-for="b in bloqueiosDia"
            :key="b.id"
            class="flex items-start justify-between gap-2 rounded-xl border border-surface-border bg-surface-subtle p-3 text-xs"
          >
            <div class="min-w-0">
              <span class="block font-bold text-ink-primary">
                <Lock class="mr-1 inline h-3.5 w-3.5" aria-hidden="true" />
                Data Bloqueada ({{ b.turno_display }})
              </span>
              <p class="mt-0.5 text-ink-body">{{ b.motivo }}</p>
            </div>
            <BaseButton
              v-if="isGestor"
              variant="ghost"
              size="xs"
              class="shrink-0 text-rose-700 hover:bg-rose-50 hover:text-rose-800"
              @click="emit('remover-bloqueio', b)"
            >
              <template #icon-left><Trash2 class="h-3.5 w-3.5" aria-hidden="true" /></template>
              Remover Bloqueio
            </BaseButton>
          </div>
        </div>

        <!-- Reservas na data selecionada -->
        <div v-if="reservasDia.length > 0" class="space-y-3">
          <article
            v-for="r in reservasDia"
            :key="r.id"
            class="space-y-2 rounded-xl border p-3.5 text-xs"
            :class="
              r.minha_reserva
                ? 'border-blue-200 bg-blue-50/60'
                : r.status === 'PENDENTE'
                  ? 'border-amber-200 bg-amber-50/70'
                  : 'border-surface-border bg-surface-subtle'
            "
          >
            <div class="flex items-center justify-between gap-2">
              <span class="text-sm font-extrabold text-ink-primary">
                {{ r.unidade_identificador }}
                <span v-if="r.unidade_bloco" class="text-xs font-normal text-ink-muted">({{ r.unidade_bloco }})</span>
              </span>
              <StatusBadge :label="r.status_display" :variant="statusVariant(r.status)" :show-dot="false" />
            </div>

            <div class="space-y-1 text-ink-body">
              <p><strong>Turno:</strong> {{ r.turno_display }}</p>
              <p v-if="r.responsavel_nome"><strong>Responsável:</strong> {{ r.responsavel_nome }}</p>
              <p v-if="isGestor && r.responsavel_telefone"><strong>Contato:</strong> {{ r.responsavel_telefone }}</p>
              <p v-if="r.titulo_evento"><strong>Evento:</strong> {{ r.titulo_evento }}</p>
              <p v-if="r.quantidade_convidados > 0"><strong>Convidados estimados:</strong> {{ r.quantidade_convidados }}</p>
              <p v-if="r.data_anterior" class="text-[11px] font-medium text-indigo-700">
                <RefreshCw class="mr-0.5 inline h-3 w-3" aria-hidden="true" />
                Reagendada (anterior: {{ formatarDataBR(r.data_anterior) }})
              </p>
            </div>

            <div class="flex flex-wrap items-center gap-2 border-t border-surface-border pt-2">
              <BaseButton variant="ghost" size="xs" @click="emit('ver-detalhes', r)">
                <template #icon-left><Eye class="h-3.5 w-3.5" aria-hidden="true" /></template>
                Ver detalhes
              </BaseButton>

              <template v-if="podeGerenciar(r)">
                <BaseButton
                  v-if="isGestor && r.status === 'PENDENTE'"
                  variant="primary"
                  size="xs"
                  @click="emit('aprovar', r)"
                >
                  <template #icon-left><Check class="h-3.5 w-3.5" aria-hidden="true" /></template>
                  Aprovar
                </BaseButton>
                <BaseButton variant="secondary" size="xs" @click="emit('reagendar', r)">
                  <template #icon-left><RefreshCw class="h-3.5 w-3.5" aria-hidden="true" /></template>
                  Reagendar
                </BaseButton>
                <BaseButton variant="ghost" size="xs" class="text-rose-700 hover:bg-rose-50 hover:text-rose-800" @click="emit('cancelar', r)">
                  Cancelar
                </BaseButton>
              </template>
            </div>
          </article>
        </div>

        <div
          v-else-if="bloqueiosDia.length === 0"
          class="rounded-xl border border-dashed border-surface-border bg-surface-subtle py-6 text-center text-xs"
        >
          <p class="flex items-center justify-center gap-1 font-semibold text-emerald-700">
            <Check class="h-3.5 w-3.5" aria-hidden="true" /> Data Livre no Calendário
          </p>
          <p class="mt-1 text-[11px] text-ink-muted">
            {{ podeReservarNoDia ? 'Clique em "Nova Reserva" para agendar o espaço.' : 'Nenhuma ocupação registrada para este dia.' }}
          </p>
        </div>
      </section>

      <!-- Minhas reservas ativas -->
      <section
        class="space-y-3 rounded-2xl border border-surface-border bg-surface-card p-5 shadow-card"
        aria-label="Minhas reservas ativas"
      >
        <h3 class="flex items-center justify-between text-xs font-bold uppercase tracking-wider text-ink-body">
          <span class="inline-flex items-center gap-1.5">
            <Pin class="h-3.5 w-3.5" aria-hidden="true" />
            Minhas Reservas Ativas
          </span>
          <span class="rounded-full bg-brand-50 px-2 py-0.5 text-[10px] tabular-nums-money text-brand-700">
            {{ minhasReservasAtivas.length }}
          </span>
        </h3>

        <p v-if="minhasReservasAtivas.length === 0" class="py-4 text-center text-xs text-ink-muted">
          Você não possui reservas futuras ativas no momento.
        </p>

        <div v-else class="space-y-2.5">
          <div
            v-for="mr in minhasReservasAtivas"
            :key="mr.id"
            class="space-y-2 rounded-xl border border-surface-border bg-surface-subtle p-3 text-xs"
          >
            <div class="flex items-center justify-between gap-2">
              <strong class="tabular-nums-money text-ink-primary">
                {{ formatarDataBR(mr.data_reserva) }} • {{ mr.unidade_identificador }}
              </strong>
              <StatusBadge :label="mr.status_display" :variant="statusVariant(mr.status)" :show-dot="false" />
            </div>
            <p class="text-[11px] text-ink-muted">
              {{ mr.espaco_nome }} ({{ mr.turno_display }})
              <span v-if="mr.titulo_evento"> • {{ mr.titulo_evento }}</span>
            </p>
            <div class="flex items-center gap-2 pt-1">
              <BaseButton variant="secondary" size="xs" @click="emit('reagendar', mr)">
                <template #icon-left><RefreshCw class="h-3.5 w-3.5" aria-hidden="true" /></template>
                Reagendar
              </BaseButton>
              <BaseButton variant="ghost" size="xs" class="text-rose-700 hover:bg-rose-50 hover:text-rose-800" @click="emit('cancelar', mr)">
                Cancelar
              </BaseButton>
            </div>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup>
import { CalendarPlus, Check, ChevronLeft, ChevronRight, Eye, Lock, Pin, RefreshCw, Star, Trash2 } from "lucide-vue-next"
import BaseButton from "@/components/ui/BaseButton.vue"
import StatusBadge from "@/components/ui/StatusBadge.vue"
import EmptyErrorState from "@/components/ui/EmptyErrorState.vue"

defineProps({
  tituloMes: { type: String, default: "" },
  diasCalendario: { type: Array, default: () => [] },
  diaSelecionadoIso: { type: String, default: "" },
  carregando: { type: Boolean, default: false },
  isGestor: { type: Boolean, default: false },
  permiteTurnos: { type: Boolean, default: false },
  reservasDia: { type: Array, default: () => [] },
  bloqueiosDia: { type: Array, default: () => [] },
  minhasReservasAtivas: { type: Array, default: () => [] },
  podeReservarNoDia: { type: Boolean, default: false },
})

const emit = defineEmits([
  "mudar-mes",
  "ir-hoje",
  "selecionar-dia",
  "nova-reserva",
  "ver-detalhes",
  "aprovar",
  "reagendar",
  "cancelar",
  "remover-bloqueio",
])

const diasSemana = ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"]
const legenda = [
  { label: "Livre", cor: "bg-emerald-500" },
  { label: "Minha Reserva", cor: "bg-blue-600" },
  { label: "Reservado", cor: "bg-rose-500" },
  { label: "Pendente", cor: "bg-amber-500" },
  { label: "Bloqueado", cor: "bg-slate-500" },
]

function formatarDataBR(iso) {
  if (!iso) return ""
  const [y, m, d] = String(iso).split("-")
  return `${d}/${m}/${y}`
}

function formatarDataExtenso(iso) {
  if (!iso) return ""
  const [y, m, d] = String(iso).split("-").map(Number)
  const dt = new Date(y, m - 1, d)
  return dt.toLocaleDateString("pt-BR", { weekday: "long", day: "2-digit", month: "long", year: "numeric" })
}

function statusVariant(status) {
  if (status === "CONFIRMADA") return "success"
  if (status === "PENDENTE") return "warning"
  if (status === "RECUSADA") return "danger"
  return "neutral"
}

function corReservaCalendario(r) {
  if (r.status === "PENDENTE") return "border border-amber-300 bg-amber-100 text-amber-900"
  if (r.minha_reserva) return "bg-blue-600 text-white shadow-sm"
  return "border border-rose-200 bg-rose-100 text-rose-900"
}

function descricaoReserva(r) {
  const partes = [r.unidade_identificador]
  if (r.turno_display) partes.push(r.turno_display)
  if (r.responsavel_nome) partes.push(r.responsavel_nome)
  if (r.titulo_evento) partes.push(r.titulo_evento)
  return partes.filter(Boolean).join(" • ")
}

function podeGerenciar(r) {
  return Boolean(r.pode_gerenciar) && ["CONFIRMADA", "PENDENTE"].includes(r.status)
}

function ariaLabelCelula(c) {
  const data = formatarDataExtenso(c.iso)
  if (!c.mesAtual) return `${data} (fora do mês exibido)`
  const partes = [`${c.reservasAtivas.length} reserva(s)`, `${c.bloqueios.length} bloqueio(s)`]
  if (c.reservasAtivas.length === 0 && c.bloqueios.length === 0) partes.push("disponível")
  return `${data}${c.ehHoje ? " (hoje)" : ""}: ${partes.join(", ")}`
}
</script>
