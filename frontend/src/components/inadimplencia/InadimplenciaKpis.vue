<template>
  <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
    <KpiCard
      label="Unidades Inadimplentes"
      :value="String(relatorio?.total_inadimplentes || 0)"
      tone="danger"
    >
      <template #icon>
        <Users class="h-5 w-5" aria-hidden="true" />
      </template>
      <template #action>
        <StatusBadge
          :label="`${relatorio?.taxa_inadimplencia_percentual || 0}% do condomínio`"
          :variant="taxaBadgeTone"
          :show-dot="false"
        />
      </template>
    </KpiCard>

    <KpiCard
      label="Principal em Atraso"
      :value="formatMoeda(relatorio?.totais_consolidados?.total_taxas)"
      :subtitle="`${relatorio?.totais_consolidados?.total_titulos || 0} títulos vencidos`"
      tone="brand"
    >
      <template #icon>
        <Wallet class="h-5 w-5" aria-hidden="true" />
      </template>
    </KpiCard>

    <KpiCard
      label="Multas & Juros Apurados"
      :value="formatMoeda((relatorio?.totais_consolidados?.total_multas || 0) + (relatorio?.totais_consolidados?.total_juros || 0))"
      tone="warning"
    >
      <template #icon>
        <Percent class="h-5 w-5" aria-hidden="true" />
      </template>
      <template #action>
        <p class="tabular-nums-money text-xs text-ink-muted">
          Multa: {{ formatMoeda(relatorio?.totais_consolidados?.total_multas) }} |
          Juros: {{ formatMoeda(relatorio?.totais_consolidados?.total_juros) }}
        </p>
      </template>
    </KpiCard>

    <KpiCard
      label="Saldo Devedor Consolidado"
      :value="formatMoeda(relatorio?.totais_consolidados?.total_saldo_devedor)"
      :subtitle="`Calculado até ${formatData(relatorio?.data_atualizacao)}`"
      tone="danger"
    >
      <template #icon>
        <AlertTriangle class="h-5 w-5" aria-hidden="true" />
      </template>
    </KpiCard>
  </div>
</template>

<script setup>
import { computed } from "vue"
import { AlertTriangle, Percent, Users, Wallet } from "lucide-vue-next"
import KpiCard from "@/components/ui/KpiCard.vue"
import StatusBadge from "@/components/ui/StatusBadge.vue"

const props = defineProps({
  relatorio: { type: Object, default: null },
})

const formatMoeda = (val) => {
  if (val === undefined || val === null) return "R$ 0,00"
  const n = typeof val === "string" ? parseFloat(val) : val
  return Number(n).toLocaleString("pt-BR", { style: "currency", currency: "BRL" })
}

const formatData = (d) => {
  if (!d) return ""
  if (typeof d === "string" && d.includes("-")) {
    const [y, m, dia] = d.split("-")
    return `${dia}/${m}/${y}`
  }
  return d
}

const taxaBadgeTone = computed(() => {
  const taxa = props.relatorio?.taxa_inadimplencia_percentual || 0
  if (taxa > 15) return "danger"
  if (taxa > 5) return "warning"
  return "success"
})
</script>
