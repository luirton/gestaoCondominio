<template>
  <div class="space-y-6">
    <PageHeader
      variant="clean"
      title="Usuários & Credenciais"
      subtitle="Contas de acesso, vínculos com condomínios e perfis de permissão."
    >
      <template #actions>
        <BaseButton v-if="authStore.isSindico" variant="dark" @click="openCreateModal">
          <Plus class="h-4 w-4" aria-hidden="true" />
          Novo usuário
        </BaseButton>
      </template>
    </PageHeader>

    <!-- Aviso de permissão do Subsíndico (somente visualização) -->
    <div
      v-if="authStore.isSubSindico && !authStore.hasFullSindicoAccess"
      class="flex items-start gap-3 rounded-2xl border border-blue-200 bg-blue-50 p-4 text-sm text-blue-950"
    >
      <Info class="mt-0.5 h-5 w-5 shrink-0 text-blue-700" aria-hidden="true" />
      <p class="leading-relaxed">
        Como <strong>Subsíndico</strong>, você possui acesso de visualização aos usuários e perfis do condomínio. A criação, edição e exclusão de contas de usuário é reservada ao <strong>Síndico</strong> (ou Subsíndico com acesso total autorizado).
      </p>
    </div>
    <div
      v-else-if="authStore.isSubSindico && authStore.hasFullSindicoAccess"
      class="flex items-start gap-3 rounded-2xl border border-indigo-200 bg-indigo-50 p-4 text-sm text-indigo-950"
    >
      <ShieldCheck class="mt-0.5 h-5 w-5 shrink-0 text-indigo-700" aria-hidden="true" />
      <p class="leading-relaxed">
        Você está atuando como <strong>Subsíndico</strong> com <strong>mesmo acesso do Síndico</strong> autorizado pela gestão.
      </p>
    </div>

    <!-- Busca -->
    <div class="flex flex-col gap-3 rounded-2xl border border-surface-border bg-white p-4 shadow-card sm:flex-row sm:items-center sm:justify-between">
      <div class="relative w-full sm:max-w-sm">
        <label for="usuarios-busca" class="sr-only">Buscar usuários por login, e-mail ou nome da pessoa</label>
        <Search class="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-subtle" aria-hidden="true" />
        <input
          id="usuarios-busca"
          v-model="searchQuery"
          type="search"
          placeholder="Buscar por login, e-mail ou nome da pessoa..."
          class="w-full rounded-xl border border-surface-border bg-white py-2 pl-9 pr-3 text-sm text-ink-primary placeholder:text-ink-subtle focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
          @input="fetchUsuarios"
        />
      </div>
      <span class="text-xs font-medium text-ink-muted" aria-live="polite">Total: {{ usuarios.length }} contas</span>
    </div>

    <!-- Estados de carregamento, erro e lista vazia -->
    <EmptyErrorState v-if="loading" type="loading" title="Carregando usuários..." />
    <EmptyErrorState
      v-else-if="loadError"
      type="error"
      title="Não foi possível carregar os usuários"
      :description="loadError"
      action-label="Tentar novamente"
      @action="fetchUsuarios"
    />
    <EmptyErrorState
      v-else-if="!usuarios.length"
      type="empty"
      title="Nenhum usuário encontrado"
      description="Não há contas de acesso correspondentes aos filtros atuais."
    />

    <div v-else class="rounded-2xl border border-surface-border bg-white shadow-card">
      <!-- Tabela -->
      <div class="overflow-x-auto">
        <table class="w-full min-w-[640px] border-collapse text-left text-sm">
          <caption class="sr-only">Lista de usuários, vínculos com condomínios e perfis de permissão</caption>
          <thead>
            <tr class="border-b border-surface-border bg-surface-subtle text-xs font-semibold uppercase tracking-wider text-ink-muted">
              <th scope="col" class="p-3 sm:p-4">Login (Username)</th>
              <th scope="col" class="hidden p-3 sm:p-4 md:table-cell">E-mail</th>
              <th scope="col" class="p-3 sm:p-4">Pessoa Vinculada</th>
              <th scope="col" class="p-3 sm:p-4">Perfis &amp; Condomínios</th>
              <th scope="col" class="p-3 text-center sm:p-4">Status</th>
              <th scope="col" class="p-3 text-right sm:p-4">Ações</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-surface-border text-ink-body">
            <tr v-for="item in usuarios" :key="item.id" class="align-top transition-colors hover:bg-surface-subtle">
              <td class="p-3 align-top sm:p-4">
                <div class="flex flex-wrap items-center gap-1.5">
                  <span class="break-all font-semibold text-ink-primary">{{ item.username }}</span>
                  <StatusBadge v-if="item.is_superuser" label="Superadmin" variant="danger" />
                </div>
                <span class="mt-1 block break-all text-xs text-ink-muted md:hidden">{{ item.email || '—' }}</span>
              </td>
              <td class="hidden break-all p-3 align-top sm:p-4 md:table-cell">{{ item.email || '—' }}</td>
              <td class="p-3 align-top sm:p-4">
                <span v-if="item.pessoa_nome" class="font-medium text-ink-primary">{{ item.pessoa_nome }}</span>
                <span v-else class="italic text-ink-subtle">Nenhuma (Admin do Sistema)</span>
              </td>
              <td class="p-3 align-top sm:p-4">
                <div v-if="item.vinculos_condominios?.length > 0" class="flex flex-col gap-1.5">
                  <div v-for="v in item.vinculos_condominios" :key="v.id" class="flex flex-wrap items-center gap-x-2 gap-y-1">
                    <StatusBadge :label="v.perfil_nome || v.perfil" :variant="perfilVariant(v.perfil)" />
                    <span
                      v-if="v.perfil === 'SUBSINDICO' && v.acesso_total_sindico"
                      class="inline-flex items-center rounded-full bg-indigo-600 px-2 py-0.5 text-[10px] font-bold text-white"
                      title="Subsíndico com mesmo acesso do Síndico"
                    >
                      Acesso Total
                    </span>
                    <span class="text-xs text-ink-muted">{{ v.condominio_nome }}</span>
                  </div>
                </div>
                <span v-else class="italic text-ink-subtle">Sem perfil associado</span>
              </td>
              <td class="p-3 text-center align-top sm:p-4">
                <StatusBadge :label="item.is_active ? 'Ativo' : 'Inativo'" :variant="item.is_active ? 'success' : 'neutral'" />
              </td>
              <td class="p-3 text-right align-top sm:p-4">
                <div class="inline-flex flex-wrap items-center justify-end gap-1">
                  <BaseButton
                    v-if="authStore.isSindico"
                    variant="ghost"
                    size="xs"
                    aria-label="Editar"
                    @click="openModal(item)"
                  >
                    <Pencil class="h-3.5 w-3.5" aria-hidden="true" />
                    Editar
                  </BaseButton>
                  <span v-else-if="authStore.isSubSindico" class="text-xs italic text-ink-muted">Visualização</span>
                  <BaseButton
                    v-if="authStore.canDelete && !item.is_superuser"
                    variant="ghost"
                    size="xs"
                    class="text-rose-700 hover:bg-rose-50"
                    aria-label="Excluir"
                    @click="requestDelete(item)"
                  >
                    <Trash2 class="h-3.5 w-3.5" aria-hidden="true" />
                    Excluir
                  </BaseButton>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Modal de cadastro/edição -->
    <BaseModal
      v-model="showModal"
      :title="isEditing ? 'Editar usuário' : 'Novo usuário de acesso'"
      size="lg"
      :persistent="saving"
    >
      <form id="usuario-form" class="space-y-4" @submit.prevent="saveUsuario">
        <div
          v-if="modalErrorMessage"
          role="alert"
          class="flex items-start justify-between gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800"
        >
          <span class="flex items-start gap-2">
            <AlertCircle class="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
            <span class="leading-relaxed">{{ modalErrorMessage }}</span>
          </span>
          <button
            type="button"
            aria-label="Fechar aviso"
            class="-my-1 -mr-1 shrink-0 rounded-lg p-1 text-rose-700 hover:bg-rose-100"
            @click="modalErrorMessage = ''"
          >
            <X class="h-4 w-4" aria-hidden="true" />
          </button>
        </div>

        <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <FormField label="Login (Username)" id="usuario-username" required v-slot="{ id, describedBy, inputClass }">
            <input
              :id="id"
              v-model="form.username"
              type="text"
              required
              autocomplete="off"
              placeholder="ex: mariana.silva"
              :aria-describedby="describedBy"
              :class="inputClass"
            />
          </FormField>
          <FormField label="E-mail" id="usuario-email" v-slot="{ id, describedBy, inputClass }">
            <input
              :id="id"
              v-model="form.email"
              type="email"
              autocomplete="off"
              placeholder="email@exemplo.com"
              :aria-describedby="describedBy"
              :class="inputClass"
            />
          </FormField>
        </div>

        <FormField
          :label="isEditing ? 'Alterar senha (deixe em branco para manter a atual)' : 'Senha de acesso'"
          id="usuario-password"
          :required="!isEditing"
          v-slot="{ id, describedBy, inputClass }"
        >
          <input
            :id="id"
            v-model="form.password"
            type="password"
            :required="!isEditing"
            autocomplete="new-password"
            placeholder="••••••••"
            :aria-describedby="describedBy"
            :class="inputClass"
          />
        </FormField>

        <div class="space-y-2">
          <div v-if="!isEditing" class="relative">
            <label for="usuario-busca-pessoa" class="sr-only">Filtrar pessoas por nome ou CPF</label>
            <Search class="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-subtle" aria-hidden="true" />
            <input
              id="usuario-busca-pessoa"
              v-model="filtroBuscaPessoa"
              type="search"
              placeholder="Filtrar por nome ou CPF..."
              class="w-full rounded-xl border border-surface-border bg-white py-2 pl-9 pr-3 text-sm text-ink-primary placeholder:text-ink-subtle focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
            />
          </div>
          <FormField
            label="Pessoa Vinculada (Opcional)"
            id="usuario-pessoa"
            :hint="isEditing ? '' : `Exibindo ${pessoasFiltradas.length} de ${pessoas.length} pessoas. Conecta a credencial de login aos dados civis e moradia.`"
            v-slot="{ id, describedBy, inputClass }"
          >
            <select
              :id="id"
              v-model="form.pessoa"
              :disabled="isEditing"
              :aria-describedby="isEditing ? 'usuario-pessoa-bloqueio' : describedBy"
              :class="[inputClass, isEditing ? 'cursor-not-allowed' : '']"
            >
              <option :value="null">Nenhuma (Usuário exclusivo do sistema)</option>
              <option v-for="p in pessoasExibicao" :key="p.id" :value="p.id">
                {{ p.nome }} (CPF: {{ p.cpf || 'Não inf.' }})
              </option>
            </select>
          </FormField>
          <p v-if="isEditing" id="usuario-pessoa-bloqueio" class="flex items-start gap-1.5 text-xs font-medium text-amber-800">
            <Lock class="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span>A pessoa vinculada está bloqueada e não pode ser alterada na edição de usuário.</span>
          </p>
        </div>

        <fieldset class="space-y-3 rounded-xl border border-surface-border bg-surface-subtle p-3">
          <legend class="px-1 text-xs font-bold uppercase tracking-wider text-ink-body">Perfil &amp; Condomínio de Acesso</legend>
          <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div v-if="condominios.length > 1">
              <FormField label="Condomínio" required v-slot="{ id, describedBy, inputClass }">
                <select :id="id" v-model="perfilForm.condominio" required :aria-describedby="describedBy" :class="inputClass">
                  <option v-for="c in condominios" :key="c.id" :value="c.id">{{ c.nome }}</option>
                </select>
              </FormField>
            </div>
            <div v-else>
              <span class="mb-1.5 block text-xs font-semibold text-ink-body">Condomínio</span>
              <div class="rounded-xl border border-surface-border bg-white px-3 py-2 text-sm font-semibold text-ink-primary">
                {{ condominios[0]?.nome || 'Nenhum condomínio disponível' }}
              </div>
            </div>
            <FormField label="Perfil de Permissão" required v-slot="{ id, describedBy, inputClass }">
              <select :id="id" v-model="perfilForm.perfil" required :aria-describedby="describedBy" :class="inputClass">
                <option value="SINDICO">Síndico (Acesso Total)</option>
                <option value="SUBSINDICO">Subsíndico</option>
                <option value="CONSELHEIRO">Conselheiro</option>
                <option value="CONDOMINO">Condômino</option>
                <option value="INQUILINO">Inquilino (Meu Espaço &amp; Reserva de Deck)</option>
                <option value="FUNCIONARIO">Funcionário</option>
              </select>
            </FormField>
          </div>

          <div
            v-if="perfilForm.perfil === 'SUBSINDICO'"
            class="mt-2 flex items-start gap-2 rounded-xl border border-indigo-200 bg-indigo-50/80 p-2.5"
          >
            <input
              id="subAcessoTotal"
              v-model="perfilForm.acesso_total_sindico"
              type="checkbox"
              class="mt-0.5 h-4 w-4 shrink-0 accent-indigo-600 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600"
            />
            <label for="subAcessoTotal" class="cursor-pointer text-xs text-indigo-950">
              <span class="block font-bold">Conceder mesmo acesso do Síndico</span>
              <span class="mt-0.5 block text-[11px] font-normal text-indigo-900">
                O usuário mantém o nome e cargo de <strong>Subsíndico</strong>, mas passa a ter todas as permissões do Síndico (incluindo gestão de usuários, contas bancárias e exclusões).
              </span>
            </label>
          </div>
          <p
            v-else-if="perfilForm.perfil === 'SINDICO'"
            class="flex items-start gap-1.5 text-xs font-medium text-blue-800"
          >
            <Info class="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span>O condomínio pode ter mais de um usuário com perfil de Síndico simultaneamente.</span>
          </p>
          <p
            v-else-if="perfilForm.perfil === 'INQUILINO'"
            class="flex items-start gap-1.5 text-xs font-medium text-teal-800"
          >
            <Info class="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span>O perfil de <strong>Inquilino</strong> exibe o <strong>Meu Espaço</strong> e permite <strong>Reserva de Deck</strong>, sem acesso à Prestação de Contas.</span>
          </p>
        </fieldset>

        <div class="flex items-center gap-2 pt-1">
          <input
            id="userAtivo"
            v-model="form.is_active"
            type="checkbox"
            class="h-4 w-4 accent-brand-600 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600"
          />
          <label for="userAtivo" class="cursor-pointer text-sm font-medium text-ink-body">Conta Ativa</label>
        </div>
      </form>
      <template #footer>
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <BaseButton variant="secondary" :disabled="saving" @click="showModal = false">Cancelar</BaseButton>
          <BaseButton variant="primary" type="submit" form="usuario-form" :loading="saving">Salvar usuário</BaseButton>
        </div>
      </template>
    </BaseModal>

    <ConfirmDialog
      v-model="showDeleteConfirm"
      title="Excluir usuário"
      :message="deleteMessage"
      tone="danger"
      confirm-label="Excluir"
      cancel-label="Cancelar"
      :loading="deleting"
      @confirm="confirmDelete"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import usuariosApi from '@/api/usuarios.js'
