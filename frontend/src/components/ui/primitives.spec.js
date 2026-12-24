// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from "vitest"
import { createApp, defineComponent, h, nextTick, ref } from "vue"
import BaseModal from "./BaseModal.vue"
import BaseButton from "./BaseButton.vue"
import ConfirmDialog from "./ConfirmDialog.vue"
import FormField from "./FormField.vue"
import PageHeader from "./PageHeader.vue"
import UnidadeDetalheModal from "../inadimplencia/UnidadeDetalheModal.vue"

const apps = []

function mount(Component, props = {}, slots = {}) {
  const container = document.createElement("div")
  document.body.appendChild(container)
  const app = createApp({ render: () => h(Component, props, slots) })
  app.mount(container)
  apps.push({ app, container })
  return { app, container }
}

function findButtonByText(text) {
  return [...document.querySelectorAll("button")].find(
    (button) => button.textContent.trim() === text
  )
}

function normalizarTexto(valor) {
  return String(valor ?? "")
    .replace(/\u00a0/g, " ")
    .replace(/\s+/g, " ")
    .trim()
}

function dispatchEscape() {
  const event = new KeyboardEvent("keydown", {
    key: "Escape",
    bubbles: true,
    cancelable: true,
  })
  window.dispatchEvent(event)
  return event
}

afterEach(() => {
  while (apps.length) {
    const { app, container } = apps.pop()
    app.unmount()
    container.remove()
  }
  document.body.innerHTML = ""
})

describe("BaseModal.vue", () => {
  function mountBaseModal({ open: initialOpen = true, ...props } = {}) {
    const open = ref(initialOpen)
    const onUpdate = vi.fn((value) => {
      open.value = value
    })
    const onClose = vi.fn()
    const Wrapper = defineComponent({
      setup() {
        return () =>
          h(BaseModal, {
            modelValue: open.value,
            title: "Título do modal",
            "onUpdate:modelValue": onUpdate,
            onClose,
            ...props,
          })
      },
    })
    return { ...mount(Wrapper), open, onUpdate, onClose }
  }

  it("não renderiza o diálogo quando modelValue é false e o exibe ao abrir", async () => {
    const { open } = mountBaseModal({ open: false })
    await nextTick()

    expect(document.querySelector('[role="dialog"]')).toBeNull()

    open.value = true
    await nextTick()

    expect(document.querySelector('[role="dialog"]')).not.toBeNull()
  })

  it("renderiza diálogo modal acessível com título vinculado por aria-labelledby", async () => {
    mountBaseModal()
    await nextTick()

    const dialog = document.querySelector('[role="dialog"]')
    const titulo = dialog.querySelector("h2")

    expect(dialog).not.toBeNull()
    expect(dialog.getAttribute("aria-modal")).toBe("true")
    expect(titulo).not.toBeNull()
    expect(titulo.textContent).toBe("Título do modal")
    expect(dialog.getAttribute("aria-labelledby")).toBe(titulo.id)
    expect(dialog.querySelector('button[aria-label="Fechar janela"]')).not.toBeNull()
  })

  it("fecha com Escape emitindo update:modelValue false e close", async () => {
    const { onUpdate, onClose, open } = mountBaseModal()
    await nextTick()

    const event = dispatchEscape()
    await nextTick()

    expect(event.defaultPrevented).toBe(true)
    expect(onUpdate).toHaveBeenCalledTimes(1)
    expect(onUpdate).toHaveBeenCalledWith(false)
    expect(onClose).toHaveBeenCalledTimes(1)
    expect(open.value).toBe(false)
    expect(document.querySelector('[role="dialog"]')).toBeNull()
  })

  it("não fecha com Escape quando persistent é true", async () => {
    const { onUpdate, onClose } = mountBaseModal({ persistent: true })
    await nextTick()

    dispatchEscape()
    await nextTick()

    expect(onUpdate).not.toHaveBeenCalled()
    expect(onClose).not.toHaveBeenCalled()
    expect(document.querySelector('[role="dialog"]')).not.toBeNull()
  })

  it("não fecha pelo botão Fechar nem pelo overlay quando persistent é true", async () => {
    const { onUpdate, onClose } = mountBaseModal({ persistent: true })
    await nextTick()

    const dialog = document.querySelector('[role="dialog"]')
    dialog.querySelector('button[aria-label="Fechar janela"]').click()
    dialog.parentElement.click()
    await nextTick()

    expect(onUpdate).not.toHaveBeenCalled()
    expect(onClose).not.toHaveBeenCalled()
    expect(document.querySelector('[role="dialog"]')).not.toBeNull()
  })

  it("fecha pelo botão Fechar quando não é persistente", async () => {
    const { onUpdate, onClose } = mountBaseModal()
    await nextTick()

    document.querySelector('[role="dialog"] button[aria-label="Fechar janela"]').click()
    await nextTick()

    expect(onUpdate).toHaveBeenCalledWith(false)
    expect(onClose).toHaveBeenCalledTimes(1)
    expect(document.querySelector('[role="dialog"]')).toBeNull()
  })

  it("fecha pelo clique no overlay quando não é persistente", async () => {
    const { onUpdate, onClose } = mountBaseModal()
    await nextTick()

    document.querySelector('[role="dialog"]').parentElement.click()
    await nextTick()

    expect(onUpdate).toHaveBeenCalledWith(false)
    expect(onClose).toHaveBeenCalledTimes(1)
    expect(document.querySelector('[role="dialog"]')).toBeNull()
  })
})

