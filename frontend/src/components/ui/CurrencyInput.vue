<template>
  <div class="relative w-full">
    <span aria-hidden="true" :class="prefixClasses">R$</span>
    <input
      ref="inputRef"
      type="text"
      inputmode="numeric"
      autocomplete="off"
      :id="id"
      :name="name"
      :placeholder="placeholder"
      :disabled="disabled"
      :readonly="readonly"
      :required="required"
      :aria-label="ariaLabel"
      :aria-describedby="ariaDescribedby"
      :aria-invalid="isInvalid ? 'true' : undefined"
      :class="inputClasses"
      @input="handleInput"
      @paste="handlePaste"
      @keydown="handleKeydown"
      @blur="handleBlur"
      @focus="handleFocus"
    />
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from "vue"
import { formatCurrencyInput, parseCurrencyDigits, parseCurrencyInput } from "../../utils/masks"

const props = defineProps({
  modelValue: { type: [Number, String], default: null },
  id: { type: String, default: undefined },
  name: { type: String, default: undefined },
  placeholder: { type: String, default: "0,00" },
  min: { type: Number, default: undefined },
  max: { type: Number, default: undefined },
  allowZero: { type: Boolean, default: true },
  allowNegative: { type: Boolean, default: false },
  nullable: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
  readonly: { type: Boolean, default: false },
  required: { type: Boolean, default: false },
  size: { type: String, default: "md" },
  align: { type: String, default: undefined },
  invalid: { type: Boolean, default: false },
  ariaInvalid: { type: [Boolean, String], default: undefined },
  ariaLabel: { type: String, default: undefined },
  ariaDescribedby: { type: String, default: undefined },
  maxDigits: { type: Number, default: 14 },
})

const emit = defineEmits(["update:modelValue", "blur", "focus"])

const inputRef = ref(null)
let pendingNegative = false

const sizeVariants = {
  md: {
    input: "rounded-xl py-2 pl-9 pr-3 text-sm font-semibold",
    prefix: "left-3 text-xs font-semibold",
  },
  sm: {
    input: "rounded-lg py-1.5 pl-8 pr-2.5 text-xs font-bold",
    prefix: "left-2.5 text-[11px] font-medium",
  },
  xs: {
    input: "rounded-lg py-1 pl-7 pr-2 text-xs font-semibold",
    prefix: "left-2 text-[10px] font-medium",
  },
}

const alignClasses = {
  left: "text-left",
  right: "text-right",
  center: "text-center",
}

const currentSize = computed(() => sizeVariants[props.size] || sizeVariants.md)

const effectiveAlign = computed(() => {
  if (props.align) return props.align
  return props.size === "md" ? "left" : "right"
})

const isInvalid = computed(
  () => Boolean(props.invalid || props.ariaInvalid === true || props.ariaInvalid === "true"),
)

const inputClasses = computed(() => [
  "block w-full border tabular-nums-money placeholder:text-ink-subtle transition-colors focus-visible:outline focus-visible:outline-2",
  currentSize.value.input,
  alignClasses[effectiveAlign.value] || alignClasses.left,
  isInvalid.value
    ? "border-rose-400 bg-white text-ink-primary focus-visible:border-rose-500 focus-visible:outline-rose-600"
    : "border-surface-border bg-white text-ink-primary hover:border-slate-300 focus-visible:border-brand-600 focus-visible:outline-brand-600",
  "disabled:cursor-not-allowed disabled:border-surface-border disabled:bg-surface-subtle disabled:text-ink-muted",
  "read-only:cursor-default read-only:border-surface-border read-only:bg-surface-subtle read-only:text-ink-body",
])

const prefixClasses = computed(() => [
  "pointer-events-none select-none absolute top-1/2 -translate-y-1/2",
  currentSize.value.prefix,
  isInvalid.value ? "text-rose-700" : props.disabled ? "text-ink-subtle" : "text-ink-muted",
])

function formatOptions() {
  return { allowNegative: props.allowNegative, nullable: props.nullable }
}

