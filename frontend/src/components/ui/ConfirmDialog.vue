<template>
  <BaseModal :model-value="modelValue" :title="title" size="sm" :persistent="loading" @update:model-value="onClose">
    <template #icon><div :class="['h-10 w-10 rounded-xl flex items-center justify-center', iconTone]"><AlertTriangle class="h-5 w-5" aria-hidden="true" /></div></template>
    <p class="text-sm leading-relaxed text-ink-body whitespace-pre-line">{{ message }}</p><slot name="extra" />
    <template #footer><div class="flex flex-col-reverse sm:flex-row sm:justify-end gap-2"><BaseButton variant="secondary" @click="cancel">{{ cancelLabel }}</BaseButton><BaseButton :variant="tone === 'danger' ? 'danger' : 'primary'" :loading="loading" @click="emit('confirm')">{{ confirmLabel }}</BaseButton></div></template>
  </BaseModal>
</template>
<script setup>
import { computed } from 'vue'
import { AlertTriangle } from 'lucide-vue-next'
import BaseModal from './BaseModal.vue'
import BaseButton from './BaseButton.vue'
const props = defineProps({ modelValue: { type: Boolean, required: true }, title: { type: String, required: true }, message: { type: String, required: true }, confirmLabel: { type: String, default: 'Confirmar' }, cancelLabel: { type: String, default: 'Cancelar' }, tone: { type: String, default: 'danger' }, loading: { type: Boolean, default: false } })
const emit = defineEmits(['update:modelValue', 'confirm', 'cancel'])
const iconTone = computed(() => ({ danger: 'bg-rose-50 text-rose-700', warning: 'bg-amber-50 text-amber-800', primary: 'bg-brand-50 text-brand-700' }[props.tone]))
const onClose = value => { if (!props.loading) { emit('update:modelValue', value); if (!value) emit('cancel') } }
const cancel = () => onClose(false)
</script>