import pessoasApi from '@/api/pessoas.js'
import condominiosApi from '@/api/condominios.js'
import { useAuthStore } from '@/stores/auth'
import { useToast } from '@/composables/useToast'
import PageHeader from '@/components/ui/PageHeader.vue'
import BaseButton from '@/components/ui/BaseButton.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import FormField from '@/components/ui/FormField.vue'
import ConfirmDialog from '@/components/ui/ConfirmDialog.vue'
import StatusBadge from '@/components/ui/StatusBadge.vue'
import EmptyErrorState from '@/components/ui/EmptyErrorState.vue'
import { Plus, Search, Pencil, Trash2, AlertCircle, ShieldCheck, Info, Lock, X } from 'lucide-vue-next'

const authStore = useAuthStore()
const toast = useToast()

const usuarios = ref([])
const pessoas = ref([])
const condominios = ref([])
const loading = ref(false)
const loadError = ref('')
const saving = ref(false)
const deleting = ref(false)
const searchQuery = ref('')
const filtroBuscaPessoa = ref('')
const modalErrorMessage = ref('')
const pessoaVinculadaNome = ref('')

const showModal = ref(false)
const showDeleteConfirm = ref(false)
const isEditing = ref(false)
const selectedId = ref(null)
const itemToDelete = ref(null)