describe("ConfirmDialog.vue", () => {
  function mountConfirm({ open: initialOpen = true, ...props } = {}) {
    const open = ref(initialOpen)
    const onUpdate = vi.fn((value) => {
      open.value = value
    })
    const onConfirm = vi.fn()
    const onCancel = vi.fn()
    const Wrapper = defineComponent({
      setup() {
        return () =>
          h(ConfirmDialog, {
            modelValue: open.value,
            title: "Excluir registro",
            message: "Deseja realmente excluir este registro?",
            "onUpdate:modelValue": onUpdate,
            onConfirm,
            onCancel,
            ...props,
          })
      },
    })
    return { ...mount(Wrapper), open, onUpdate, onConfirm, onCancel }
  }

  it("renderiza título, mensagem e rótulos padrão das ações", async () => {
    mountConfirm({ tone: "danger" })
    await nextTick()

    const dialog = document.querySelector('[role="dialog"]')
    expect(dialog).not.toBeNull()
    expect(dialog.textContent).toContain("Excluir registro")
    expect(dialog.textContent).toContain("Deseja realmente excluir este registro?")
    expect(findButtonByText("Cancelar")).not.toBeUndefined()
    const confirmar = findButtonByText("Confirmar")
    expect(confirmar).not.toBeUndefined()
    expect(confirmar.className).toContain("bg-rose-700")
  })

  it("emite confirm ao clicar no botão de confirmação sem fechar o diálogo", async () => {
    const { onConfirm, onCancel, onUpdate } = mountConfirm()
    await nextTick()

    findButtonByText("Confirmar").click()
    await nextTick()

    expect(onConfirm).toHaveBeenCalledTimes(1)
    expect(onCancel).not.toHaveBeenCalled()
    expect(onUpdate).not.toHaveBeenCalled()
    expect(document.querySelector('[role="dialog"]')).not.toBeNull()
  })

  it("emite cancel e update:modelValue false ao clicar em cancelar", async () => {
    const { onConfirm, onCancel, onUpdate, open } = mountConfirm()
    await nextTick()

    findButtonByText("Cancelar").click()
    await nextTick()

    expect(onCancel).toHaveBeenCalledTimes(1)
    expect(onUpdate).toHaveBeenCalledWith(false)
    expect(onConfirm).not.toHaveBeenCalled()
    expect(open.value).toBe(false)
    expect(document.querySelector('[role="dialog"]')).toBeNull()
  })

  it("emite cancel ao fechar por Escape", async () => {
    const { onCancel, onUpdate } = mountConfirm()
    await nextTick()

    dispatchEscape()
    await nextTick()

    expect(onCancel).toHaveBeenCalledTimes(1)
    expect(onUpdate).toHaveBeenCalledWith(false)
    expect(document.querySelector('[role="dialog"]')).toBeNull()
  })

  it("desabilita ações quando loading é true", async () => {
    const { onConfirm, onCancel, onUpdate } = mountConfirm({ loading: true })
    await nextTick()

    const dialog = document.querySelector('[role="dialog"]')
    const confirmar = findButtonByText("Confirmar")
    const cancelar = findButtonByText("Cancelar")

    expect(confirmar.disabled).toBe(true)
    expect(confirmar.getAttribute("aria-busy")).toBe("true")

    confirmar.click()
    cancelar.click()
    dispatchEscape()
    dialog.querySelector('button[aria-label="Fechar janela"]').click()
    await nextTick()

    expect(onConfirm).not.toHaveBeenCalled()
    expect(onCancel).not.toHaveBeenCalled()
    expect(onUpdate).not.toHaveBeenCalled()
    expect(document.querySelector('[role="dialog"]')).not.toBeNull()
  })
})

