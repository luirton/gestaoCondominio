<template>
  <div class="space-y-4">
    <nav
      aria-label="Etapas do envio de boletos"
      class="rounded-2xl border border-surface-border bg-surface-card p-2 shadow-card"
    >
      <ol class="flex flex-col gap-2 sm:flex-row sm:items-center">
        <li v-for="etapa in etapas" :key="etapa.n" class="flex-1">
          <button
            type="button"
            :aria-current="etapaAtiva === etapa.n ? 'step' : undefined"
            class="flex w-full items-center gap-2.5 rounded-xl px-3 py-2.5 text-left text-sm font-semibold transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
            :class="etapaAtiva === etapa.n
              ? 'bg-brand-50 text-brand-700 border border-brand-200'
              : 'border border-transparent text-ink-muted hover:bg-surface-subtle hover:text-ink-primary'"
            @click="irPara(etapa.n)"
          >
            <span
              class="flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-xs font-bold"
              :class="etapaAtiva === etapa.n ? 'bg-brand-600 text-white' : 'bg-slate-100 text-ink-body'"
              aria-hidden="true"
            >
              {{ etapa.n }}
            </span>
            <span>{{ etapa.label }}</span>
          </button>
        </li>
      </ol>
    </nav>

    <!-- Etapa 1: Competência -->
    <section
      v-if="etapaAtiva === 1"
      aria-label="Etapa 1: competência e vencimento"
      class="rounded-2xl border border-surface-border bg-surface-card p-5 shadow-card"
    >
      <h3 class="mb-3 flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-ink-muted">
        <Calendar class="h-4 w-4" aria-hidden="true" />
        1. Competência e Vencimento
      </h3>

      <div class="grid grid-cols-1 gap-3 md:grid-cols-3">
        <FormField label="Período de competência" id="boletos-periodo">
          <template #default="{ id, inputClass }">
            <select
              :id="id"
              :value="periodoSelecionadoId ?? ''"
              :class="inputClass"
              @change="onPeriodoChange($event.target.value)"
            >
              <option value="">Selecione um período</option>
              <option v-for="p in periodos" :key="p.id" :value="p.id">
                Período: {{ p.mes_referencia_rotulo }}
              </option>
            </select>
          </template>
        </FormField>

        <FormField label="Mês de Referência" id="boletos-mes-referencia" required>
          <template #default="{ id, inputClass }">
            <input
              :id="id"
              type="text"
              :value="mesReferencia"
              :class="[inputClass, 'font-semibold uppercase']"
              placeholder="Ex: SETEMBRO/2026"
              @input="emit('update:mesReferencia', $event.target.value)"
            />
          </template>
        </FormField>

        <FormField label="Data de Vencimento" id="boletos-data-vencimento" required>
          <template #default="{ id, inputClass }">
            <input
              :id="id"
              type="text"
              :value="dataVencimentoTexto"
              :class="[inputClass, 'font-semibold']"
              placeholder="Ex: 05/10/2026"
              @input="emit('update:dataVencimentoTexto', $event.target.value)"
            />
          </template>
        </FormField>
      </div>

      <div class="mt-4 flex items-start gap-2.5">
        <input
          id="boletos-anexar-inadimplencia"
          type="checkbox"
          :checked="anexarInadimplenciaGlobal"
          class="mt-0.5 h-4 w-4 rounded border-slate-300 text-rose-600 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-rose-600"
          @change="emit('update:anexarInadimplenciaGlobal', $event.target.checked)"
        />
        <label for="boletos-anexar-inadimplencia" class="cursor-pointer text-xs leading-snug text-ink-body">
          <strong class="text-ink-primary">Anexar Aviso de Débito se houver inadimplência</strong>
          <span class="mt-0.5 block text-[11px] text-ink-muted">
            Gera e anexa 1 PDF separado para cada unidade do proprietário que estiver em atraso.
          </span>
        </label>
      </div>
    </section>

    <!-- Etapa 2: Pasta de Boletos -->
    <section
      v-else-if="etapaAtiva === 2"
      aria-label="Etapa 2: pasta de boletos"
      class="rounded-2xl border bg-surface-card p-5 shadow-card"
      :class="totalBoletosVinculados > 0 ? 'border-emerald-300' : 'border-blue-300'"
    >
      <div class="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
        <div class="min-w-0 space-y-2">
          <div class="flex flex-wrap items-center gap-2">
            <h3 class="flex items-center gap-2 text-xs font-bold uppercase tracking-wider" :class="totalBoletosVinculados > 0 ? 'text-emerald-700' : 'text-blue-700'">
              <Folder class="h-4 w-4" aria-hidden="true" />
              2. Pasta com os Boletos em PDF
            </h3>
            <span
              v-if="nomePastaSelecionada"
              class="inline-flex items-center gap-1 rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[11px] font-bold text-emerald-800"
            >
              <Folder class="h-3 w-3" aria-hidden="true" />
              {{ nomePastaSelecionada }}
            </span>
          </div>

          <p class="text-xs leading-relaxed text-ink-body">
            Padrão reconhecido automaticamente pelo número inicial do arquivo:<br />
            <code class="rounded border border-surface-border bg-white px-1.5 py-0.5 text-[11px] text-ink-primary">42_LUIRTON_...pdf → CASA 42</code>
            &nbsp;e&nbsp;
            <code class="rounded border border-surface-border bg-white px-1.5 py-0.5 text-[11px] text-ink-primary">01_NOME.pdf / 1_NOME.pdf → CASA 01</code>
          </p>

          <p class="text-[11px] font-semibold text-ink-muted">
            Boletos vinculados: <span class="tabular-nums-money text-ink-primary">{{ totalBoletosVinculados }}</span>
          </p>

          <div
            v-if="arquivosNaoReconhecidos.length > 0"
            class="mt-2 flex items-start gap-1.5 rounded-lg border border-amber-200 bg-amber-50 px-2.5 py-1.5 text-[11px] text-amber-800"
          >
            <AlertTriangle class="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span>
              <b>{{ arquivosNaoReconhecidos.length }}</b> PDF(s) na pasta sem unidade correspondente:
              <span class="font-mono">{{ arquivosNaoReconhecidos.slice(0, 4).join(", ") }}{{ arquivosNaoReconhecidos.length > 4 ? '...' : '' }}</span>
            </span>
          </div>

          <div
            v-if="sincronizandoLinksWhatsApp"
            class="mt-2 inline-flex items-center gap-1.5 rounded-lg border border-blue-200 bg-blue-50 px-2.5 py-1.5 text-[11px] text-blue-800"
          >
            <RefreshCw class="h-3.5 w-3.5 animate-spin text-blue-600" aria-hidden="true" />
            <span>Gerando links seguros temporários (15 dias) para disparo via WhatsApp...</span>
          </div>
          <div
            v-else-if="totalLinksWhatsAppGerados > 0"
            class="mt-2 flex items-start gap-1.5 rounded-lg border border-emerald-200 bg-emerald-50 px-2.5 py-1.5 text-[11px] text-emerald-800"
          >
            <CheckCircle2 class="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span><b>{{ totalLinksWhatsAppGerados }}</b> link(s) seguro(s) de boleto pronto(s) para WhatsApp (válidos por 15 dias sem login).</span>
          </div>
          <div
            v-else-if="erroLinksWhatsApp"
            class="mt-2 flex items-start gap-1.5 rounded-lg border border-rose-200 bg-rose-50 px-2.5 py-1.5 text-[11px] text-rose-800"
          >
            <AlertTriangle class="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span>{{ erroLinksWhatsApp }}</span>
          </div>
        </div>

        <div class="flex shrink-0 flex-col gap-2">
          <input
            ref="inputPastaRef"
            type="file"
            webkitdirectory
            directory
            multiple
            accept=".pdf,application/pdf"
            class="hidden"
            aria-hidden="true"
            tabindex="-1"
            @change="onArquivosChange"
          />
          <input
            ref="inputArquivosRef"
            type="file"
            multiple
            accept=".pdf,application/pdf"
            class="hidden"
            aria-hidden="true"
            tabindex="-1"
            @change="onArquivosChange"
          />

          <BaseButton variant="primary" size="sm" @click="abrirSeletorPasta">
            <template #icon-left><Folder class="h-4 w-4" aria-hidden="true" /></template>
            {{ nomePastaSelecionada ? 'Trocar Pasta de Boletos' : 'Selecionar Pasta de Boletos' }}
          </BaseButton>

          <div class="flex items-center gap-2">
            <BaseButton variant="secondary" size="sm" class="flex-1" @click="abrirSeletorArquivos">
              <template #icon-left><Upload class="h-4 w-4" aria-hidden="true" /></template>
              Selecionar PDFs Avulsos
            </BaseButton>
            <BaseButton
              v-if="totalBoletosVinculados > 0"
              variant="ghost"
              size="sm"
              class="text-rose-700 hover:bg-rose-50 hover:text-rose-800"
              title="Limpar boletos carregados"
              @click="emit('limpar-pasta')"
            >
              <template #icon-left><X class="h-4 w-4" aria-hidden="true" /></template>
              Limpar
            </BaseButton>
          </div>
        </div>
      </div>
    </section>

    <!-- Etapa 3: Revisão & Disparo -->
    <section
      v-else
      aria-label="Etapa 3: revisão e disparo"
      class="rounded-2xl border border-surface-border bg-surface-card p-5 shadow-card"
    >
      <h3 class="mb-3 flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-ink-muted">
        <CheckCircle2 class="h-4 w-4" aria-hidden="true" />
        3. Revisão &amp; Disparo
      </h3>

      <div class="grid grid-cols-1 gap-3 text-xs sm:grid-cols-2 lg:grid-cols-4">
        <div class="rounded-xl border border-surface-border bg-surface-subtle px-3 py-2.5">
          <span class="block text-[10px] font-bold uppercase tracking-wider text-ink-muted">Competência</span>
          <span class="mt-0.5 block font-bold text-ink-primary">{{ mesReferencia || 'Não informada' }}</span>
          <span class="block text-[11px] text-ink-muted tabular-nums-money">Venc. {{ dataVencimentoTexto || '-' }}</span>
        </div>

        <div class="rounded-xl border border-surface-border bg-surface-subtle px-3 py-2.5">
          <span class="block text-[10px] font-bold uppercase tracking-wider text-ink-muted">Pasta / Boletos</span>
          <span class="mt-0.5 block truncate font-bold text-ink-primary">{{ nomePastaSelecionada || 'Nenhuma pasta selecionada' }}</span>
          <span class="block text-[11px] text-ink-muted tabular-nums-money">{{ totalBoletosVinculados }} boleto(s) vinculado(s)</span>
        </div>

        <div class="rounded-xl border border-surface-border bg-surface-subtle px-3 py-2.5">
          <span class="block text-[10px] font-bold uppercase tracking-wider text-ink-muted">Links WhatsApp</span>
          <StatusBadge
            class="mt-1"
            :label="sincronizandoLinksWhatsApp ? 'Sincronizando' : (erroLinksWhatsApp ? 'Erro ao gerar links' : `${totalLinksWhatsAppGerados} link(s) gerado(s)`)"
            :variant="sincronizandoLinksWhatsApp ? 'info' : (erroLinksWhatsApp ? 'danger' : (totalLinksWhatsAppGerados > 0 ? 'success' : 'neutral'))"
            :show-dot="false"
          />
        </div>

        <div class="rounded-xl border border-surface-border bg-surface-subtle px-3 py-2.5">
          <span class="block text-[10px] font-bold uppercase tracking-wider text-ink-muted">Proprietários prontos</span>
          <span class="mt-0.5 block text-base font-bold tabular-nums-money text-emerald-700">{{ gruposProntosCount }}</span>
          <span class="block text-[11px] text-ink-muted">boleto + e-mail válidos</span>
        </div>
      </div>

      <div class="mt-4 flex flex-wrap gap-2">
        <BaseButton variant="secondary" size="sm" @click="irPara(1)">
          <template #icon-left><Calendar class="h-4 w-4" aria-hidden="true" /></template>
          Revisar Competência
        </BaseButton>
        <BaseButton variant="secondary" size="sm" @click="irPara(2)">
          <template #icon-left><Folder class="h-4 w-4" aria-hidden="true" /></template>
          Revisar Pasta de Boletos
        </BaseButton>
      </div>
    </section>
  </div>
