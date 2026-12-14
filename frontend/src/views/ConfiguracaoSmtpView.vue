<template>
  <div class="space-y-6 max-w-5xl">
    <!-- Cabeçalho -->
    <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
      <div>
        <div class="flex items-center gap-2.5">
          <h2 class="text-xl font-bold text-slate-800">Servidor de E-mail (SMTP)</h2>
          <span
            v-if="!loading"
            :class="statusBadgeClass"
            class="px-2.5 py-0.5 rounded-full text-[11px] font-semibold border"
          >
            {{ statusLabel }}
          </span>
        </div>
        <p class="text-xs text-slate-500 mt-0.5">
          Configure o servidor SMTP utilizado pelo aplicativo do condomínio
          <strong v-if="condominioNome" class="text-slate-700">({{ condominioNome }})</strong>
          para disparos de cobrança, notificações e confirmações de cadastro.
        </p>
      </div>

      <div v-if="configurado && form.id && authStore.canDelete">
        <button
          type="button"
          @click="removerConfiguracao"
          :disabled="saving"
          class="px-3.5 py-2 text-xs font-semibold text-rose-600 bg-rose-50 hover:bg-rose-100 border border-rose-200 rounded-xl transition"
        >
          Remover SMTP Próprio
        </button>
      </div>
    </div>

    <!-- Alertas -->
    <div
      v-if="alertMessage"
      :class="alertType === 'error' ? 'bg-rose-50 border-rose-200 text-rose-800' : 'bg-emerald-50 border-emerald-200 text-emerald-800'"
      class="p-4 rounded-xl border text-xs flex justify-between items-center shadow-sm"
    >
      <div class="flex items-center gap-2">
        <span>{{ alertType === 'error' ? '⚠️' : '✅' }}</span>
        <span>{{ alertMessage }}</span>
      </div>
      <button @click="alertMessage = ''" class="font-bold text-sm ml-4">&times;</button>
    </div>

    <!-- Atalhos de Provedores Comuns -->
    <div class="bg-white p-4 rounded-2xl border border-slate-200 shadow-sm">
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h3 class="text-xs font-bold uppercase tracking-wider text-slate-500">Preenchimento Rápido de Provedor</h3>
          <p class="text-[11px] text-slate-400">Selecione um provedor para preencher automaticamente o host, porta e criptografia recomendados.</p>
        </div>
        <div class="flex flex-wrap gap-2">
          <button
            type="button"
            @click="aplicarPreset('gmail')"
            class="px-3 py-1.5 text-xs font-semibold rounded-xl border border-slate-200 bg-slate-50 hover:bg-blue-50 hover:border-blue-300 hover:text-blue-700 text-slate-700 transition"
          >
            Gmail / Workspace
          </button>
          <button
            type="button"
            @click="aplicarPreset('outlook')"
            class="px-3 py-1.5 text-xs font-semibold rounded-xl border border-slate-200 bg-slate-50 hover:bg-blue-50 hover:border-blue-300 hover:text-blue-700 text-slate-700 transition"
          >
            Outlook / Microsoft 365
          </button>
          <button
            type="button"
            @click="aplicarPreset('zoho')"
            class="px-3 py-1.5 text-xs font-semibold rounded-xl border border-slate-200 bg-slate-50 hover:bg-blue-50 hover:border-blue-300 hover:text-blue-700 text-slate-700 transition"
          >
            Zoho Mail
          </button>
          <button
            type="button"
            @click="aplicarPreset('hostinger')"
            class="px-3 py-1.5 text-xs font-semibold rounded-xl border border-slate-200 bg-slate-50 hover:bg-blue-50 hover:border-blue-300 hover:text-blue-700 text-slate-700 transition"
          >
            Hostinger / Titan (SSL)
          </button>
        </div>
      </div>
    </div>

    <div v-if="loading" class="bg-white p-10 rounded-2xl border border-slate-200 text-center text-xs text-slate-400">
      Carregando configurações SMTP do condomínio...
    </div>

    <div v-else class="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <!-- Formulário Principal (2 colunas) -->
      <form @submit.prevent="salvarConfiguracao" class="lg:col-span-2 bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <div class="p-5 border-b border-slate-100 flex items-center justify-between bg-slate-50/60">
          <div>
            <h3 class="text-sm font-bold text-slate-800">Credenciais e Conexão SMTP</h3>
            <p class="text-[11px] text-slate-500">Informe os dados fornecidos pelo seu provedor de e-mail.</p>
          </div>
          <label class="inline-flex items-center gap-2 cursor-pointer select-none">
            <input
              v-model="form.ativo"
              type="checkbox"
              class="w-4 h-4 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
            />
            <span class="text-xs font-semibold text-slate-700">SMTP Ativo</span>
          </label>
        </div>

        <div class="p-5 space-y-5 text-xs">
          <!-- Servidor, Porta e Timeout -->
          <div class="grid grid-cols-1 sm:grid-cols-4 gap-4">
            <div class="sm:col-span-2">
              <label class="block font-semibold text-slate-700 mb-1">Servidor SMTP (Host) *</label>
              <input
                v-model="form.host"
                required
                type="text"
                placeholder="smtp.gmail.com"
                class="w-full px-3 py-2 border border-slate-300 rounded-xl font-mono text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div>
              <label class="block font-semibold text-slate-700 mb-1">Porta *</label>
              <input
                v-model.number="form.porta"
                required
                type="number"
                min="1"
                max="65535"
                placeholder="587"
                class="w-full px-3 py-2 border border-slate-300 rounded-xl font-mono text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div>
              <label class="block font-semibold text-slate-700 mb-1">Timeout (seg)</label>
              <input
                v-model.number="form.timeout"
                type="number"
                min="5"
                max="120"
                placeholder="15"
                class="w-full px-3 py-2 border border-slate-300 rounded-xl font-mono text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
          </div>

          <!-- Criptografia -->
          <div>
            <label class="block font-semibold text-slate-700 mb-1.5">Protocolo de Segurança / Criptografia</label>
            <div class="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
              <button
                type="button"
                @click="selecionarSeguranca('TLS')"
                :class="modoSeguranca === 'TLS' ? 'border-blue-600 bg-blue-50/70 text-blue-800 ring-1 ring-blue-600' : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'"
                class="p-2.5 rounded-xl border text-left transition"
              >
                <div class="font-bold text-xs">STARTTLS (TLS)</div>
                <div class="text-[11px] opacity-80">Padrão porta 587</div>
              </button>
              <button
                type="button"
                @click="selecionarSeguranca('SSL')"
                :class="modoSeguranca === 'SSL' ? 'border-blue-600 bg-blue-50/70 text-blue-800 ring-1 ring-blue-600' : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'"
                class="p-2.5 rounded-xl border text-left transition"
              >
                <div class="font-bold text-xs">SSL / TLS Direto</div>
                <div class="text-[11px] opacity-80">Padrão porta 465</div>
              </button>
              <button
                type="button"
                @click="selecionarSeguranca('NENHUMA')"
                :class="modoSeguranca === 'NENHUMA' ? 'border-amber-600 bg-amber-50 text-amber-800 ring-1 ring-amber-600' : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'"
                class="p-2.5 rounded-xl border text-left transition"
              >
                <div class="font-bold text-xs">Sem Criptografia</div>
                <div class="text-[11px] opacity-80">Porta 25 / Relay interno</div>
              </button>
            </div>
          </div>

          <!-- Usuário e Senha SMTP -->
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2 border-t border-slate-100">
            <div>
              <label class="block font-semibold text-slate-700 mb-1">Usuário / Login SMTP *</label>
              <input
                v-model="form.usuario_smtp"
                required
                type="text"
                placeholder="condominio@gmail.com"
                class="w-full px-3 py-2 border border-slate-300 rounded-xl text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <div>
              <div class="flex items-center justify-between mb-1">
                <label class="font-semibold text-slate-700">Senha SMTP / App Password</label>
                <span v-if="form.possui_senha && !form.senha_smtp" class="text-[10px] font-semibold text-emerald-700 bg-emerald-50 border border-emerald-200 px-1.5 py-0.5 rounded">
                  Senha salva
                </span>
              </div>
              <div class="relative">
                <input
                  v-model="form.senha_smtp"
                  :type="mostrarSenha ? 'text' : 'password'"
                  :placeholder="form.possui_senha ? '•••••••• (deixe vazio para manter)' : 'Digite a senha ou App Password'"
                  class="w-full px-3 py-2 pr-16 border border-slate-300 rounded-xl text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
                <button
                  type="button"
                  @click="mostrarSenha = !mostrarSenha"
                  class="absolute right-2.5 top-1/2 -translate-y-1/2 text-[11px] font-semibold text-slate-500 hover:text-slate-800 px-1.5 py-0.5"
                >
                  {{ mostrarSenha ? 'Ocultar' : 'Mostrar' }}
                </button>
              </div>
            </div>
          </div>

          <!-- Identidade do Remetente -->
          <div class="pt-3 border-t border-slate-100 space-y-4">
            <div>
              <h4 class="text-xs font-bold text-slate-700">Identidade do Remetente nos E-mails</h4>
              <p class="text-[11px] text-slate-400">Como os moradores verão os e-mails enviados pelo condomínio.</p>
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label class="block font-semibold text-slate-700 mb-1">Nome de Exibição</label>
                <input
                  v-model="form.nome_exibicao_remetente"
                  type="text"
                  :placeholder="condominioNome || 'Administração do Condomínio'"
                  class="w-full px-3 py-2 border border-slate-300 rounded-xl text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>

              <div>
                <label class="block font-semibold text-slate-700 mb-1">E-mail do Remetente (From)</label>
                <input
                  v-model="form.email_remetente"
                  type="email"
                  placeholder="Opcional (usa o Usuário SMTP se vazio)"
                  class="w-full px-3 py-2 border border-slate-300 rounded-xl text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
            </div>

            <div>
              <label class="block font-semibold text-slate-700 mb-1">E-mail para Respostas (Reply-To)</label>
              <input
                v-model="form.email_resposta"
                type="email"
                placeholder="Ex: sindico@condominio.com.br (opcional)"
                class="w-full px-3 py-2 border border-slate-300 rounded-xl text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
          </div>
        </div>

        <div class="px-5 py-4 bg-slate-50 border-t border-slate-100 flex items-center justify-between">
          <span class="text-[11px] text-slate-500">
            Perfil ativo: <strong class="text-slate-700">{{ authStore.currentRole }}</strong>
          </span>
          <button
            type="submit"
            :disabled="saving"
            class="px-5 py-2.5 bg-blue-600 hover:bg-blue-500 text-white text-xs font-bold rounded-xl shadow transition disabled:opacity-50"
          >
            {{ saving ? 'Salvando Configuração...' : 'Salvar Configuração SMTP' }}
          </button>
        </div>
      </form>

      <!-- Coluna Lateral: Disparo de Teste e Dicas -->
      <div class="space-y-5">
        <!-- Card de Teste de Conexão -->
        <div class="bg-white rounded-2xl border border-slate-200 shadow-sm p-5 space-y-4">
          <div>
            <h3 class="text-sm font-bold text-slate-800">Testar Envio Agora</h3>
            <p class="text-[11px] text-slate-500 mt-0.5">
              Valide se o servidor SMTP e a senha informados conseguem autenticar e entregar mensagens.
            </p>
          </div>

          <div class="text-xs space-y-3">
            <div>
              <label class="block font-semibold text-slate-700 mb-1">Enviar e-mail de teste para *</label>
              <input
                v-model="destinatarioTeste"
                type="email"
                placeholder="seuemail@exemplo.com"
                class="w-full px-3 py-2 border border-slate-300 rounded-xl text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <button
              type="button"
              @click="testarConexaoSmtp"
              :disabled="testing || !destinatarioTeste"
              class="w-full py-2.5 px-4 bg-slate-800 hover:bg-slate-700 text-white font-semibold rounded-xl text-xs shadow-sm transition disabled:opacity-50"
            >
              {{ testing ? 'Conectando ao Servidor SMTP...' : 'Enviar E-mail de Teste' }}
            </button>

            <div
              v-if="testeResultado"
              :class="testeSucesso ? 'bg-emerald-50 border-emerald-200 text-emerald-800' : 'bg-rose-50 border-rose-200 text-rose-800'"
              class="p-3 rounded-xl border text-[11px] leading-relaxed"
            >
              {{ testeResultado }}
            </div>
          </div>
        </div>

        <!-- Dica para Gmail / Senha de App -->
        <div class="bg-blue-50/70 rounded-2xl border border-blue-200 p-4 text-xs text-blue-900 space-y-2">
          <div class="font-bold flex items-center gap-1.5">
            <span>💡</span>
            <span>Usa Gmail ou Google Workspace?</span>
          </div>
          <p class="text-[11px] text-blue-800 leading-relaxed">
            O Google exige uma <strong>Senha de App</strong> de 16 caracteres (com verificação em duas etapas ativa na conta Google), em vez da senha comum do e-mail.
          </p>
          <ul class="text-[11px] text-blue-800 list-disc list-inside space-y-0.5">
            <li>Host: <code class="font-mono font-semibold">smtp.gmail.com</code></li>
            <li>Porta: <code class="font-mono font-semibold">587</code> com <strong>STARTTLS</strong></li>
          </ul>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue"
