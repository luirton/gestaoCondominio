<template>
  <div class="min-h-screen supports-[min-height:100dvh]:min-h-[100dvh] bg-slate-900 flex flex-col justify-center py-6 sm:py-12 sm:px-6 lg:px-8 relative overflow-hidden">
    <!-- Elementos decorativos de fundo -->
    <div class="absolute -top-40 -right-40 w-96 h-96 bg-blue-600/20 rounded-full blur-3xl pointer-events-none"></div>
    <div class="absolute -bottom-40 -left-40 w-96 h-96 bg-indigo-600/20 rounded-full blur-3xl pointer-events-none"></div>

    <div class="sm:mx-auto sm:w-full sm:max-w-md z-10 px-4 sm:px-0">
      <div class="text-center mb-6">
        <div class="mx-auto w-14 h-14 rounded-2xl bg-blue-600 flex items-center justify-center text-white shadow-xl shadow-blue-500/30">
          <svg class="w-7 h-7" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 7a2 2 0 012 2m4 0a6 6 0 01-7.743 5.743L11 17H9v2H7v2H4a1 1 0 01-1-1v-2.586a1 1 0 01.293-.707l5.964-5.964A6 6 0 1121 9z" />
          </svg>
        </div>
        <h2 class="mt-4 text-2xl font-extrabold text-white tracking-tight">
          Redefinir Senha de Acesso
        </h2>
        <p class="mt-1 text-xs text-slate-400">
          Cadastre uma nova senha para acessar o portal do seu condomínio
        </p>
      </div>

      <div class="bg-slate-800/90 backdrop-blur-md py-8 px-6 shadow-2xl rounded-2xl border border-slate-700 sm:px-10">
        <!-- Verificando validade do link -->
        <div v-if="validating" class="py-8 text-center text-slate-300 text-sm space-y-3">
          <div class="inline-block animate-spin w-8 h-8 border-4 border-blue-500 border-t-transparent rounded-full"></div>
          <p>Validando seu link de recuperação...</p>
        </div>

        <!-- Senha alterada com sucesso -->
        <div v-else-if="successMessage" class="p-4 rounded-xl bg-emerald-950/70 border border-emerald-800 text-emerald-200 text-xs space-y-4">
          <div class="flex items-start gap-2.5">
            <span class="text-lg text-emerald-400 shrink-0">✅</span>
            <div>
              <strong class="font-bold block text-sm text-emerald-300">Senha Redefinida!</strong>
              <p class="mt-1 leading-relaxed">{{ successMessage }}</p>
            </div>
          </div>
          <button
            type="button"
            @click="irParaLogin"
            class="w-full py-2.5 px-4 bg-emerald-600 hover:bg-emerald-500 text-white rounded-xl font-bold text-xs shadow transition cursor-pointer"
          >
            Ir para a Tela de Login
          </button>
        </div>

        <!-- Link inválido ou expirado -->
        <div v-else-if="!tokenValid" class="space-y-4">
          <div class="p-4 rounded-xl bg-rose-950/60 border border-rose-800 text-rose-200 text-xs leading-relaxed">
            <strong class="block text-sm text-rose-300 mb-1">⚠️ Link inválido ou expirado</strong>
            {{ errorMessage || "Este link de recuperação não é mais válido ou já foi utilizado. Solicite um novo link informando seu CPF na tela de login." }}
          </div>
          <button
            type="button"
            @click="irParaLogin(true)"
            class="w-full py-2.5 px-4 bg-blue-600 hover:bg-blue-500 text-white rounded-xl font-semibold text-xs shadow transition cursor-pointer"
          >
            Solicitar Novo Link de Recuperação
          </button>
        </div>

        <!-- Formulário de Nova Senha -->
        <form v-else class="space-y-4" @submit.prevent="handleResetSubmit">
          <div v-if="dadosUsuario.nome || dadosUsuario.cpf" class="p-3 bg-slate-900/80 border border-slate-700 rounded-xl text-xs text-slate-300">
            <div class="font-bold text-white">{{ dadosUsuario.nome }}</div>
            <div v-if="dadosUsuario.cpf" class="text-[11px] text-slate-400 mt-0.5">
              Login (CPF): <strong class="text-blue-300">{{ dadosUsuario.cpf }}</strong>
            </div>
          </div>

          <div v-if="errorMessage" class="p-3 rounded-lg bg-rose-950/60 border border-rose-800 text-rose-300 text-xs flex items-start">
            <span class="mr-2 text-rose-400 font-bold shrink-0">⚠️</span>
            <span>{{ errorMessage }}</span>
          </div>

          <div>
            <label class="block text-xs font-medium text-slate-200">Nova Senha *</label>
            <div class="mt-1">
              <input
                v-model="password"
                type="password"
                required
                autocomplete="new-password"
                placeholder="Digite sua nova senha"
                class="appearance-none block w-full px-3 py-2.5 border border-slate-600 rounded-xl bg-slate-900/80 text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm"
              />
            </div>
          </div>

          <div>
            <label class="block text-xs font-medium text-slate-200">Confirmar Nova Senha *</label>
            <div class="mt-1">
              <input
                v-model="confirmPassword"
                type="password"
                required
                autocomplete="new-password"
                placeholder="Repita a nova senha"
                class="appearance-none block w-full px-3 py-2.5 border border-slate-600 rounded-xl bg-slate-900/80 text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm"
              />
            </div>
          </div>

          <div class="pt-2">
            <button
              type="submit"
              :disabled="submitting"
              class="w-full flex justify-center py-2.5 px-4 border border-transparent rounded-xl shadow-lg text-sm font-semibold text-white bg-blue-600 hover:bg-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50 transition cursor-pointer"
            >
              <svg v-if="submitting" class="animate-spin -ml-1 mr-2 h-5 w-5 text-white" fill="none" viewBox="0 0 24 24">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
              </svg>
              {{ submitting ? "Salvando nova senha..." : "Salvar Nova Senha" }}
            </button>
          </div>

          <div class="text-center pt-2">
            <router-link to="/login" class="text-xs text-slate-400 hover:text-slate-200 transition">
              ← Voltar para o Login
            </router-link>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue"
