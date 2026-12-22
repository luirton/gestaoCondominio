<template>
  <section :class="variant === 'banner' ? 'rounded-2xl bg-gradient-to-r from-shell-900 via-brand-800 to-brand-600 text-white p-5 sm:p-6 shadow-card relative overflow-hidden' : 'flex flex-col md:flex-row md:items-center md:justify-between gap-4'">
    <div class="min-w-0">
      <p v-if="eyebrow" class="mb-1 text-xs font-bold uppercase tracking-wider opacity-80">{{ eyebrow }}</p>
      <div class="flex flex-wrap items-center gap-3"><h1 :class="variant === 'banner' ? 'text-2xl font-bold tracking-tight' : 'text-xl sm:text-2xl font-bold tracking-tight text-ink-primary'">{{ title }}</h1><slot name="badge" /></div>
      <p v-if="subtitle" :class="variant === 'banner' ? 'mt-1 text-sm text-white/80' : 'mt-1 text-sm text-ink-muted'">{{ subtitle }}</p>
    </div>
    <div v-if="$slots.actions" class="shrink-0"><slot name="actions" /></div>
  </section>
</template>
<script setup>
defineProps({ title: { type: String, required: true }, subtitle: { type: String, default: '' }, eyebrow: { type: String, default: '' }, variant: { type: String, default: 'clean' } })
</script>
