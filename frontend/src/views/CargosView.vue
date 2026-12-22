<template>
  <div class="space-y-6">
    <PageHeader
      variant="clean"
      title="Mandatos & Cargos Condominiais"
      subtitle="Síndicos, subsíndicos, conselheiros, vigências e isenções."
    >
      <template #actions>
        <BaseButton v-if="authStore.canEdit" variant="dark" @click="openCreateModal">
          <Plus aria-hidden="true" /> Novo mandato
        </BaseButton>
      </template>
    </PageHeader>

    <div class="flex flex-col gap-3 rounded-2xl border border-surface-border bg-white p-4 shadow-card sm:flex-row sm:items-center sm:justify-between">
      <div class="relative w-full sm:max-w-sm">
        <label for="cargos-busca" class="sr-only">Buscar mandatos por membro, cargo ou condomínio</label>
        <Search aria-hidden="true" class="absolute left-3 top-2.5 h-4 w-4" />
        <input
          id="cargos-busca"
          v-model="searchQuery"
          type="search"
          placeholder="Buscar por membro, cargo ou condomínio..."
          class="w-full rounded-xl border py-2 pl-9 pr-3"
          @input="fetchCargos"
        />
      </div>
      <span class="text-xs font-medium text-ink-muted">Total: {{ cargos.length }} mandatos</span>
    </div>

    <EmptyErrorState v-if="loading" type="loading" title="Carregando mandatos..." />
    <EmptyErrorState
      v-else-if="loadError"
      type="error"
      title="Não foi possível carregar mandatos"
      :description="loadError"
      action-label="Tentar novamente"
      @action="fetchCargos"
    />
    <EmptyErrorState
      v-else-if="!cargos.length"
      type="empty"
      title="Nenhum mandato encontrado"
      description="Nenhum mandato corresponde aos filtros atuais."
    />

    <div v-else class="rounded-2xl border border-surface-border bg-white shadow-card">
      <div class="overflow-x-auto">
        <table class="w-full text-left text-sm">
          <thead>
            <tr>
              <th scope="col" class="p-3 sm:p-4">Membro da Gestão</th>
              <th scope="col" class="p-3 sm:p-4">Cargo Condominial</th>
              <th scope="col" class="hidden p-4 lg:table-cell">Condomínio</th>
              <th scope="col" class="hidden p-4 lg:table-cell">Início do Mandato</th>
              <th scope="col" class="hidden p-4 lg:table-cell">Término do Mandato</th>
              <th scope="col" class="p-3 text-center sm:p-4">Status</th>
              <th scope="col" class="p-3 text-right sm:p-4">Ações</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in cargos" :key="item.id" class="border-t">
              <td class="p-3 font-medium sm:p-4">
                {{ item.pessoa_nome }}
                <span class="block font-mono text-xs font-normal text-ink-muted">{{ item.pessoa_cpf || 'Sem CPF' }}</span>
                <span class="block text-xs font-normal text-ink-muted lg:hidden">{{ item.condominio_nome }}</span>
              </td>
              <td class="p-3 sm:p-4">
                <div class="flex flex-wrap items-center gap-1.5">
                  <span class="inline-flex items-center rounded-full border border-brand-200 bg-brand-50 px-2.5 py-0.5 text-xs font-semibold text-brand-700">
                    {{ item.cargo_display }}
                  </span>
                  <StatusBadge
                    v-if="item.cargo === 'SUBSINDICO' && item.acesso_total_sindico"
                    label="Acesso Total"
                    variant="info"
                    title="Subsíndico com mesmo acesso do Síndico"
                  />
                  <StatusBadge
                    v-if="item.isento_condominio"
                    label="Isento de Cota"
                    variant="warning"
                    title="Isenção de cota condominial da unidade"
                  />
                </div>
                <span class="mt-1 block text-xs text-ink-muted tabular-nums-money lg:hidden">
                  {{ formatDate(item.data_inicio) }} até {{ item.data_fim ? formatDate(item.data_fim) : 'Indeterminado' }}
                </span>
              </td>
              <td class="hidden p-4 lg:table-cell">{{ item.condominio_nome }}</td>
              <td class="hidden p-4 tabular-nums-money lg:table-cell">{{ formatDate(item.data_inicio) }}</td>
              <td class="hidden p-4 tabular-nums-money lg:table-cell">{{ item.data_fim ? formatDate(item.data_fim) : 'Indeterminado' }}</td>
              <td class="p-3 text-center sm:p-4">
                <StatusBadge :label="item.ativo ? 'Ativo' : 'Inativo'" :variant="item.ativo ? 'success' : 'neutral'" />
              </td>
              <td class="p-3 text-right sm:p-4">
                <div class="inline-flex gap-1">
                  <BaseButton v-if="authStore.canEdit" variant="ghost" size="xs" aria-label="Editar" @click="openModal(item)">
                    <Pencil aria-hidden="true" />Editar
                  </BaseButton>
                  <BaseButton
                    v-if="authStore.canDelete"
                    variant="ghost"
                    size="xs"
                    class="text-rose-700 hover:bg-rose-50"
                    aria-label="Excluir"
                    @click="requestDelete(item)"
                  >
                    <Trash2 aria-hidden="true" />Excluir
                  </BaseButton>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <BaseModal
      v-model="showModal"
      :title="isEditing ? 'Editar Mandato' : 'Novo Mandato Condominial'"
      size="lg"
      :persistent="saving"
    >
      <form id="cargo-form" class="space-y-4" @submit.prevent="saveCargo">
        <div v-if="modalErrorMessage" role="alert" class="flex items-start justify-between gap-2 rounded-xl bg-rose-50 p-3 text-rose-800">
          <span class="flex gap-2"><AlertCircle aria-hidden="true" />{{ modalErrorMessage }}</span>
          <button type="button" aria-label="Fechar aviso" @click="modalErrorMessage = ''">×</button>
        </div>

        <FormField label="Pessoa Eleita" required v-slot="{ id, describedBy, inputClass }">
          <select :id="id" v-model="form.pessoa" :aria-describedby="describedBy" :class="inputClass" required>
            <option value="" disabled>Selecione a pessoa</option>
            <option v-for="p in pessoas" :key="p.id" :value="p.id">{{ p.nome }} (CPF: {{ p.cpf || 'Não informado' }})</option>
          </select>
        </FormField>

        <FormField v-if="condominios.length > 1" label="Condomínio" required v-slot="{ id, describedBy, inputClass }">
          <select :id="id" v-model="form.condominio" :aria-describedby="describedBy" :class="inputClass" required>
            <option value="" disabled>Selecione o condomínio</option>
            <option v-for="c in condominios" :key="c.id" :value="c.id">{{ c.nome }}</option>
          </select>
        </FormField>
        <div v-else class="rounded-xl border bg-slate-50 p-3">
          <span class="block text-xs text-ink-muted">Condomínio Vinculado</span>
          <span class="text-sm font-semibold">{{ condominios[0]?.nome }}</span>
        </div>

        <FormField
          label="Cargo"
          required
          :hint="form.cargo === 'SINDICO' ? 'É permitido cadastrar mais de um Síndico(a) ativo(a) simultaneamente no condomínio.' : ''"
          v-slot="{ id, describedBy, inputClass }"
        >
          <select :id="id" v-model="form.cargo" :aria-describedby="describedBy" :class="inputClass" required>
            <option value="SINDICO">Síndico(a)</option>
            <option value="SUBSINDICO">Subsíndico(a)</option>
            <option value="CONSELHEIRO_FISCAL">Conselheiro(a) Fiscal</option>
            <option value="CONSELHEIRO_CONSULTIVO">Conselheiro(a) Consultivo</option>
            <option value="OUTRO">Outro Cargo</option>
          </select>
        </FormField>

        <div class="grid gap-3 sm:grid-cols-2">
          <FormField label="Início do Mandato" required v-slot="{ id, describedBy, inputClass }">
            <input :id="id" v-model="form.data_inicio" :aria-describedby="describedBy" :class="inputClass" type="date" required />
          </FormField>
          <FormField label="Término Previsto" v-slot="{ id, describedBy, inputClass }">
            <input :id="id" v-model="form.data_fim" :aria-describedby="describedBy" :class="inputClass" type="date" />
          </FormField>
        </div>

        <div class="space-y-2 pt-1">
          <div class="flex items-center gap-2">
            <input id="mandatoAtivo" v-model="form.ativo" type="checkbox" class="rounded border-surface-border" />
            <label for="mandatoAtivo" class="text-sm font-medium text-ink-body">Mandato Vigente / Ativo</label>
          </div>

          <div v-if="form.cargo === 'SUBSINDICO'" class="flex items-start gap-2 rounded-xl border border-indigo-200 bg-indigo-50/70 p-2.5">
            <input
              id="acessoTotalSindicoCargo"
              v-model="form.acesso_total_sindico"
              :disabled="!authStore.hasFullSindicoAccess"
              type="checkbox"
              class="mt-0.5 rounded border-indigo-300 text-indigo-600 focus:ring-indigo-500 disabled:opacity-50"
            />
            <label for="acessoTotalSindicoCargo" class="cursor-pointer font-medium text-indigo-900">
              <span class="block text-sm font-bold">Mesmo Acesso do Síndico</span>
              <span class="block text-xs font-normal text-indigo-700">
                Se marcado pelo Síndico, este Subsíndico(a) terá exatamente os mesmos acessos e permissões do Síndico no sistema, mantendo o nome de Subsíndico(a).
              </span>
            </label>
          </div>

          <div class="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50/70 p-2.5">
            <input
              id="isentoCondominio"
              v-model="form.isento_condominio"
              type="checkbox"
              class="mt-0.5 rounded border-amber-300 text-amber-600 focus:ring-amber-500"
            />
            <label for="isentoCondominio" class="cursor-pointer font-medium text-amber-900">
              <span class="block text-sm font-bold">Isento de Condomínio</span>
              <span class="block text-xs font-normal text-amber-700">
                Se marcado, o titular deste cargo tem isenção da taxa condominial da sua unidade ao gerar as cotas.
              </span>
            </label>
          </div>
        </div>
      </form>
      <template #footer>
        <BaseButton variant="secondary" @click="showModal = false">Cancelar</BaseButton>
        <BaseButton variant="primary" type="submit" form="cargo-form" :loading="saving">Salvar mandato</BaseButton>
      </template>
    </BaseModal>

    <ConfirmDialog
      v-model="showDeleteConfirm"
      title="Excluir mandato"
      :message="`Tem certeza que deseja excluir o mandato de '${itemToDelete?.pessoa_nome}'?`"
      tone="danger"
      confirm-label="Excluir"
      :loading="deleting"
      @confirm="confirmDelete"
    />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import cargosApi from '@/api/cargos.js'