</template>

<script setup>
import { ref } from "vue"
import { AlertTriangle, Calendar, CheckCircle2, Folder, RefreshCw, Upload, X } from "lucide-vue-next"
import BaseButton from "@/components/ui/BaseButton.vue"
import FormField from "@/components/ui/FormField.vue"
import StatusBadge from "@/components/ui/StatusBadge.vue"

const props = defineProps({
  etapaAtiva: { type: Number, default: 1 },
  periodos: { type: Array, default: () => [] },
  periodoSelecionadoId: { type: [Number, String], default: null },
  mesReferencia: { type: String, default: "" },
  dataVencimentoTexto: { type: String, default: "" },
  anexarInadimplenciaGlobal: { type: Boolean, default: true },
  nomePastaSelecionada: { type: String, default: "" },
  totalBoletosVinculados: { type: Number, default: 0 },
  arquivosNaoReconhecidos: { type: Array, default: () => [] },
  sincronizandoLinksWhatsApp: { type: Boolean, default: false },
  totalLinksWhatsAppGerados: { type: Number, default: 0 },
  erroLinksWhatsApp: { type: String, default: "" },
  gruposProntosCount: { type: Number, default: 0 },
})
const emit = defineEmits([
  "update:etapaAtiva",
  "update:periodoSelecionadoId",
  "update:mesReferencia",
  "update:dataVencimentoTexto",
  "update:anexarInadimplenciaGlobal",
  "periodo-change",
  "arquivos-selecionados",
  "limpar-pasta",
])

const etapas = [
  { n: 1, label: "Competência" },
  { n: 2, label: "Pasta de Boletos" },
  { n: 3, label: "Revisão & Disparo" },
]

const inputPastaRef = ref(null)
const inputArquivosRef = ref(null)

function irPara(n) {
  emit("update:etapaAtiva", n)
}

function onPeriodoChange(value) {
  emit("update:periodoSelecionadoId", value === "" ? null : Number(value))
  emit("periodo-change")
}

function abrirSeletorPasta() {
  if (!inputPastaRef.value) return
  inputPastaRef.value.value = ""
  inputPastaRef.value.click()
}

function abrirSeletorArquivos() {
  if (!inputArquivosRef.value) return
  inputArquivosRef.value.value = ""
  inputArquivosRef.value.click()
}

function onArquivosChange(event) {
  const files = Array.from(event.target.files || [])
  emit("arquivos-selecionados", files)
}
</script>
