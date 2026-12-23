<template>
  <section
    class="flex flex-col justify-between gap-5 rounded-2xl border p-4 shadow-sm sm:p-6 md:flex-row md:items-center"
    :class="extrato.esta_em_dia ? 'border-emerald-200 bg-emerald-50/70' : 'border-rose-200 bg-rose-50/70'"
    aria-labelledby="status-financeiro-titulo"
  >
    <div class="flex items-start gap-4">
      <div
        class="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl shadow-inner"
        :class="extrato.esta_em_dia ? 'bg-emerald-100 text-emerald-700' : 'bg-rose-100 text-rose-700'"
      >
        <CheckCircle2 v-if="extrato.esta_em_dia" class="h-7 w-7" aria-hidden="true" />
        <AlertTriangle v-else class="h-7 w-7" aria-hidden="true" />
      </div>

      <div>
        <div class="flex flex-wrap items-center gap-2">
          <h2
            id="status-financeiro-titulo"
            class="text-lg font-bold"
            :class="extrato.esta_em_dia ? 'text-emerald-950' : 'text-rose-950'"
          >
            {{ extrato.unidade.identificador }} - {{ extrato.esta_em_dia ? 'Situação Regular (Adimplente)' : 'Débitos Pendentes em Atraso' }}
          </h2>
          <StatusBadge
            :label="extrato.esta_em_dia ? 'Em dia' : 'Inadimplente'"
            :variant="extrato.esta_em_dia ? 'success' : 'danger'"
          />
        </div>
        <p class="mt-1 text-xs" :class="extrato.esta_em_dia ? 'text-emerald-900' : 'text-rose-900'">
          {{ extrato.esta_em_dia
            ? 'Parabéns! Não consta nenhuma taxa condominial pendente para a sua casa até a presente data.'
            : `Constam ${extrato.qtd_titulos} cota(s) pendente(s) com vencimento expirado. Saldo total atualizado: ${formatMoeda(extrato.totais.total_geral)}.`
          }}
        </p>
      </div>
    </div>

    <div class="w-full shrink-0 md:w-auto">
      <BaseButton
        v-if="extrato.esta_em_dia"
        variant="primary"
        size="lg"
        :loading="emitindoNadaConsta"
        class="w-full md:w-auto"
        @click="$emit('emitir-nada-consta')"
      >
        <template #icon-left>
          <FileCheck2 class="h-4 w-4" aria-hidden="true" />
        </template>
        {{ emitindoNadaConsta ? 'Gerando Certidão...' : 'Emitir Declaração de Nada Consta (PDF)' }}
      </BaseButton>

      <BaseButton
        v-else
        variant="danger"
        size="lg"
        :loading="baixandoPdf"
        class="w-full md:w-auto"
        @click="$emit('baixar-aviso')"
      >
        <template #icon-left>
          <FileDown class="h-4 w-4" aria-hidden="true" />
        </template>
        {{ baixandoPdf ? 'Baixando...' : 'Baixar Aviso de Débito em PDF' }}
      </BaseButton>
    </div>
  </section>
</template>

<script setup>
import { AlertTriangle, CheckCircle2, FileCheck2, FileDown } from "lucide-vue-next"
import StatusBadge from "@/components/ui/StatusBadge.vue"
import BaseButton from "@/components/ui/BaseButton.vue"

defineProps({
  extrato: { type: Object, required: true },
  emitindoNadaConsta: { type: Boolean, default: false },
  baixandoPdf: { type: Boolean, default: false },
})

defineEmits(["emitir-nada-consta", "baixar-aviso"])

const formatMoeda = (val) => {
  if (val === undefined || val === null) return "R$ 0,00"
  const n = typeof val === "string" ? parseFloat(val) : val
  return n.toLocaleString("pt-BR", { style: "currency", currency: "BRL" })
}
</script>
