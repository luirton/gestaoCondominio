<template>
  <div class="space-y-6">
    <PageHeader
      variant="clean"
      title="Servidor de E-mail (SMTP)"
      :subtitle="condominioNome ? `Configuração de disparo para ${condominioNome}` : 'Configuração do servidor de envio de e-mails.'"
    >
      <template #badge>
        <StatusBadge v-if="!loading" :label="statusLabel" :variant="statusVariant" />
      </template>
      <template #actions>
        <BaseButton
          v-if="configurado && form.id && authStore.canDelete"
          variant="danger"
          size="sm"
          :disabled="saving"
          @click="requestRemove"
        >
          <Trash2 class="h-4 w-4" aria-hidden="true" />
          Remover SMTP Próprio
        </BaseButton>
      </template>
    </PageHeader>

    <!-- Atalhos de Provedores Comuns -->
    <section class="rounded-2xl border border-surface-border bg-white p-4 shadow-card" aria-labelledby="smtp-presets-titulo">
      <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 id="smtp-presets-titulo" class="text-xs font-bold uppercase tracking-wider text-ink-body">Preenchimento Rápido de Provedor</h2>
          <p class="mt-0.5 text-xs text-ink-muted">Selecione um provedor para preencher automaticamente o host, porta e criptografia recomendados.</p>
        </div>
        <div class="flex flex-wrap gap-2">
          <button
            type="button"
            class="rounded-xl border border-surface-border bg-white px-3 py-1.5 text-xs font-semibold text-ink-body transition-colors hover:border-brand-300 hover:bg-brand-50 hover:text-brand-800 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
            @click="aplicarPreset('gmail')"
          >
            Gmail / Workspace
          </button>
          <button
            type="button"
            class="rounded-xl border border-surface-border bg-white px-3 py-1.5 text-xs font-semibold text-ink-body transition-colors hover:border-brand-300 hover:bg-brand-50 hover:text-brand-800 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
            @click="aplicarPreset('outlook')"
          >
            Outlook / Microsoft 365
          </button>
          <button
            type="button"
            class="rounded-xl border border-surface-border bg-white px-3 py-1.5 text-xs font-semibold text-ink-body transition-colors hover:border-brand-300 hover:bg-brand-50 hover:text-brand-800 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
            @click="aplicarPreset('zoho')"
          >
            Zoho Mail
          </button>
          <button
            type="button"
            class="rounded-xl border border-surface-border bg-white px-3 py-1.5 text-xs font-semibold text-ink-body transition-colors hover:border-brand-300 hover:bg-brand-50 hover:text-brand-800 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
            @click="aplicarPreset('hostinger')"
          >
            Hostinger / Titan (SSL)
          </button>
        </div>
      </div>
    </section>

    <!-- Carregando / erro de carga -->
    <EmptyErrorState v-if="loading" type="loading" title="Carregando configurações SMTP..." />
    <EmptyErrorState
      v-else-if="loadError"
      type="error"
      title="Não foi possível carregar as configurações SMTP"
      :description="loadError"
      action-label="Tentar novamente"
      @action="carregarConfiguracao"
    />

    <div v-else class="grid grid-cols-1 gap-6 lg:grid-cols-3">
      <!-- Formulário Principal (2 colunas) -->
      <form
        class="overflow-hidden rounded-2xl border border-surface-border bg-white shadow-card lg:col-span-2"
        @submit.prevent="salvarConfiguracao"
      >
        <div class="flex flex-col gap-3 border-b border-surface-border bg-surface-subtle p-5 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 class="text-sm font-bold text-ink-primary">Credenciais e Conexão SMTP</h2>
            <p class="mt-0.5 text-xs text-ink-muted">Informe os dados fornecidos pelo seu provedor de e-mail.</p>
          </div>
          <div class="flex items-center gap-2">
            <input
              id="smtp-ativo"
              v-model="form.ativo"
              type="checkbox"
              class="h-4 w-4 shrink-0 accent-brand-600 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600"
            />
            <label for="smtp-ativo" class="cursor-pointer select-none text-xs font-semibold text-ink-body">SMTP Ativo</label>
          </div>
        </div>

        <div class="space-y-5 p-5">
          <!-- Servidor, Porta e Timeout -->
          <div class="grid grid-cols-1 gap-4 sm:grid-cols-4">
            <FormField
              class="sm:col-span-2"
              label="Servidor SMTP (Host)"
              id="smtp-host"
              required
              v-slot="{ id, describedBy, inputClass }"
            >
              <input
                :id="id"
                v-model="form.host"
                type="text"
                required
                autocomplete="off"
                placeholder="smtp.gmail.com"
                :aria-describedby="describedBy"
                :class="[inputClass, 'font-mono']"
              />
            </FormField>
            <FormField label="Porta" id="smtp-porta" required v-slot="{ id, describedBy, inputClass }">
              <input
                :id="id"
                v-model.number="form.porta"
                type="number"
                required
                min="1"
                max="65535"
                placeholder="587"
                :aria-describedby="describedBy"
                :class="[inputClass, 'font-mono']"
              />
            </FormField>
            <FormField label="Timeout (seg)" id="smtp-timeout" v-slot="{ id, describedBy, inputClass }">
              <input
                :id="id"
                v-model.number="form.timeout"
                type="number"
                min="5"
                max="120"
                placeholder="15"
                :aria-describedby="describedBy"
                :class="[inputClass, 'font-mono']"
              />
            </FormField>
          </div>

          <!-- Criptografia -->
          <div>
            <p class="mb-1.5 text-xs font-semibold text-ink-body">Protocolo de Segurança / Criptografia</p>
            <div role="group" aria-label="Protocolo de segurança" class="grid grid-cols-1 gap-2.5 sm:grid-cols-3">
              <button
                type="button"
                :aria-pressed="modoSeguranca === 'TLS'"
                :class="[
                  modoSeguranca === 'TLS'
                    ? 'border-brand-600 bg-brand-50 text-brand-800 ring-1 ring-brand-600'
                    : 'border-surface-border bg-white text-ink-body hover:bg-surface-subtle',
                  'rounded-xl border p-2.5 text-left transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600',
                ]"
                @click="selecionarSeguranca('TLS')"
              >
                <span class="block text-xs font-bold">STARTTLS (TLS)</span>
                <span class="mt-0.5 block text-[11px] text-ink-muted">Padrão porta 587</span>
              </button>
              <button
                type="button"
                :aria-pressed="modoSeguranca === 'SSL'"
                :class="[
                  modoSeguranca === 'SSL'
                    ? 'border-brand-600 bg-brand-50 text-brand-800 ring-1 ring-brand-600'
                    : 'border-surface-border bg-white text-ink-body hover:bg-surface-subtle',
                  'rounded-xl border p-2.5 text-left transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600',
                ]"
                @click="selecionarSeguranca('SSL')"
              >
                <span class="block text-xs font-bold">SSL / TLS Direto</span>
                <span class="mt-0.5 block text-[11px] text-ink-muted">Padrão porta 465</span>
              </button>
              <button
                type="button"
                :aria-pressed="modoSeguranca === 'NENHUMA'"
                :class="[
                  modoSeguranca === 'NENHUMA'
                    ? 'border-amber-600 bg-amber-50 text-amber-900 ring-1 ring-amber-600'
                    : 'border-surface-border bg-white text-ink-body hover:bg-surface-subtle',
                  'rounded-xl border p-2.5 text-left transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600',
                ]"
                @click="selecionarSeguranca('NENHUMA')"
              >
                <span class="block text-xs font-bold">Sem Criptografia</span>
                <span class="mt-0.5 block text-[11px] text-ink-muted">Porta 25 / Relay interno</span>
              </button>
            </div>
          </div>

          <!-- Usuário e Senha SMTP -->
          <div class="grid grid-cols-1 gap-4 border-t border-surface-border pt-4 sm:grid-cols-2">
            <FormField label="Usuário / Login SMTP" id="smtp-usuario" required v-slot="{ id, describedBy, inputClass }">
              <input
                :id="id"
                v-model="form.usuario_smtp"
                type="text"
                required
                autocomplete="off"
                placeholder="condominio@gmail.com"
                :aria-describedby="describedBy"
                :class="inputClass"
              />
            </FormField>

            <FormField label="Senha SMTP / App Password" id="smtp-senha" v-slot="{ id, describedBy, inputClass }">
              <div class="relative">
                <input
                  :id="id"
                  v-model="form.senha_smtp"
                  :type="mostrarSenha ? 'text' : 'password'"
                  autocomplete="new-password"
                  :placeholder="form.possui_senha ? '•••••••• (deixe vazio para manter)' : 'Digite a senha ou App Password'"
                  :aria-describedby="describedBy"
                  :class="[inputClass, 'pr-11']"
                />
                <button
                  type="button"
                  :aria-label="mostrarSenha ? 'Ocultar senha SMTP' : 'Mostrar senha SMTP'"
                  class="absolute right-1.5 top-1/2 inline-flex h-8 w-8 -translate-y-1/2 items-center justify-center rounded-lg text-ink-muted transition-colors hover:bg-surface-subtle hover:text-ink-primary focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
                  @click="mostrarSenha = !mostrarSenha"
                >
                  <EyeOff v-if="mostrarSenha" class="h-4 w-4" aria-hidden="true" />
                  <Eye v-else class="h-4 w-4" aria-hidden="true" />
                </button>
              </div>
              <div v-if="form.possui_senha && !form.senha_smtp" class="mt-1.5">
                <StatusBadge label="Senha salva" variant="success" />
              </div>
            </FormField>
          </div>

          <!-- Identidade do Remetente -->
          <div class="space-y-4 border-t border-surface-border pt-4">
            <div>
              <h3 class="text-xs font-bold text-ink-primary">Identidade do Remetente nos E-mails</h3>
              <p class="mt-0.5 text-xs text-ink-muted">Como os moradores verão os e-mails enviados pelo condomínio.</p>
            </div>

            <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <FormField label="Nome de Exibição" id="smtp-nome-exibicao" v-slot="{ id, describedBy, inputClass }">
                <input
                  :id="id"
                  v-model="form.nome_exibicao_remetente"
                  type="text"
                  autocomplete="off"
                  :placeholder="condominioNome || 'Administração do Condomínio'"
                  :aria-describedby="describedBy"
                  :class="inputClass"
                />
              </FormField>

              <FormField label="E-mail do Remetente (From)" id="smtp-email-remetente" v-slot="{ id, describedBy, inputClass }">
                <input
                  :id="id"
                  v-model="form.email_remetente"
                  type="email"
                  autocomplete="off"
                  placeholder="Opcional (usa o Usuário SMTP se vazio)"
                  :aria-describedby="describedBy"
                  :class="inputClass"
                />
              </FormField>
            </div>

            <FormField label="E-mail para Respostas (Reply-To)" id="smtp-email-resposta" v-slot="{ id, describedBy, inputClass }">
              <input
                :id="id"
                v-model="form.email_resposta"
                type="email"
                autocomplete="off"
                placeholder="Ex: sindico@condominio.com.br (opcional)"
                :aria-describedby="describedBy"
                :class="inputClass"
              />
            </FormField>
          </div>
        </div>

        <div class="flex flex-col-reverse gap-3 border-t border-surface-border bg-surface-subtle px-5 py-4 sm:flex-row sm:items-center sm:justify-between">
          <span class="text-xs text-ink-muted">
            Perfil ativo: <strong class="text-ink-body">{{ authStore.currentRole }}</strong>
          </span>
          <BaseButton type="submit" variant="primary" :loading="saving">Salvar configuração SMTP</BaseButton>
        </div>
      </form>

      <!-- Coluna Lateral: Disparo de Teste e Dicas -->
      <div class="space-y-5">
        <section class="space-y-4 rounded-2xl border border-surface-border bg-white p-5 shadow-card" aria-labelledby="smtp-teste-titulo">
          <div>
            <h2 id="smtp-teste-titulo" class="text-sm font-bold text-ink-primary">Testar Envio Agora</h2>
            <p class="mt-0.5 text-xs text-ink-muted">
              Valide se o servidor SMTP e a senha informados conseguem autenticar e entregar mensagens.
            </p>
          </div>

          <div class="space-y-3">
            <FormField label="Enviar e-mail de teste para" id="smtp-teste-destinatario" required v-slot="{ id, describedBy, inputClass }">
              <input
                :id="id"
                v-model="destinatarioTeste"
                type="email"
                autocomplete="email"
                placeholder="seuemail@exemplo.com"
                :aria-describedby="describedBy"
                :class="inputClass"
              />
            </FormField>

            <BaseButton variant="dark" block :loading="testando" :disabled="!destinatarioTeste" @click="testarConexaoSmtp">
              Enviar e-mail de teste
            </BaseButton>

            <div
              v-if="testeResultado"
              :role="testeSucesso ? 'status' : 'alert'"
              :class="testeSucesso ? 'border-emerald-200 bg-emerald-50 text-emerald-800' : 'border-rose-200 bg-rose-50 text-rose-800'"
              class="flex items-start gap-2 rounded-xl border p-3 text-xs leading-relaxed"
            >
              <CircleCheck v-if="testeSucesso" class="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
              <AlertCircle v-else class="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
              <span>{{ testeResultado }}</span>
            </div>
          </div>
        </section>

        <!-- Dica para Gmail / Senha de App -->
        <section class="space-y-2 rounded-2xl border border-blue-200 bg-blue-50 p-4 text-xs text-blue-950" aria-labelledby="smtp-dica-titulo">
          <h2 id="smtp-dica-titulo" class="flex items-center gap-1.5 font-bold">
            <Info class="h-4 w-4 shrink-0 text-blue-700" aria-hidden="true" />
            <span>Usa Gmail ou Google Workspace?</span>
          </h2>
          <p class="text-xs leading-relaxed text-blue-900">
            O Google exige uma <strong>Senha de App</strong> de 16 caracteres (com verificação em duas etapas ativa na conta Google), em vez da senha comum do e-mail.
          </p>
          <ul class="list-inside list-disc space-y-0.5 text-xs text-blue-900">
            <li>Host: <code class="font-mono font-semibold">smtp.gmail.com</code></li>
            <li>Porta: <code class="font-mono font-semibold">587</code> com <strong>STARTTLS</strong></li>
          </ul>
        </section>
      </div>
    </div>

    <ConfirmDialog
      v-model="showRemoveConfirm"
      title="Remover SMTP próprio?"
      message="Deseja remover o SMTP próprio deste condomínio e voltar a utilizar o padrão global do sistema?"
      tone="danger"
      confirm-label="Remover SMTP próprio"
      cancel-label="Cancelar"
      :loading="saving"
      @confirm="removerConfiguracao"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue"
