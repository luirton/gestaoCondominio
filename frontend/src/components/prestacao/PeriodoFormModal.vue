<template>
  <BaseModal
    :model-value="modelValue"
    :title="editingId ? 'Editar Parâmetros do Período' : 'Novo Período de Prestação'"
    subtitle="Datas, valores da cota, saldos por conta bancária e assinatura do síndico."
    size="xl"
    :persistent="saving"
    @update:model-value="onUpdateModelValue"
  >
    <form id="periodo-form" class="space-y-6" novalidate @submit.prevent="onSubmit">
      <div
        v-if="isReadOnly"
        class="flex items-start gap-2.5 rounded-xl border border-slate-200 bg-surface-subtle p-3 text-xs text-ink-body"
      >
        <Lock class="h-4 w-4 shrink-0 text-ink-muted mt-0.5" aria-hidden="true" />
        <span>{{ bannerSomenteLeitura }}</span>
      </div>

      <!-- Campo Condomínio Vinculado -->
      <div class="rounded-xl border border-surface-border bg-surface-subtle p-3">
        <FormField label="Condomínio" id="periodo-condominio" required>
          <template #default="{ id, inputClass, describedBy, invalid }">
            <div class="relative">
              <Building2 class="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-muted" aria-hidden="true" />
              <select
                :id="id"
                v-model="form.condominio"
                :class="[inputClass, 'pl-9 font-bold']"
                :disabled="isReadOnly"
                :aria-describedby="describedBy"
                :aria-invalid="invalid || undefined"
                required
                @change="emit('condominio-change')"
              >
                <option v-for="c in condominiosList" :key="c.id" :value="c.id">
                  {{ c.nome }} {{ c.cidade ? `(${c.cidade})` : '' }}
                </option>
              </select>
            </div>
          </template>
        </FormField>
      </div>

      <!-- Bloco 0: Seleção Automática pelo Rótulo Calendário -->
      <div class="rounded-xl border border-indigo-200 bg-indigo-50 p-4 shadow-sm">
        <div class="flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
          <div class="min-w-0">
            <p class="flex items-center gap-1.5 text-xs font-bold text-indigo-900">
              <Calendar class="h-4 w-4" aria-hidden="true" />
              Preenchimento Automático pelo Calendário (Rótulo)
            </p>
            <p class="mt-0.5 text-[11px] text-indigo-700">
              Ao selecionar o mês e ano, preenche automaticamente o rótulo, primeiro/último dia de prestação, referência e vencimentos.
            </p>
          </div>
          <div class="flex items-end gap-2">
            <FormField label="Mês/Ano do Calendário" id="periodo-mes-ano">
              <template #default="{ id, inputClass }">
                <input
                  :id="id"
                  type="month"
                  :value="seletorMesAno"
                  :class="[inputClass, 'font-bold text-indigo-900']"
                  :disabled="isReadOnly"
                  @input="onSeletorMesAnoInput($event.target.value)"
                />
              </template>
            </FormField>
            <BaseButton variant="primary" size="sm" :disabled="isReadOnly" @click="emit('mes-ano-change')">
              Preencher
            </BaseButton>
          </div>
        </div>
      </div>

      <!-- Bloco 1: Datas e Referências -->
      <div>
        <h4 class="mb-3 border-b border-surface-border pb-1 text-xs font-bold uppercase tracking-wider text-blue-600">
          1. Tabela de Datas &amp; Referências
        </h4>
        <div class="grid grid-cols-1 gap-3 md:grid-cols-3">
          <FormField label="Rótulo do Mês" id="periodo-rotulo" required>
            <template #default="{ id, inputClass, describedBy, invalid }">
              <input
                :id="id"
                v-model="form.mes_referencia_rotulo"
                type="text"
                :disabled="isReadOnly"
                :class="[inputClass, 'font-bold']"
                :aria-describedby="describedBy"
                :aria-invalid="invalid || undefined"
                placeholder="Ex: SETEMBRO/2026"
                required
              />
            </template>
          </FormField>

          <FormField label="Mês de Referência (Último dia)" id="periodo-mes-ref" required>
            <template #default="{ id, inputClass, describedBy, invalid }">
              <input
                :id="id"
                v-model="form.mes_referencia"
                type="date"
                :disabled="isReadOnly"
                :class="inputClass"
                :aria-describedby="describedBy"
                :aria-invalid="invalid || undefined"
                required
                @change="emit('mes-referencia-change')"
              />
            </template>
          </FormField>

          <FormField label="Data de Vencimento da Cota" id="periodo-vencimento" required>
            <template #default="{ id, inputClass, describedBy, invalid }">
              <input
                :id="id"
                v-model="form.data_vencimento"
                type="date"
                :disabled="isReadOnly"
                :class="inputClass"
                :aria-describedby="describedBy"
                :aria-invalid="invalid || undefined"
                required
              />
            </template>
          </FormField>

          <FormField label="Início da Prestação (1º dia)" id="periodo-inicio" required>
            <template #default="{ id, inputClass, describedBy, invalid }">
              <input
                :id="id"
                v-model="form.data_inicio_prestacao"
                type="date"
                :disabled="isReadOnly"
                :class="inputClass"
                :aria-describedby="describedBy"
                :aria-invalid="invalid || undefined"
                required
              />
            </template>
          </FormField>

          <FormField label="Fim da Prestação (Último dia)" id="periodo-fim" required>
            <template #default="{ id, inputClass, describedBy, invalid }">
              <input
                :id="id"
                v-model="form.data_fim_prestacao"
                type="date"
                :disabled="isReadOnly"
                :class="inputClass"
                :aria-describedby="describedBy"
                :aria-invalid="invalid || undefined"
                required
              />
            </template>
          </FormField>

          <FormField label="Data do Saldo Bancário Final" id="periodo-saldo-data">
            <template #default="{ id, inputClass, describedBy }">
              <input
                :id="id"
                v-model="form.data_saldo_bancario"
                type="date"
                :disabled="isReadOnly"
                :class="inputClass"
                :aria-describedby="describedBy"
              />
            </template>
          </FormField>

          <FormField label="Mês Próx. Vencimento" id="periodo-mes-prox">
            <template #default="{ id, inputClass, describedBy }">
              <input
                :id="id"
                v-model="form.mes_prox_vencimento"
                type="text"
                :disabled="isReadOnly"
                :class="inputClass"
                :aria-describedby="describedBy"
                placeholder="Ex: OUTUBRO"
              />
            </template>
          </FormField>

          <FormField label="Data Próx. Vencimento" id="periodo-data-prox">
            <template #default="{ id, inputClass, describedBy }">
              <input
                :id="id"
                v-model="form.data_prox_vencimento"
                type="date"
                :disabled="isReadOnly"
                :class="inputClass"
                :aria-describedby="describedBy"
              />
            </template>
          </FormField>
        </div>
      </div>

      <!-- Bloco 2: Valores Parametrizados da Cota -->
      <div>
        <h4 class="mb-3 border-b border-surface-border pb-1 text-xs font-bold uppercase tracking-wider text-blue-600">
          2. Valores Parametrizados da Cota
        </h4>
        <div class="grid grid-cols-1 gap-3 md:grid-cols-2">
          <FormField label="Valor Padrão da Cota" id="periodo-cota-padrao" required>
            <template #default="{ id, describedBy, invalid }">
              <CurrencyInput
                v-model="form.valor_cota_padrao"
                :id="id"
                :aria-describedby="describedBy"
                :invalid="invalid"
                size="md"
                :nullable="false"
                required
                :allow-zero="true"
                :min="0"
                :readonly="isReadOnly"
                placeholder="0,00"
              />
            </template>
          </FormField>

          <FormField
            label="Cota Extra (R$ - Opcional)"
            id="periodo-cota-extra"
            :hint="form.cota_extra ? `Cota total somada: R$ ${formatMoney((Number(form.valor_cota_padrao) || 0) + (Number(form.cota_extra) || 0))}` : ''"
          >
            <template #default="{ id, describedBy, invalid }">
              <CurrencyInput
                v-model="form.cota_extra"
                :id="id"
                :aria-describedby="describedBy"
                :invalid="invalid"
                size="md"
                nullable
                :allow-zero="true"
                :min="0"
                :readonly="isReadOnly"
                placeholder="0,00 (Opcional)"
              />
            </template>
          </FormField>
        </div>
      </div>

      <!-- Bloco 3: Mestre-Detalhe de Saldos por Conta Bancária -->
      <div>
        <div class="mb-3 flex flex-col justify-between gap-2 border-b border-surface-border pb-1 sm:flex-row sm:items-center">
          <div>
            <h4 class="text-xs font-bold uppercase tracking-wider text-blue-600">
              3. Saldos Anteriores &amp; Bancário (Mestre-Detalhe por Conta)
            </h4>
            <p class="text-[11px] text-ink-muted">
              Saldos anteriores são carregados automaticamente da prestação anterior ao mês de referência.
            </p>
          </div>
          <div class="flex flex-wrap items-center gap-2">
            <BaseButton
              v-if="!isReadOnly"
              variant="secondary"
              size="xs"
              :loading="loadingSaldosAnt"
              title="Puxar os saldos finais da prestação anterior"
              @click="emit('carregar-saldos-anteriores')"
            >
              <template #icon-left><RefreshCw class="h-3.5 w-3.5" aria-hidden="true" /></template>
              Carregar da Prestação Anterior
            </BaseButton>

            <BaseButton
              v-if="!isReadOnly && contasDisponiveis.length > 0"
              variant="secondary"
              size="xs"
              class="border-brand-200 bg-brand-50 text-brand-700 hover:bg-brand-100"
              :aria-expanded="incluirExpandido ? 'true' : 'false'"
              aria-controls="incluir-conta-inline"
              @click="incluirExpandido = !incluirExpandido"
            >
              <template #icon-left><ListPlus class="h-3.5 w-3.5" aria-hidden="true" /></template>
              Incluir conta existente ({{ contasDisponiveis.length }})
            </BaseButton>

            <BaseButton
              v-if="!isReadOnly && canCreateConta"
              variant="secondary"
              size="xs"
              class="border-emerald-200 bg-emerald-50 text-emerald-700 hover:bg-emerald-100"
              :aria-expanded="contaExpandida ? 'true' : 'false'"
              aria-controls="conta-bancaria-inline"
              @click="contaExpandida = !contaExpandida"
            >
              <template #icon-left><Plus class="h-3.5 w-3.5" aria-hidden="true" /></template>
              Cadastrar Tipo de Conta
            </BaseButton>

            <span
              v-else-if="!isReadOnly && isSubSindico"
              class="inline-flex items-center gap-1 rounded-lg border border-surface-border bg-surface-subtle px-2.5 py-1.5 text-[11px] font-medium text-ink-muted"
              title="Apenas o Síndico pode cadastrar novas contas bancárias"
            >
              <Lock class="h-3.5 w-3.5" aria-hidden="true" />
              Contas Bancárias (Edição Síndico)
            </span>
          </div>
        </div>

        <div
          v-if="!isReadOnly && incluirExpandido && contasDisponiveis.length > 0"
          id="incluir-conta-inline"
          class="mb-3 flex flex-col gap-2.5 rounded-xl border border-brand-200 bg-brand-50/60 p-3 sm:flex-row sm:items-end"
        >
          <FormField label="Conta cadastrada no condomínio" id="periodo-incluir-conta" class="flex-1">
            <template #default="{ id, inputClass, describedBy }">
              <select
                :id="id"
                v-model="contaParaIncluirId"
                :class="inputClass"
                :aria-describedby="describedBy"
              >
                <option :value="null" disabled>Selecione uma conta...</option>
                <option v-for="c in contasDisponiveis" :key="c.id" :value="c.id">
                  {{ c.descricao }} — {{ c.banco_nome }} ({{ c.tipo_display }})
                </option>
              </select>
            </template>
          </FormField>

          <div class="flex flex-wrap items-center gap-2">
            <BaseButton
              variant="primary"
              size="sm"
              :disabled="!contaParaIncluirId"
              @click="onIncluirConta"
            >
              Incluir
            </BaseButton>
            <BaseButton
              v-if="contasDisponiveis.length > 1"
              variant="secondary"
              size="sm"
              @click="onIncluirTodas"
            >
              Incluir todas
            </BaseButton>
            <BaseButton
              variant="ghost"
              size="xs"
              icon-only
              aria-label="Recolher inclusão de conta existente"
              @click="incluirExpandido = false"
            >
              <template #icon-left><X class="h-4 w-4" aria-hidden="true" /></template>
            </BaseButton>
          </div>
        </div>

        <div class="overflow-hidden rounded-xl border border-surface-border shadow-sm">
          <div class="overflow-x-auto">
            <table class="w-full border-collapse text-left text-xs">
              <caption class="sr-only">Saldos anteriores e finais por conta bancária</caption>
              <thead class="border-b border-surface-border bg-surface-subtle font-semibold uppercase tracking-wider text-ink-body">
                <tr>
                  <th scope="col" class="p-3">Conta / Instituição</th>
                  <th scope="col" class="p-3">Tipo de Conta</th>
                  <th scope="col" class="w-44 p-3 text-right">Saldo Anterior (R$)</th>
                  <th scope="col" class="w-44 p-3 text-right">Saldo Final Bancário (R$)</th>
                  <th v-if="!isReadOnly" scope="col" class="w-14 p-3 text-center">Ações</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-slate-100">
                <tr v-if="saldosContasForm.length === 0">
                  <td :colspan="isReadOnly ? 4 : 5" class="p-5 text-center text-xs text-ink-muted">
                    <template v-if="contasDisponiveis.length > 0">
                      Nenhuma conta vinculada a este período.<template v-if="!isReadOnly"> Use "Incluir conta existente" acima para adicionar uma conta do condomínio.</template>
                    </template>
                    <template v-else-if="totalContasCondominio === 0">
                      Nenhuma conta bancária cadastrada para este condomínio.<template v-if="canCreateConta && !isReadOnly"> Use "Cadastrar Tipo de Conta" acima para começar.</template><template v-else> Solicite ao síndico o cadastro.</template>
                    </template>
                    <template v-else>
                      Nenhuma conta vinculada a este período.
                    </template>
                  </td>
                </tr>
                <tr v-for="item in saldosContasForm" :key="item.conta" class="hover:bg-surface-subtle/70">
                  <td class="p-3">
                    <span class="block font-bold text-ink-primary">{{ item.descricao }}</span>
                    <span class="text-[11px] text-ink-muted">{{ item.banco_nome }} - Ag: {{ item.agencia || '-' }} / CC: {{ item.conta_num || '-' }}</span>
                  </td>
                  <td class="p-3">
                    <span class="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-slate-700">
                      {{ item.tipo_display }}
                    </span>
                  </td>
                  <td class="p-3 text-right">
                    <CurrencyInput
                      v-model="item.saldo_anterior"
                      size="sm"
                      align="right"
                      :nullable="false"
                      :allow-zero="true"
                      :allow-negative="true"
                      :readonly="isReadOnly"
                      :aria-label="`Saldo anterior — ${item.descricao}`"
                    />
                  </td>
                  <td class="p-3 text-right">
                    <CurrencyInput
                      v-model="item.saldo_final"
                      size="sm"
                      align="right"
                      :nullable="false"
                      :allow-zero="true"
                      :allow-negative="true"
                      :readonly="isReadOnly"
                      :aria-label="`Saldo final bancário — ${item.descricao}`"
                    />
                  </td>
                  <td v-if="!isReadOnly" class="p-3">
                    <BaseButton
                      variant="ghost"
                      size="xs"
                      icon-only
                      class="min-h-[36px] min-w-[36px] sm:min-h-[32px] sm:min-w-[32px] text-ink-muted hover:bg-rose-50 hover:text-rose-700 focus-visible:outline-rose-600"
                      :aria-label="`Remover conta ${item.descricao} deste período`"
                      title="Remove apenas deste período (a conta continua cadastrada no condomínio)"
                      @click="emit('remover-conta', item.conta)"
                    >
                      <template #icon-left><Trash2 class="h-4 w-4" aria-hidden="true" /></template>
                    </BaseButton>
                  </td>
                </tr>
              </tbody>
              <tfoot class="border-t border-surface-border bg-surface-subtle font-bold text-ink-primary">
                <tr>
                  <td colspan="2" class="p-3 text-right text-[11px] uppercase text-ink-muted">
                    Totais Somados:
                  </td>
                  <td class="p-3 text-right text-sm tabular-nums-money text-emerald-700">
                    R$ {{ formatMoney(totalSaldoAnteriorCalculado) }}
                  </td>
                  <td class="p-3 text-right text-sm tabular-nums-money text-blue-700">
                    R$ {{ formatMoney(totalSaldoFinalCalculado) }}
                  </td>
                  <td v-if="!isReadOnly" class="p-3"></td>
                </tr>
              </tfoot>
            </table>
          </div>
        </div>

        <div
          v-if="!isReadOnly && ultimaContaRemovida"
          role="status"
          aria-live="polite"
          class="mt-2.5 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-amber-200 bg-amber-50/90 px-3 py-2 text-xs text-amber-900"
        >
          <span class="flex items-start gap-2">
            <Info class="h-4 w-4 shrink-0 text-amber-700" aria-hidden="true" />
            <span>
              Conta "{{ ultimaContaRemovida.descricao }}" removida deste período. A alteração só será gravada ao clicar em "Salvar Período".
            </span>
          </span>
          <BaseButton
            variant="ghost"
            size="xs"
            class="font-bold text-amber-900 underline hover:bg-amber-100"
            @click="emit('desfazer-remocao-conta')"
          >
            Desfazer
          </BaseButton>
        </div>

        <ContaBancariaInlineForm
          v-if="!isReadOnly"
          v-model="contaExpandida"
          class="mt-3"
          :condominio-id="form.condominio"
          :saving="savingConta"
          :error="contaError"
          @submit="onContaSubmit"
        />
      </div>

      <!-- Bloco 4: Responsável Síndico -->
      <div>
        <div class="mb-3 flex flex-wrap items-center justify-between gap-2 border-b border-surface-border pb-1">
          <div>
            <h4 class="text-xs font-bold uppercase tracking-wider text-blue-600">
              4. Assinatura do Síndico
            </h4>
            <p class="text-[11px] text-ink-muted">
              Preenchimento automático do síndico ativo. Caso exista mais de um síndico, selecione o responsável pela assinatura.
            </p>
          </div>
          <div class="flex flex-wrap items-center gap-2">
            <select
              v-if="sindicosAtivos.length > 1"
              :disabled="isReadOnly"
              :aria-label="`Selecionar síndico responsável pela assinatura (${sindicosAtivos.length} disponíveis)`"
              class="rounded-md border border-blue-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-ink-body focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
              @change="emit('select-sindico', $event.target.value)"
            >
              <option
                v-for="s in sindicosAtivos"
                :key="s.id"
                :value="s.id"
                :selected="s.nome === form.sindico_nome"
              >
                {{ s.nome }}
              </option>
            </select>
            <BaseButton
              variant="secondary"
              size="xs"
              class="border-blue-200 bg-blue-50 text-blue-700 hover:bg-blue-100"
              :disabled="isReadOnly"
              title="Sincroniza automaticamente o nome e CPF do síndico ativo no condomínio"
              @click="emit('sync-sindico')"
            >
              <template #icon-left><RefreshCw class="h-3.5 w-3.5" aria-hidden="true" /></template>
              Sincronizar Síndico Ativo
            </BaseButton>
          </div>
        </div>

        <div class="grid grid-cols-1 gap-3 md:grid-cols-3">
          <FormField label="Nome do Síndico (Bloqueado)" id="periodo-sindico-nome">
            <template #default="{ id, inputClass }">
              <input
                :id="id"
                type="text"
                :value="form.sindico_nome"
                readonly
                :class="[inputClass, 'cursor-not-allowed bg-surface-subtle font-bold']"
              />
            </template>
          </FormField>

          <FormField label="CPF do Síndico (Bloqueado)" id="periodo-sindico-cpf">
            <template #default="{ id, inputClass }">
              <input
                :id="id"
                type="text"
                :value="form.sindico_cpf"
                readonly
                placeholder="000.000.000-00"
                :class="[inputClass, 'cursor-not-allowed bg-surface-subtle font-bold tabular-nums-money']"
              />
            </template>
          </FormField>

          <FormField label="Data da Assinatura (Bloqueada)" id="periodo-assinatura">
            <template #default="{ id, inputClass }">
              <input
                :id="id"
                type="date"
                :value="form.data_assinatura"
                readonly
                :class="[inputClass, 'cursor-not-allowed bg-surface-subtle font-bold tabular-nums-money']"
              />
            </template>
          </FormField>
        </div>
      </div>

      <p
        v-if="errorMessage"
        role="alert"
        class="rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs font-medium text-rose-700"
      >
        {{ errorMessage }}
      </p>
    </form>

    <template #footer>
      <BaseButton v-if="isReadOnly" variant="secondary" @click="fechar">Fechar</BaseButton>
      <template v-else>
        <BaseButton variant="secondary" :disabled="saving" @click="fechar">Cancelar</BaseButton>
        <BaseButton variant="primary" type="submit" form="periodo-form" :loading="saving">
          Salvar Período
        </BaseButton>
      </template>
    </template>
  </BaseModal>
