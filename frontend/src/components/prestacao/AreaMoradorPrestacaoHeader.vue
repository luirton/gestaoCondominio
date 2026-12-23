<template>
  <div class="flex flex-col justify-between gap-4 border-b border-surface-border bg-surface-subtle/60 p-5 md:flex-row md:items-center">
    <div>
      <h2 id="prestacoes-publicadas-titulo" class="flex items-center gap-2 text-base font-bold text-ink-primary">
        <FileCheck2 class="h-5 w-5 shrink-0 text-brand-700" aria-hidden="true" />
        Balancetes e Prestações Oficiais Publicadas
      </h2>
      <p class="mt-0.5 text-xs text-ink-muted">
        Selecione o mês para visualizar o balancete aprovado e baixar o relatório assinado em PDF.
      </p>
    </div>

    <div class="flex w-full flex-col gap-1.5 sm:flex-row sm:items-center sm:gap-2 md:w-auto">
      <label for="morador-prestacao-select" class="whitespace-nowrap text-xs font-bold text-ink-body">
        Prestação Publicada:
      </label>
      <select
        id="morador-prestacao-select"
        v-model="selectedId"
        class="w-full rounded-xl border border-surface-border bg-white px-3.5 py-2 text-xs font-bold text-ink-primary shadow-sm focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600 sm:w-auto sm:min-w-[240px]"
      >
        <option v-for="p in prestacoes" :key="p.id" :value="p.id">
          {{ p.mes_referencia_rotulo }} • {{ p.condominio_nome || 'Condomínio' }}
        </option>
      </select>
    </div>
  </div>
</template>

<script setup>
import { FileCheck2 } from "lucide-vue-next"

defineProps({
  prestacoes: { type: Array, default: () => [] },
})

const selectedId = defineModel("selectedId", { type: [String, Number], default: null })
</script>