describe("FormField.vue", () => {
  function mountFormField(props) {
    let slotState = null
    const Wrapper = defineComponent({
      setup() {
        return () =>
          h(
            FormField,
            props,
            {
              default: (slotProps) => {
                const describedBy = slotProps.describedBy ?? slotProps["described-by"]
                const inputClass = slotProps.inputClass ?? slotProps["input-class"]
                slotState = {
                  id: slotProps.id,
                  describedBy,
                  invalid: slotProps.invalid,
                  inputClass,
                }
                return h("input", {
                  id: slotProps.id,
                  "aria-describedby": describedBy,
                  "aria-invalid": slotProps.invalid ? "true" : undefined,
                  class: inputClass,
                  "data-testid": "campo",
                })
              },
            }
          )
      },
    })
    return { ...mount(Wrapper), get slot() { return slotState } }
  }

  it("vincula label e input pelo id informado e marca campo obrigatório", () => {
    const { container, slot } = mountFormField({
      label: "E-mail",
      id: "email",
      required: true,
    })

    const label = container.querySelector("label")
    const input = container.querySelector('[data-testid="campo"]')

    expect(label.htmlFor).toBe("email")
    expect(input.id).toBe("email")
    expect(slot.id).toBe("email")
    expect(label.textContent).toContain("E-mail")
    expect(label.querySelector("span")?.textContent).toBe("*")
    expect(label.querySelector("span")?.getAttribute("aria-hidden")).toBe("true")
    expect(label.classList.contains("sr-only")).toBe(false)
  })

  it("gera id único de fallback e aplica hideLabel quando não há id explícito", () => {
    const primeiro = mountFormField({ label: "Observações", hideLabel: true })
    const segundo = mountFormField({ label: "Outro campo", hideLabel: true })
    const label = primeiro.container.querySelector("label")
    const input = primeiro.container.querySelector('[data-testid="campo"]')
    const outroInput = segundo.container.querySelector('[data-testid="campo"]')

    expect(input.id).toMatch(/^field-\d+$/)
    expect(label.htmlFor).toBe(input.id)
    expect(primeiro.slot.id).toBe(input.id)
    expect(label.classList.contains("sr-only")).toBe(true)
    expect(label.textContent).not.toContain("*")
    expect(outroInput.id).not.toBe(input.id)
  })

  it("expõe hint e error, combina describedBy e marca invalid com role alert", () => {
    const { container, slot } = mountFormField({
      label: "Senha",
      id: "senha",
      hint: "Mínimo 8 caracteres",
      error: "Campo obrigatório",
      required: true,
    })

    const input = container.querySelector('[data-testid="campo"]')
    const hint = container.querySelector("#senha-hint")
    const erro = container.querySelector('[role="alert"]')

    expect(hint).not.toBeNull()
    expect(hint.textContent).toBe("Mínimo 8 caracteres")
    expect(erro).not.toBeNull()
    expect(erro.id).toBe("senha-error")
    expect(erro.textContent).toBe("Campo obrigatório")
    expect(slot.describedBy).toBe("senha-hint senha-error")
    expect(slot.invalid).toBe(true)
    expect(slot.inputClass).toContain("border-rose-400")
    expect(slot.inputClass).not.toContain("border-surface-border")
    expect(input.getAttribute("aria-describedby")).toBe("senha-hint senha-error")
    expect(input.getAttribute("aria-invalid")).toBe("true")
  })

  it("usa apenas o hint em describedBy e mantém invalid false sem erro", () => {
    const { container, slot } = mountFormField({
      label: "Biografia",
      id: "bio",
      hint: "Conte até 200 caracteres",
    })

    const input = container.querySelector('[data-testid="campo"]')

    expect(slot.describedBy).toBe("bio-hint")
    expect(slot.invalid).toBe(false)
    expect(input.getAttribute("aria-describedby")).toBe("bio-hint")
    expect(input.getAttribute("aria-invalid")).toBeNull()
    expect(container.querySelector("#bio-hint")?.textContent).toBe("Conte até 200 caracteres")
    expect(container.querySelector('[role="alert"]')).toBeNull()
    expect(slot.inputClass).toContain("border-surface-border")
    expect(slot.inputClass).not.toContain("border-rose-400")
  })

  it("usa apenas o error em describedBy quando não há hint", () => {
    const { container, slot } = mountFormField({
      label: "Nome",
      id: "nome",
      error: "Informe o nome",
    })

    const input = container.querySelector('[data-testid="campo"]')
    const erro = container.querySelector('[role="alert"]')

    expect(slot.describedBy).toBe("nome-error")
    expect(slot.invalid).toBe(true)
    expect(input.getAttribute("aria-describedby")).toBe("nome-error")
    expect(container.querySelector("#nome-hint")).toBeNull()
    expect(erro?.id).toBe("nome-error")
    expect(erro?.textContent).toBe("Informe o nome")
    expect(slot.inputClass).toContain("border-rose-400")
  })

  it("não define describedBy quando não há hint nem error", () => {
    const { container, slot } = mountFormField({
      label: "Código",
      id: "codigo",
    })

    const input = container.querySelector('[data-testid="campo"]')

    expect(slot.describedBy).toBeUndefined()
    expect(slot.invalid).toBe(false)
    expect(input.hasAttribute("aria-describedby")).toBe(false)
    expect(container.querySelector('[role="alert"]')).toBeNull()
    expect(container.querySelector("#codigo-hint")).toBeNull()
    expect(slot.inputClass).toContain("border-surface-border")
  })
})

