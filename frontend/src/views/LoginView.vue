<template>
  <div class="min-h-screen bg-surface-canvas flex flex-col lg:grid lg:grid-cols-12">
    <header class="lg:hidden bg-shell-900 text-white px-6 py-6">
      <div class="mx-auto flex max-w-md items-center gap-3">
        <span class="grid h-11 w-11 place-items-center rounded-xl bg-brand-600 text-lg font-black">CG</span>
        <div><p class="font-bold">CondoGestão</p><p class="text-xs text-slate-200">Gestão condominial integrada</p></div>
      </div>
    </header>
    <aside class="hidden lg:flex lg:flex-col lg:justify-between lg:col-span-5 bg-gradient-to-br from-shell-950 via-shell-900 to-brand-950 text-white p-10">
      <div>
        <div class="grid h-14 w-14 place-items-center rounded-2xl bg-brand-600 text-2xl font-black">CG</div>
        <h2 class="mt-5 text-3xl font-extrabold">CondoGestão</h2>
        <p class="mt-2 text-sm text-slate-200">Plataforma integrada de gestão condominial</p>
        <ul class="mt-12 space-y-5">
          <li class="flex items-center gap-3"><BarChart3 class="h-5 w-5 text-amber-300" aria-hidden="true" />Transparência financeira</li>
          <li class="flex items-center gap-3"><Home class="h-5 w-5 text-amber-300" aria-hidden="true" />Autoatendimento do morador</li>
          <li class="flex items-center gap-3"><CalendarCheck2 class="h-5 w-5 text-amber-300" aria-hidden="true" />Reservas e comunicados</li>
        </ul>
      </div>
      <p class="text-xs text-slate-200">Gestão simples, clara e acessível.</p>
    </aside>
    <main class="flex-1 lg:col-span-7 flex items-center justify-center p-4 sm:p-8">
      <section class="bg-surface-card border border-surface-border rounded-3xl shadow-card p-6 sm:p-10 w-full max-w-md">
        <div class="mb-7">
          <h1 class="text-2xl font-extrabold tracking-tight text-ink-primary">Entrar no CondoGestão</h1>
          <p class="mt-2 text-sm text-ink-muted">Acesse sua conta para continuar.</p>
        </div>
        <form class="space-y-5" @submit.prevent="handleSubmit">
          <div v-if="errorMessage" role="alert" class="rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800">{{ errorMessage }}</div>
          <div
            v-if="sessionExpiredNotice && !errorMessage"
            role="status"
            aria-live="polite"
            aria-atomic="true"
            class="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 p-3.5 text-sm text-amber-900"
          >
            <Clock class="mt-0.5 h-4 w-4 shrink-0 text-amber-700" aria-hidden="true" />
            <div class="flex-1">
              <p class="font-semibold leading-snug text-amber-900">Sua sessão expirou por inatividade.</p>
              <p class="mt-0.5 text-xs leading-relaxed text-amber-800">Por segurança, encerramos o acesso após 30 minutos sem uso. Faça login novamente para continuar.</p>
            </div>
            <button
              type="button"
              aria-label="Fechar aviso de sessão expirada"
              class="p-1 rounded-lg text-amber-800 hover:bg-amber-100 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
              @click="sessionExpiredNotice = false"
            >
              <X class="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
          <div>
            <label for="login-username" class="block text-sm font-semibold text-ink-body">CPF ou usuário</label>
            <input id="login-username" v-model="username" @input="onLoginInput" type="text" required autocomplete="username" placeholder="Digite seu CPF ou usuário" class="mt-1 block w-full rounded-xl border border-surface-border bg-white px-3 py-2.5 text-ink-primary placeholder:text-ink-muted focus-visible:outline-2 focus-visible:outline-brand-600" />
          </div>
          <div>
            <div class="flex items-center justify-between">
              <label for="login-password" class="block text-sm font-semibold text-ink-body">Senha</label>
              <button type="button" @click="openForgotModal" class="text-sm font-semibold text-brand-700 hover:text-brand-800">Esqueci minha senha</button>
            </div>
            <input id="login-password" v-model="password" @input="onPasswordInput" type="password" required autocomplete="current-password" class="mt-1 block w-full rounded-xl border border-surface-border bg-white px-3 py-2.5 text-ink-primary focus-visible:outline-2 focus-visible:outline-brand-600" />
          </div>
          <button type="submit" :disabled="loading" class="flex w-full items-center justify-center rounded-xl bg-brand-600 px-4 py-3 text-sm font-bold text-white shadow-sm hover:bg-brand-700 disabled:opacity-60">{{ loading ? 'Autenticando…' : 'Entrar no Sistema' }}</button>
        </form>
        <p class="mt-6 flex items-start gap-2 border-t border-surface-border pt-5 text-xs text-ink-muted"><Info class="h-4 w-4 shrink-0 text-brand-700" aria-hidden="true" />Primeiro acesso? Solicite suas credenciais à administração do condomínio.</p>
      </section>
    </main>
    <BaseModal v-model="showForgotModal" title="Recuperar Senha" @close="closeForgotModal">
      <form class="space-y-4" @submit.prevent="handleForgotSubmit">
        <p class="text-sm text-ink-body">Informe seu CPF. Enviaremos o link de redefinição para o e-mail cadastrado.</p>
        <div v-if="forgotErrorMessage" role="alert" class="rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800">{{ forgotErrorMessage }}</div>
        <div v-if="forgotSuccessMessage" role="status" class="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800">{{ forgotSuccessMessage }}</div>
        <div>
          <label for="forgot-cpf" class="block text-sm font-semibold text-ink-body">CPF</label>
          <input id="forgot-cpf" v-model="forgotCpf" @input="onForgotCpfInput" required class="mt-1 w-full rounded-xl border border-surface-border px-3 py-2.5 text-ink-primary" placeholder="000.000.000-00" />
        </div>
        <div class="flex justify-end gap-2">
          <button type="button" @click="closeForgotModal" class="rounded-xl border border-surface-border px-4 py-2 text-sm font-semibold text-ink-body">Fechar</button>
          <button type="submit" :disabled="forgotLoading" class="rounded-xl bg-brand-600 px-4 py-2 text-sm font-semibold text-white">{{ forgotLoading ? 'Enviando…' : 'Enviar link' }}</button>
        </div>
      </form>
    </BaseModal>
  </div>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { BarChart3, Home, CalendarCheck2, Info, Clock, X } from 'lucide-vue-next'