const form = ref({
  username: "",
  email: "",
  password: "",
  pessoa: null,
  is_active: true,
})

const perfilForm = ref({
  condominio: "",
  perfil: "CONDOMINO",
  acesso_total_sindico: false,
})

const PERFIL_VARIANTS = {
  SINDICO: "info",
  SUBSINDICO: "info",
  CONSELHEIRO: "warning",
  CONDOMINO: "neutral",
  INQUILINO: "neutral",
}

const perfilVariant = (perfil) => PERFIL_VARIANTS[perfil] || "neutral"

const deleteMessage = computed(
  () => `Tem certeza que deseja excluir o usuário "${itemToDelete.value?.username || ""}"?`
)

const pessoasFiltradas = computed(() => {
  if (!filtroBuscaPessoa.value.trim()) return pessoas.value
  const termoTexto = filtroBuscaPessoa.value.toLowerCase().trim()
  const apenasNumeros = filtroBuscaPessoa.value.replace(/\D/g, "")
  return pessoas.value.filter((p) => {
    const nomeMatch = p.nome && p.nome.toLowerCase().includes(termoTexto)
    const cpfPuro = (p.cpf || "").replace(/\D/g, "")
    const cpfMatch = apenasNumeros ? cpfPuro.includes(apenasNumeros) : false
    return nomeMatch || cpfMatch
  })
})

