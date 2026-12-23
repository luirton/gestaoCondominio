<template>
  <div class="space-y-6">
    <PageHeader variant="clean" title="Unidades Habitacionais" subtitle="Casas, apartamentos, blocos e moradores vinculados.">
      <template #actions><BaseButton v-if="authStore.canEdit" variant="dark" @click="openCreateModal"><Plus aria-hidden="true"/> Nova unidade</BaseButton></template>
    </PageHeader>
    <div class="rounded-2xl border border-surface-border bg-surface-card p-4 shadow-card flex flex-col sm:flex-row gap-3 sm:items-center sm:justify-between">
      <div class="flex flex-wrap gap-3 w-full sm:w-auto"><div class="relative"><label for="unidades-busca" class="sr-only">Buscar unidades</label><Search aria-hidden="true" class="absolute left-3 top-2.5 h-4 w-4"/><input id="unidades-busca" v-model="searchQuery" @input="fetchUnidades" type="search" placeholder="Buscar unidade..." class="w-full sm:w-64 pl-9 pr-3 py-2 border rounded-xl"/></div>
        <div v-if="condominios.length > 1"><label for="unidades-filtro-condo" class="sr-only">Filtrar por condomínio</label><select id="unidades-filtro-condo" v-model="selectedCondominioFilter" @change="fetchUnidades" class="px-3 py-2 border rounded-xl"><option value="">Todos os meus condomínios</option><option v-for="c in condominios" :key="c.id" :value="c.id">{{ c.nome }}</option></select></div>
      </div><span class="text-xs font-medium text-ink-muted">Total: {{ unidades.length }} unidades</span>
    </div>
    <EmptyErrorState v-if="loading" type="loading" title="Carregando unidades..."/><EmptyErrorState v-else-if="loadError" type="error" title="Não foi possível carregar as unidades" :description="loadError" action-label="Tentar novamente" @action="fetchUnidades"/><EmptyErrorState v-else-if="!unidades.length" type="empty" title="Nenhuma unidade cadastrada" description="Nenhuma unidade encontrada para este filtro."/>
    <div v-else class="rounded-2xl border border-surface-border bg-surface-card shadow-card"><div class="overflow-x-auto"><table class="w-full text-left text-sm"><thead><tr><th scope="col" class="p-4">Identificador</th><th scope="col" class="hidden sm:table-cell p-4">Bloco / Torre</th><th scope="col" class="p-4">Condomínio</th><th scope="col" class="p-4">Moradores / Responsável</th><th scope="col" class="p-4 text-right">Ações</th></tr></thead><tbody><tr v-for="item in unidades" :key="item.id" class="border-t"><td class="p-4 font-semibold">{{ item.identificador }}<span class="sm:hidden block text-xs text-ink-muted">{{ item.bloco_torre || '—' }}</span></td><td class="hidden sm:table-cell p-4">{{ item.bloco_torre || '—' }}</td><td class="p-4">{{ item.condominio_nome }}</td><td class="p-4"><div v-if="item.moradores_ativos?.length" class="space-y-1"><div v-for="m in item.moradores_ativos" :key="m.id">{{ m.pessoa_nome }} ({{ m.tipo }}) <span v-if="m.responsavel" class="font-semibold">Responsável</span></div></div><StatusBadge v-else label="Desocupada" variant="neutral"/></td><td class="p-4 text-right"><div class="inline-flex gap-1"><BaseButton v-if="authStore.canEdit" variant="ghost" size="xs" aria-label="Editar" @click="openModal(item)"><Pencil aria-hidden="true"/>Editar</BaseButton><BaseButton v-if="authStore.canDelete" variant="ghost" size="xs" class="text-rose-700 hover:bg-rose-50" aria-label="Excluir" @click="requestDelete(item)"><Trash2 aria-hidden="true"/>Excluir</BaseButton></div></td></tr></tbody></table></div></div>
    <BaseModal v-model="showModal" :title="isEditing ? 'Editar Unidade' : 'Nova Unidade'" size="md" :persistent="saving"><form id="unidade-form" @submit.prevent="saveUnidade" class="space-y-4"><div v-if="modalErrorMessage" role="alert" class="flex gap-2 rounded-xl bg-rose-50 p-3 text-rose-800"><AlertCircle aria-hidden="true"/>{{ modalErrorMessage }}</div>
      <FormField label="Condomínio" required v-slot="{ id, describedBy, inputClass }"><select :id="id" v-model="form.condominio" :aria-describedby="describedBy" :class="inputClass" required><option value="" disabled>Selecione um condomínio</option><option v-for="c in condominios" :key="c.id" :value="c.id">{{ c.nome }}</option></select></FormField>
      <FormField label="Identificador" required v-slot="{ id, describedBy, inputClass }"><input :id="id" v-model="form.identificador" :aria-describedby="describedBy" :class="inputClass" required/></FormField>
      <FormField label="Bloco / Torre" v-slot="{ id, describedBy, inputClass }"><input :id="id" v-model="form.bloco_torre" :aria-describedby="describedBy" :class="inputClass"/></FormField>
      <FormField label="Observações" v-slot="{ id, describedBy, inputClass }"><textarea :id="id" v-model="form.observacoes" :aria-describedby="describedBy" :class="inputClass" rows="3"/></FormField>
    </form><template #footer><BaseButton variant="secondary" @click="showModal = false">Cancelar</BaseButton><BaseButton variant="primary" type="submit" form="unidade-form" :loading="saving">Salvar unidade</BaseButton></template></BaseModal>
    <ConfirmDialog v-model="showDeleteConfirm" title="Excluir unidade" :message="`Tem certeza que deseja excluir a unidade ${itemToDelete?.identificador}?`" tone="danger" confirm-label="Excluir" :loading="deleting" @confirm="confirmDelete"/>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import condominiosApi from '@/api/condominios'
