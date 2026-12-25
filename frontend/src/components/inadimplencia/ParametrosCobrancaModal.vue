<template>
  <BaseModal
    :model-value="modelValue"
    title="Parâmetros de Cobrança & Vigências"
    subtitle="Histórico de regras de multas e juros por período de vencimento"
    size="lg"
    :persistent="salvando"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <div class="space-y-6 text-xs">
      <!-- Histórico de vigências -->
      <section>
        <h3 class="mb-2 flex flex-wrap items-center justify-between gap-1 text-xs font-bold uppercase tracking-wider text-ink-body">
          <span class="flex items-center gap-1.5">
            <ScrollText class="h-4 w-4" aria-hidden="true" />
            Histórico de Vigências Registradas
          </span>
          <span class="text-[11px] font-normal text-ink-muted">Cálculo pela data de vencimento da cota</span>
        </h3>

        <div class="overflow-hidden rounded-xl border border-surface-border">
          <div class="overflow-x-auto">
            <table class="w-full border-collapse text-left text-xs">
              <caption class="sr-only">Histórico de vigências dos parâmetros de cobrança</caption>
              <thead class="border-b bg-surface-subtle font-semibold text-ink-body">
                <tr>
                  <th scope="col" class="p-2.5">Início Vigência</th>
                  <th scope="col" class="p-2.5">Fim Vigência</th>
                  <th scope="col" class="p-2.5">Multa</th>
                  <th scope="col" class="p-2.5">Juros Diário</th>
                  <th scope="col" class="p-2.5 text-center">Status</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-surface-border">
                <tr v-if="!historico.length">
                  <td colspan="5" class="p-4 text-center text-ink-muted">
                    Nenhuma vigência registrada.
                  </td>
                </tr>
                <tr
                  v-for="vig in historico"
                  :key="vig.id"
                  :class="{ 'bg-blue-50/40 font-medium': !vig.data_fim }"
                >
                  <td class="p-2.5 font-bold tabular-nums-money text-ink-primary">{{ formatData(vig.data_inicio) }}</td>
                  <td class="p-2.5 tabular-nums-money text-ink-body">
                    {{ vig.data_fim ? formatData(vig.data_fim) : "Atualmente em vigor" }}
                  </td>
                  <td class="p-2.5 tabular-nums-money text-ink-primary">
                    {{ vig.tipo_multa === "FIXO" ? formatMoeda(vig.valor_multa) : `${vig.valor_multa}%` }}
                  </td>
                  <td class="p-2.5 tabular-nums-money text-ink-primary">
                    {{ (parseFloat(vig.percentual_juros_dia) * 100).toFixed(2) }}% / dia
                  </td>
                  <td class="p-2.5 text-center">
                    <StatusBadge
                      :label="vig.data_fim ? 'Encerrada' : 'Ativa'"
                      :variant="vig.data_fim ? 'neutral' : 'success'"
                      :show-dot="false"
                    />
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </section>

      <hr class="border-surface-border" />

      <!-- Formulário de alteração / nova vigência -->
      <form id="parametros-cobranca-form" class="space-y-4" @submit.prevent="emit('submit')">
        <h3 class="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-ink-body">
          <Settings class="h-4 w-4" aria-hidden="true" />
          Atualizar Regra Atual ou Criar Nova Vigência
        </h3>

        <div class="space-y-2 rounded-xl border border-blue-200 bg-blue-50/60 p-3">
          <div class="flex items-center gap-2">
            <input
              id="criar-nova-vigencia"
              type="checkbox"
              :checked="criarNovaVigencia"
              class="cursor-pointer rounded border-slate-300 text-blue-600 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
              @change="emit('update:criarNovaVigencia', $event.target.checked)"
            />
            <label for="criar-nova-vigencia" class="cursor-pointer font-bold text-blue-900">
              Iniciar uma nova vigência a partir de uma data específica
            </label>
          </div>

          <div v-if="criarNovaVigencia" class="pt-2">
            <FormField
              label="Data de Início da Nova Vigência"
              id="nova-vigencia-data-inicio"
              required
              hint="A vigência anterior será encerrada automaticamente no dia imediatamente anterior."
            >
              <template #default="{ id, inputClass, describedBy, invalid }">
                <input
                  :id="id"
                  :value="novaDataInicio"
                  type="date"
                  required
                  :class="inputClass"
                  :aria-describedby="describedBy"
                  :aria-invalid="invalid || undefined"
                  @input="emit('update:novaDataInicio', $event.target.value)"
                />
              </template>
            </FormField>
          </div>
        </div>

        <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <FormField label="Tipo de Multa" id="parametros-tipo-multa">
            <template #default="{ id, inputClass, describedBy }">
              <select :id="id" v-model="form.tipo_multa" :class="inputClass" :aria-describedby="describedBy">
                <option value="FIXO">Valor Fixo (R$)</option>
                <option value="PERCENTUAL">Percentual (%)</option>
              </select>
            </template>
          </FormField>

          <FormField
            :label="form.tipo_multa === 'FIXO' ? 'Valor da Multa (R$)' : 'Percentual da Multa (%)'"
            id="parametros-valor-multa"
            required
          >
            <template #default="{ id, inputClass, describedBy, invalid }">
              <CurrencyInput
                v-if="form.tipo_multa === 'FIXO'"
                v-model="form.valor_multa"
                :id="id"
                :aria-describedby="describedBy"
                :invalid="invalid"
                size="md"
                :nullable="false"
                required
                :allow-zero="true"
                :min="0"
                :max="999999.99"
                placeholder="0,00"
              />
              <input
                v-else
                :id="id"
                v-model="form.valor_multa"
                type="number"
                step="0.01"
                min="0"
                max="100"
                required
                :class="[inputClass, 'font-semibold tabular-nums-money']"
                :aria-describedby="describedBy"
                :aria-invalid="invalid || undefined"
              />
            </template>
          </FormField>
        </div>

        <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <FormField
            label="Juros por Dia (Fator Decimal)"
            id="parametros-juros-dia"
            required
            hint="Ex: 0.0024 = 0,24% ao dia"
          >
            <template #default="{ id, inputClass, describedBy, invalid }">
              <input
                :id="id"
                v-model="form.percentual_juros_dia"
                type="number"
                step="0.0001"
                required
                :class="[inputClass, 'tabular-nums-money']"
                :aria-describedby="describedBy"
                :aria-invalid="invalid || undefined"
              />
            </template>
          </FormField>

          <FormField label="Qtd. Cotas para Ajuizamento" id="parametros-qtd-ajuizamento" required>
            <template #default="{ id, inputClass, describedBy, invalid }">
              <input
                :id="id"
                v-model="form.qtd_parcelas_ajuizamento"
                type="number"
                min="1"
                required
                :class="[inputClass, 'tabular-nums-money']"
                :aria-describedby="describedBy"
                :aria-invalid="invalid || undefined"
              />
            </template>
          </FormField>
        </div>

        <FormField label="E-mail de Contato para Cobrança" id="parametros-email-cobranca" required>
          <template #default="{ id, inputClass, describedBy, invalid }">
            <input
              :id="id"
              v-model="form.email_cobranca"
              type="email"
              required
              :class="inputClass"
              :aria-describedby="describedBy"
              :aria-invalid="invalid || undefined"
            />
          </template>
        </FormField>

        <FormField label="Texto: Prazo de Negociação" id="parametros-prazo-negociacao">
          <template #default="{ id, inputClass, describedBy }">
            <input
              :id="id"
              v-model="form.prazo_negociacao_info"
              type="text"
              :class="inputClass"
              :aria-describedby="describedBy"
            />
          </template>
        </FormField>
      </form>
    </div>

    <template #footer>
      <BaseButton variant="secondary" :disabled="salvando" @click="emit('update:modelValue', false)">
        Cancelar
      </BaseButton>
      <BaseButton variant="primary" type="submit" form="parametros-cobranca-form" :loading="salvando">
        {{ salvando ? "Salvando..." : criarNovaVigencia ? "Criar Nova Vigência" : "Salvar Regra Vigente" }}
      </BaseButton>
    </template>
  </BaseModal>
</template>

<script setup>
import { ScrollText, Settings } from "lucide-vue-next"
import BaseModal from "@/components/ui/BaseModal.vue"
import BaseButton from "@/components/ui/BaseButton.vue"
import FormField from "@/components/ui/FormField.vue"
import CurrencyInput from "@/components/ui/CurrencyInput.vue"
import StatusBadge from "@/components/ui/StatusBadge.vue"

defineProps({
  modelValue: { type: Boolean, required: true },
  historico: { type: Array, default: () => [] },
  form: { type: Object, required: true },
  criarNovaVigencia: { type: Boolean, default: false },
  novaDataInicio: { type: String, default: "" },
  salvando: { type: Boolean, default: false },
})

const emit = defineEmits([
  "update:modelValue",
  "update:criarNovaVigencia",
  "update:novaDataInicio",
  "submit",
])

const formatMoeda = (val) => {
  if (val === undefined || val === null) return "R$ 0,00"
  const n = typeof val === "string" ? parseFloat(val) : val
  return Number(n).toLocaleString("pt-BR", { style: "currency", currency: "BRL" })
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