const pessoasExibicao = computed(() => {
  const lista = [...pessoasFiltradas.value]
  if (isEditing.value && form.value.pessoa && !lista.some((p) => p.id === form.value.pessoa)) {
    lista.unshift({
      id: form.value.pessoa,
      nome: pessoaVinculadaNome.value || "Pessoa Vinculada Atual",
      cpf: "",
    })
  }
  return lista
})

const fetchAuxiliaryData = async () => {
  try {
    const [listaPessoas, listaCondominios] = await Promise.all([
      pessoasApi.listAll(),
      condominiosApi.listAll(),
    ])
    pessoas.value = listaPessoas
    condominios.value = listaCondominios
    if (!perfilForm.value.condominio && condominios.value.length > 0) {
      const activeId = authStore.activeCondominioId ? Number(authStore.activeCondominioId) : null
      const condoAtivo = activeId && condominios.value.find((c) => Number(c.id) === activeId)
      perfilForm.value.condominio = condoAtivo ? condoAtivo.id : condominios.value[0].id
    }
  } catch {
    toast.error("Erro ao carregar pessoas ou condomínios.")
  }
}

const fetchUsuarios = async () => {
  loading.value = true
  loadError.value = ""
  try {
    usuarios.value = await usuariosApi.listAll({ search: searchQuery.value })
  } catch {
    loadError.value = "Tente novamente."
    toast.error("Erro ao carregar usuários.")
  } finally {
    loading.value = false
  }
}

