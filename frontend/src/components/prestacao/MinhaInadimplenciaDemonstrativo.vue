<template>
  <section
    v-if="!extrato.esta_em_dia"
    class="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm"
    aria-labelledby="demonstrativo-titulo"
  >
    <div class="flex flex-col justify-between gap-2 border-b border-slate-100 p-5 sm:flex-row sm:items-center">
      <div>
        <h2 id="demonstrativo-titulo" class="text-sm font-bold text-slate-800">
          Demonstrativo Detalhado de Títulos Vencidos
        </h2>
        <p class="mt-0.5 text-xs text-ink-muted">Encargos apurados até {{ formatData(extrato.data_atualizacao) }}</p>
      </div>
      <span class="inline-flex w-fit items-center rounded-full border border-rose-200 bg-rose-50 px-3 py-1 text-xs font-semibold text-rose-800 tabular-nums-money">
        Total a Pagar: {{ formatMoeda(extrato.totais.total_geral) }}
      </span>
    </div>

    <div class="hidden md:block">
      <div class="overflow-x-auto">
        <table class="w-full border-collapse text-left text-xs">
          <caption class="sr-only">Demonstrativo detalhado de títulos vencidos</caption>
          <thead class="border-b bg-slate-50 font-bold text-slate-700">
            <tr>
              <th scope="col" class="p-3 text-center">Item</th>
              <th scope="col" class="p-3">Referência</th>
              <th scope="col" class="p-3">Vencimento</th>
              <th scope="col" class="p-3 text-center">Dias Vencidos</th>
              <th scope="col" class="p-3 text-right">Taxa (R$)</th>
              <th scope="col" class="p-3 text-right">Multa (R$)</th>
              <th scope="col" class="p-3 text-right">Juros (R$)</th>
              <th scope="col" class="p-3 text-right">Total (R$)</th>
              <th scope="col" class="p-3">Observações</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100">
            <tr v-for="it in extrato.itens" :key="it.cota_id" class="hover:bg-slate-50/80">
              <td class="p-3 text-center font-bold text-slate-600 tabular-nums-money">{{ it.item }}</td>
              <td class="p-3 font-semibold text-slate-800">{{ it.periodo_rotulo }}</td>
              <td class="p-3 text-slate-700 tabular-nums-money">{{ formatData(it.vencimento) }}</td>
              <td class="p-3 text-center text-slate-700 tabular-nums-money">{{ it.dias_atraso }}</td>
              <td class="p-3 text-right text-slate-700 tabular-nums-money">{{ formatMoeda(it.taxa) }}</td>
              <td class="p-3 text-right text-slate-700 tabular-nums-money">{{ formatMoeda(it.multa) }}</td>
              <td class="p-3 text-right text-slate-700 tabular-nums-money">{{ formatMoeda(it.juros) }}</td>
              <td class="p-3 text-right font-bold text-rose-700 tabular-nums-money">{{ formatMoeda(it.total) }}</td>
              <td class="p-3 italic text-ink-muted">{{ it.observacao || '-' }}</td>
            </tr>
          </tbody>
          <tfoot class="border-t bg-slate-50 font-bold text-slate-800">
            <tr>
              <td colspan="4" class="p-3 text-left">SUBTOTAIS E SALDO DEVEDOR:</td>
              <td class="p-3 text-right tabular-nums-money">{{ formatMoeda(extrato.totais.taxa) }}</td>
              <td class="p-3 text-right tabular-nums-money">{{ formatMoeda(extrato.totais.multa) }}</td>
              <td class="p-3 text-right tabular-nums-money">{{ formatMoeda(extrato.totais.juros) }}</td>
              <td class="p-3 text-right text-sm text-rose-700 tabular-nums-money">{{ formatMoeda(extrato.totais.total_geral) }}</td>
              <td class="p-3"></td>
            </tr>
          </tfoot>
        </table>
      </div>
    </div>

    <div class="space-y-3 p-4 md:hidden">
      <ul class="space-y-3">
        <li
          v-for="it in extrato.itens"
          :key="`item-mobile-${it.cota_id}`"
          class="rounded-xl border border-slate-200 bg-white p-4 text-xs"
        >
          <div class="flex items-start justify-between gap-2">
            <p class="font-semibold text-slate-900">{{ it.periodo_rotulo }}</p>
            <span class="shrink-0 text-ink-muted">Item {{ it.item }}</span>
          </div>

          <dl class="mt-3 grid grid-cols-2 gap-x-4 gap-y-2.5">
            <div>
              <dt class="text-ink-muted">Vencimento</dt>
              <dd class="font-semibold text-slate-800 tabular-nums-money">{{ formatData(it.vencimento) }}</dd>
            </div>
            <div>
              <dt class="text-ink-muted">Dias vencidos</dt>
              <dd class="font-semibold text-slate-800 tabular-nums-money">{{ it.dias_atraso }}</dd>
            </div>
            <div>
              <dt class="text-ink-muted">Taxa (R$)</dt>
              <dd class="font-semibold text-slate-800 tabular-nums-money">{{ formatMoeda(it.taxa) }}</dd>
            </div>
            <div>
              <dt class="text-ink-muted">Multa (R$)</dt>
              <dd class="font-semibold text-slate-800 tabular-nums-money">{{ formatMoeda(it.multa) }}</dd>
            </div>
            <div>
              <dt class="text-ink-muted">Juros (R$)</dt>
              <dd class="font-semibold text-slate-800 tabular-nums-money">{{ formatMoeda(it.juros) }}</dd>
            </div>
          </dl>

          <div class="mt-3 flex items-center justify-between gap-2 border-t border-slate-200 pt-3">
            <span class="font-bold text-slate-800">Total (R$)</span>
            <span class="font-bold text-rose-700 tabular-nums-money">{{ formatMoeda(it.total) }}</span>
          </div>

          <p v-if="it.observacao" class="mt-2 italic text-ink-muted">
            Observações: <span class="text-slate-700">{{ it.observacao }}</span>
          </p>
        </li>
      </ul>

      <div class="rounded-xl border border-rose-200 bg-rose-50 p-4 text-xs">
        <p class="font-bold uppercase tracking-wide text-slate-900">Subtotais e Saldo Devedor</p>
        <dl class="mt-3 space-y-2">
          <div class="flex items-center justify-between gap-2">
            <dt class="text-slate-700">Taxa</dt>
            <dd class="font-semibold text-slate-800 tabular-nums-money">{{ formatMoeda(extrato.totais.taxa) }}</dd>
          </div>
          <div class="flex items-center justify-between gap-2">
            <dt class="text-slate-700">Multa</dt>
            <dd class="font-semibold text-slate-800 tabular-nums-money">{{ formatMoeda(extrato.totais.multa) }}</dd>
          </div>
          <div class="flex items-center justify-between gap-2">
            <dt class="text-slate-700">Juros</dt>
            <dd class="font-semibold text-slate-800 tabular-nums-money">{{ formatMoeda(extrato.totais.juros) }}</dd>
          </div>
          <div class="flex items-center justify-between gap-2 border-t border-rose-200 pt-2 text-sm font-bold">
            <dt class="text-slate-900">Total a Pagar</dt>
            <dd class="text-rose-700 tabular-nums-money">{{ formatMoeda(extrato.totais.total_geral) }}</dd>
          </div>
        </dl>
      </div>
    </div>

    <div class="space-y-1 border-t border-amber-200 bg-amber-50/70 p-5 text-xs text-amber-900">
      <p class="mb-1 font-bold">Orientações da Administração:</p>
      <p>• {{ extrato.parametro?.prazo_negociacao_info }}</p>
      <p>• {{ extrato.parametro?.aviso_protesto_info }}</p>
      <p v-if="extrato.sujeito_ajuizamento" class="font-bold text-rose-800">
        • {{ extrato.parametro?.aviso_ajuizamento_info }}
      </p>
      <div class="pt-2 text-slate-800">
        <strong>Canal para envio de comprovantes e acordos:</strong> {{ extrato.parametro?.email_cobranca }}
        <span v-if="extrato.parametro?.telefone_cobranca"> | WhatsApp: {{ extrato.parametro?.telefone_cobranca }}</span>
      </div>
    </div>
  </section>
</template>

<script setup>
defineProps({
  extrato: { type: Object, required: true },
})

const formatMoeda = (val) => {
  if (val === undefined || val === null) return "R$ 0,00"
  const n = typeof val === "string" ? parseFloat(val) : val
  return n.toLocaleString("pt-BR", { style: "currency", currency: "BRL" })
}

const formatData = (d) => {
  if (!d) return ""
  if (typeof d === "string" && d.includes("-")) {
    const [y, m, dia] = d.split("-")
    return `${dia}/${m}/${y}`
  }
  return d
}
</script>