import pessoasApi from '@/api/pessoas.js'
import condominiosApi from '@/api/condominios.js'
import { useAuthStore } from '@/stores/auth'
import { useToast } from '@/composables/useToast'
import PageHeader from '@/components/ui/PageHeader.vue'
import BaseButton from '@/components/ui/BaseButton.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import FormField from '@/components/ui/FormField.vue'
import ConfirmDialog from '@/components/ui/ConfirmDialog.vue'
import EmptyErrorState from '@/components/ui/EmptyErrorState.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import { Plus, Search, Pencil, Trash2, AlertCircle } from 'lucide-vue-next'

const authStore = useAuthStore()
const toast = useToast()
const cargos = ref([])
const pessoas = ref([])
const condominios = ref([])
const loading = ref(false)
const saving = ref(false)
const deleting = ref(false)
const searchQuery = ref('')
const loadError = ref('')
const modalErrorMessage = ref('')
const showModal = ref(false)
const showDeleteConfirm = ref(false)
const isEditing = ref(false)
const selectedId = ref(null)
const itemToDelete = ref(null)

const blankForm = () => ({
  pessoa: '',
  condominio: '',
  cargo: 'SINDICO',
  data_inicio: new Date().toISOString().split('T')[0],
  data_fim: null,
  ativo: true,
  isento_condominio: false,
  acesso_total_sindico: false,
})
const form = ref(blankForm())

