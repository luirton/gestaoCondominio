<template>
  <article class="rounded-2xl border border-surface-border bg-white p-5 shadow-card xl:col-span-4">
    <div class="flex items-center justify-between">
      <div>
        <h2 class="font-bold text-ink-primary">Composição do Período</h2>
        <p class="text-sm text-ink-muted">Distribuição financeira</p>
      </div>
      <div class="flex gap-1">
        <button
          v-for="m in ['Despesas', 'Cotas']"
          :key="m"
          :class="composition === m ? 'bg-shell-900 text-white' : 'text-ink-body'"
          class="rounded-lg px-3 py-1.5 text-xs font-semibold"
          @click="composition = m"
        >
          {{ m }}
        </button>
      </div>
    </div>

    <div class="flex flex-col items-center gap-4 py-4 sm:flex-row">
      <svg
        viewBox="0 0 180 180"
        class="h-40 w-40 shrink-0"
        role="img"
        aria-label="Gráfico de composição do período"
      >
        <circle cx="90" cy="90" r="62" fill="none" stroke="#e2e8f0" stroke-width="24" />
        <circle
          cx="90"
          cy="90"
          r="62"
          fill="none"
          :stroke="composition === 'Despesas' ? '#2563eb' : '#10b981'"
          stroke-width="24"
          :stroke-dasharray="`${donutPct * 3.895} 389.5`"
          transform="rotate(-90 90 90)"
        />
        <text x="90" y="86" text-anchor="middle" font-size="15" font-weight="700" fill="#0f172a">
          {{ composition === 'Despesas' ? money(periodoAtual?.totais?.total_despesas) : `${progress}%` }}
        </text>
        <text x="90" y="105" text-anchor="middle" font-size="10" fill="#475569">
          {{ composition === 'Despesas' ? 'Total despesas' : 'Adimplência' }}
        </text>
      </svg>

      <div class="space-y-2 text-sm">
        <p v-for="row in compositionRows" :key="row.label" class="flex items-center gap-2">
          <i class="h-2.5 w-2.5 rounded-full" :style="{ background: row.color }" />
          <span>{{ row.label }}</span>
          <strong class="ml-auto tabular-nums-money">
            {{ composition === 'Cotas' ? `${Math.trunc(Number(row.value || 0))} cotas` : money(row.value) }}
          </strong>
        </p>
      </div>
    </div>
  </article>
</template>

<script setup>
import { computed, ref } from "vue"

const props = defineProps({
  periodoAtual: { type: Object, default: null },
  progress: { type: Number, default: 0 },
})

const composition = ref("Despesas")

const money = (v) =>
  `R$ ${Number(v || 0).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`

const compositionRows = computed(() =>
  composition.value === "Despesas"
    ? [
        { label: "Fixas", value: props.periodoAtual?.totais?.total_despesas_fixas, color: "#2563eb" },
        { label: "Variáveis", value: props.periodoAtual?.totais?.total_despesas_variaveis, color: "#f59e0b" },
      ]
    : [
        { label: "Pagas", value: props.periodoAtual?.cotas_pagas, color: "#10b981" },
        { label: "Pendentes", value: props.periodoAtual?.cotas_pendentes, color: "#e11d48" },
        { label: "Isentas", value: props.periodoAtual?.cotas_isentas, color: "#94a3b8" },
      ]
)

const donutPct = computed(() =>
  composition.value === "Despesas"
    ? Math.min(
        100,
        Math.round(
          (Number(props.periodoAtual?.totais?.total_despesas_fixas || 0) /
            Math.max(1, Number(props.periodoAtual?.totais?.total_despesas || 0))) *
            100
        )
      )
    : props.progress
)
</script>
