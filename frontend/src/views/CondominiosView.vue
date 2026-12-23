<template>
  <div class="space-y-6">
    <PageHeader variant="clean" title="Condomínios" subtitle="Cadastro e gestão dos condomínios vinculados à plataforma.">
      <template #actions><BaseButton v-if="authStore.user?.is_superuser" variant="dark" @click="openCreateModal"><Plus aria-hidden="true" /> Novo condomínio</BaseButton></template>
    </PageHeader>
    <div class="rounded-2xl border border-surface-border bg-surface-card p-4 shadow-card flex flex-col sm:flex-row sm:items-center justify-between gap-3">
      <div class="w-full sm:max-w-sm"><label for="condominios-busca" class="sr-only">Buscar condomínios</label><div class="relative"><Search aria-hidden="true" class="absolute left-3 top-2.5 h-4 w-4"/><input id="condominios-busca" v-model="searchQuery" @input="fetchCondominios" type="search" placeholder="Buscar por nome, CNPJ ou cidade..." class="w-full pl-9 pr-3 py-2 border rounded-xl"/></div></div>
      <span class="text-xs font-medium text-ink-muted">Total: {{ condominios.length }} condomínios</span>
    </div>
    <EmptyErrorState v-if="loading" type="loading" title="Carregando condomínios..."/>
    <EmptyErrorState v-else-if="loadError" type="error" title="Não foi possível carregar os condomínios" :description="loadError" action-label="Tentar novamente" @action="fetchCondominios"/>
    <EmptyErrorState v-else-if="!condominios.length" type="empty" title="Nenhum condomínio encontrado" description="Ajuste a busca ou cadastre um condomínio."/>
    <div v-else class="rounded-2xl border border-surface-border bg-surface-card shadow-card"><div class="overflow-x-auto"><table class="w-full text-left text-sm"><thead><tr><th scope="col" class="p-4">Nome</th><th scope="col" class="p-4">CNPJ</th><th scope="col" class="hidden md:table-cell p-4">Endereço</th><th scope="col" class="hidden md:table-cell p-4">Cidade/UF</th><th scope="col" class="p-4 text-center">Unidades</th><th scope="col" class="p-4 text-center">Status</th><th scope="col" class="p-4 text-right">Ações</th></tr></thead><tbody><tr v-for="item in condominios" :key="item.id" class="border-t"><td class="p-4 font-medium">{{ item.nome }}<span class="md:hidden block text-xs text-ink-muted">{{ item.cidade }}/{{ item.uf }}</span></td><td class="p-4 font-mono tabular-nums-money">{{ item.cnpj || '—' }}</td><td class="hidden md:table-cell p-4">{{ item.endereco }}, {{ item.numero || 'S/N' }}</td><td class="hidden md:table-cell p-4">{{ item.cidade }}/{{ item.uf }}</td><td class="p-4 text-center tabular-nums-money">{{ item.total_unidades }}</td><td class="p-4 text-center"><StatusBadge :label="item.ativo ? 'Ativo' : 'Inativo'" :variant="item.ativo ? 'success' : 'neutral'"/></td><td class="p-4 text-right"><div class="inline-flex gap-1"><BaseButton variant="ghost" size="xs" aria-label="Editar" @click="openModal(item)"><Pencil aria-hidden="true"/>Editar</BaseButton><BaseButton v-if="authStore.user?.is_superuser" variant="ghost" size="xs" class="text-rose-700 hover:bg-rose-50" aria-label="Excluir" @click="requestDelete(item)"><Trash2 aria-hidden="true"/>Excluir</BaseButton></div></td></tr></tbody></table></div></div>
    <BaseModal v-model="showModal" :title="isEditing ? 'Editar Condomínio' : 'Novo Condomínio'" size="lg" :persistent="saving">
      <form id="condo-form" @submit.prevent="saveCondominio" class="space-y-4"><div v-if="modalErrorMessage" role="alert" class="flex gap-2 rounded-xl bg-rose-50 p-3 text-rose-800"><AlertCircle aria-hidden="true"/>{{ modalErrorMessage }}</div>
        <div class="grid gap-4 sm:grid-cols-2">
          <FormField label="Nome" required v-slot="{ id, describedBy, inputClass }"><input :id="id" v-model="form.nome" :aria-describedby="describedBy" :class="inputClass" required/></FormField>
          <FormField label="CNPJ" v-slot="{ id, describedBy, inputClass }"><input :id="id" v-model="form.cnpj" @input="form.cnpj = maskCNPJ(form.cnpj)" :aria-describedby="describedBy" :class="inputClass" maxlength="18"/></FormField>
          <FormField label="CEP" v-slot="{ id, describedBy, inputClass }"><input :id="id" v-model="form.cep" @input="form.cep = maskCEP(form.cep)" :aria-describedby="describedBy" :class="inputClass" maxlength="9"/></FormField>
          <FormField label="Endereço" required v-slot="{ id, describedBy, inputClass }"><input :id="id" v-model="form.endereco" :aria-describedby="describedBy" :class="inputClass" required/></FormField>
          <FormField label="Número" v-slot="{ id, describedBy, inputClass }"><input :id="id" v-model="form.numero" :aria-describedby="describedBy" :class="inputClass"/></FormField>
          <FormField label="Complemento" v-slot="{ id, describedBy, inputClass }"><input :id="id" v-model="form.complemento" :aria-describedby="describedBy" :class="inputClass"/></FormField>
          <FormField label="Cidade" v-slot="{ id, describedBy, inputClass }"><input :id="id" v-model="form.cidade" :aria-describedby="describedBy" :class="inputClass"/></FormField>
          <FormField label="UF" v-slot="{ id, describedBy, inputClass }"><input :id="id" v-model="form.uf" :aria-describedby="describedBy" :class="inputClass" maxlength="2"/></FormField>
        </div><div class="flex items-center gap-2"><input id="condo-ativo" v-model="form.ativo" type="checkbox"/><label for="condo-ativo">Condomínio Ativo</label></div>
      </form><template #footer><BaseButton variant="secondary" @click="showModal = false">Cancelar</BaseButton><BaseButton v-if="authStore.user?.is_superuser" variant="primary" type="submit" form="condo-form" :loading="saving">Salvar</BaseButton></template>
    </BaseModal>
    <ConfirmDialog v-model="showDeleteConfirm" title="Excluir condomínio" :message="`Tem certeza que deseja excluir o condomínio ${itemToDelete?.nome}?`" tone="danger" confirm-label="Excluir" :loading="deleting" @confirm="confirmDelete"/>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import condominiosApi from '@/api/condominios'
