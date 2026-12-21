<template>
  <div class="min-h-screen supports-[min-height:100dvh]:min-h-[100dvh] bg-slate-900 flex flex-col justify-center py-6 sm:py-12 sm:px-6 lg:px-8 relative overflow-hidden">
    <!-- Decorative background elements -->
    <div class="absolute -top-40 -right-40 w-96 h-96 bg-blue-600/20 rounded-full blur-3xl pointer-events-none"></div>
    <div class="absolute -bottom-40 -left-40 w-96 h-96 bg-indigo-600/20 rounded-full blur-3xl pointer-events-none"></div>

    <div class="sm:mx-auto sm:w-full sm:max-w-md z-10">
      <div class="flex justify-center">
        <div class="w-14 h-14 rounded-2xl bg-blue-600 flex items-center justify-center font-black text-2xl text-white shadow-xl shadow-blue-500/30">
          CG
        </div>
      </div>
      <h2 class="mt-4 text-center text-3xl font-extrabold text-white tracking-tight">
        CondoGestão
      </h2>
      <p class="mt-2 text-center text-sm text-slate-400">
        Plataforma Integrada de Gestão Condominial
      </p>
    </div>

    <div class="mt-8 sm:mx-auto sm:w-full sm:max-w-md z-10 px-4 sm:px-0">
      <div class="bg-slate-800/90 backdrop-blur-md py-8 px-6 shadow-2xl rounded-2xl border border-slate-700 sm:px-10">
        <!-- Tabs Switcher -->
        <div class="flex border-b border-slate-700 mb-6">
          <button
            type="button"
            @click="switchTab('login')"
            class="flex-1 pb-3 text-center text-sm border-b-2 border-blue-500 text-white font-bold transition"
          >
            Acessar Sistema
          </button>
          <button
            type="button"
            disabled
            title="O auto-cadastro de primeiro acesso está desabilitado. Solicite suas credenciais à administração."
            class="flex-1 pb-3 text-center text-sm font-semibold text-slate-500 opacity-60 cursor-not-allowed select-none flex items-center justify-center gap-1.5"
          >
            <span>🔒</span>
            <span>Primeiro Acesso (Desabilitado)</span>
          </button>
        </div>

        <!-- ABA 1: LOGIN -->
        <div v-if="activeTab === 'login'">
          <form class="space-y-5" @submit.prevent="handleSubmit">
            <div v-if="errorMessage" class="p-3 rounded-lg bg-rose-950/60 border border-rose-800 text-rose-300 text-sm flex items-center">
              <svg class="w-5 h-5 mr-2 shrink-0 text-rose-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <span>{{ errorMessage }}</span>
            </div>

            <div>
              <label class="block text-sm font-medium text-slate-200">CPF ou Usuário</label>
              <div class="mt-1">
                <input
                  v-model="username"
                  @input="onLoginInput"
                  type="text"
                  required
                  autocomplete="username"
                  placeholder="Digite seu CPF (000.000.000-00) ou usuário"
                  class="appearance-none block w-full px-3 py-2.5 border border-slate-600 rounded-xl bg-slate-900/80 text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm transition"
                />
              </div>
            </div>

            <div>
              <div class="flex items-center justify-between">
                <label class="block text-sm font-medium text-slate-200">Senha</label>
                <button
                  type="button"
                  @click="openForgotModal"
                  class="text-xs text-blue-400 hover:text-blue-300 font-semibold transition cursor-pointer"
                >
                  Esqueci minha senha
                </button>
              </div>
              <div class="mt-1">
                <input
                  v-model="password"
                  type="password"
                  required
                  autocomplete="current-password"
                  placeholder="••••••••"
                  class="appearance-none block w-full px-3 py-2.5 border border-slate-600 rounded-xl bg-slate-900/80 text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent text-sm transition"
                />
              </div>
            </div>

            <div>
              <button
                type="submit"
                :disabled="loading"
                class="w-full flex justify-center py-2.5 px-4 border border-transparent rounded-xl shadow-lg text-sm font-semibold text-white bg-blue-600 hover:bg-blue-500 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 transition"
              >
                <svg v-if="loading" class="animate-spin -ml-1 mr-3 h-5 w-5 text-white" fill="none" viewBox="0 0 24 24">
                  <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                  <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                {{ loading ? "Autenticando via JWT..." : "Entrar no Sistema" }}
              </button>
            </div>
          </form>

          <div class="mt-4 p-2.5 rounded-xl bg-slate-900/60 border border-slate-700/70 text-center">
            <span class="text-xs text-slate-400">
              🔒 Primeiro acesso desabilitado. Solicite suas credenciais ao Síndico ou à administração do condomínio.
            </span>
          </div>
        </div>

        <!-- ABA 2: AUTO-CADASTRO DE MORADOR -->
        <div v-else>
          <!-- Mensagem de Sucesso -->
          <div v-if="regSuccessMessage" class="p-4 rounded-xl bg-emerald-950/70 border border-emerald-800 text-emerald-200 text-xs space-y-3">
            <div class="flex items-start">
              <span class="text-lg mr-2 text-emerald-400 shrink-0">✅</span>
              <div>
                <strong class="font-bold block text-sm text-emerald-300">Cadastro Concluído!</strong>
                <p class="mt-1 leading-relaxed">{{ regSuccessMessage }}</p>
              </div>
            </div>
            <button
              type="button"
              @click="goToLoginAfterSuccess"
              class="w-full py-2 px-3 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg font-bold text-xs shadow transition text-center"
            >
              Fazer Login Agora
            </button>
          </div>

          <!-- Formulário de Cadastro -->
          <form v-else class="space-y-4" @submit.prevent="handleRegister">
            <div class="p-3 bg-blue-950/40 rounded-xl border border-blue-900/60 text-blue-300 text-xs leading-relaxed">
              ℹ️ Para criar seu acesso, seu <strong>CPF</strong> deve estar previamente registrado pela administração do seu condomínio. Seu <strong>CPF será utilizado como login</strong> para entrar no sistema.
            </div>

            <div v-if="regErrorMessage" class="p-3 rounded-lg bg-rose-950/60 border border-rose-800 text-rose-300 text-xs flex items-start">
              <span class="mr-2 text-rose-400 font-bold shrink-0">⚠️</span>
              <span>{{ regErrorMessage }}</span>
            </div>

            <div>
              <label class="block text-xs font-medium text-slate-200">CPF do Morador (Login) *</label>
              <div class="mt-1">
                <input
                  v-model="regForm.cpf"
                  @input="onCpfInput"
                  type="text"
                  required
                  placeholder="000.000.000-00"
                  class="appearance-none block w-full px-3 py-2 border border-slate-600 rounded-xl bg-slate-900/80 text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500 text-xs"
                />
              </div>
              <span class="text-[10px] text-slate-400">Verificará seu registro no condomínio e será seu login de acesso.</span>
            </div>

            <div>
              <label class="block text-xs font-medium text-slate-200">E-mail para Confirmação *</label>
              <div class="mt-1">
                <input
                  v-model="regForm.email"
                  type="email"
                  required
                  placeholder="seu.email@exemplo.com"
                  class="appearance-none block w-full px-3 py-2 border border-slate-600 rounded-xl bg-slate-900/80 text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500 text-xs"
                />
              </div>
              <span class="text-[10px] text-slate-400">Enviaremos os dados de confirmação para esta caixa postal.</span>
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label class="block text-xs font-medium text-slate-200">Senha *</label>
                <div class="mt-1">
                  <input
                    v-model="regForm.password"
                    type="password"
                    required
                    placeholder="••••••••"
                    class="appearance-none block w-full px-3 py-2 border border-slate-600 rounded-xl bg-slate-900/80 text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500 text-xs"
                  />
                </div>
              </div>
              <div>
                <label class="block text-xs font-medium text-slate-200">Confirmar Senha *</label>
                <div class="mt-1">
                  <input
                    v-model="regForm.confirmPassword"
                    type="password"
                    required
                    placeholder="••••••••"
                    class="appearance-none block w-full px-3 py-2 border border-slate-600 rounded-xl bg-slate-900/80 text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500 text-xs"
                  />
                </div>
              </div>
            </div>

            <div class="pt-2">
              <button
                type="submit"
                :disabled="regLoading"
                class="w-full flex justify-center py-2.5 px-4 border border-transparent rounded-xl shadow-lg text-xs font-semibold text-white bg-blue-600 hover:bg-blue-500 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 transition"
              >
                <svg v-if="regLoading" class="animate-spin -ml-1 mr-2 h-4 w-4 text-white" fill="none" viewBox="0 0 24 24">
                  <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                  <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                {{ regLoading ? "Validando e Cadastrando..." : "Cadastrar meu Acesso" }}
              </button>
            </div>

            <div class="text-center pt-2">
              <button
                type="button"
                @click="switchTab('login')"
                class="text-xs text-slate-400 hover:text-slate-200 transition"
              >
                ← Já possui cadastro? Fazer Login
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>

    <!-- MODAL: RECUPERAR SENHA VIA CPF -->
    <div
      v-if="showForgotModal"
      @click.self="!forgotLoading && closeForgotModal()"
      class="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 backdrop-blur-xs p-4"
    >
      <div class="bg-slate-800 border border-slate-700 rounded-2xl shadow-2xl max-w-md w-full overflow-hidden text-slate-200">
        <div class="px-5 py-4 bg-slate-900/90 border-b border-slate-700/80 flex items-center justify-between">
          <div class="flex items-center gap-2.5">
            <span class="w-9 h-9 rounded-xl bg-blue-600 flex items-center justify-center text-white shadow">
              <svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 7a2 2 0 012 2m4 0a6 6 0 01-7.743 5.743L11 17H9v2H7v2H4a1 1 0 01-1-1v-2.586a1 1 0 01.293-.707l5.964-5.964A6 6 0 1121 9z" />
              </svg>
            </span>
            <div>
              <h3 class="font-bold text-sm text-white">Recuperar Senha</h3>
              <p class="text-[11px] text-slate-400">Envio de link para o e-mail vinculado ao seu CPF</p>
            </div>
          </div>
          <button
            type="button"
            :disabled="forgotLoading"
            @click="closeForgotModal"
            class="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition disabled:opacity-40 cursor-pointer"
            aria-label="Fechar"
          >
            <svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <div class="p-5 space-y-4">
          <div v-if="forgotSuccessMessage" class="p-4 rounded-xl bg-emerald-950/70 border border-emerald-800 text-emerald-200 text-xs space-y-3">
            <div class="flex items-start gap-2">
              <span class="text-base text-emerald-400 shrink-0">📩</span>
              <p class="leading-relaxed">{{ forgotSuccessMessage }}</p>
            </div>
            <button
              type="button"
              @click="closeForgotModal"
              class="w-full py-2 px-3 bg-emerald-600 hover:bg-emerald-500 text-white rounded-xl font-bold text-xs transition cursor-pointer"
            >
              Entendi, voltar ao Login
            </button>
          </div>

          <form v-else class="space-y-4" @submit.prevent="handleForgotSubmit">
            <p class="text-xs text-slate-300 leading-relaxed">
              Informe o seu <strong>CPF</strong>. Enviaremos uma mensagem com o link de redefinição de senha para o e-mail cadastrado no seu perfil de morador.
            </p>

            <div v-if="forgotErrorMessage" class="p-3 rounded-lg bg-rose-950/60 border border-rose-800 text-rose-300 text-xs flex items-start">
              <span class="mr-2 text-rose-400 font-bold shrink-0">⚠️</span>
              <span>{{ forgotErrorMessage }}</span>
            </div>

            <div>
              <label class="block text-xs font-medium text-slate-200">CPF do Morador *</label>
              <div class="mt-1">
                <input
                  v-model="forgotCpf"
                  @input="onForgotCpfInput"
                  type="text"
                  required
                  placeholder="000.000.000-00"
                  class="appearance-none block w-full px-3 py-2.5 border border-slate-600 rounded-xl bg-slate-900/80 text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm"
                />
              </div>
            </div>

            <div class="pt-2 flex items-center justify-end gap-2.5 border-t border-slate-700/80">
              <button
                type="button"
                :disabled="forgotLoading"
                @click="closeForgotModal"
                class="px-4 py-2 rounded-xl border border-slate-600 text-xs font-semibold text-slate-300 hover:bg-slate-700/60 transition cursor-pointer"
              >
                Cancelar
              </button>
              <button
                type="submit"
                :disabled="forgotLoading"
                class="inline-flex items-center px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-bold shadow transition disabled:opacity-50 cursor-pointer"
              >
                <svg v-if="forgotLoading" class="animate-spin -ml-1 mr-2 h-4 w-4 text-white" fill="none" viewBox="0 0 24 24">
                  <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                  <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                {{ forgotLoading ? "Enviando link..." : "Enviar Link de Recuperação" }}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue"
