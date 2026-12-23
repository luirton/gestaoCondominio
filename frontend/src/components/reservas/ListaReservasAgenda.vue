<template>
  <section
    class="overflow-hidden rounded-2xl border border-surface-border bg-surface-card shadow-card"
    aria-label="Lista de reservas do período"
  >
    <!-- Cabeçalho e filtro -->
    <div class="flex flex-col gap-3 border-b border-surface-border p-4 sm:flex-row sm:items-center sm:justify-between sm:p-5">
      <div>
        <h3 class="text-sm font-extrabold text-ink-primary">
          {{ isGestor ? 'Controle Geral de Reservas do Condomínio' : 'Lista de Reservas do Mês' }}
        </h3>
        <p class="text-xs text-ink-muted">
          {{
            isGestor
              ? 'Acompanhe todas as reservas, responsáveis, reagendamentos e cancelamentos com controle administrativo total.'
              : 'Relação consolidada das datas reservadas neste mês.'
          }}
        </p>
      </div>

      <div>
        <label for="reservas-filtro-status" class="sr-only">Filtrar reservas</label>
        <select
          id="reservas-filtro-status"
          :value="filtroStatus"
          aria-label="Filtrar reservas"
          class="rounded-xl border border-surface-border bg-white px-3 py-1.5 text-xs font-medium text-ink-body focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
          @change="emit('update:filtroStatus', $event.target.value)"
        >
          <option value="ATIVAS">Confirmadas &amp; Pendentes</option>
          <option value="TODAS">Todas (Incluir Canceladas/Recusadas)</option>
          <option value="MINHAS">Apenas Minhas Unidades</option>
        </select>
      </div>
    </div>

    <!-- Mobile-first: cards empilhados -->
    <div class="md:hidden">
      <EmptyErrorState v-if="carregando" type="loading" title="Carregando reservas..." />
      <EmptyErrorState
        v-else-if="reservas.length === 0"
        type="empty"
        title="Nenhuma reserva encontrada"
        description="Nenhuma reserva corresponde ao filtro selecionado neste mês."
      />
      <div v-else class="space-y-3 p-4">
        <article
          v-for="r in reservas"
          :key="r.id"
          class="space-y-2 rounded-xl border border-surface-border bg-surface-card p-3.5 text-xs shadow-sm"
        >
          <div class="flex items-start justify-between gap-2">
            <div class="min-w-0">
              <p class="font-bold tabular-nums-money text-ink-primary">
                {{ formatarDataBR(r.data_reserva) }} • {{ r.turno_display }}
              </p>
              <p class="mt-0.5 font-semibold text-ink-body">
                {{ r.unidade_identificador }}
                <span v-if="r.unidade_bloco" class="font-normal text-ink-muted">({{ r.unidade_bloco }})</span>
                <span v-if="r.minha_reserva" class="ml-1.5 rounded bg-blue-100 px-1.5 py-0.5 text-[10px] font-bold text-blue-800">Minha</span>
              </p>
            </div>
            <StatusBadge :label="r.status_display" :variant="statusVariant(r.status)" :show-dot="false" />
          </div>

          <p v-if="isGestor || isEquipeLeitura" class="text-[11px] text-ink-muted">
            Morador: <strong class="text-ink-body">{{ r.responsavel_nome || '—' }}</strong>
            <span v-if="isGestor && r.responsavel_telefone"> • {{ r.responsavel_telefone }}</span>
          </p>

          <p v-if="r.titulo_evento" class="text-[11px] text-ink-body">Evento: {{ r.titulo_evento }}</p>
          <p v-if="r.data_anterior" class="text-[11px] text-indigo-600">
            Reagendado de {{ formatarDataBR(r.data_anterior) }} ({{ r.total_reagendamentos }}x)
          </p>
          <p v-if="r.motivo_cancelamento" class="text-[11px] text-rose-600">{{ r.motivo_cancelamento }}</p>

          <div class="flex flex-wrap items-center gap-2 border-t border-surface-border pt-2">
            <BaseButton variant="ghost" size="xs" @click="emit('ver-detalhes', r)">
              <template #icon-left><Eye class="h-3.5 w-3.5" aria-hidden="true" /></template>
              Ver detalhes
            </BaseButton>
            <BaseButton
              v-if="isGestor && r.status === 'PENDENTE'"
              variant="primary"
              size="xs"
              @click="emit('aprovar', r)"
            >
              <template #icon-left><Check class="h-3.5 w-3.5" aria-hidden="true" /></template>
              Aprovar
            </BaseButton>
            <BaseButton v-if="podeGerenciar(r)" variant="secondary" size="xs" @click="emit('reagendar', r)">
              <template #icon-left><RefreshCw class="h-3.5 w-3.5" aria-hidden="true" /></template>
              Reagendar
            </BaseButton>
            <BaseButton
              v-if="podeGerenciar(r)"
              variant="ghost"
              size="xs"
              class="text-rose-700 hover:bg-rose-50 hover:text-rose-800"
              @click="emit('cancelar', r)"
            >
              Cancelar
            </BaseButton>
          </div>
        </article>
      </div>
    </div>

    <!-- Desktop: tabela -->
    <div class="hidden md:block">
      <EmptyErrorState v-if="carregando" type="loading" title="Carregando reservas..." />
      <EmptyErrorState
        v-else-if="reservas.length === 0"
        type="empty"
        title="Nenhuma reserva encontrada"
        description="Nenhuma reserva corresponde ao filtro selecionado neste mês."
      />
      <div v-else class="overflow-x-auto">
        <table class="w-full border-collapse text-left text-xs">
          <caption class="sr-only">Lista de reservas do período</caption>
          <thead class="border-b border-surface-border bg-surface-subtle text-[11px] font-bold uppercase tracking-wider text-ink-muted">
            <tr>
              <th scope="col" class="p-3.5">Data / Turno</th>
              <th scope="col" class="p-3.5">Unidade</th>
              <th v-if="isGestor || isEquipeLeitura" scope="col" class="p-3.5">Morador Responsável</th>
              <th scope="col" class="p-3.5">Status</th>
              <th scope="col" class="p-3.5">Histórico / Observações</th>
              <th scope="col" class="p-3.5 text-right">Ações</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-surface-border text-ink-body">
            <tr v-for="r in reservas" :key="r.id" class="transition-colors hover:bg-surface-subtle/70">
              <td class="whitespace-nowrap p-3.5">
                <div class="font-bold tabular-nums-money text-ink-primary">{{ formatarDataBR(r.data_reserva) }}</div>
                <div class="text-[11px] text-ink-muted">{{ r.turno_display }}</div>
              </td>
              <td class="whitespace-nowrap p-3.5">
                <span class="font-bold text-ink-primary">{{ r.unidade_identificador }}</span>
                <span v-if="r.unidade_bloco" class="ml-1 text-ink-muted">({{ r.unidade_bloco }})</span>
                <span v-if="r.minha_reserva" class="ml-1.5 rounded bg-blue-100 px-1.5 py-0.5 text-[10px] font-bold text-blue-800">Minha</span>
              </td>
              <td v-if="isGestor || isEquipeLeitura" class="p-3.5">
                <div class="font-semibold text-ink-primary">{{ r.responsavel_nome || '—' }}</div>
                <div v-if="isGestor && r.responsavel_telefone" class="text-[11px] text-ink-muted">
                  {{ r.responsavel_telefone }}
                </div>
              </td>
              <td class="whitespace-nowrap p-3.5">
                <StatusBadge :label="r.status_display" :variant="statusVariant(r.status)" :show-dot="false" />
              </td>
              <td class="max-w-xs p-3.5">
                <div v-if="r.titulo_evento" class="truncate font-medium text-ink-primary">{{ r.titulo_evento }}</div>
                <div v-if="r.data_anterior" class="text-[11px] text-indigo-600">
                  Reagendado de {{ formatarDataBR(r.data_anterior) }} ({{ r.total_reagendamentos }}x)
                </div>
                <div v-if="r.motivo_cancelamento" class="truncate text-[11px] text-rose-600" :title="r.motivo_cancelamento">
                  {{ r.motivo_cancelamento }}
                </div>
                <span v-if="!r.titulo_evento && !r.data_anterior && !r.motivo_cancelamento" class="text-ink-muted">—</span>
              </td>
              <td class="space-x-1.5 whitespace-nowrap p-3.5 text-right">
                <BaseButton variant="ghost" size="xs" @click="emit('ver-detalhes', r)">
                  <template #icon-left><Eye class="h-3.5 w-3.5" aria-hidden="true" /></template>
                  Detalhes
                </BaseButton>
                <BaseButton
                  v-if="isGestor && r.status === 'PENDENTE'"
                  variant="primary"
                  size="xs"
                  @click="emit('aprovar', r)"
                >
                  <template #icon-left><Check class="h-3.5 w-3.5" aria-hidden="true" /></template>
                  Aprovar
                </BaseButton>
                <BaseButton v-if="podeGerenciar(r)" variant="secondary" size="xs" @click="emit('reagendar', r)">
                  <template #icon-left><RefreshCw class="h-3.5 w-3.5" aria-hidden="true" /></template>
                  Reagendar
                </BaseButton>
                <BaseButton
                  v-if="podeGerenciar(r)"
                  variant="ghost"
                  size="xs"
                  class="text-rose-700 hover:bg-rose-50 hover:text-rose-800"
                  @click="emit('cancelar', r)"
                >
                  Cancelar
                </BaseButton>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>
</template>

<script setup>
import { Check, Eye, RefreshCw } from "lucide-vue-next"
import BaseButton from "@/components/ui/BaseButton.vue"
import StatusBadge from "@/components/ui/StatusBadge.vue"
import EmptyErrorState from "@/components/ui/EmptyErrorState.vue"

defineProps({
  reservas: { type: Array, default: () => [] },
  filtroStatus: { type: String, default: "ATIVAS" },
  isGestor: { type: Boolean, default: false },
  isEquipeLeitura: { type: Boolean, default: false },
  carregando: { type: Boolean, default: false },
})

const emit = defineEmits([
  "update:filtroStatus",
  "ver-detalhes",
  "aprovar",
  "reagendar",
  "cancelar",
])

function formatarDataBR(iso) {
  if (!iso) return ""
  const [y, m, d] = String(iso).split("-")
  return `${d}/${m}/${y}`
}

function statusVariant(status) {
  if (status === "CONFIRMADA") return "success"
  if (status === "PENDENTE") return "warning"
  if (status === "RECUSADA") return "danger"
  return "neutral"
}

function podeGerenciar(r) {
  return Boolean(r.pode_gerenciar) && ["CONFIRMADA", "PENDENTE"].includes(r.status)
}
</script>