function parseOptions() {
  return {
    allowNegative: props.allowNegative,
    nullable: props.nullable,
    maxDigits: props.maxDigits,
  }
}

const currentNumeric = ref(parseCurrencyInput(props.modelValue, parseOptions()))

function writeDisplay(value) {
  if (inputRef.value) {
    inputRef.value.value = formatCurrencyInput(value, formatOptions())
  }
}

function applyValidity() {
  const el = inputRef.value
  if (!el) return

  const val = currentNumeric.value
  let message = ""

  if (!props.disabled && !props.readonly) {
    if (props.required && (val === null || val === undefined)) {
      message = "Informe um valor."
    } else if (!props.allowZero && val === 0) {
      message = "O valor deve ser maior que zero."
    } else if (props.min !== undefined && val !== null && val < props.min) {
      message = `O valor mínimo é R$ ${formatCurrencyInput(props.min, { allowNegative: true })}.`
    } else if (props.max !== undefined && val !== null && val > props.max) {
      message = `O valor máximo é R$ ${formatCurrencyInput(props.max, { allowNegative: true })}.`
    }
  }

  el.setCustomValidity(message)
}

function syncFromModel(resetPending = false) {
  const parsed = parseCurrencyInput(props.modelValue, parseOptions())
  if (resetPending || parsed !== currentNumeric.value) pendingNegative = false
  currentNumeric.value = parsed
  writeDisplay(parsed)
}

function emitValue(next) {
  currentNumeric.value = next
  writeDisplay(next)
  emit("update:modelValue", next)
  applyValidity()
}

function commitValue(next) {
  if (next === currentNumeric.value) {
    writeDisplay(next)
    applyValidity()
    return
  }
  emitValue(next)
}

function moveCaretToEnd() {
  const el = inputRef.value
  if (!el || typeof el.setSelectionRange !== "function") return
  if (typeof document !== "undefined" && document.activeElement === el) {
    try {
      const end = el.value.length
      el.setSelectionRange(end, end)
    } catch {
      // Alguns tipos de input não suportam seleção de texto.
    }
  }
}

function handleInput(event) {
  if (props.readonly || props.disabled) return

  let parsed = parseCurrencyDigits(event.target.value, parseOptions())

  if (parsed === null) {
    pendingNegative = false
  } else if (pendingNegative && parsed > 0) {
    parsed = -parsed
    pendingNegative = false
  } else if (parsed !== 0) {
    pendingNegative = false
  }

  emitValue(parsed)
  moveCaretToEnd()
}

function handlePaste(event) {
  if (props.readonly || props.disabled) return

  event.preventDefault()
  const pasted = event.clipboardData?.getData("text") || ""
  if (!/\d/.test(pasted)) return

  const parsed = parseCurrencyInput(pasted, parseOptions())
  if (parsed === null) return

  pendingNegative = false
  emitValue(parsed)
  moveCaretToEnd()
}

function handleKeydown(event) {
  if (!props.allowNegative || props.readonly || props.disabled) return
  if (event.key !== "-" && event.key !== "+") return

  event.preventDefault()
  const val = currentNumeric.value

  if (event.key === "-") {
    pendingNegative = true
    if (val !== null && val !== 0 && val > 0) {
      commitValue(-Math.abs(val))
    }
  } else {
    pendingNegative = false
    if (val !== null && val < 0) {
      commitValue(Math.abs(val))
    }
  }
}

function handleBlur(event) {
  emit("blur", event)
}

function handleFocus(event) {
  emit("focus", event)
}

watch(
  () => props.modelValue,
  () => {
    syncFromModel(false)
    applyValidity()
  },
)

watch(
  () => [props.allowNegative, props.nullable, props.maxDigits],
  () => {
    syncFromModel(true)
    applyValidity()
  },
)

watch(
  () => [props.min, props.max, props.required, props.allowZero, props.disabled, props.readonly],
  () => {
    applyValidity()
  },
)

onMounted(() => {
  syncFromModel(true)
  applyValidity()
})
</script>