import { extractResults } from '@/api/pagination'
import PageHeader from '@/components/ui/PageHeader.vue'
import BaseButton from '@/components/ui/BaseButton.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import FormField from '@/components/ui/FormField.vue'
import ConfirmDialog from '@/components/ui/ConfirmDialog.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import EmptyErrorState from '@/components/ui/EmptyErrorState.vue'
import { useToast } from '@/composables/useToast'
import { Plus, Search, Pencil, Trash2, AlertCircle } from 'lucide-vue-next'
import { useAuthStore } from '@/stores/auth'
import { maskCNPJ, maskCEP } from '@/utils/masks'

const authStore = useAuthStore()
const toast = useToast()
const condominios = ref([])
const loading = ref(false)
const saving = ref(false)
const deleting = ref(false)
const loadError = ref('')
const searchQuery = ref('')
const modalErrorMessage = ref('')
const showModal = ref(false)
const showDeleteConfirm = ref(false)
const itemToDelete = ref(null)
const isEditing = ref(false)
const selectedId = ref(null)
const blankForm = () => ({ nome: '', cnpj: '', endereco: '', numero: '', complemento: '', bairro: '', cidade: 'São Paulo', uf: 'SP', cep: '', ativo: true })
const form = ref(blankForm())

const fetchCondominios = async () => {
  loading.value = true
  try {
    const res = await condominiosApi.list({ search: searchQuery.value })
    condominios.value = extractResults(res.data)
    loadError.value = ''
  } catch {
    loadError.value = 'Tente novamente.'
    toast.error('Erro ao carregar condomínios.')
  } finally { loading.value = false }
}
const openCreateModal = () => openModal()
const openModal = (item = null) => {
  modalErrorMessage.value = ''
  isEditing.value = !!item
  selectedId.value = item?.id ?? null
  form.value = item ? { ...blankForm(), ...item, cnpj: maskCNPJ(item.cnpj || ''), cep: maskCEP(item.cep || '') } : blankForm()
  showModal.value = true
}
const saveCondominio = async () => {
  saving.value = true
  modalErrorMessage.value = ''
  try {
    const payload = { ...form.value }
    if (!payload.cnpj) payload.cnpj = null
    if (isEditing.value) { await condominiosApi.update(selectedId.value, payload); toast.success('Condomínio atualizado com sucesso!') }
    else { await condominiosApi.create(payload); toast.success('Condomínio cadastrado com sucesso!') }
    showModal.value = false
    await fetchCondominios()
  } catch (err) {
    const details = err.response?.data
    modalErrorMessage.value = details && typeof details === 'object' ? Object.entries(details).map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(', ') : v}`).join(' | ') : 'Erro ao salvar condomínio.'
  } finally { saving.value = false }
}
const requestDelete = (item) => { itemToDelete.value = item; showDeleteConfirm.value = true }
const confirmDelete = async () => {
  if (!itemToDelete.value) return
  deleting.value = true
  try { await condominiosApi.remove(itemToDelete.value.id); toast.success('Condomínio excluído com sucesso!'); await fetchCondominios() }
  catch { toast.error('Erro ao excluir condomínio. Apenas Síndico pode realizar exclusões.') }
  finally { deleting.value = false; showDeleteConfirm.value = false; itemToDelete.value = null }
}
onMounted(fetchCondominios)
</script>