import { useRouter, useRoute } from "vue-router"
import { useAuthStore } from "@/stores/auth"
import apiClient from "@/api/client"
import { maskCPF } from "@/utils/masks"

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()

const activeTab = ref("login")

// Login state
const username = ref("")
const password = ref("")
const loading = ref(false)
const errorMessage = ref("")

// Register state
const regForm = ref({
  cpf: "",
  email: "",
  password: "",
  confirmPassword: "",
})
const regLoading = ref(false)
const regErrorMessage = ref("")
const regSuccessMessage = ref("")

// Forgot password state
const showForgotModal = ref(false)
const forgotCpf = ref("")
const forgotLoading = ref(false)
const forgotErrorMessage = ref("")
const forgotSuccessMessage = ref("")

onMounted(() => {
  if (route.query.cpf) {
    username.value = maskCPF(String(route.query.cpf))
    password.value = ""
  }
  if (route.query.recuperar === "1") {
    openForgotModal()
  }
})

const openForgotModal = () => {
  forgotErrorMessage.value = ""
  forgotSuccessMessage.value = ""
  const currentLoginDigits = String(username.value || "").replace(/\D/g, "")
  if (currentLoginDigits.length === 11) {
    forgotCpf.value = maskCPF(currentLoginDigits)
  } else {
    forgotCpf.value = ""
  }
  showForgotModal.value = true
}