describe("UnidadeDetalheModal.vue", () => {
  function itemBase(overrides = {}) {
    return {
      cota_id: 1,
      item: 1,
      vencimento: "2026-01-10",
      dias_atraso: 10,
      taxa: 100,
      multa: 2,
      juros: 1,
      total: 103,
      observacao: "",
      ...overrides,
    }
  }

  function unidadeBase(overrides = {}) {
    return {
      unidade: { identificador: "Apto 101" },
      responsavel: { nome: "Maria" },
      itens: [],
      ...overrides,
    }
  }

  async function lerRegraJurosMulta() {
    await nextTick()
    const dialog = document.querySelector('[role="dialog"]')
    expect(dialog).not.toBeNull()
    const paragrafo = [...dialog.querySelectorAll("p")].find((p) =>
      p.textContent.includes("Regra de Juros")
    )
    expect(paragrafo).not.toBeUndefined()
    const valores = [...paragrafo.querySelectorAll("b")].map((b) => b.textContent.trim())
    return { dialog, juros: valores[0], multa: valores[1] }
  }

  it("renderiza título, subtítulo e multa PERCENTUAL formatada em porcentagem", async () => {
    mount(UnidadeDetalheModal, {
      modelValue: true,
      unidade: unidadeBase({
        parametro: {
          percentual_juros_dia: 0.0024,
          tipo_multa: "PERCENTUAL",
          valor_multa: 2,
        },
      }),
    })

    const { dialog, juros, multa } = await lerRegraJurosMulta()

    expect(dialog.textContent).toContain("Aviso de Débito em Atraso")
    expect(dialog.textContent).toContain("Apto 101 - Maria")
    expect(juros).toBe("0,24% ao dia")
    expect(multa).toBe("2,00%")
  })

  it("aceita valor PERCENTUAL como string e normaliza para duas casas", async () => {
    mount(UnidadeDetalheModal, {
      modelValue: true,
      unidade: unidadeBase({
        parametro: { tipo_multa: "PERCENTUAL", valor_multa: "2" },
      }),
    })

    const { multa } = await lerRegraJurosMulta()

    expect(multa).toBe("2,00%")
  })

  it("formata multa FIXO em reais", async () => {
    mount(UnidadeDetalheModal, {
      modelValue: true,
      unidade: unidadeBase({
        parametro: { tipo_multa: "FIXO", valor_multa: 50 },
      }),
    })

    const { multa } = await lerRegraJurosMulta()

    expect(normalizarTexto(multa)).toBe("R$ 50,00")
  })

  it("usa R$ 10,00 como fallback quando não há parâmetro de multa", async () => {
    mount(UnidadeDetalheModal, {
      modelValue: true,
      unidade: unidadeBase({ parametro: null, itens: [] }),
    })

    const { juros, multa } = await lerRegraJurosMulta()

    expect(juros).toBe("0,24% ao dia")
    expect(normalizarTexto(multa)).toBe("R$ 10,00")
  })

  it("usa R$ 10,00 como fallback quando o percentual de multa é inválido", async () => {
    mount(UnidadeDetalheModal, {
      modelValue: true,
      unidade: unidadeBase({
        parametro: { tipo_multa: "PERCENTUAL", valor_multa: "abc" },
      }),
    })

    const { multa } = await lerRegraJurosMulta()

    expect(normalizarTexto(multa)).toBe("R$ 10,00")
  })

  it("lê a multa via parametro_utilizado do primeiro item quando a unidade não tem parâmetro", async () => {
    mount(UnidadeDetalheModal, {
      modelValue: true,
      unidade: unidadeBase({
        itens: [
          itemBase({
            cota_id: 11,
            item: 1,
            parametro_utilizado: { tipo_multa: "PERCENTUAL", valor_multa: 2 },
          }),
          itemBase({
            cota_id: 12,
            item: 2,
            parametro_utilizado: { tipo_multa: "FIXO", valor_multa: 99 },
          }),
        ],
      }),
    })

    const { multa } = await lerRegraJurosMulta()

    expect(multa).toBe("2,00%")
  })

  it("prioriza o parâmetro da unidade sobre o parametro_utilizado do item", async () => {
    mount(UnidadeDetalheModal, {
      modelValue: true,
      unidade: unidadeBase({
        parametro: { tipo_multa: "FIXO", valor_multa: 30 },
        itens: [
          itemBase({
            parametro_utilizado: { tipo_multa: "PERCENTUAL", valor_multa: 2 },
          }),
        ],
      }),
    })

    const { multa } = await lerRegraJurosMulta()

    expect(normalizarTexto(multa)).toBe("R$ 30,00")
  })

  it("consulta parametro_utilizado FIXO do item quando o parâmetro da unidade não traz valor_multa", async () => {
    mount(UnidadeDetalheModal, {
      modelValue: true,
      unidade: unidadeBase({
        parametro: { percentual_juros_dia: 0.001, tipo_multa: "FIXO" },
        itens: [
          itemBase({
            parametro_utilizado: { tipo_multa: "FIXO", valor_multa: 25 },
          }),
        ],
      }),
    })

    const { juros, multa } = await lerRegraJurosMulta()

    expect(juros).toBe("0,10% ao dia")
    expect(normalizarTexto(multa)).toBe("R$ 25,00")
  })
})

