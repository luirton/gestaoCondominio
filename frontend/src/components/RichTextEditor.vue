<template>
  <div
    class="rounded-xl border border-slate-300 bg-white overflow-hidden transition focus-within:ring-2 focus-within:ring-indigo-500 focus-within:border-indigo-500"
    :class="{ 'opacity-60 pointer-events-none bg-slate-100': disabled }"
  >
    <!-- Barra de Ferramentas -->
    <div class="flex flex-wrap items-center gap-1 px-2.5 py-1.5 bg-slate-50 border-b border-slate-200 text-slate-700">
      <!-- Estilo Básico: Negrito, Itálico, Sublinhado, Tachado -->
      <button
        type="button"
        @mousedown.prevent="exec('bold')"
        :class="activeFormats.bold ? 'bg-indigo-100 text-indigo-700 border-indigo-300' : 'hover:bg-slate-200/70 border-transparent'"
        class="w-7 h-7 rounded-lg border flex items-center justify-center font-bold text-xs transition cursor-pointer"
        title="Negrito (Ctrl+B)"
      >
        B
      </button>
      <button
        type="button"
        @mousedown.prevent="exec('italic')"
        :class="activeFormats.italic ? 'bg-indigo-100 text-indigo-700 border-indigo-300' : 'hover:bg-slate-200/70 border-transparent'"
        class="w-7 h-7 rounded-lg border flex items-center justify-center italic font-serif text-xs transition cursor-pointer"
        title="Itálico (Ctrl+I)"
      >
        I
      </button>
      <button
        type="button"
        @mousedown.prevent="exec('underline')"
        :class="activeFormats.underline ? 'bg-indigo-100 text-indigo-700 border-indigo-300' : 'hover:bg-slate-200/70 border-transparent'"
        class="w-7 h-7 rounded-lg border flex items-center justify-center underline text-xs font-semibold transition cursor-pointer"
        title="Sublinhado (Ctrl+U)"
      >
        S
      </button>
      <button
        type="button"
        @mousedown.prevent="exec('strikeThrough')"
        :class="activeFormats.strikeThrough ? 'bg-indigo-100 text-indigo-700 border-indigo-300' : 'hover:bg-slate-200/70 border-transparent'"
        class="w-7 h-7 rounded-lg border flex items-center justify-center line-through text-xs font-semibold transition cursor-pointer"
        title="Tachado"
      >
        ab
      </button>

      <span class="h-4 w-px bg-slate-300 mx-1"></span>

      <!-- Tamanho da Fonte -->
      <select
        @change="onFontSizeChange($event)"
        class="text-[11px] font-semibold bg-white border border-slate-200 rounded-lg px-1.5 py-1 text-slate-700 focus:outline-none hover:border-slate-300 cursor-pointer"
        title="Tamanho do texto"
      >
        <option value="">Tamanho</option>
        <option value="2">Pequeno</option>
        <option value="3">Normal</option>
        <option value="4">Médio</option>
        <option value="5">Grande</option>
      </select>

      <!-- Cor do Texto -->
      <div class="relative flex items-center" title="Cor do texto">
        <label class="w-7 h-7 rounded-lg hover:bg-slate-200/70 flex flex-col items-center justify-center cursor-pointer">
          <span class="text-[11px] font-extrabold leading-none">A</span>
          <span class="w-4 h-1 rounded-full mt-0.5" :style="{ backgroundColor: selectedColor }"></span>
          <input
            type="color"
            v-model="selectedColor"
            @input="exec('foreColor', selectedColor)"
            class="sr-only"
          />
        </label>
      </div>

      <!-- Destaque / Marca-texto -->
      <button
        type="button"
        @mousedown.prevent="toggleHighlight"
        class="w-7 h-7 rounded-lg hover:bg-slate-200/70 flex items-center justify-center text-xs transition cursor-pointer"
        title="Destacar texto (Marca-texto amarelo)"
      >
        <span class="px-1 py-0.2 bg-amber-200 text-slate-900 font-bold rounded text-[10px]">ab</span>
      </button>

      <span class="h-4 w-px bg-slate-300 mx-1"></span>

      <!-- Listas -->
      <button
        type="button"
        @mousedown.prevent="exec('insertUnorderedList')"
        :class="activeFormats.insertUnorderedList ? 'bg-indigo-100 text-indigo-700 border-indigo-300' : 'hover:bg-slate-200/70 border-transparent'"
        class="w-7 h-7 rounded-lg border flex items-center justify-center transition cursor-pointer"
        title="Lista com marcadores"
      >
        <svg class="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16M4 18h16" />
        </svg>
      </button>
      <button
        type="button"
        @mousedown.prevent="exec('insertOrderedList')"
        :class="activeFormats.insertOrderedList ? 'bg-indigo-100 text-indigo-700 border-indigo-300' : 'hover:bg-slate-200/70 border-transparent'"
        class="w-7 h-7 rounded-lg border flex items-center justify-center text-[11px] font-bold transition cursor-pointer"
        title="Lista numerada"
      >
        1.
      </button>

      <span class="h-4 w-px bg-slate-300 mx-1"></span>

      <!-- Alinhamento -->
      <button
        type="button"
        @mousedown.prevent="exec('justifyLeft')"
        class="w-7 h-7 rounded-lg hover:bg-slate-200/70 flex items-center justify-center transition cursor-pointer"
        title="Alinhar à esquerda"
      >
        <svg class="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h10M4 18h14" />
        </svg>
      </button>
      <button
        type="button"
        @mousedown.prevent="exec('justifyCenter')"
        class="w-7 h-7 rounded-lg hover:bg-slate-200/70 flex items-center justify-center transition cursor-pointer"
        title="Centralizar"
      >
        <svg class="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M7 12h10M5 18h14" />
        </svg>
      </button>

      <span class="h-4 w-px bg-slate-300 mx-1"></span>

      <!-- Inserir Link e Limpar Formatação -->
      <button
        type="button"
        @mousedown.prevent="insertLink"
        class="w-7 h-7 rounded-lg hover:bg-slate-200/70 flex items-center justify-center transition cursor-pointer"
        title="Inserir link"
      >
        <svg class="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1" />
        </svg>
      </button>
      <button
        type="button"
        @mousedown.prevent="clearFormat"
        class="w-7 h-7 rounded-lg hover:bg-slate-200/70 text-slate-500 hover:text-rose-600 flex items-center justify-center transition cursor-pointer"
        title="Limpar formatação"
      >
        <svg class="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
        </svg>
      </button>
    </div>

    <!-- Área Editável -->
    <div
      ref="editorEl"
      :contenteditable="!disabled"
      @input="onInput"
      @paste.prevent="onPaste"
      @keyup="refreshActiveFormats"
      @mouseup="refreshActiveFormats"
      @blur="onInput"
      :data-placeholder="placeholder"
      class="rich-editor-content px-3.5 py-2.5 text-xs text-slate-800 leading-relaxed min-h-[150px] max-h-[280px] overflow-y-auto focus:outline-none"
    ></div>
  </div>
