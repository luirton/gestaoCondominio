<template>
  <span :class="['inline-flex items-center gap-1.5 rounded-full border font-semibold', size === 'md' ? 'px-3 py-1 text-sm' : 'px-2.5 py-0.5 text-xs', variantClasses]">
    <span v-if="showDot" :class="['h-1.5 w-1.5 rounded-full', dotClass]" aria-hidden="true"></span>
    {{ label }}
  </span>
</template>
<script setup>
import { computed } from 'vue'
const props = defineProps({ label: { type: String, required: true }, variant: { type: String, default: 'neutral' }, size: { type: String, default: 'sm' }, showDot: { type: Boolean, default: true } })
const styles = { success: ['bg-emerald-50 text-emerald-800 border-emerald-200','bg-emerald-600'], warning: ['bg-amber-50 text-amber-800 border-amber-200','bg-amber-600'], danger: ['bg-rose-50 text-rose-800 border-rose-200','bg-rose-600'], info: ['bg-blue-50 text-blue-800 border-blue-200','bg-blue-600'], neutral: ['bg-slate-100 text-slate-700 border-slate-300','bg-slate-500'] }
const selected = computed(() => styles[props.variant] || styles.neutral)
const variantClasses = computed(() => selected.value[0])
const dotClass = computed(() => selected.value[1])
</script>