const closeForgotModal = () => {
  showForgotModal.value = false
  forgotErrorMessage.value = ""
  forgotSuccessMessage.value = ""
}

const onForgotCpfInput = () => {
  forgotCpf.value = maskCPF(forgotCpf.value)
}

const handleForgotSubmit = async () => {
  forgotErrorMessage.value = ""
  forgotSuccessMessage.value = ""
  forgotLoading.value = true
  try {
    const res = await apiClient.post("/auth/password-reset/", {
      cpf: forgotCpf.value,
    })
    forgotSuccessMessage.value =
      res.data?.detail || "Enviamos o link de recuperação para o e-mail vinculado ao seu CPF."
  } catch (err) {
    forgotErrorMessage.value =
      err.response?.data?.detail ||
      "Não foi possível enviar o e-mail de recuperação. Verifique o CPF informado."
  } finally {
    forgotLoading.value = false
  }
}

const switchTab = (tab) => {
  if (tab === "register") return
  activeTab.value = "login"
  errorMessage.value = ""
  regErrorMessage.value = ""
}

const onCpfInput = () => {
  regForm.value.cpf = maskCPF(regForm.value.cpf)
}

const onLoginInput = () => {
  const val = username.value || ""
  // Se estiver digitando apenas números/pontuação de CPF, aplica a máscara automaticamente
  if (val && /^[\d.\-]+$/.test(val)) {
    username.value = maskCPF(val)
  }
}

