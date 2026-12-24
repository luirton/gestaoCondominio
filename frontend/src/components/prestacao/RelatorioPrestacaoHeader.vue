<template>
  <div class="print:hidden">
    <PageHeader
      title="Relatório de Prestação de Contas"
      subtitle="Demonstrativo oficial espelhado no PDF para assembleia e publicação aos moradores."
    >
      <template #badge>
        <StatusBadge v-if="currentPeriodo" :label="statusInfo.label" :variant="statusInfo.variant" />
      </template>

      <template #actions>
        <div class="flex flex-wrap items-center gap-2">
          <label for="relatorio-periodo" class="sr-only">Selecionar período de prestação</label>
          <select
            id="relatorio-periodo"
            v-if="periodosDisponiveis.length > 0"
            v-model="periodoModel"
            class="h-10 rounded-xl border border-white/40 bg-white px-3 text-sm font-semibold text-ink-primary shadow-sm focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
            @change="emit('change')"
          >
            <option v-for="p in periodosDisponiveis" :key="p.id" :value="p.id">
              {{ p.mes_referencia_rotulo }} {{ podeGerenciar ? `(${p.status})` : "" }}
            </option>
          </select>

          <BaseButton v-if="currentPeriodo" variant="on-banner-secondary" size="sm" :loading="exportingPdf" @click="emit('export-pdf')">
            <template #icon-left><FileDown class="h-4 w-4" aria-hidden="true" /></template>
            Exportar PDF
          </BaseButton>

          <BaseButton v-if="currentPeriodo" variant="on-banner-secondary" size="sm" :loading="exportingExcel" @click="emit('export-excel')">
            <template #icon-left><FileSpreadsheet class="h-4 w-4" aria-hidden="true" /></template>
            Exportar Excel
          </BaseButton>

          <template v-if="podeGerenciar && currentPeriodo">
            <BaseButton variant="on-banner-secondary" size="sm" @click="emit('enviar-email')">
              <template #icon-left><Mail class="h-4 w-4" aria-hidden="true" /></template>
              Enviar aos Condôminos
            </BaseButton>

            <BaseButton v-if="currentPeriodo.status === 'ABERTO'" variant="on-banner" size="sm" @click="emit('acao', 'fechar')">
              <template #icon-left><Lock class="h-4 w-4" aria-hidden="true" /></template>
              Fechar Período
            </BaseButton>

            <BaseButton v-if="currentPeriodo.status === 'FECHADO'" variant="on-banner" size="sm" @click="emit('acao', 'publicar')">
              <template #icon-left><Globe class="h-4 w-4" aria-hidden="true" /></template>
              Publicar
            </BaseButton>

            <BaseButton v-if="currentPeriodo.status !== 'ABERTO'" variant="on-banner-secondary" size="sm" @click="emit('acao', 'reabrir')">
              <template #icon-left><RotateCcw class="h-4 w-4" aria-hidden="true" /></template>
              Reabrir
            </BaseButton>
          </template>
        </div>
      </template>
    </PageHeader>
  </div>
</template>

<script setup>
import { computed } from "vue"
import { FileDown, FileSpreadsheet, Globe, Lock, Mail, RotateCcw } from "lucide-vue-next"
import PageHeader from "@/components/ui/PageHeader.vue"
import StatusBadge from "@/components/ui/StatusBadge.vue"
import BaseButton from "@/components/ui/BaseButton.vue"

const props = defineProps({
  periodosDisponiveis: { type: Array, default: () => [] },
  selectedPeriodoId: { type: [Number, String], default: null },
  currentPeriodo: { type: Object, default: null },
  statusInfo: { type: Object, default: () => ({ label: "", variant: "neutral" }) },
  exportingPdf: { type: Boolean, default: false },
  exportingExcel: { type: Boolean, default: false },
  podeGerenciar: { type: Boolean, default: false },
})

const emit = defineEmits([
  "update:selectedPeriodoId",
  "change",
  "export-pdf",
  "export-excel",
  "enviar-email",
  "acao",
])

// Mantém o tipo original dos ids (number) vindo das opções do select.
const periodoModel = computed({
  get: () => props.selectedPeriodoId,
  set: (value) => emit("update:selectedPeriodoId", value),
})
</script>