</template>

<script setup>
import { computed, ref, watch } from "vue"
import { Building2, Calendar, Info, ListPlus, Lock, Plus, RefreshCw, Trash2, X } from "lucide-vue-next"
import BaseModal from "@/components/ui/BaseModal.vue"
import BaseButton from "@/components/ui/BaseButton.vue"
import FormField from "@/components/ui/FormField.vue"
import CurrencyInput from "@/components/ui/CurrencyInput.vue"
import ContaBancariaInlineForm from "@/components/prestacao/ContaBancariaInlineForm.vue"

const props = defineProps({
  modelValue: { type: Boolean, required: true },
  editingId: { type: [Number, String], default: null },
  form: { type: Object, required: true },
  seletorMesAno: { type: String, default: "" },
  condominiosList: { type: Array, default: () => [] },
  saldosContasForm: { type: Array, default: () => [] },
  sindicosAtivos: { type: Array, default: () => [] },
  loadingSaldosAnt: { type: Boolean, default: false },
  saving: { type: Boolean, default: false },
  savingConta: { type: Boolean, default: false },
  errorMessage: { type: String, default: "" },
  contaError: { type: String, default: "" },
  canCreateConta: { type: Boolean, default: false },
  isSubSindico: { type: Boolean, default: false },
  contasDisponiveis: { type: Array, default: () => [] },
  ultimaContaRemovida: { type: Object, default: null },
  canEditPeriodo: { type: Boolean, default: true },
  totalContasCondominio: { type: Number, default: 0 },
})
const emit = defineEmits([
  "update:modelValue",
  "update:seletorMesAno",
  "submit",
  "condominio-change",
  "mes-ano-change",
  "mes-referencia-change",
  "carregar-saldos-anteriores",
  "sync-sindico",
  "select-sindico",
  "criar-conta",
  "remover-conta",
  "desfazer-remocao-conta",
  "incluir-conta",
  "incluir-todas-contas",
])