</template>

<script setup>
import { ref, watch, onMounted } from "vue"
import { sanitizeRichHtml } from "@/utils/sanitizeHtml"

const props = defineProps({
  modelValue: {
    type: String,
    default: "",
  },
  placeholder: {
    type: String,
    default: "Digite e formate sua mensagem...",
  },
  disabled: {
    type: Boolean,
    default: false,
  },
})

const emit = defineEmits(["update:modelValue", "update:plainText"])

const editorEl = ref(null)
const selectedColor = ref("#1e293b")
const highlighted = ref(false)
const activeFormats = ref({
  bold: false,
  italic: false,
  underline: false,
  strikeThrough: false,
  insertUnorderedList: false,
  insertOrderedList: false,
})

function setEditorHtml(html) {
  if (!editorEl.value) return
  const clean = sanitizeRichHtml(html)
  if (editorEl.value.innerHTML !== clean) {
    editorEl.value.innerHTML = clean
  }
}

onMounted(() => {
  setEditorHtml(props.modelValue)
  emitPlainText()
})

watch(
  () => props.modelValue,
  (newVal) => {
    if (!editorEl.value) return
    setEditorHtml(newVal)
    emitPlainText()
  }
)

function emitPlainText() {
  if (!editorEl.value) return
  const plain = (editorEl.value.innerText || "").trim()
  emit("update:plainText", plain)
}

