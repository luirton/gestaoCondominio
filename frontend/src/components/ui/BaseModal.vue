<template>
  <Teleport to="body">
    <div v-if="modelValue" class="fixed inset-0 z-50 flex items-center justify-center bg-shell-950/65 backdrop-blur-sm p-4 overflow-y-auto" @click.self="onOverlay">
      <section ref="panel" role="dialog" aria-modal="true" :aria-labelledby="titleId" tabindex="-1" :class="['relative my-auto w-full rounded-2xl border border-surface-border bg-white text-ink-primary shadow-2xl', sizes[size] || sizes.md, theme === 'dark' ? 'bg-shell-900 text-white border-shell-700' : '']">
        <header class="flex items-start gap-3 border-b border-surface-border p-5">
          <div v-if="$slots.icon" class="shrink-0"><slot name="icon" /></div>
          <div class="min-w-0 flex-1"><h2 :id="titleId" class="text-lg font-bold">{{ title }}</h2><p v-if="subtitle" class="mt-1 text-sm text-ink-muted">{{ subtitle }}</p></div>
          <button type="button" aria-label="Fechar janela" @click="close" class="rounded-lg p-2 text-ink-muted hover:bg-surface-subtle"><X class="h-5 w-5" aria-hidden="true" /></button>
        </header>
        <div class="p-5"><slot /></div>
        <footer v-if="$slots.footer" class="flex flex-wrap items-center justify-end gap-2.5 border-t border-surface-border bg-surface-subtle px-5 py-4"><slot name="footer" /></footer>
      </section>
    </div>
  </Teleport>
</template>
<script setup>
import { onBeforeUnmount, ref, watch } from 'vue'
import { X } from 'lucide-vue-next'
const props = defineProps({ modelValue: { type: Boolean, required: true }, title: { type: String, required: true }, subtitle: { type: String, default: '' }, size: { type: String, default: 'md' }, persistent: { type: Boolean, default: false }, theme: { type: String, default: 'light' } })
const emit = defineEmits(['update:modelValue', 'close'])
const sizes = { sm: 'max-w-sm', md: 'max-w-lg', lg: 'max-w-2xl', xl: 'max-w-4xl' }
const titleId = `modal-title-${Math.random().toString(36).slice(2)}`
const panel = ref(null); let previousFocus = null
const focusables = () => [...(panel.value?.querySelectorAll('a[href],button:not([disabled]),input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])') || [])]
const close = () => { if (!props.persistent) { emit('update:modelValue', false); emit('close') } }
const onOverlay = () => close()
const onKeydown = event => {
  if (!props.modelValue) return
  if (event.key === 'Escape') { event.preventDefault(); close(); return }
  if (event.key !== 'Tab') return
  const items = focusables()
  if (!items.length) { event.preventDefault(); panel.value?.focus(); return }
  const first = items[0], last = items[items.length - 1]
  if (event.shiftKey && (document.activeElement === first || !panel.value?.contains(document.activeElement))) { event.preventDefault(); last.focus() }
  else if (!event.shiftKey && (document.activeElement === last || !panel.value?.contains(document.activeElement))) { event.preventDefault(); first.focus() }
}
watch(() => props.modelValue, open => {
  if (open) { previousFocus = document.activeElement; window.addEventListener('keydown', onKeydown); requestAnimationFrame(() => (focusables()[0] || panel.value)?.focus()) }
  else { window.removeEventListener('keydown', onKeydown); previousFocus?.focus?.(); previousFocus = null }
}, { immediate: true })
onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))
</script>