const openCreateModal = () => openModal()

const openModal = (item = null) => {
  modalErrorMessage.value = ""
  filtroBuscaPessoa.value = ""
  if (item) {
    isEditing.value = true
    selectedId.value = item.id
    pessoaVinculadaNome.value = item.pessoa_nome || ""
    form.value = {
      username: item.username,
      email: item.email || "",
      password: "",
      pessoa: item.pessoa,
      is_active: item.is_active,
    }
    const activeCondoId = authStore.activeCondominioId ? Number(authStore.activeCondominioId) : null
    const vinculoAtual =
      (activeCondoId && item.vinculos_condominios?.find((v) => Number(v.condominio) === activeCondoId)) ||
      item.vinculos_condominios?.[0]

    if (vinculoAtual) {
      perfilForm.value.condominio = vinculoAtual.condominio
      perfilForm.value.perfil = vinculoAtual.perfil
      perfilForm.value.acesso_total_sindico = !!vinculoAtual.acesso_total_sindico
    } else {
      const defaultCondoId = activeCondoId || condominios.value[0]?.id || ""
      perfilForm.value = {
        condominio: defaultCondoId,
        perfil: "CONDOMINO",
        acesso_total_sindico: false,
      }
    }
  } else {
    isEditing.value = false
    selectedId.value = null
    pessoaVinculadaNome.value = ""
    form.value = {
      username: "",
      email: "",
      password: "",
      pessoa: null,
      is_active: true,
    }
    const defaultCondoId =
      authStore.activeCondominioId &&
      condominios.value.some((c) => String(c.id) === String(authStore.activeCondominioId))
        ? Number(authStore.activeCondominioId)
        : condominios.value[0]?.id || ""

    perfilForm.value = {
      condominio: defaultCondoId,
      perfil: "CONDOMINO",
      acesso_total_sindico: false,
    }
  }
  showModal.value = true
}

