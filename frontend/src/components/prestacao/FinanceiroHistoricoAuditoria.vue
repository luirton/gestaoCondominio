<template>
  <section class="grid gap-6 xl:grid-cols-12">
    <article class="rounded-2xl border border-surface-border bg-white p-5 shadow-card xl:col-span-7">
      <h2 class="mb-4 font-bold">Histórico de Períodos</h2>
      <div class="overflow-x-auto">
        <table class="w-full min-w-[620px] text-left text-sm">
          <caption class="sr-only">Histórico financeiro dos períodos de prestação</caption>
          <thead class="bg-surface-subtle text-xs uppercase text-ink-muted">
            <tr>
              <th scope="col" class="p-3">Período</th>
              <th scope="col" class="p-3">Receitas</th>
              <th scope="col" class="p-3">Despesas</th>
              <th scope="col" class="p-3">Saldo Mês</th>
              <th scope="col" class="p-3">Situação</th>
              <th scope="col" class="p-3">Ação</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="p in historico" :key="p.periodo_id" class="border-t border-surface-border">
              <td class="p-3 font-semibold">{{ p.rotulo }}</td>
              <td class="p-3 tabular-nums-money">{{ money(p.receitas) }}</td>
              <td class="p-3 tabular-nums-money">{{ money(p.despesas) }}</td>
              <td class="p-3 tabular-nums-money">{{ money(p.saldo_mes) }}</td>
              <td class="p-3">
                <StatusBadge
                  :label="p.status || (p.saldo_mes >= 0 ? 'Positivo' : 'Déficit')"
                  :variant="statusVariant(p.status || (p.saldo_mes >= 0 ? 'Positivo' : 'Déficit'))"
                />
              </td>
              <td class="p-3">
                <router-link class="font-semibold text-brand-700 underline" :to="`/prestacao/relatorio/${p.periodo_id}`">
                  Abrir
                </router-link>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </article>

    <article class="space-y-4 rounded-2xl border border-surface-border bg-white p-5 shadow-card xl:col-span-5">
      <h2 class="font-bold">Alertas &amp; Auditoria</h2>
      <div class="space-y-3">
        <div
          :class="Number(periodoAtual?.cotas_pendentes || 0) === 0 ? 'flex gap-3 rounded-xl border border-emerald-200 bg-emerald-50 text-emerald-900 p-3' : 'flex gap-3 rounded-xl border border-amber-200 bg-amber-50 text-amber-900 p-3'"
        >
          <i :class="Number(periodoAtual?.cotas_pendentes || 0) === 0 ? 'w-1 shrink-0 rounded bg-emerald-500' : 'w-1 shrink-0 rounded bg-amber-500'" />
          <AlertTriangle
            class="h-5 w-5 shrink-0"
            :class="Number(periodoAtual?.cotas_pendentes || 0) === 0 ? 'text-emerald-700' : 'text-amber-700'"
            aria-hidden="true"
          />
          <div class="text-sm">
            <strong>Cotas em aberto</strong>
            <p class="text-ink-body">{{ periodoAtual?.cotas_pendentes }} unidades aguardam confirmação.</p>
            <router-link to="/inadimplencia" class="font-semibold text-brand-700 underline">
              Resolver pagamentos &rarr;
            </router-link>
          </div>
        </div>

        <div
          :class="Number(periodoAtual?.despesas_sem_comprovante || 0) === 0 ? 'flex gap-3 rounded-xl border border-emerald-200 bg-emerald-50 text-emerald-900 p-3' : 'flex gap-3 rounded-xl border border-amber-200 bg-amber-50 text-amber-900 p-3'"
        >
          <i :class="Number(periodoAtual?.despesas_sem_comprovante || 0) === 0 ? 'w-1 shrink-0 rounded bg-emerald-500' : 'w-1 shrink-0 rounded bg-amber-500'" />
          <Paperclip
            class="h-5 w-5 shrink-0"
            :class="Number(periodoAtual?.despesas_sem_comprovante || 0) === 0 ? 'text-emerald-700' : 'text-amber-700'"
            aria-hidden="true"
          />
          <div class="text-sm">
            <strong>Comprovantes</strong>
            <p class="text-ink-body">{{ periodoAtual?.despesas_sem_comprovante }} despesas sem comprovante.</p>
            <router-link :to="`/prestacao/despesas/${periodoAtual?.periodo_id}`" class="font-semibold text-brand-700 underline">
              Anexar comprovantes &rarr;
            </router-link>
          </div>
        </div>
      </div>
    </article>
  </section>
</template>

<script setup>
import { AlertTriangle, Paperclip } from "lucide-vue-next"
import StatusBadge from "@/components/ui/StatusBadge.vue"

defineProps({
  historico: { type: Array, default: () => [] },
  periodoAtual: { type: Object, default: null },
})

const statusVariant = (status) =>
  ({
    PUBLICADO: "success",
    FECHADO: "info",
    ABERTO: "warning",
    Positivo: "success",
    Déficit: "danger",
  })[status] || "neutral"

const money = (v) =>
  `R$ ${Number(v || 0).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
</script>