import smtpApi from "@/api/smtp.js"
import { useAuthStore } from "@/stores/auth"
import { useToast } from "@/composables/useToast"
import PageHeader from "@/components/ui/PageHeader.vue"
import BaseButton from "@/components/ui/BaseButton.vue"
import FormField from "@/components/ui/FormField.vue"
import StatusBadge from "@/components/ui/StatusBadge.vue"
import ConfirmDialog from "@/components/ui/ConfirmDialog.vue"
import EmptyErrorState from "@/components/ui/EmptyErrorState.vue"
import { AlertCircle, CircleCheck, Eye, EyeOff, Info, Trash2 } from "lucide-vue-next"

const authStore = useAuthStore()
const toast = useToast()

const loading = ref(true)
const saving = ref(false)
const testando = ref(false)
const mostrarSenha = ref(false)

const configurado = ref(false)
const condominioNome = ref("")
const loadError = ref("")
const showRemoveConfirm = ref(false)

const destinatarioTeste = ref(authStore.user?.email || "")
const testeResultado = ref("")
const testeSucesso = ref(false)

const form = ref({
  id: null,
  condominio: null,
  nome_exibicao_remetente: "",
  email_remetente: "",
  email_resposta: "",
  host: "smtp.gmail.com",
  porta: 587,
  usuario_smtp: "",
  senha_smtp: "",
  possui_senha: false,
  usar_tls: true,
  usar_ssl: false,
  timeout: 15,
  ativo: true,
})