import { useRoute, useRouter } from "vue-router"
import apiClient from "@/api/client"

const route = useRoute()
const router = useRouter()

const uid = ref("")
const token = ref("")
const validating = ref(true)
const tokenValid = ref(false)
const submitting = ref(false)
const password = ref("")
const confirmPassword = ref("")
const errorMessage = ref("")
const successMessage = ref("")
const loginRetornado = ref("")
const dadosUsuario = ref({
  nome: "",
  cpf: "",
})

onMounted(async () => {
  uid.value = String(route.query.uid || "").trim()
  token.value = String(route.query.token || "").trim()

  if (!uid.value || !token.value) {
    tokenValid.value = false
    errorMessage.value = "Link de recuperação incompleto. Verifique o link enviado para o seu e-mail."
    validating.value = false
    return
  }

  try {
    const res = await apiClient.get("/auth/password-reset-confirm/", {
      params: { uid: uid.value, token: token.value },
    })
    tokenValid.value = Boolean(res.data?.valid)
    dadosUsuario.value = {
      nome: res.data?.nome || "",
      cpf: res.data?.cpf || "",
    }
  } catch (err) {
    tokenValid.value = false
    errorMessage.value =
      err.response?.data?.detail ||
      "Este link de recuperação é inválido ou já expirou. Solicite um novo link."
  } finally {
    validating.value = false
  }
})

const handleResetSubmit = async () => {
  errorMessage.value = ""
  if (password.value !== confirmPassword.value) {
    errorMessage.value = "As senhas digitadas não conferem."
    return
  }
  if (password.value.length < 8) {
    errorMessage.value = "A nova senha deve conter no mínimo 8 caracteres."
    return
  }

  submitting.value = true
  try {
    const res = await apiClient.post("/auth/password-reset-confirm/", {
      uid: uid.value,
      token: token.value,
      password: password.value,
    })
    loginRetornado.value = res.data?.login || dadosUsuario.value.cpf || ""
    successMessage.value =
      res.data?.detail || "Sua senha foi redefinida com sucesso! Faça login com seu CPF e nova senha."
  } catch (err) {
    errorMessage.value =
      err.response?.data?.detail || "Não foi possível redefinir a senha. Solicite um novo link."
  } finally {
    submitting.value = false
  }
}

const irParaLogin = (abrirRecuperacao = false) => {
  const query = {}
  if (loginRetornado.value) {
    query.cpf = loginRetornado.value
  }
  if (abrirRecuperacao) {
    query.recuperar = "1"
  }
  router.push({ path: "/login", query })
}
</script>
