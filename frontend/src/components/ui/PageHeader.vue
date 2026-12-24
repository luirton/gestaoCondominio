<template>
  <section class="relative overflow-hidden rounded-2xl bg-gradient-to-r from-shell-900 via-brand-800 to-brand-600 p-5 text-white shadow-card sm:p-6">
    <div class="flex flex-col gap-5 xl:flex-row xl:items-center xl:justify-between">
      <div class="min-w-0 flex-1">
        <p v-if="eyebrow" class="mb-1 text-xs font-bold uppercase tracking-wider text-blue-50">{{ eyebrow }}</p>
        <div class="flex flex-wrap items-center gap-x-3 gap-y-2">
          <h1 class="break-words text-xl font-bold leading-tight tracking-tight text-white sm:text-2xl">{{ title }}</h1>
          <slot name="badge" />
        </div>
        <p v-if="subtitle" class="mt-1.5 max-w-3xl text-sm leading-relaxed text-blue-50">{{ subtitle }}</p>
      </div>
      <div v-if="$slots.actions" class="flex w-full flex-wrap items-center gap-2.5 xl:w-auto xl:max-w-[62%] xl:shrink-0 xl:justify-end">
        <slot name="actions" />
      </div>
    </div>
  </section>
</template>
<script setup>
defineProps({ title: { type: String, required: true }, subtitle: { type: String, default: '' }, eyebrow: { type: String, default: '' } })
</script>
