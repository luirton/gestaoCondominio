<template>
  <div class="flex flex-col gap-4 rounded-2xl border border-emerald-200 bg-emerald-50/40 p-5 md:flex-row md:items-center md:justify-between">
    <div class="flex items-start gap-4">
      <div class="grid h-12 w-12 shrink-0 place-items-center rounded-xl bg-shell-900 text-white shadow-sm">
        <FileText class="h-6 w-6" aria-hidden="true" />
      </div>
      <div class="min-w-0">
        <div class="flex flex-wrap items-center gap-2">
          <StatusBadge label="Publicado oficial" variant="success" />
          <span class="text-xs font-bold text-ink-body">{{ prestacao.condominio_nome }}</span>
        </div>
        <h3 class="mt-1 text-xl font-extrabold text-ink-primary">
          Prestação de Contas • {{ prestacao.mes_referencia_rotulo }}
        </h3>
        <p class="mt-0.5 text-xs text-ink-muted">
          Vigência: <strong class="font-semibold text-ink-body">{{ formatDate(prestacao.data_inicio) }}</strong> a <strong class="font-semibold text-ink-body">{{ formatDate(prestacao.data_fim) }}</strong> •
          Síndico Responsável: <strong class="font-semibold text-ink-body">{{ prestacao.sindico_nome || "Administração do Condomínio" }}</strong>
        </p>
      </div>
    </div>

    <div class="flex flex-wrap items-center gap-2">
      <BaseButton variant="dark" size="sm" @click="$emit('ver-relatorio', prestacao)">
        Visualizar Balancete
        <template #icon-right>
          <ArrowRight class="h-4 w-4" aria-hidden="true" />
        </template>
      </BaseButton>
      <BaseButton
        variant="danger"
        size="sm"
        :loading="downloading"
        @click="$emit('baixar-pdf', prestacao)"
      >
        <template #icon-left>
          <FileDown class="h-4 w-4" aria-hidden="true" />
        </template>
        Baixar PDF Assinado
      </BaseButton>
    </div>
  </div>
</template>

<script setup>
import { ArrowRight, FileDown, FileText } from "lucide-vue-next"
import StatusBadge from "@/components/ui/StatusBadge.vue"
import BaseButton from "@/components/ui/BaseButton.vue"

defineProps({
  prestacao: { type: Object, required: true },
  downloading: { type: Boolean, default: false },
})

defineEmits(["ver-relatorio", "baixar-pdf"])

function formatDate(val) {
  if (!val) return "-"
  const d = new Date(val + "T00:00:00")
  return d.toLocaleDateString("pt-BR")
}
</script>
