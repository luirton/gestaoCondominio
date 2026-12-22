<template>
  <div>
    <label :for="fieldId" :class="hideLabel ? 'sr-only' : 'block text-xs font-semibold text-ink-body mb-1.5'">{{ label }}<span v-if="required" class="text-rose-700 ml-0.5" aria-hidden="true">*</span></label>
    <slot :id="fieldId" :described-by="describedBy" :invalid="Boolean(error)" :input-class="inputClass" />
    <p v-if="hint" :id="hintId" class="mt-1 text-xs text-ink-muted">{{ hint }}</p>
    <p v-if="error" :id="errorId" role="alert" class="mt-1 text-xs font-medium text-rose-700">{{ error }}</p>
  </div>
</template>
<script>
let uid = 0
</script>
<script setup>
import { computed } from 'vue'
const props = defineProps({ label: { type: String, required: true }, id: String, required: { type: Boolean, default: false }, hint: String, error: String, hideLabel: { type: Boolean, default: false } })
const fallbackId = `field-${++uid}`
const fieldId = computed(() => props.id || fallbackId)
const hintId = computed(() => `${fieldId.value}-hint`)
const errorId = computed(() => `${fieldId.value}-error`)
const describedBy = computed(() => [props.hint ? hintId.value : null, props.error ? errorId.value : null].filter(Boolean).join(' ') || undefined)
const inputClass = computed(() => `block w-full rounded-xl border bg-white px-3 py-2 text-sm text-ink-primary placeholder:text-ink-subtle transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600 disabled:bg-surface-subtle disabled:text-ink-muted ${props.error ? 'border-rose-400 focus-visible:outline-rose-600' : 'border-surface-border hover:border-slate-300'}`)
</script>