const modoSeguranca = computed(() => {
  if (form.value.usar_tls) return "TLS"
  if (form.value.usar_ssl) return "SSL"
  return "NENHUMA"
})

const statusLabel = computed(() => {
  if (!configurado.value) return "Padrão Global"
  return form.value.ativo ? "SMTP Próprio Ativo" : "SMTP Próprio Inativo"
})

const statusVariant = computed(() => {
  if (!configurado.value) return "neutral"
  return form.value.ativo ? "success" : "warning"
})

const selecionarSeguranca = (modo) => {
  if (modo === "TLS") {
    form.value.usar_tls = true
    form.value.usar_ssl = false
    if (form.value.porta === 465 || form.value.porta === 25) form.value.porta = 587
  } else if (modo === "SSL") {
    form.value.usar_tls = false
    form.value.usar_ssl = true
    if (form.value.porta === 587 || form.value.porta === 25) form.value.porta = 465
  } else {
    form.value.usar_tls = false
    form.value.usar_ssl = false
  }
}

const aplicarPreset = (provedor) => {
  if (provedor === "gmail") {
    form.value.host = "smtp.gmail.com"
    form.value.porta = 587
    form.value.usar_tls = true
    form.value.usar_ssl = false
  } else if (provedor === "outlook") {
    form.value.host = "smtp.office365.com"
    form.value.porta = 587
    form.value.usar_tls = true
    form.value.usar_ssl = false
  } else if (provedor === "zoho") {
    form.value.host = "smtp.zoho.com"
    form.value.porta = 587
    form.value.usar_tls = true
    form.value.usar_ssl = false
  } else if (provedor === "hostinger") {
    form.value.host = "smtp.titan.email"
    form.value.porta = 465
    form.value.usar_tls = false
    form.value.usar_ssl = true
  }
}

