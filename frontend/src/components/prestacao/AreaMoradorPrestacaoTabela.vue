<template>
  <div class="border-t border-surface-border">
    <div class="border-b border-surface-border bg-surface-subtle px-4 py-3">
      <h3 class="text-xs font-bold uppercase tracking-wider text-ink-body">
        Histórico de Prestações Publicadas do Condomínio
      </h3>
    </div>

    <div class="overflow-x-auto">
      <table class="w-full border-collapse text-left text-xs">
        <caption class="sr-only">Histórico de prestações publicadas do condomínio</caption>
        <thead class="bg-surface-subtle uppercase text-ink-muted">
          <tr>
            <th scope="col" class="px-4 py-3 font-semibold">Referência</th>
            <th scope="col" class="px-4 py-3 font-semibold">Condomínio</th>
            <th scope="col" class="px-4 py-3 font-semibold">Vigência</th>
            <th scope="col" class="px-4 py-3 text-right font-semibold">Receitas (R$)</th>
            <th scope="col" class="px-4 py-3 text-right font-semibold">Despesas (R$)</th>
            <th scope="col" class="px-4 py-3 text-right font-semibold">Saldo Mês (R$)</th>
            <th scope="col" class="px-4 py-3 text-right font-semibold">Ações</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-surface-border">
          <tr
            v-for="p in prestacoes"
            :key="p.id"
            class="transition-colors"
            :class="selectedId === p.id ? 'bg-brand-50/60' : 'hover:bg-surface-subtle/60'"
          >
            <td class="px-4 py-3 font-bold text-ink-primary">
              {{ p.mes_referencia_rotulo }}
            </td>
            <td class="px-4 py-3 font-medium text-ink-body">
              {{ p.condominio_nome }}
            </td>
            <td class="whitespace-nowrap px-4 py-3 text-ink-muted">
              {{ formatDate(p.data_inicio) }} a {{ formatDate(p.data_fim) }}
            </td>
            <td class="px-4 py-3 text-right font-medium text-emerald-700 tabular-nums-money">
              R$ {{ formatMoney(p.total_receitas) }}
            </td>
            <td class="px-4 py-3 text-right font-medium text-rose-700 tabular-nums-money">
              R$ {{ formatMoney(p.total_despesas) }}
            </td>
            <td class="px-4 py-3 text-right font-bold text-blue-700 tabular-nums-money">
              R$ {{ formatMoney(p.saldo_mes) }}
            </td>
            <td class="px-4 py-3">
              <div class="flex flex-wrap items-center justify-end gap-1.5">
                <StatusBadge v-if="selectedId === p.id" label="Selecionado" variant="info" />
                <BaseButton v-else variant="ghost" size="xs" @click="$emit('selecionar', p.id)">
                  Selecionar
                </BaseButton>
                <BaseButton variant="ghost" size="xs" @click="$emit('ver-relatorio', p)">
                  Ver Detalhes
                </BaseButton>
                <BaseButton
                  variant="ghost"
                  size="xs"
                  :loading="downloadingId === p.id"
                  :aria-label="`Baixar PDF assinado da prestação ${p.mes_referencia_rotulo}`"
                  @click="$emit('baixar-pdf', p)"
                >
                  <template #icon-left>
                    <FileDown class="h-4 w-4" aria-hidden="true" />
                  </template>
                  PDF
                </BaseButton>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { FileDown } from "lucide-vue-next"
import StatusBadge from "@/components/ui/StatusBadge.vue"
import BaseButton from "@/components/ui/BaseButton.vue"

defineProps({
  prestacoes: { type: Array, default: () => [] },
  selectedId: { type: [String, Number], default: null },
  downloadingId: { type: [String, Number], default: null },
})

defineEmits(["selecionar", "ver-relatorio", "baixar-pdf"])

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