import { useAuthStore } from "@/stores/auth"
import apiClient from "@/api/client"

const authStore = useAuthStore()

const loading = ref(true)
const saving = ref(false)
const testing = ref(false)
const mostrarSenha = ref(false)

const configurado = ref(false)
const condominioNome = ref("")
const alertMessage = ref("")
const alertType = ref("success")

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
  if (!configurado.value) return "Padrão do Sistema (Não configurado)"
  return form.value.ativo ? "SMTP Próprio Ativo" : "SMTP Próprio Inativo"
})

const statusBadgeClass = computed(() => {
  if (!configurado.value) return "bg-slate-100 text-slate-600 border-slate-300"
  return form.value.ativo
    ? "bg-emerald-50 text-emerald-700 border-emerald-200"
    : "bg-amber-50 text-amber-700 border-amber-200"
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
  alertMessage.value = ""
  try {
    const res = await apiClient.get("/configuracoes-smtp/atual/")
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
    alertType.value = "error"
    alertMessage.value = err.response?.data?.detail || "Não foi possível carregar as configurações de SMTP."
  } finally {
    loading.value = false
  }
}

const salvarConfiguracao = async () => {
  saving.value = true
  alertMessage.value = ""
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

    const res = await apiClient.post("/configuracoes-smtp/atual/", payload)
    configurado.value = true
    const dados = res.data.dados || {}
    form.value.id = dados.id || form.value.id
    form.value.possui_senha = !!dados.possui_senha
    form.value.senha_smtp = ""

    alertType.value = "success"
    alertMessage.value = "Configuração SMTP salva com sucesso para o condomínio!"
  } catch (err) {
    alertType.value = "error"
    const data = err.response?.data
    if (data && typeof data === "object" && !data.detail) {
      alertMessage.value = Object.entries(data)
        .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(", ") : v}`)
        .join(" | ")
    } else {
      alertMessage.value = data?.detail || "Erro ao salvar configuração SMTP."
    }
  } finally {
    saving.value = false
  }
}

const testarConexaoSmtp = async () => {
  if (!destinatarioTeste.value) return
  testing.value = true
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

    const res = await apiClient.post("/configuracoes-smtp/testar/", payload)
    testeSucesso.value = true
    testeResultado.value = res.data.message || "E-mail de teste enviado com sucesso!"
  } catch (err) {
    testeSucesso.value = false
    testeResultado.value = err.response?.data?.detail || "Falha ao enviar e-mail de teste."
  } finally {
    testing.value = false
  }
}

const removerConfiguracao = async () => {
  if (!form.value.id) return
  if (!confirm("Deseja remover o SMTP próprio deste condomínio e voltar a utilizar o padrão global do sistema?")) {
    return
  }
  saving.value = true
  alertMessage.value = ""
  try {
    await apiClient.delete(`/configuracoes-smtp/${form.value.id}/`)
    alertType.value = "success"
    alertMessage.value = "Configuração SMTP própria removida. O condomínio voltou a usar o padrão global."
    await carregarConfiguracao()
  } catch (err) {
    alertType.value = "error"
    alertMessage.value = err.response?.data?.detail || "Erro ao remover configuração SMTP."
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  carregarConfiguracao()
})
</script>