function onInput() {
  if (!editorEl.value) return
  const html = sanitizeRichHtml(editorEl.value.innerHTML)
  if (editorEl.value.innerHTML !== html) editorEl.value.innerHTML = html
  emit("update:modelValue", html)
  emitPlainText()
  refreshActiveFormats()
}

function onPaste(event) {
  if (props.disabled || !editorEl.value) return
  const clipboard = event.clipboardData
  const html = clipboard?.getData("text/html")
  const plainText = clipboard?.getData("text/plain") || ""
  const candidate = html || plainText.replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[char])
  const clean = sanitizeRichHtml(candidate)
  const selection = window.getSelection()
  if (!selection || selection.rangeCount === 0) {
    editorEl.value.insertAdjacentHTML("beforeend", clean)
  } else {
    const range = selection.getRangeAt(0)
    range.deleteContents()
    const fragment = range.createContextualFragment(clean)
    const lastNode = fragment.lastChild
    range.insertNode(fragment)
    if (lastNode) {
      range.setStartAfter(lastNode)
      range.collapse(true)
      selection.removeAllRanges()
      selection.addRange(range)
    }
  }
  onInput()
}

function exec(command, value = null) {
  if (props.disabled || !editorEl.value) return
  editorEl.value.focus()
  document.execCommand(command, false, value)
  onInput()
}

function onFontSizeChange(event) {
  const val = event.target.value
  if (val) {
    exec("fontSize", val)
    event.target.value = ""
  }
}

function toggleHighlight() {
  highlighted.value = !highlighted.value
  exec("hiliteColor", highlighted.value ? "#fef08a" : "transparent")
}

function insertLink() {
  if (props.disabled) return
  const url = window.prompt("Informe o endereço do link (ex: https://...):", "https://")
  if (url && url.trim() && url.trim() !== "https://") {
    exec("createLink", url.trim())
  }
}

function clearFormat() {
  exec("removeFormat")
  exec("hiliteColor", "transparent")
}

function refreshActiveFormats() {
  try {
    activeFormats.value = {
      bold: document.queryCommandState("bold"),
      italic: document.queryCommandState("italic"),
      underline: document.queryCommandState("underline"),
      strikeThrough: document.queryCommandState("strikeThrough"),
      insertUnorderedList: document.queryCommandState("insertUnorderedList"),
      insertOrderedList: document.queryCommandState("insertOrderedList"),
    }
  } catch {
    // Ignora caso não haja seleção ativa
  }
}
</script>

<style scoped>
.rich-editor-content:empty::before {
  content: attr(data-placeholder);
  color: #94a3b8;
  pointer-events: none;
}

.rich-editor-content :deep(p) {
  margin-bottom: 0.5rem;
}

.rich-editor-content :deep(p:last-child) {
  margin-bottom: 0;
}

.rich-editor-content :deep(ul) {
  list-style-type: disc;
  padding-left: 1.25rem;
  margin: 0.4rem 0;
}

.rich-editor-content :deep(ol) {
  list-style-type: decimal;
  padding-left: 1.25rem;
  margin: 0.4rem 0;
}

.rich-editor-content :deep(a) {
  color: #2563eb;
  text-decoration: underline;
}
</style>
