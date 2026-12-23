import { ref } from "vue"

const toasts = ref([])
const timers = new Map()
const remaining = new Map()
const started = new Map()
let nextId = 0
const defaults = { success: 4500, info: 4500, warning: 6500, error: 8000 }

function dismiss(id) {
  clearTimeout(timers.get(id))
  timers.delete(id); remaining.delete(id); started.delete(id)
  toasts.value = toasts.value.filter((toast) => toast.id !== id)
}
function pause(id) {
  if (!timers.has(id)) return
  remaining.set(id, Math.max(0, remaining.get(id) - (Date.now() - started.get(id))))
  clearTimeout(timers.get(id)); timers.delete(id)
}
function resume(id) {
  if (timers.has(id) || !remaining.has(id)) return
  const delay = remaining.get(id)
  if (delay <= 0) return dismiss(id)
  started.set(id, Date.now())
  timers.set(id, setTimeout(() => dismiss(id), delay))
}
function show({ type = 'info', title = '', message = '', duration } = {}) {
  const id = ++nextId
  const actualDuration = duration ?? defaults[type] ?? defaults.info
  while (toasts.value.length >= 4) dismiss(toasts.value[0].id)
  toasts.value.push({ id, type, title, message, duration: actualDuration })
  if (actualDuration > 0) { remaining.set(id, actualDuration); resume(id) }
  return id
}
function clear() { [...toasts.value].forEach(({ id }) => dismiss(id)) }
const shortcut = (type, defaultTitle) => (message, title = defaultTitle, duration) => show({ type, title, message, duration })
export function useToast() {
  return { toasts, show, success: shortcut('success', 'Sucesso'), error: shortcut('error', 'Erro'), warning: shortcut('warning', 'Atenção'), info: shortcut('info', 'Informação'), dismiss, clear, pause, resume }
}
