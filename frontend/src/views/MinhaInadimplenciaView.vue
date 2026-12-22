<template>
  <div class="space-y-6">
    <PageHeader
      variant="banner"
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
            class="w-full rounded-lg border border-white/40 bg-white px-3 py-2 text-xs font-semibold text-ink-primary focus-visible:outline-white sm:w-56"
            @change="carregarExtrato"
          >
            <option v-for="u in unidades" :key="u.unidade_id" :value="u.unidade_id">
              {{ u.identificador }} ({{ u.condominio_nome }})
            </option>
          </select>
        </div>
      </template>
    </PageHeader>

    <!-- Loading State -->
    <EmptyErrorState
      v-if="carregando"
      type="loading"
      title="Consultando pendências financeiras no sistema..."
    />

    <!-- Erro ao carregar unidades -->
    <EmptyErrorState
      v-else-if="erroUnidades"
      type="error"
      title="Não foi possível carregar suas unidades"
      :description="erroUnidades"
      action-label="Tentar novamente"
      @action="carregarUnidades"
    />

    <!-- Sem Unidade Vinculada -->
    <EmptyErrorState
      v-else-if="unidades.length === 0"
      type="empty"
      title="Nenhuma unidade vinculada"
      description="Seu cadastro não possui nenhuma casa ou unidade vinculada. Procure o síndico."
    />

    <div v-else-if="extrato" class="space-y-6">
      <!-- Status Card Principal -->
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

        <!-- Ação do Botão Principal -->
        <div class="w-full shrink-0 md:w-auto">
          <!-- Se estiver em dia: Emitir Nada Consta -->
          <BaseButton
            v-if="extrato.esta_em_dia"
            variant="primary"
            size="lg"
            :loading="emitindoNadaConsta"
            class="w-full md:w-auto"
            @click="emitirNadaConsta"
          >
            <template #icon-left>
              <FileCheck2 class="h-4 w-4" aria-hidden="true" />
            </template>
            {{ emitindoNadaConsta ? 'Gerando Certidão...' : 'Emitir Declaração de Nada Consta (PDF)' }}
          </BaseButton>

          <!-- Se estiver com débitos: Baixar Espelho do Aviso de Débito em PDF -->
          <BaseButton
            v-else
            variant="danger"
            size="lg"
            :loading="baixandoPdf"
            class="w-full md:w-auto"
            @click="baixarAvisoDebito"
          >
            <template #icon-left>
              <FileDown class="h-4 w-4" aria-hidden="true" />
            </template>
            {{ baixandoPdf ? 'Baixando...' : 'Baixar Aviso de Débito em PDF' }}
          </BaseButton>
        </div>
      </section>

      <!-- Tabela Analítica de Débitos (Exibida se houver inadimplência) -->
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

        <!-- Tabela de débitos (telas >= md) -->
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

        <!-- Cards de débitos empilhados (telas < md) -->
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

        <!-- Orientações de Pagamento e Contato -->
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
    </div>

    <!-- Erro ao carregar o extrato -->
    <EmptyErrorState
      v-else
      type="error"
      title="Não foi possível carregar o extrato da unidade"
      :description="erroExtrato || 'Tente novamente em instantes.'"
      action-label="Tentar novamente"
      @action="carregarExtrato"
    />
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue"
import { AlertTriangle, CheckCircle2, FileCheck2, FileDown } from "lucide-vue-next"
import authApi from "@/api/auth"
import { financeiroApi } from "@/api/financeiro"
import { useToast } from "@/composables/useToast"
import PageHeader from "@/components/ui/PageHeader.vue"
import BaseButton from "@/components/ui/BaseButton.vue"
import StatusBadge from "@/components/ui/StatusBadge.vue"
import EmptyErrorState from "@/components/ui/EmptyErrorState.vue"

const toast = useToast()
const unidades = ref([])
const unidadeSelecionadaId = ref(null)
const extrato = ref(null)
const carregando = ref(false)
const baixandoPdf = ref(false)
const emitindoNadaConsta = ref(false)
const erroUnidades = ref("")
const erroExtrato = ref("")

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

const carregarUnidades = async () => {
  carregando.value = true
  erroUnidades.value = ""
  try {
    const res = await authApi.getMe()
    unidades.value = res.data.unidades_vinculadas || []
    if (unidades.value.length > 0) {
      unidadeSelecionadaId.value = unidades.value[0].unidade_id
      await carregarExtrato()
    } else {
      extrato.value = null
    }
  } catch (err) {
    console.error("Erro ao carregar unidades do morador:", err)
    erroUnidades.value = err.response?.data?.detail || "Não foi possível carregar suas unidades. Tente novamente."
  } finally {
    carregando.value = false
  }
}

const carregarExtrato = async () => {
  if (!unidadeSelecionadaId.value) return
  carregando.value = true
  erroExtrato.value = ""
  try {
    const res = await financeiroApi.getInadimplenciaUnidade(unidadeSelecionadaId.value)
    extrato.value = res.data
  } catch (err) {
    console.error("Erro ao carregar extrato da unidade:", err)
    extrato.value = null
    erroExtrato.value = err.response?.data?.detail || "Não foi possível consultar a situação financeira da unidade. Tente novamente."
  } finally {
    carregando.value = false
  }
}

const baixarAvisoDebito = async () => {
  if (!unidadeSelecionadaId.value) return
  baixandoPdf.value = true
  try {
    const res = await financeiroApi.getAvisoDebitoPdf(unidadeSelecionadaId.value)
    const blob = new Blob([res.data], { type: "application/pdf" })
    const url = URL.createObjectURL(blob)
    const link = document.createElement("a")
    link.href = url
    link.download = `aviso_debito_${extrato.value?.unidade?.identificador?.replace(/\s+/g, '_')?.toLowerCase() || 'unidade'}.pdf`
    link.click()
    URL.revokeObjectURL(url)
  } catch (err) {
    console.error("Erro ao baixar PDF:", err)
    toast.error("Erro ao gerar o PDF de aviso de débito.")
  } finally {
    baixandoPdf.value = false
  }
}

const emitirNadaConsta = async () => {
  if (!unidadeSelecionadaId.value) return
  emitindoNadaConsta.value = true
  try {
    const res = await financeiroApi.emitirNadaConsta(unidadeSelecionadaId.value)
    if (res.data.sucesso) {
      const pdfRes = await financeiroApi.getNadaConstaPdf(res.data.certidao.id)
      const blob = new Blob([pdfRes.data], { type: "application/pdf" })
      const url = URL.createObjectURL(blob)
      const link = document.createElement("a")
      link.href = url
      link.download = `nada_consta_${extrato.value?.unidade?.identificador?.replace(/\s+/g, '_')?.toLowerCase() || 'certidao'}.pdf`
      link.click()
      URL.revokeObjectURL(url)
    }
  } catch (err) {
    console.error("Erro ao emitir nada consta:", err)
    toast.error(err.response?.data?.detail || "Não foi possível emitir a Certidão de Nada Consta.")
  } finally {
    emitindoNadaConsta.value = false
  }
}

onMounted(() => {
  carregarUnidades()
})
</script>