describe("PageHeader.vue - banner azul padrão", () => {
  it("renderiza o banner azul com um único h1, eyebrow, subtítulo, badge e ações", () => {
    const { container } = mount(
      PageHeader,
      {
        title: "Título da página",
        subtitle: "Subtítulo da página",
        eyebrow: "Área do Morador",
      },
      {
        badge: () => h("span", { class: "badge-teste" }, "Badge"),
        actions: () => h("button", { type: "button" }, "Ação"),
      }
    )

    const section = container.querySelector("section")
    expect(section.className).toContain("from-shell-900")
    expect(section.className).toContain("via-brand-800")
    expect(section.className).toContain("to-brand-600")
    expect(section.className).toContain("text-white")
    expect(section.className).toContain("rounded-2xl")

    const titulos = container.querySelectorAll("h1")
    expect(titulos).toHaveLength(1)
    expect(titulos[0].textContent).toBe("Título da página")
    expect(titulos[0].className).toContain("break-words")

    const eyebrow = [...container.querySelectorAll("p")].find(
      (p) => p.textContent === "Área do Morador"
    )
    const subtitle = [...container.querySelectorAll("p")].find(
      (p) => p.textContent === "Subtítulo da página"
    )
    expect(eyebrow.className).toContain("text-blue-50")
    expect(subtitle.className).toContain("text-blue-50")
    expect(container.innerHTML).not.toContain("text-white/80")
    expect(container.innerHTML).not.toContain("opacity-80")

    expect(container.querySelector(".badge-teste")).not.toBeNull()
    expect(findButtonByText("Ação")).toBeDefined()
  })

  it("não renderiza eyebrow, subtítulo, badge ou ações quando ausentes", () => {
    const { container } = mount(PageHeader, { title: "Só título" })

    expect(container.querySelectorAll("h1")).toHaveLength(1)
    expect(container.querySelectorAll("h1")[0].textContent).toBe("Só título")
    expect(container.querySelectorAll("p")).toHaveLength(0)
    expect(container.querySelectorAll("button")).toHaveLength(0)
  })
})