const contaExpandida = ref(false)
const incluirExpandido = ref(false)
const contaParaIncluirId = ref(null)

const isReadOnly = computed(() => !props.canEditPeriodo)
const bannerSomenteLeitura = computed(() => {
  if (props.editingId && ["FECHADO", "PUBLICADO"].includes(props.form?.status)) {
    return `Período com status ${props.form.status} em modo somente leitura. Para editar parâmetros, saldos ou contas, reabra o período na tela de Prestação.`
  }
  return "Seu perfil possui acesso somente leitura para configuração de períodos."
})

function resetInclusaoInline() {
  incluirExpandido.value = false
  contaParaIncluirId.value = null
}

watch(
  () => props.savingConta,
  (novo, anterior) => {
    if (anterior && !novo && !props.contaError) contaExpandida.value = false
  }
)

watch(
  () => props.contasDisponiveis.length,
  (total) => {
    if (total === 0) resetInclusaoInline()
  }
)

watch(
  () => props.modelValue,
  (aberto) => {
    if (!aberto) {
      resetInclusaoInline()
      contaExpandida.value = false
    }
  }
)

watch(isReadOnly, (somenteLeitura) => {
  if (somenteLeitura) {
    resetInclusaoInline()
    contaExpandida.value = false
  }
})

function onSubmit() {
  if (isReadOnly.value) return
  emit("submit")
}

function onUpdateModelValue(value) {
  if (props.saving) return
  if (!value) resetInclusaoInline()
  emit("update:modelValue", value)
}

function fechar() {
  if (props.saving) return
  resetInclusaoInline()
  emit("update:modelValue", false)
}

function onSeletorMesAnoInput(value) {
  emit("update:seletorMesAno", value)
  emit("mes-ano-change")
}

function onContaSubmit(payload) {
  emit("criar-conta", payload)
}

function onIncluirConta() {
  if (!contaParaIncluirId.value) return
  emit("incluir-conta", contaParaIncluirId.value)
  contaParaIncluirId.value = null
}

function onIncluirTodas() {
  emit("incluir-todas-contas")
  contaParaIncluirId.value = null
}

function formatMoney(val) {
  if (val === undefined || val === null || val === "") return "0,00"
  return Number(val).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

const totalSaldoAnteriorCalculado = computed(() => {
  return props.saldosContasForm.reduce((acc, item) => acc + (Number(item.saldo_anterior) || 0), 0)
})

const totalSaldoFinalCalculado = computed(() => {
  return props.saldosContasForm.reduce((acc, item) => acc + (Number(item.saldo_final) || 0), 0)
})
</script>