const carregarConfiguracao = async () => {
  loading.value = true
  loadError.value = ""
  try {
    const res = await smtpApi.getAtual()
    configurado.value = !!res.data.configurado
    condominioNome.value = res.data.condominio_nome || ""
    const dados = res.data.dados || {}
    form.value = {
      id: dados.id || null,
      condominio: res.data.condominio || dados.condominio || null,
      nome_exibicao_remetente: dados.nome_exibicao_remetente ?? condominioNome.value,
      email_remetente: dados.email_remetente || "",
      email_resposta: dados.email_resposta || "",
      host: dados.host || "smtp.gmail.com",
      porta: dados.porta || 587,
      usuario_smtp: dados.usuario_smtp || "",
      senha_smtp: "",
      possui_senha: !!dados.possui_senha,
      usar_tls: dados.usar_tls !== undefined ? dados.usar_tls : true,
      usar_ssl: dados.usar_ssl !== undefined ? dados.usar_ssl : false,
      timeout: dados.timeout || 15,
      ativo: dados.ativo !== undefined ? dados.ativo : true,
    }
  } catch (err) {
    const msg = err.response?.data?.detail || "Não foi possível carregar as configurações de SMTP."
    loadError.value = msg
    toast.error(msg)
  } finally {
    loading.value = false
  }
}

