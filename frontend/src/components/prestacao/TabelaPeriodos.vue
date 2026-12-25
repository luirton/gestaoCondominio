<template>
  <section
    class="overflow-hidden rounded-2xl border border-surface-border bg-surface-card shadow-card"
    aria-label="Períodos de prestação de contas"
  >
    <EmptyErrorState
      v-if="loading"
      type="loading"
      title="Carregando períodos..."
    />

    <EmptyErrorState
      v-else-if="error"
      type="error"
      title="Não foi possível carregar os períodos"
      :description="error"
      action-label="Tentar novamente"
      @action="emit('retry')"
    />

    <EmptyErrorState
      v-else-if="periodos.length === 0"
      type="empty"
      title="Nenhum período cadastrado"
      description="Cadastre um novo período de prestação de contas para começar."
    />

    <div v-else class="overflow-x-auto">
      <table class="w-full border-collapse text-left text-sm">
        <caption class="sr-only">Períodos de prestação de contas</caption>
        <thead class="border-b border-surface-border bg-surface-subtle text-xs font-semibold uppercase tracking-wider text-ink-muted">
          <tr>
            <th scope="col" class="px-4 py-3">Referência</th>
            <th scope="col" class="px-4 py-3">Período de Prestação</th>
            <th scope="col" class="px-4 py-3">Vencimento Cota</th>
            <th scope="col" class="px-4 py-3">Cotas Pagas</th>
            <th scope="col" class="px-4 py-3 text-right">Saldo Mês</th>
            <th scope="col" class="px-4 py-3">Status</th>
            <th scope="col" class="px-4 py-3 text-right">Ações</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-surface-border">
          <tr v-for="p in periodos" :key="p.id" class="transition-colors hover:bg-surface-subtle/70">
            <td class="whitespace-nowrap px-4 py-3.5 font-bold text-ink-primary">
              {{ p.mes_referencia_rotulo }}
            </td>
            <td class="whitespace-nowrap px-4 py-3.5 tabular-nums-money text-ink-body">
              {{ formatDate(p.data_inicio_prestacao) }} a {{ formatDate(p.data_fim_prestacao) }}
            </td>
            <td class="px-4 py-3.5 text-ink-body">
              <span class="tabular-nums-money">{{ formatDate(p.data_vencimento) }}</span>
              <span class="tabular-nums-money"> (R$ {{ formatMoney(p.valor_cota_total || p.valor_cota_padrao) }})</span>
              <span v-if="p.cota_extra" class="block text-[11px] font-medium text-indigo-600">
                (Base: R$ {{ formatMoney(p.valor_cota_padrao) }} + Extra: R$ {{ formatMoney(p.cota_extra) }})
              </span>
            </td>
            <td class="whitespace-nowrap px-4 py-3.5">
              <span class="inline-flex items-center rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold tabular-nums-money text-slate-700">
                {{ p.qtd_cotas_pagas }} / {{ p.qtd_cotas_total }}
              </span>
              <span v-if="p.qtd_cotas_isentas" class="ml-1 text-[11px] font-medium text-amber-700">
                ({{ p.qtd_cotas_isentas }} isenta{{ p.qtd_cotas_isentas > 1 ? 's' : '' }})
              </span>
            </td>
            <td class="whitespace-nowrap px-4 py-3.5 text-right font-bold tabular-nums-money text-blue-700">
              R$ {{ formatMoney(p.totais?.saldo_mes) }}
            </td>
            <td class="whitespace-nowrap px-4 py-3.5">
              <StatusBadge :label="p.status" :variant="statusVariant(p.status)" :show-dot="false" />
            </td>
            <td class="whitespace-nowrap px-4 py-3.5">
              <div class="flex flex-wrap items-center justify-end gap-1">
                <BaseButton
                  v-if="canEdit && p.status === 'ABERTO' && (p.qtd_cotas_unidades === 0 || (p.qtd_cotas_total === 0 && !p.qtd_cotas_isentas))"
                  variant="secondary"
                  size="xs"
                  title="Gera cotas para todas as unidades ativas"
                  @click="emit('gerar-cotas', p)"
                >
                  <template #icon-left><Coins class="h-3.5 w-3.5" aria-hidden="true" /></template>
                  Gerar Cotas
                </BaseButton>

                <router-link
                  :to="`/prestacao/pagamentos/${p.id}`"
                  class="inline-flex items-center gap-1.5 rounded-lg border border-surface-border bg-white px-2.5 py-1.5 text-xs font-semibold text-ink-body shadow-sm transition-colors hover:bg-surface-subtle hover:text-ink-primary focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
                >
                  Pagamentos
                </router-link>

                <router-link
                  :to="`/prestacao/relatorio/${p.id}`"
                  class="inline-flex items-center gap-1.5 rounded-lg border border-blue-200 bg-blue-50 px-2.5 py-1.5 text-xs font-semibold text-blue-700 transition-colors hover:bg-blue-100 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
                >
                  Prestação
                </router-link>

                <BaseButton
                  variant="ghost"
                  size="xs"
                  :title="periodoEmLeitura(p) ? 'Visualizar parâmetros' : 'Editar parâmetros'"
                  @click="emit('editar', p)"
                >
                  <template #icon-left>
                    <Eye v-if="periodoEmLeitura(p)" class="h-3.5 w-3.5" aria-hidden="true" />
                    <Pencil v-else class="h-3.5 w-3.5" aria-hidden="true" />
                  </template>
                  {{ periodoEmLeitura(p) ? "Visualizar" : "Editar" }}
                </BaseButton>

                <BaseButton
                  v-if="canEdit && (p.status !== 'PUBLICADO' || isSuperuser)"
                  variant="ghost"
                  size="xs"
                  class="text-rose-700 hover:bg-rose-50 hover:text-rose-800"
                  title="Excluir prestação de contas"
                  @click="emit('excluir', p)"
                >
                  <template #icon-left><Trash2 class="h-3.5 w-3.5" aria-hidden="true" /></template>
                  Excluir
                </BaseButton>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>

<script setup>
import { Coins, Eye, Pencil, Trash2 } from "lucide-vue-next"
import EmptyErrorState from "@/components/ui/EmptyErrorState.vue"
import StatusBadge from "@/components/ui/StatusBadge.vue"
import BaseButton from "@/components/ui/BaseButton.vue"

const props = defineProps({
  periodos: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
  error: { type: String, default: "" },
  canEdit: { type: Boolean, default: true },
  isSuperuser: { type: Boolean, default: false },
})
const emit = defineEmits(["editar", "excluir", "gerar-cotas", "retry"])

function periodoEmLeitura(periodo) {
  return !props.canEdit || (periodo.status !== "ABERTO" && !props.isSuperuser)
}

function statusVariant(status) {
  if (status === "PUBLICADO") return "success"
  if (status === "FECHADO") return "info"
  if (status === "ABERTO") return "warning"
  return "neutral"
}

function formatDate(val) {
  if (!val) return "-"
  const d = new Date(val + "T00:00:00")
  return d.toLocaleDateString("pt-BR")
}

function formatMoney(val) {
  if (val === undefined || val === null || val === "") return "0,00"
  return Number(val).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}
</script>
