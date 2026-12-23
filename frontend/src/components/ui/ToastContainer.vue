<template>
  <Teleport to="body">
    <div class="fixed bottom-4 right-4 left-4 sm:left-auto sm:w-full sm:max-w-sm z-[60] flex flex-col gap-2.5 pointer-events-none">
      <div v-for="t in toasts" :key="t.id" :role="t.type === 'error' ? 'alert' : 'status'" :aria-live="t.type === 'error' ? 'assertive' : 'polite'" :class="['pointer-events-auto shadow-lg rounded-xl overflow-hidden flex border bg-white', styles[t.type].border]" @mouseenter="pause(t.id)" @focusin="pause(t.id)" @mouseleave="resume(t.id)" @focusout="resume(t.id)">
        <div :class="['w-1 shrink-0', styles[t.type].bar]" aria-hidden="true"></div>
        <div class="flex min-w-0 flex-1 items-start gap-3 p-3"><component :is="styles[t.type].icon" :class="['mt-0.5 h-5 w-5 shrink-0', styles[t.type].iconClass]" aria-hidden="true" :stroke-width="1.85"/><div class="min-w-0 flex-1"><p v-if="t.title" class="text-sm font-bold text-ink-primary">{{ t.title }}</p><p v-if="t.message" class="text-xs text-ink-body">{{ t.message }}</p></div><button type="button" aria-label="Fechar notificação" @click="dismiss(t.id)" class="rounded-lg p-1 text-ink-muted hover:bg-surface-subtle hover:text-ink-primary focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"><X class="h-4 w-4" aria-hidden="true" /></button></div>
      </div>
    </div>
  </Teleport>
</template>
<script setup>
import { AlertCircle, AlertTriangle, CheckCircle2, Info, X } from 'lucide-vue-next'
import { useToast } from '../../composables/useToast'
const { toasts, dismiss, pause, resume } = useToast()
const styles = { error: { border: 'border-rose-200', bar: 'bg-rose-600', icon: AlertCircle, iconClass: 'text-rose-700' }, success: { border: 'border-emerald-200', bar: 'bg-emerald-600', icon: CheckCircle2, iconClass: 'text-emerald-700' }, warning: { border: 'border-amber-200', bar: 'bg-amber-500', icon: AlertTriangle, iconClass: 'text-amber-700' }, info: { border: 'border-blue-200', bar: 'bg-brand-600', icon: Info, iconClass: 'text-brand-700' } }
</script>
