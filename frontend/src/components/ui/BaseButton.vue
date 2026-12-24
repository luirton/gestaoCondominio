<template>
  <button :type="type" :disabled="disabled || loading" :aria-busy="loading ? 'true' : undefined" :class="[base, variants[variant], iconOnly ? iconSizes[size] : sizes[size], block ? 'w-full' : '']">
    <Loader2 v-if="loading" class="h-4 w-4 animate-spin" aria-hidden="true" />
    <slot v-else name="icon-left" />
    <slot />
    <slot name="icon-right" />
  </button>
</template>
<script setup>
import { Loader2 } from 'lucide-vue-next'
defineProps({ variant: { type: String, default: 'primary' }, size: { type: String, default: 'md' }, type: { type: String, default: 'button' }, loading: { type: Boolean, default: false }, disabled: { type: Boolean, default: false }, block: { type: Boolean, default: false }, iconOnly: { type: Boolean, default: false } })
const base = 'inline-flex items-center justify-center font-semibold transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 disabled:cursor-not-allowed disabled:opacity-55'
const variants = {
  primary: 'bg-brand-600 text-white hover:bg-brand-700 border border-transparent shadow-sm focus-visible:outline-brand-600',
  dark: 'bg-shell-900 text-white hover:bg-shell-800 border border-transparent shadow-sm focus-visible:outline-brand-600',
  secondary: 'bg-white text-ink-body border border-surface-border hover:bg-surface-subtle hover:text-ink-primary shadow-sm focus-visible:outline-brand-600',
  danger: 'bg-rose-700 text-white hover:bg-rose-800 border border-transparent shadow-sm focus-visible:outline-brand-600',
  ghost: 'bg-transparent text-ink-body border border-transparent hover:bg-surface-subtle hover:text-ink-primary focus-visible:outline-brand-600',
  'on-banner': 'border border-transparent bg-white text-brand-800 shadow-sm hover:bg-blue-50 focus-visible:outline-white',
  'on-banner-secondary': 'border border-white/30 bg-shell-900/35 text-white hover:bg-shell-900/55 focus-visible:outline-white',
}
const sizes = { xs: 'px-2.5 py-1.5 text-xs rounded-lg gap-1.5 [&_svg]:h-3.5 [&_svg]:w-3.5', sm: 'px-3 py-2 text-xs rounded-xl gap-1.5 [&_svg]:h-3.5 [&_svg]:w-3.5', md: 'px-4 py-2.5 text-sm rounded-xl gap-2 [&_svg]:h-4 [&_svg]:w-4', lg: 'px-5 py-3 text-sm rounded-xl gap-2 [&_svg]:h-4 [&_svg]:w-4' }
const iconSizes = { xs: 'p-1.5 rounded-lg', sm: 'p-1.5 rounded-xl', md: 'p-2 rounded-xl', lg: 'p-2 rounded-xl' }
</script>