describe("BaseButton.vue - variantes do banner e foco por variante", () => {
  it("aplica as classes on-banner e on-banner-secondary com foco branco", () => {
    const { container: c1 } = mount(BaseButton, { variant: "on-banner" }, { default: () => "Principal" })
    const principal = c1.querySelector("button")
    expect(principal.className).toContain("bg-white")
    expect(principal.className).toContain("text-brand-800")
    expect(principal.className).toContain("focus-visible:outline-white")
    expect(principal.className).not.toContain("focus-visible:outline-brand-600")

    const { container: c2 } = mount(BaseButton, { variant: "on-banner-secondary" }, { default: () => "Secundário" })
    const secundario = c2.querySelector("button")
    expect(secundario.className).toContain("bg-shell-900/35")
    expect(secundario.className).toContain("text-white")
    expect(secundario.className).toContain("focus-visible:outline-white")
    expect(secundario.className).not.toContain("focus-visible:outline-brand-600")
  })

  it.each(["primary", "secondary", "ghost", "dark", "danger"])(
    "mantém o foco brand-600 na variante %s",
    (variant) => {
      const { container } = mount(BaseButton, { variant }, { default: () => "Botão" })
      const button = container.querySelector("button")
      expect(button.className).toContain("focus-visible:outline-brand-600")
    }
  )
})
