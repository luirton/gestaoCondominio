<template>
  <PageHeader
    eyebrow="Minhas Finanças"
    title="Situação Financeira & Certidões"
    subtitle="Consulte a situação financeira da sua unidade, emita o espelho de débitos ou retire a Certidão de Nada Consta."
  >
    <template #badge>
      <StatusBadge label="Autoatendimento do Condômino" variant="info" />
    </template>

    <template #actions>
      <div v-if="unidades.length > 1" class="w-full sm:w-auto">
        <label for="minha-inad-unidade" class="mb-1 block text-xs font-semibold text-white">
          Selecione a Unidade:
        </label>
        <select
          id="minha-inad-unidade"
          v-model="unidadeSelecionadaId"
          class="h-10 w-full rounded-xl border border-white/40 bg-white px-3 text-sm font-semibold text-ink-primary shadow-sm focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white sm:w-56"
          @change="$emit('change')"
        >
          <option v-for="u in unidades" :key="u.unidade_id" :value="u.unidade_id">
            {{ u.identificador }} ({{ u.condominio_nome }})
          </option>
        </select>
      </div>
    </template>
  </PageHeader>
</template>

<script setup>
import PageHeader from "@/components/ui/PageHeader.vue"
import StatusBadge from "@/components/ui/StatusBadge.vue"

defineProps({
  unidades: { type: Array, default: () => [] },
})

const unidadeSelecionadaId = defineModel("unidadeSelecionadaId", { default: null })

defineEmits(["change"])
</script>
