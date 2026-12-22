<template>
  <div class="flex min-h-screen flex-col bg-surface-canvas lg:grid lg:grid-cols-12">
    <header class="bg-shell-900 px-6 py-6 text-white lg:hidden">
      <div class="mx-auto flex max-w-md items-center gap-3">
        <span class="grid h-11 w-11 place-items-center rounded-xl bg-brand-600 text-lg font-black" aria-hidden="true">CG</span>
        <div>
          <p class="font-bold">CondoGestão</p>
          <p class="text-xs text-slate-200">Gestão condominial integrada</p>
        </div>
      </div>
    </header>

    <aside class="hidden bg-gradient-to-br from-shell-950 via-shell-900 to-brand-950 p-10 text-white lg:col-span-5 lg:flex lg:flex-col lg:justify-between">
      <div>
        <div class="grid h-14 w-14 place-items-center rounded-2xl bg-brand-600 text-2xl font-black" aria-hidden="true">CG</div>
        <h2 class="mt-5 text-3xl font-extrabold">CondoGestão</h2>
        <p class="mt-2 text-sm text-slate-200">Plataforma integrada de gestão condominial</p>
        <ul class="mt-12 space-y-5">
          <li class="flex items-center gap-3">
            <ShieldCheck class="h-5 w-5 text-amber-300" aria-hidden="true" />
            Recuperação segura de acesso
          </li>
          <li class="flex items-center gap-3">
            <KeyRound class="h-5 w-5 text-amber-300" aria-hidden="true" />
            Nova senha validada por link
          </li>
          <li class="flex items-center gap-3">
            <Home class="h-5 w-5 text-amber-300" aria-hidden="true" />
            Autoatendimento do morador
          </li>
        </ul>
      </div>
      <p class="text-xs text-slate-200">Gestão simples, clara e acessível.</p>
    </aside>

    <main class="flex flex-1 items-center justify-center bg-surface-canvas p-4 sm:p-8 lg:col-span-7">
      <section
        class="w-full max-w-md rounded-3xl border border-surface-border bg-surface-card p-6 shadow-card sm:p-10"
        aria-labelledby="redefinir-senha-titulo"
      >
        <div class="mb-7">
          <div class="mb-4 inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-50 text-brand-700">
            <KeyRound class="h-6 w-6" aria-hidden="true" />
          </div>
          <h1 id="redefinir-senha-titulo" class="text-2xl font-extrabold tracking-tight text-ink-primary">
            Redefinir Senha
          </h1>
          <p class="mt-2 text-sm text-ink-muted">
            Cadastre uma nova senha para acessar o portal do seu condomínio.
          </p>
        </div>

        <!-- Verificando validade do link -->
        <EmptyErrorState
          v-if="validating"
          type="loading"
          title="Validando link de recuperação..."
        />

        <!-- Senha alterada com sucesso -->
        <div
          v-else-if="successMessage"
          role="status"
          class="space-y-4 rounded-2xl border border-emerald-200 bg-emerald-50 p-5 text-emerald-900"
        >
          <div class="flex items-start gap-3">
            <CheckCircle2 class="h-6 w-6 shrink-0 text-emerald-700" aria-hidden="true" />
            <div class="text-sm">
              <strong class="block font-bold">Senha Redefinida!</strong>
              <p class="mt-1">{{ successMessage }}</p>
            </div>
          </div>
          <BaseButton type="button" variant="primary" block @click="irParaLogin">
            Ir para a Tela de Login
          </BaseButton>
        </div>

        <!-- Link inválido ou expirado -->
        <div v-else-if="!tokenValid" class="space-y-4">
          <div role="alert" class="rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900">
            <div class="flex items-start gap-3">
              <AlertTriangle class="mt-0.5 h-5 w-5 shrink-0 text-rose-700" aria-hidden="true" />
              <div>
                <strong class="block font-bold">Link inválido ou expirado</strong>
                <p class="mt-1">
                  {{ errorMessage || "Este link de recuperação não é mais válido ou já foi utilizado. Solicite um novo link informando seu CPF na tela de login." }}
                </p>
              </div>
            </div>
          </div>
          <BaseButton type="button" variant="primary" block @click="irParaLogin(true)">
            Solicitar Novo Link de Recuperação
          </BaseButton>
        </div>

        <!-- Formulário de Nova Senha -->
        <form v-else class="space-y-5" @submit.prevent="handleResetSubmit">
          <div
            v-if="dadosUsuario.nome || dadosUsuario.cpf"
            class="rounded-xl border border-surface-border bg-surface-subtle p-3 text-xs text-ink-body"
          >
            <p class="font-bold text-ink-primary">{{ dadosUsuario.nome }}</p>
            <p v-if="dadosUsuario.cpf" class="mt-0.5 text-xs text-ink-muted">
              Login (CPF): <strong class="font-semibold text-ink-primary">{{ dadosUsuario.cpf }}</strong>
            </p>
          </div>

          <div
            v-if="errorMessage"
            role="alert"
            class="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-900"
          >
            <AlertCircle class="mt-0.5 h-5 w-5 shrink-0 text-rose-700" aria-hidden="true" />
            <span>{{ errorMessage }}</span>
          </div>

          <FormField label="Nova Senha" id="nova-senha" required v-slot="{ id, describedBy, inputClass }">
            <input
              :id="id"
              v-model="password"
              type="password"
              required
              autocomplete="new-password"
              placeholder="Digite sua nova senha"
              :aria-describedby="describedBy"
              :class="inputClass"
            />
          </FormField>

          <FormField label="Confirmar Nova Senha" id="confirmar-nova-senha" required v-slot="{ id, describedBy, inputClass }">
            <input
              :id="id"
              v-model="confirmPassword"
              type="password"
              required
              autocomplete="new-password"
              placeholder="Repita a nova senha"
              :aria-describedby="describedBy"
              :class="inputClass"
            />
          </FormField>

          <div class="pt-1">
            <BaseButton type="submit" variant="primary" block :loading="submitting">
              {{ submitting ? "Salvando nova senha..." : "Salvar Nova Senha" }}
            </BaseButton>
          </div>

          <div class="pt-1 text-center">
            <router-link to="/login" class="text-sm font-semibold text-brand-700 hover:text-brand-800">
              Voltar ao login
            </router-link>
          </div>
        </form>
      </section>
    </main>
  </div>
</template>

<script setup>
import { ref, onMounted } from "vue"
import { useRoute, useRouter } from "vue-router"
import { AlertCircle, AlertTriangle, CheckCircle2, Home, KeyRound, ShieldCheck } from "lucide-vue-next"
import { validatePasswordReset, confirmPasswordReset } from "@/api/auth"
import FormField from "@/components/ui/FormField.vue"
import BaseButton from "@/components/ui/BaseButton.vue"
import EmptyErrorState from "@/components/ui/EmptyErrorState.vue"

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
    const res = await validatePasswordReset({ uid: uid.value, token: token.value })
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
    const res = await confirmPasswordReset({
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
