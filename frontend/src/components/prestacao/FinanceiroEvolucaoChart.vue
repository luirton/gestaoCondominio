<template>
  <article class="rounded-2xl border border-surface-border bg-white p-5 shadow-card xl:col-span-8">
    <div class="mb-4 flex flex-wrap items-center justify-between gap-3">
      <div>
        <h2 class="font-bold text-ink-primary">Evolução Financeira</h2>
        <p class="text-sm text-ink-muted">Últimos períodos registrados</p>
      </div>
      <div class="flex flex-wrap gap-1 rounded-xl bg-surface-subtle p-1">
        <button
          v-for="m in modes"
          :key="m"
          :class="chartMode === m ? 'bg-shell-900 text-white' : 'text-ink-body'"
          class="rounded-lg px-3 py-1.5 text-xs font-semibold"
          @click="chartMode = m"
        >
          {{ m }}
        </button>
      </div>
    </div>

    <svg
      viewBox="0 0 640 240"
      role="img"
      aria-label="Gráfico de evolução financeira por período"
      class="w-full overflow-visible"
    >
      <defs>
        <linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#2563eb" stop-opacity=".28" />
          <stop offset="1" stop-color="#2563eb" stop-opacity="0" />
        </linearGradient>
      </defs>

      <g v-for="(p, i) in plotted" :key="p.periodo_id">
        <template v-if="chartMode === 'Comparativo'">
          <rect :x="x(i) - 14" :y="y(p.receitas)" width="12" :height="Math.max(1, 190 - y(p.receitas))" rx="4" fill="#10b981" />
          <rect :x="x(i)" :y="y(p.despesas)" width="12" :height="Math.max(1, 190 - y(p.despesas))" rx="4" fill="#f43f5e" />
          <text :x="x(i) - 1" y="220" text-anchor="middle" font-size="10" fill="#475569">{{ p.rotulo }}</text>
        </template>
        <template v-else>
          <path v-if="i === plotted.length - 1" :d="areaPath" fill="url(#areaGrad)" />
          <circle
            :cx="x(i)"
            :cy="y(value(p))"
            r="5"
            fill="#2563eb"
            tabindex="0"
            :aria-label="`${p.rotulo}: ${money(value(p))}`"
            @focus="tip = p.rotulo"
            @blur="tip = ''"
            @mouseenter="tip = p.rotulo"
            @mouseleave="tip = ''"
          />
          <text :x="x(i)" y="220" text-anchor="middle" font-size="10" fill="#475569">{{ p.rotulo }}</text>
        </template>
      </g>

      <path
        v-if="chartMode !== 'Comparativo' && plotted.length > 1"
        :d="linePath"
        fill="none"
        stroke="#2563eb"
        stroke-width="3"
        stroke-linecap="round"
      />

      <g v-if="tip">
        <rect x="250" y="2" width="140" height="24" rx="7" fill="#0F172A" />
        <text x="320" y="18" text-anchor="middle" fill="#FFFFFF" font-size="12">{{ tip }}</text>
      </g>
    </svg>

    <p v-if="!historico.length" class="py-6 text-center text-sm text-ink-muted">
      Histórico insuficiente para gráficos.
    </p>
  </article>
</template>

<script setup>
import { computed, ref } from "vue"

const props = defineProps({
  historico: { type: Array, default: () => [] },
})

const chartMode = ref("Comparativo")
const tip = ref("")
const modes = ["Comparativo", "Receitas", "Despesas", "Saldo Mês"]

const money = (v) =>
  `R$ ${Number(v || 0).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`

const plotted = computed(() => props.historico.slice(-8))
const x = (i) => (plotted.value.length < 2 ? 320 : 40 + (i * 560) / (plotted.value.length - 1))
const value = (p) =>
  chartMode.value === "Receitas"
    ? Number(p.receitas || 0)
    : chartMode.value === "Despesas"
      ? Number(p.despesas || 0)
      : Number(p.saldo_mes || 0)
const maxVal = computed(() =>
  Math.max(
    1,
    ...plotted.value.flatMap((p) => [
      Number(p.receitas || 0),
      Number(p.despesas || 0),
      Math.abs(Number(p.saldo_mes || 0)),
    ])
  )
)
const y = (v) => 190 - (Math.max(0, Number(v || 0)) / maxVal.value) * 160
const linePath = computed(() =>
  plotted.value.map((p, i) => `${i ? "L" : "M"} ${x(i)} ${y(value(p))}`).join(" ")
)
const areaPath = computed(
  () => `${linePath.value} L ${x(plotted.value.length - 1)} 190 L ${x(0)} 190 Z`
)
</script>