const salvarConfiguracao = async () => {
  saving.value = true
  try {
    const payload = {
      condominio: form.value.condominio,
      nome_exibicao_remetente: form.value.nome_exibicao_remetente,
      email_remetente: form.value.email_remetente,
      email_resposta: form.value.email_resposta,
      host: form.value.host,
      porta: form.value.porta,
      usuario_smtp: form.value.usuario_smtp,
      usar_tls: form.value.usar_tls,
      usar_ssl: form.value.usar_ssl,
      timeout: form.value.timeout || 15,
      ativo: form.value.ativo,
    }
    if (form.value.senha_smtp) {
      payload.senha_smtp = form.value.senha_smtp
    }

    const res = await smtpApi.saveAtual(payload)
    configurado.value = true
    const dados = res.data.dados || {}
    form.value.id = dados.id || form.value.id
    form.value.possui_senha = !!dados.possui_senha
    form.value.senha_smtp = ""

    toast.success("Configuração SMTP salva com sucesso para o condomínio!")
  } catch (err) {
    const data = err.response?.data
    let msg = "Erro ao salvar configuração SMTP."
    if (data && typeof data === "object" && !data.detail) {
      msg = Object.entries(data)
        .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(", ") : v}`)
        .join(" | ")
    } else if (data?.detail) {
      msg = data.detail
    }
    toast.error(msg)
  } finally {
    saving.value = false
  }
}

const testarConexaoSmtp = async () => {
  if (!destinatarioTeste.value) return
  testando.value = true
  testeResultado.value = ""
  try {
    const payload = {
      condominio: form.value.condominio,
      destinatario_teste: destinatarioTeste.value,
      nome_exibicao_remetente: form.value.nome_exibicao_remetente,
      email_remetente: form.value.email_remetente,
      email_resposta: form.value.email_resposta,
      host: form.value.host,
      porta: form.value.porta,
      usuario_smtp: form.value.usuario_smtp,
      usar_tls: form.value.usar_tls,
      usar_ssl: form.value.usar_ssl,
      timeout: form.value.timeout || 15,
    }
    if (form.value.senha_smtp) {
      payload.senha_smtp = form.value.senha_smtp
    }

    const res = await smtpApi.testar(payload)
    testeSucesso.value = true
    testeResultado.value = res.data.message || "E-mail de teste enviado com sucesso!"
  } catch (err) {
    testeSucesso.value = false
    testeResultado.value = err.response?.data?.detail || "Falha ao enviar e-mail de teste."
  } finally {
    testando.value = false
  }
}

const requestRemove = () => {
  if (!form.value.id) return
  showRemoveConfirm.value = true
}

const removerConfiguracao = async () => {
  if (!form.value.id) return
  saving.value = true
  try {
    await smtpApi.remove(form.value.id)
    showRemoveConfirm.value = false
    toast.success("Configuração SMTP própria removida. O condomínio voltou a usar o padrão global.")
    await carregarConfiguracao()
  } catch (err) {
    toast.error(err.response?.data?.detail || "Erro ao remover configuração SMTP.")
  } finally {
    saving.value = false
    showRemoveConfirm.value = false
  }
}

onMounted(() => {
  carregarConfiguracao()
})
</script>
