<template>
  <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
    <KpiCard
      variant="hero"
      tone="accent"
      label="Saldo do Mês"
      :value="`R$ ${formatMoney(prestacao.saldo_mes)}`"
      subtitle="Resultado operacional líquido"
    >
      <template #icon>
        <Wallet class="h-5 w-5" aria-hidden="true" />
      </template>
    </KpiCard>

    <KpiCard
      tone="success"
      label="Total Receitas"
      :value="`R$ ${formatMoney(prestacao.total_receitas)}`"
      subtitle="Cotas + Receitas extras"
    >
      <template #icon>
        <TrendingUp class="h-5 w-5" aria-hidden="true" />
      </template>
    </KpiCard>

    <KpiCard
      tone="danger"
      label="Total Despesas"
      :value="`R$ ${formatMoney(prestacao.total_despesas)}`"
      :subtitle="`Fixas: R$ ${formatMoney(prestacao.total_despesas_fixas)} | Var.: R$ ${formatMoney(prestacao.total_despesas_variaveis)}`"
    >
      <template #icon>
        <Receipt class="h-5 w-5" aria-hidden="true" />
      </template>
    </KpiCard>

    <KpiCard
      tone="brand"
      label="Cotas Pagas"
      :value="`${prestacao.cotas_pagas ?? 0} / ${prestacao.cotas_total ?? 0}`"
      :progress="percentualCotasPagas"
      :progress-label="`${percentualCotasPagas}%`"
      :subtitle="cotasResumo"
    >
      <template #icon>
        <CheckCircle2 class="h-5 w-5" aria-hidden="true" />
      </template>
    </KpiCard>
  </div>
</template>

<script setup>
import { CheckCircle2, Receipt, TrendingUp, Wallet } from "lucide-vue-next"
import KpiCard from "@/components/ui/KpiCard.vue"

defineProps({
  prestacao: { type: Object, required: true },
  percentualCotasPagas: { type: Number, default: 0 },
  cotasResumo: { type: String, default: "" },
})

function formatMoney(val) {
  if (val === undefined || val === null || val === "") return "0,00"
  return Number(val).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}
</script>