const handleSubmit = async () => {
  loading.value = true
  errorMessage.value = ""
  try {
    await authStore.login(username.value, password.value)
    
    // Redireciona de acordo com o perfil
    if (["CONDOMINO", "INQUILINO"].includes(authStore.currentRole)) {
      router.push("/meu-espaco")
    } else {
      router.push("/")
    }
  } catch (err) {
    errorMessage.value = authStore.error || "Falha na autenticação. Verifique suas credenciais."
  } finally {
    loading.value = false
  }
}

const handleRegister = async () => {
  regErrorMessage.value = ""
  regSuccessMessage.value = ""

  if (regForm.value.password !== regForm.value.confirmPassword) {
    regErrorMessage.value = "As senhas digitadas não conferem."
    return
  }

  if (regForm.value.password.length < 4) {
    regErrorMessage.value = "A senha deve conter no mínimo 4 caracteres."
    return
  }

  regLoading.value = true
  try {
    const res = await apiClient.post("/auth/register-condomino/", {
      cpf: regForm.value.cpf,
      email: regForm.value.email,
      password: regForm.value.password,
    })

    regSuccessMessage.value =
      res.data?.detail ||
      res.data?.message ||
      "Cadastro concluído! Utilize seu CPF e senha para acessar o sistema."
  } catch (err) {
    const data = err.response?.data
    if (data?.detail) {
      regErrorMessage.value = data.detail
    } else if (typeof data === "object") {
      regErrorMessage.value = Object.entries(data)
        .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(", ") : v}`)
        .join(" | ")
    } else {
      regErrorMessage.value = "Não foi possível realizar o cadastro. Verifique os dados ou contate o síndico."
    }
  } finally {
    regLoading.value = false
  }
}

const goToLoginAfterSuccess = () => {
  username.value = regForm.value.cpf
  password.value = regForm.value.password
  activeTab.value = "login"
  regSuccessMessage.value = ""
}
</script>
