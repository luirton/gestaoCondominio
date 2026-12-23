<template>
  <BaseModal
    :model-value="modelValue"
    title="Lançar Débito / Multa Avulsa"
    subtitle="Inclua cotas antigas não pagas, cotas extras ou multas aplicadas diretamente na inadimplência da unidade."
    size="md"
    :persistent="salvando"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <form id="debito-avulso-form" class="space-y-4 text-xs" @submit.prevent="emit('submit')">
      <p
        v-if="erro"
        role="alert"
        class="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3 font-medium text-rose-700"
      >
        <AlertTriangle class="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
        <span>{{ erro }}</span>
      </p>

      <FormField label="Unidade" id="debito-unidade" required>
        <template #default="{ id, inputClass, describedBy, invalid }">
          <select
            :id="id"
            v-model="form.unidade"
            required
            :class="inputClass"
            :aria-describedby="describedBy"
            :aria-invalid="invalid || undefined"
          >
            <option value="" disabled>Selecione a unidade...</option>
            <option v-for="u in unidadesDisponiveis" :key="u.id" :value="u.id">
              {{ u.identificador }}{{ u.proprietario_nome ? ` - ${u.proprietario_nome}` : "" }}
            </option>
          </select>
        </template>
      </FormField>

      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <FormField label="Tipo de Lançamento" id="debito-tipo" required>
          <template #default="{ id, inputClass, describedBy }">
            <select
              :id="id"
              v-model="form.tipo_lancamento"
              required
              :class="inputClass"
              :aria-describedby="describedBy"
            >
              <option value="COTA">Cota Condominial</option>
              <option value="COTA_EXTRA">Cota Extra</option>
              <option value="MULTA">Multa Aplicada</option>
              <option value="OUTRO">Outro Débito</option>
            </select>
          </template>
        </FormField>

        <FormField
          label="Competência / Mês Referência"
          id="debito-competencia"
          hint="Derivada automaticamente da data de vencimento."
        >
          <template #default="{ id, inputClass, describedBy }">
            <input
              :id="id"
              :value="mesReferenciaExibicao"
              type="text"
              readonly
              placeholder="MM/AAAA"
              :class="[inputClass, 'tabular-nums-money']"
              :aria-describedby="describedBy"
            />
          </template>
        </FormField>
      </div>

      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <FormField label="Data de Vencimento" id="debito-vencimento" required>
          <template #default="{ id, inputClass, describedBy, invalid }">
            <input
              :id="id"
              v-model="form.data_vencimento"
              type="date"
              required
              :class="inputClass"
              :aria-describedby="describedBy"
              :aria-invalid="invalid || undefined"
            />
          </template>
        </FormField>

        <FormField label="Valor do Título (R$)" id="debito-valor" required>
          <template #default="{ id, inputClass, describedBy, invalid }">
            <input
              :id="id"
              v-model="form.valor_titulo"
              type="number"
              step="0.01"
              min="0.01"
              required
              placeholder="0,00"
              :class="[inputClass, 'font-semibold tabular-nums-money']"
              :aria-describedby="describedBy"
              :aria-invalid="invalid || undefined"
            />
          </template>
        </FormField>
      </div>

      <FormField label="Descrição" id="debito-descricao">
        <template #default="{ id, inputClass, describedBy }">
          <input
            :id="id"
            v-model="form.descricao"
            type="text"
            maxlength="150"
            :placeholder="form.tipo_lancamento === 'MULTA' ? 'Ex: Multa por barulho' : 'Ex: OUTUBRO/2025'"
            :class="inputClass"
            :aria-describedby="describedBy"
          />
        </template>
      </FormField>

      <FormField label="Observação" id="debito-observacao">
        <template #default="{ id, inputClass, describedBy }">
          <textarea
            :id="id"
            v-model="form.observacao"
            rows="2"
            placeholder="Detalhes adicionais (opcional)..."
            :class="inputClass"
            :aria-describedby="describedBy"
          ></textarea>
        </template>
      </FormField>

      <p class="rounded-xl border border-surface-border bg-surface-subtle p-2.5 text-[11px] text-ink-muted">
        Itens com vencimento anterior à data atual aparecerão imediatamente na lista de
        inadimplência com cálculo automático de multa e juros.
      </p>
    </form>

    <template #footer>
      <BaseButton variant="secondary" :disabled="salvando" @click="emit('update:modelValue', false)">
        Cancelar
      </BaseButton>
      <BaseButton variant="primary" type="submit" form="debito-avulso-form" :loading="salvando">
        {{ salvando ? "Salvando..." : "Lançar Débito" }}
      </BaseButton>
    </template>
  </BaseModal>
</template>

<script setup>
import { computed } from "vue"
import { AlertTriangle } from "lucide-vue-next"
import BaseModal from "@/components/ui/BaseModal.vue"
import BaseButton from "@/components/ui/BaseButton.vue"
import FormField from "@/components/ui/FormField.vue"

const props = defineProps({
  modelValue: { type: Boolean, required: true },
  unidadesDisponiveis: { type: Array, default: () => [] },
  form: { type: Object, required: true },
  salvando: { type: Boolean, default: false },
  erro: { type: String, default: "" },
})

const emit = defineEmits(["update:modelValue", "submit"])

const mesReferenciaExibicao = computed(() => {
  const data = props.form?.data_vencimento
  if (!data || !data.includes("-")) return ""
  const [ano, mes] = data.split("-")
  return `${mes}/${ano}`
})
</script>