const saveUsuario = async () => {
  saving.value = true
  modalErrorMessage.value = ""
  try {
    let userId = selectedId.value
    const acessoTotal =
      perfilForm.value.perfil === "SUBSINDICO" ? !!perfilForm.value.acesso_total_sindico : false
    const payload = {
      ...form.value,
      condominio_id: perfilForm.value.condominio,
      perfil: perfilForm.value.perfil,
      acesso_total_sindico: acessoTotal,
    }

    if (isEditing.value) {
      if (!payload.password) delete payload.password
      delete payload.pessoa // Bloqueia pessoa vinculada na edição
      await usuariosApi.update(userId, payload)
      toast.success("Usuário e perfil atualizados com sucesso!")
    } else {
      const res = await usuariosApi.create(payload)
      userId = res.data.id
      toast.success("Usuário cadastrado com sucesso!")
    }

    if (userId && perfilForm.value.condominio && perfilForm.value.perfil) {
      await usuariosApi.vincularCondominio({
        usuario: userId,
        condominio: perfilForm.value.condominio,
        perfil: perfilForm.value.perfil,
        acesso_total_sindico: acessoTotal,
        ativo: true,
      })
    }

    if (userId && Number(userId) === Number(authStore.user?.id)) {
      await authStore.fetchCurrentUser()
    }

    showModal.value = false
    await fetchUsuarios()
  } catch (err) {
    const errorDetails = err.response?.data
    let msg = "Erro ao salvar usuário."
    if (errorDetails && typeof errorDetails === "object") {
      msg = Object.entries(errorDetails)
        .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(", ") : v}`)
        .join(" | ")
    }
    modalErrorMessage.value = msg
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
    await usuariosApi.remove(itemToDelete.value.id)
    toast.success("Usuário excluído com sucesso!")
    await fetchUsuarios()
  } catch {
    toast.error("Erro ao excluir usuário. Subsíndicos não têm permissão para exclusão.")
  } finally {
    deleting.value = false
    showDeleteConfirm.value = false
    itemToDelete.value = null
  }
}

onMounted(async () => {
  await fetchAuxiliaryData()
  await fetchUsuarios()
})
</script>
