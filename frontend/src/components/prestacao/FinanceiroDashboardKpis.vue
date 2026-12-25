<template>
  <section class="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
    <KpiCard
      label="Saldo Bancário (Inter CC)"
      :value="money(periodoAtual?.totais?.total_saldo_bancario)"
      variant="hero"
      tone="accent"
      :subtitle="Number(periodoAtual?.totais?.diferenca_saldo || 0) === 0 ? '100% Conciliado' : `Diferença: ${money(periodoAtual?.totais?.diferenca_saldo)}`"
      :sparkline="sparkSaldo"
    >
      <template #icon><Landmark aria-hidden="true" /></template>
    </KpiCard>

    <KpiCard
      label="Total de Receitas"
      :value="money(periodoAtual?.totais?.total_receitas)"
      tone="success"
      :subtitle="`Cotas ${money(periodoAtual?.totais?.total_cotas_regulares)} · Extras ${money(periodoAtual?.totais?.total_receitas_extras)}`"
      :sparkline="sparkReceitas"
    >
      <template #icon><TrendingUp aria-hidden="true" /></template>
    </KpiCard>

    <KpiCard
      label="Total de Despesas"
      :value="money(periodoAtual?.totais?.total_despesas)"
      tone="danger"
      :subtitle="`Fixas ${money(periodoAtual?.totais?.total_despesas_fixas)} · Variáveis ${money(periodoAtual?.totais?.total_despesas_variaveis)}`"
      :sparkline="sparkDespesas"
    >
      <template #icon><TrendingDown aria-hidden="true" /></template>
    </KpiCard>

    <KpiCard
      label="Saldo do Mês"
      :value="money(periodoAtual?.totais?.saldo_mes)"
      tone="brand"
      :subtitle="Number(periodoAtual?.totais?.total_antecipacoes || 0) > 0
        ? `Subtotal ${money(periodoAtual?.totais?.subtotal)} · Conciliado ${money(periodoAtual?.totais?.total_saldo_conciliado)}`
        : `Subtotal ${money(periodoAtual?.totais?.subtotal)}`"
      :progress="progress"
      :progress-label="progressLabel"
    >
      <template #icon><Wallet aria-hidden="true" /></template>
    </KpiCard>
  </section>
</template>

<script setup>
import { Landmark, TrendingDown, TrendingUp, Wallet } from "lucide-vue-next"
import KpiCard from "@/components/ui/KpiCard.vue"

defineProps({
  periodoAtual: { type: Object, default: null },
  sparkSaldo: { type: Array, default: () => [] },
  sparkReceitas: { type: Array, default: () => [] },
  sparkDespesas: { type: Array, default: () => [] },
  progress: { type: Number, default: 0 },
  progressLabel: { type: String, default: "" },
})

const money = (v) =>
  `R$ ${Number(v || 0).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
</script>