const fetchAuxiliaryData = async () => {
  try {
    ;[pessoas.value, condominios.value] = await Promise.all([pessoasApi.listAll(), condominiosApi.listAll()])
    if (!form.value.condominio && condominios.value.length) form.value.condominio = condominios.value[0].id
  } catch {
    toast.error('Erro ao carregar pessoas ou condomínios.')
  }
}

const fetchCargos = async () => {
  loading.value = true
  loadError.value = ''
  try {
    cargos.value = await cargosApi.listAll({ search: searchQuery.value })
  } catch {
    loadError.value = 'Tente novamente.'
    toast.error('Erro ao carregar mandatos.')
  } finally {
    loading.value = false
  }
}

const formatDate = (dateStr) => {
  if (!dateStr) return ''
  const parts = dateStr.split('-')
  return parts.length === 3 ? `${parts[2]}/${parts[1]}/${parts[0]}` : dateStr
}

const openCreateModal = () => openModal()
const openModal = (item = null) => {
  modalErrorMessage.value = ''
  isEditing.value = !!item
  selectedId.value = item?.id ?? null
  if (item) {
    form.value = { isento_condominio: false, acesso_total_sindico: false, ...item }
  } else {
    const defaultCondoId =
      authStore.activeCondominioId && condominios.value.some((c) => String(c.id) === String(authStore.activeCondominioId))
        ? Number(authStore.activeCondominioId)
        : condominios.value[0]?.id || ''
    form.value = { ...blankForm(), pessoa: pessoas.value[0]?.id || '', condominio: defaultCondoId }
  }
  showModal.value = true
}

const saveCargo = async () => {
  saving.value = true
  modalErrorMessage.value = ''
  try {
    if (isEditing.value) {
      await cargosApi.update(selectedId.value, form.value)
      toast.success('Mandato atualizado com sucesso!')
    } else {
      await cargosApi.create(form.value)
      toast.success('Mandato registrado com sucesso!')
    }
    showModal.value = false
    await fetchCargos()
  } catch (err) {
    const details = err.response?.data
    modalErrorMessage.value =
      details && typeof details === 'object'
        ? Object.entries(details)
            .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(', ') : v}`)
            .join(' | ')
        : 'Erro ao salvar mandato.'
  } finally {
    saving.value = false
  }
}

const requestDelete = (item) => {
  itemToDelete.value = item
  showDeleteConfirm.value = true
}

const confirmDelete = async () => {
  if (!itemToDelete.value) return
  deleting.value = true
  try {
    await cargosApi.remove(itemToDelete.value.id)
    toast.success('Mandato excluído com sucesso!')
    await fetchCargos()
  } catch {
    toast.error('Erro ao excluir mandato.')
  } finally {
    deleting.value = false
    showDeleteConfirm.value = false
    itemToDelete.value = null
  }
}

onMounted(async () => {
  await fetchAuxiliaryData()
  await fetchCargos()
})
</script>