import unidadesApi from '@/api/unidades'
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
const authStore = useAuthStore(), toast = useToast()
const unidades = ref([]), condominios = ref([]), loading = ref(false), saving = ref(false), deleting = ref(false)
const searchQuery = ref(''), selectedCondominioFilter = ref(''), loadError = ref(''), modalErrorMessage = ref('')
const showModal = ref(false), showDeleteConfirm = ref(false), isEditing = ref(false), selectedId = ref(null), itemToDelete = ref(null)
const blankForm = () => ({ condominio: '', identificador: '', bloco_torre: '', fracao_ideal: null, area_privativa: null, observacoes: '' })
const form = ref(blankForm())
const fetchCondominios = async () => { try { condominios.value = await condominiosApi.listAll(); if (!form.value.condominio && condominios.value.length) form.value.condominio = condominios.value[0].id } catch { toast.error('Erro ao carregar condomínios.') } }
const fetchUnidades = async () => { loading.value = true; try { const params = { search: searchQuery.value }; if (selectedCondominioFilter.value) params.condominio = selectedCondominioFilter.value; unidades.value = await unidadesApi.listAll(params); loadError.value = '' } catch { loadError.value = 'Tente novamente.'; toast.error('Erro ao carregar unidades.') } finally { loading.value = false } }
const openCreateModal = () => openModal()
const openModal = (item = null) => { modalErrorMessage.value = ''; isEditing.value = !!item; selectedId.value = item?.id ?? null; if (item) form.value = { ...blankForm(), ...item }; else { const defaultId = authStore.activeCondominioId && condominios.value.some(c => String(c.id) === String(authStore.activeCondominioId)) ? Number(authStore.activeCondominioId) : (condominios.value[0]?.id || ''); form.value = { ...blankForm(), condominio: defaultId } } showModal.value = true }
const saveUnidade = async () => { saving.value = true; modalErrorMessage.value = ''; try { if (isEditing.value) { await unidadesApi.update(selectedId.value, form.value); toast.success('Unidade atualizada com sucesso!') } else { await unidadesApi.create(form.value); toast.success('Unidade cadastrada com sucesso!') } showModal.value = false; await fetchUnidades() } catch (err) { const data = err.response?.data; modalErrorMessage.value = data && typeof data === 'object' ? Object.entries(data).map(([k,v]) => `${k}: ${Array.isArray(v) ? v.join(', ') : v}`).join(' | ') : 'Erro ao salvar unidade.' } finally { saving.value = false } }
const requestDelete = item => { itemToDelete.value = item; showDeleteConfirm.value = true }
const confirmDelete = async () => { if (!itemToDelete.value) return; deleting.value = true; try { await unidadesApi.remove(itemToDelete.value.id); toast.success('Unidade excluída com sucesso!'); await fetchUnidades() } catch { toast.error('Erro ao excluir unidade.') } finally { deleting.value = false; showDeleteConfirm.value = false; itemToDelete.value = null } }
onMounted(async () => { await fetchCondominios(); await fetchUnidades() })
</script>