import BaseModal from '@/components/ui/BaseModal.vue'
import { useAuthStore } from '@/stores/auth'
import authApi from '@/api/auth'
import { maskCPF } from '@/utils/masks'
const router = useRouter(), route = useRoute(), authStore = useAuthStore()
const username = ref(''), password = ref(''), loading = ref(false), errorMessage = ref(''), sessionExpiredNotice = ref(false), showForgotModal = ref(false), forgotCpf = ref(''), forgotLoading = ref(false), forgotErrorMessage = ref(''), forgotSuccessMessage = ref('')
const consumeSessionExpiredNotice = () => {
  if (route.query.motivo !== 'sessao_expirada') return
  sessionExpiredNotice.value = true
  const rest = { ...route.query }
  delete rest.motivo
  router.replace({ path: route.path, query: rest })
}
onMounted(() => {
  consumeSessionExpiredNotice()
  if (route.query.cpf) username.value = maskCPF(String(route.query.cpf))
  if (route.query.recuperar === '1') openForgotModal()
})
const onLoginInput = () => {
  errorMessage.value = ''
  const val = username.value || ''
  if (val && /^[\d.\-]+$/.test(val)) username.value = maskCPF(val)
}
const onPasswordInput = () => { errorMessage.value = '' }
const openForgotModal = () => { forgotErrorMessage.value = ''; forgotSuccessMessage.value = ''; const digits = String(username.value || '').replace(/\D/g, ''); forgotCpf.value = digits.length === 11 ? maskCPF(digits) : ''; showForgotModal.value = true }
const closeForgotModal = () => { showForgotModal.value = false; forgotErrorMessage.value = ''; forgotSuccessMessage.value = '' }
const onForgotCpfInput = () => forgotCpf.value = maskCPF(forgotCpf.value)
const handleForgotSubmit = async () => { forgotErrorMessage.value = ''; forgotSuccessMessage.value = ''; forgotLoading.value = true; try { const res = await authApi.requestPasswordReset({ cpf: forgotCpf.value }); forgotSuccessMessage.value = res.data?.detail || 'Enviamos o link de recuperação para o e-mail vinculado ao seu CPF.' } catch (err) { forgotErrorMessage.value = err.response?.data?.detail || 'Não foi possível enviar o e-mail de recuperação. Verifique o CPF informado.' } finally { forgotLoading.value = false } }
const handleSubmit = async () => {
  sessionExpiredNotice.value = false
  loading.value = true
  errorMessage.value = ''
  try {
    await authStore.login(username.value, password.value)
    router.push(['CONDOMINO', 'INQUILINO'].includes(authStore.currentRole) ? '/meu-espaco' : '/')
  } catch (err) {
    errorMessage.value = authStore.error || 'Falha na autenticação. Verifique suas credenciais.'
  } finally {
    loading.value = false
  }
}
</script>
