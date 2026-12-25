// @vitest-environment jsdom
import { afterEach, describe, expect, it } from "vitest"
import { createApp, h, nextTick, reactive, ref } from "vue"
import CurrencyInput from "./CurrencyInput.vue"

const apps = []

function mountCurrencyInput(initialProps = {}) {
  const container = document.createElement("div")
  document.body.appendChild(container)
  const emitted = { update: [], blur: [], focus: [] }
  const state = reactive({ ...initialProps })
  const model = ref(initialProps.modelValue ?? null)

  const app = createApp({
    render() {
      return h(CurrencyInput, {
        ...state,
        modelValue: model.value,
        "onUpdate:modelValue": (value) => {
          emitted.update.push(value)
          model.value = value
        },
        onBlur: (event) => emitted.blur.push(event),
        onFocus: (event) => emitted.focus.push(event),
      })
    },
  })
  app.mount(container)
  apps.push({ app, container })

  return {
    container,
    emitted,
    model,
    state,
    input: () => container.querySelector("input"),
    prefix: () => container.querySelector('span[aria-hidden="true"]'),
  }
}

async function flush() {
  await nextTick()
  await nextTick()
}

async function typeInto(input, value) {
  input.focus()
  input.value = value
  input.dispatchEvent(new Event("input", { bubbles: true }))
  await flush()
}

async function pasteInto(input, text) {
  const event = new Event("paste", { bubbles: true, cancelable: true })
  Object.defineProperty(event, "clipboardData", { value: { getData: () => text } })
  input.dispatchEvent(event)
  await flush()
  return event
}

async function pressKey(input, key) {
  const event = new KeyboardEvent("keydown", { key, bubbles: true, cancelable: true })
  input.dispatchEvent(event)
  await flush()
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

describe("CurrencyInput.vue — renderização e atributos", () => {
  it("renderiza o prefixo R$, o input e o valor inicial formatado", async () => {
    const { input, prefix, container } = mountCurrencyInput({ modelValue: 1234.5 })
    await flush()

    expect(container.querySelector("div").className).toContain("relative w-full")
    expect(prefix().textContent).toBe("R$")
    expect(prefix().getAttribute("aria-hidden")).toBe("true")
    expect(input().value).toBe("1.234,50")
    expect(input().type).toBe("text")
    expect(input().getAttribute("inputmode")).toBe("numeric")
    expect(input().getAttribute("autocomplete")).toBe("off")
    expect(input().getAttribute("placeholder")).toBe("0,00")
  })

  it("mostra 0,00 quando o valor é nulo sem nullable e fica vazio com nullable", async () => {
    const a = mountCurrencyInput({ modelValue: null })
    const b = mountCurrencyInput({ modelValue: null, nullable: true })
    await flush()

    expect(a.input().value).toBe("0,00")
    expect(b.input().value).toBe("")
  })

  it("aceita valor inicial em string e formatos variados", async () => {
    const { input } = mountCurrencyInput({ modelValue: "R$ 1.250,5" })
    await flush()

    expect(input().value).toBe("1.250,50")
  })

  it("sincroniza mudanças externas de modelValue", async () => {
    const { input, model } = mountCurrencyInput({ modelValue: 10 })
    await flush()
    expect(input().value).toBe("10,00")

    model.value = 250.5
    await flush()
    expect(input().value).toBe("250,50")

    model.value = "380"
    await flush()
    expect(input().value).toBe("380,00")
  })

  it("repassa id, name, placeholder, aria-label e aria-describedby", async () => {
    const { input } = mountCurrencyInput({
      modelValue: 1,
      id: "valor",
      name: "valor",
      placeholder: "Informe o valor",
      ariaLabel: "Valor da cota",
      ariaDescribedby: "valor-error",
    })
    await flush()

    expect(input().id).toBe("valor")
    expect(input().getAttribute("name")).toBe("valor")
    expect(input().getAttribute("placeholder")).toBe("Informe o valor")
    expect(input().getAttribute("aria-label")).toBe("Valor da cota")
    expect(input().getAttribute("aria-describedby")).toBe("valor-error")
  })

  it("emite focus e blur", async () => {
    const { input, emitted } = mountCurrencyInput({ modelValue: 10 })
    await flush()

    input().dispatchEvent(new Event("focus"))
    input().dispatchEvent(new Event("blur"))

    expect(emitted.focus).toHaveLength(1)
    expect(emitted.blur).toHaveLength(1)
  })

  it("define aria-invalid e classes de erro a partir de invalid ou ariaInvalid", async () => {
    const padrao = mountCurrencyInput({ modelValue: 10 })
    const invalido = mountCurrencyInput({ modelValue: 10, invalid: true })
    const ariaString = mountCurrencyInput({ modelValue: 10, ariaInvalid: "true" })
    const ariaBool = mountCurrencyInput({ modelValue: 10, ariaInvalid: true })
    const ariaFalso = mountCurrencyInput({ modelValue: 10, ariaInvalid: "false" })
    await flush()

    expect(padrao.input().getAttribute("aria-invalid")).toBeNull()
    expect(padrao.input().className).toContain("border-surface-border")
    expect(padrao.input().className).toContain("focus-visible:outline-brand-600")
    expect(padrao.prefix().className).toContain("text-ink-muted")

    for (const montado of [invalido, ariaString, ariaBool]) {
      expect(montado.input().getAttribute("aria-invalid")).toBe("true")
      expect(montado.input().className).toContain("border-rose-400")
      expect(montado.input().className).toContain("focus-visible:outline-rose-600")
      expect(montado.input().className).toContain("focus-visible:border-rose-500")
      expect(montado.prefix().className).toContain("text-rose-700")
    }

    expect(ariaFalso.input().getAttribute("aria-invalid")).toBeNull()
    expect(ariaFalso.input().className).toContain("border-surface-border")
  })

  it("aplica classes de tamanho e alinhamento padrão", async () => {
    const md = mountCurrencyInput({ modelValue: 10 })
    const sm = mountCurrencyInput({ modelValue: 10, size: "sm" })
    const xs = mountCurrencyInput({ modelValue: 10, size: "xs" })
    await flush()

    for (const cls of [
      "block",
      "w-full",
      "rounded-xl",
      "border",
      "py-2",
      "pl-9",
      "pr-3",
      "text-sm",
      "font-semibold",
      "tabular-nums-money",
      "transition-colors",
      "text-left",
    ]) {
      expect(md.input().className).toContain(cls)
    }
    for (const cls of ["absolute", "top-1/2", "-translate-y-1/2", "pointer-events-none", "select-none", "left-3", "text-xs", "font-semibold"]) {
      expect(md.prefix().className).toContain(cls)
    }

    for (const cls of ["rounded-lg", "py-1.5", "pl-8", "pr-2.5", "text-xs", "font-bold", "text-right"]) {
      expect(sm.input().className).toContain(cls)
    }
    for (const cls of ["left-2.5", "text-[11px]", "font-medium"]) {
      expect(sm.prefix().className).toContain(cls)
    }

    for (const cls of ["rounded-lg", "py-1", "pl-7", "pr-2", "text-xs", "font-semibold", "text-right"]) {
      expect(xs.input().className).toContain(cls)
    }
    for (const cls of ["left-2", "text-[10px]", "font-medium"]) {
      expect(xs.prefix().className).toContain(cls)
    }
  })

  it("permite sobrescrever o alinhamento via prop align", async () => {
    const mdDireita = mountCurrencyInput({ modelValue: 10, align: "right" })
    const smEsquerda = mountCurrencyInput({ modelValue: 10, size: "sm", align: "left" })
    await flush()

    expect(mdDireita.input().className).toContain("text-right")
    expect(mdDireita.input().className).not.toContain("text-left")
    expect(smEsquerda.input().className).toContain("text-left")
    expect(smEsquerda.input().className).not.toContain("text-right")
  })

  it("aplica classes e atributos de disabled e readonly", async () => {
    const desabilitado = mountCurrencyInput({ modelValue: 10, disabled: true })
    const somenteLeitura = mountCurrencyInput({ modelValue: 10, readonly: true })
    await flush()

    expect(desabilitado.input().disabled).toBe(true)
    expect(desabilitado.input().className).toContain("disabled:cursor-not-allowed")
    expect(desabilitado.input().className).toContain("disabled:bg-surface-subtle")
    expect(desabilitado.input().className).toContain("disabled:text-ink-muted")
    expect(desabilitado.prefix().className).toContain("text-ink-subtle")

    expect(somenteLeitura.input().readOnly).toBe(true)
    expect(somenteLeitura.input().className).toContain("read-only:cursor-default")
    expect(somenteLeitura.input().className).toContain("read-only:bg-surface-subtle")
    expect(somenteLeitura.input().className).toContain("read-only:text-ink-body")
    expect(somenteLeitura.prefix().className).toContain("text-ink-muted")
  })
})

describe("CurrencyInput.vue — digitação, colagem e limpeza", () => {
  it("digita progressivamente no estilo caixa eletrônico (1 -> 0,01 -> 150,00)", async () => {
    const { input, model, emitted } = mountCurrencyInput({ modelValue: 0 })
    await flush()

    await typeInto(input(), "1")
    expect(input().value).toBe("0,01")
    expect(model.value).toBe(0.01)

    await typeInto(input(), `${input().value}5`)
    expect(input().value).toBe("0,15")
    expect(model.value).toBe(0.15)

    await typeInto(input(), `${input().value}0`)
    expect(input().value).toBe("1,50")
    expect(model.value).toBe(1.5)

    await typeInto(input(), `${input().value}0`)
    expect(input().value).toBe("15,00")
    expect(model.value).toBe(15)

    await typeInto(input(), `${input().value}0`)
    expect(input().value).toBe("150,00")
    expect(model.value).toBe(150)

    expect(emitted.update).toEqual([0.01, 0.15, 1.5, 15, 150])
  })

  it("trata o valor digitado como dígitos crus quando o input recebe 15000", async () => {
    const { input, model } = mountCurrencyInput({ modelValue: 0 })
    await flush()

    await typeInto(input(), "15000")
    expect(input().value).toBe("150,00")
    expect(model.value).toBe(150)
  })

  it("limpa para null/vazio com nullable e aceita nova digitação", async () => {
    const { input, model, emitted } = mountCurrencyInput({ modelValue: 12.34, nullable: true })
    await flush()
    expect(input().value).toBe("12,34")

    await typeInto(input(), "12,3")
    expect(input().value).toBe("1,23")
    expect(model.value).toBe(1.23)

    await typeInto(input(), "1,2")
    expect(input().value).toBe("0,12")
    expect(model.value).toBe(0.12)

    await typeInto(input(), "")
    expect(input().value).toBe("")
    expect(model.value).toBeNull()
    expect(emitted.update.at(-1)).toBeNull()

    await typeInto(input(), "5")
    expect(input().value).toBe("0,05")
    expect(model.value).toBe(0.05)
  })

  it("limpa para 0,00 com nullable false", async () => {
    const { input, model, emitted } = mountCurrencyInput({ modelValue: 12.34 })
    await flush()

    await typeInto(input(), "")
    expect(input().value).toBe("0,00")
    expect(model.value).toBe(0)
    expect(emitted.update.at(-1)).toBe(0)

    await typeInto(input(), "0")
    expect(input().value).toBe("0,00")
    expect(model.value).toBe(0)
  })

  it("colagem: interpreta valores completos e ignora texto inválido", async () => {
    const { input, model, emitted } = mountCurrencyInput({ modelValue: 0 })
    await flush()

    let event = await pasteInto(input(), "1.250,50")
    expect(event.defaultPrevented).toBe(true)
    expect(input().value).toBe("1.250,50")
    expect(model.value).toBe(1250.5)

    event = await pasteInto(input(), "380.50")
    expect(input().value).toBe("380,50")
    expect(model.value).toBe(380.5)

    event = await pasteInto(input(), "R$ 380")
    expect(input().value).toBe("380,00")
    expect(model.value).toBe(380)

    event = await pasteInto(input(), "1.200")
    expect(input().value).toBe("1.200,00")
    expect(model.value).toBe(1200)

    await pasteInto(input(), "1.234,56")
    expect(input().value).toBe("1.234,56")
    expect(model.value).toBe(1234.56)

    await pasteInto(input(), "1,234.56")
    expect(input().value).toBe("1.234,56")
    expect(model.value).toBe(1234.56)

    const totalUpdates = emitted.update.length
    event = await pasteInto(input(), "texto inválido")
    expect(event.defaultPrevented).toBe(true)
    expect(input().value).toBe("1.234,56")
    expect(model.value).toBe(1234.56)

    await pasteInto(input(), "")
    expect(input().value).toBe("1.234,56")
    expect(model.value).toBe(1234.56)

    await pasteInto(input(), "-")
    expect(input().value).toBe("1.234,56")
    expect(model.value).toBe(1234.56)
    expect(emitted.update).toHaveLength(totalUpdates)
  })

  it("ignora o sinal negativo na digitação e nas teclas quando allowNegative é false", async () => {
    const { input, model, emitted } = mountCurrencyInput({ modelValue: 0 })
    await flush()

    await typeInto(input(), "-50,25")
    expect(input().value).toBe("50,25")
    expect(model.value).toBe(50.25)

    const menos = await pressKey(input(), "-")
    expect(menos.defaultPrevented).toBe(false)

    const mais = await pressKey(input(), "+")
    expect(mais.defaultPrevented).toBe(false)

    expect(input().value).toBe("50,25")
    expect(model.value).toBe(50.25)
    expect(emitted.update).toEqual([50.25])
  })

  it("alterna o sinal com as teclas - e + quando allowNegative é true", async () => {
    const { input, model } = mountCurrencyInput({ modelValue: 50.25, allowNegative: true })
    await flush()

    const menos = await pressKey(input(), "-")
    expect(menos.defaultPrevented).toBe(true)
    expect(input().value).toBe("-50,25")
    expect(model.value).toBe(-50.25)

    const mais = await pressKey(input(), "+")
    expect(mais.defaultPrevented).toBe(true)
    expect(input().value).toBe("50,25")
    expect(model.value).toBe(50.25)
  })

  it("guarda o sinal negativo pendente quando '-' é pressionado antes dos dígitos", async () => {
    const { input, model } = mountCurrencyInput({ modelValue: 0, allowNegative: true })
    await flush()

    const menos = await pressKey(input(), "-")
    expect(menos.defaultPrevented).toBe(true)
    expect(input().value).toBe("0,00")
    expect(model.value).toBe(0)

    await typeInto(input(), `${input().value}0`)
    expect(input().value).toBe("0,00")
    expect(model.value).toBe(0)

    await typeInto(input(), `${input().value}5`)
    expect(input().value).toBe("-0,05")
    expect(model.value).toBe(-0.05)

    await typeInto(input(), `${input().value}0`)
    expect(input().value).toBe("-0,50")
    expect(model.value).toBe(-0.5)

    await typeInto(input(), `${input().value}0`)
    expect(input().value).toBe("-5,00")
    expect(model.value).toBe(-5)
  })

  it("mantém o sinal pendente ao começar do vazio com nullable", async () => {
    const { input, model } = mountCurrencyInput({
      modelValue: null,
      nullable: true,
      allowNegative: true,
    })
    await flush()
    expect(input().value).toBe("")

    const menos = await pressKey(input(), "-")
    expect(menos.defaultPrevented).toBe(true)
    expect(input().value).toBe("")
    expect(model.value).toBeNull()

    await typeInto(input(), "5")
    expect(input().value).toBe("-0,05")
    expect(model.value).toBe(-0.05)
  })

  it("aplica allowNegative na colagem", async () => {
    const comNegativo = mountCurrencyInput({ modelValue: 0, allowNegative: true })
    const semNegativo = mountCurrencyInput({ modelValue: 0 })
    await flush()

    await pasteInto(comNegativo.input(), "-50,25")
    expect(comNegativo.input().value).toBe("-50,25")
    expect(comNegativo.model.value).toBe(-50.25)

    await pasteInto(semNegativo.input(), "-50,25")
    expect(semNegativo.input().value).toBe("50,25")
    expect(semNegativo.model.value).toBe(50.25)
  })

  it("respeita maxDigits na digitação e reage à mudança da prop", async () => {
    const digitando = mountCurrencyInput({ modelValue: 0, maxDigits: 3 })
    await flush()
    await typeInto(digitando.input(), "12345")
    expect(digitando.input().value).toBe("1,23")
    expect(digitando.model.value).toBe(1.23)

    const reagindo = mountCurrencyInput({ modelValue: 123.45, maxDigits: 5 })
    await flush()
    expect(reagindo.input().value).toBe("123,45")

    reagindo.state.maxDigits = 3
    await flush()
    expect(reagindo.input().value).toBe("9,99")
  })

  it("não altera nem emite quando disabled ou readonly", async () => {
    const desabilitado = mountCurrencyInput({ modelValue: 10, disabled: true, allowNegative: true })
    const somenteLeitura = mountCurrencyInput({ modelValue: 10, readonly: true, allowNegative: true })
    await flush()

    const pasteDesabilitado = await pasteInto(desabilitado.input(), "50")
    expect(pasteDesabilitado.defaultPrevented).toBe(false)
    const keyDesabilitado = await pressKey(desabilitado.input(), "-")
    expect(keyDesabilitado.defaultPrevented).toBe(false)
    await typeInto(desabilitado.input(), "999")
    expect(desabilitado.model.value).toBe(10)
    expect(desabilitado.emitted.update).toHaveLength(0)

    const pasteLeitura = await pasteInto(somenteLeitura.input(), "50")
    expect(pasteLeitura.defaultPrevented).toBe(false)
    const keyLeitura = await pressKey(somenteLeitura.input(), "-")
    expect(keyLeitura.defaultPrevented).toBe(false)
    await typeInto(somenteLeitura.input(), "999")
    expect(somenteLeitura.model.value).toBe(10)
    expect(somenteLeitura.emitted.update).toHaveLength(0)
  })
})

describe("CurrencyInput.vue — validação nativa (setCustomValidity)", () => {
  it("exige valor quando required e o valor é nulo", async () => {
    const { input } = mountCurrencyInput({ modelValue: null, nullable: true, required: true })
    await flush()

    expect(input().validationMessage).toBe("Informe um valor.")
    expect(input().validity.customError).toBe(true)

    await typeInto(input(), "1")
    expect(input().validationMessage).toBe("")
    expect(input().validity.customError).toBe(false)

    await typeInto(input(), "")
    expect(input().validationMessage).toBe("Informe um valor.")
  })

  it("considera 0 preenchido quando não é nullable", async () => {
    const { input } = mountCurrencyInput({ modelValue: 0, required: true })
    await flush()

    expect(input().validationMessage).toBe("")
  })

  it("exige valor maior que zero quando allowZero é false", async () => {
    const { input } = mountCurrencyInput({ modelValue: 0, allowZero: false })
    await flush()

    expect(input().validationMessage).toBe("O valor deve ser maior que zero.")

    await typeInto(input(), "1")
    expect(input().validationMessage).toBe("")

    await typeInto(input(), "0")
    expect(input().validationMessage).toBe("O valor deve ser maior que zero.")
  })

  it("valida valor mínimo com mensagem formatada em pt-BR", async () => {
    const { input } = mountCurrencyInput({ modelValue: 0, min: 10 })
    await flush()

    expect(input().validationMessage).toBe("O valor mínimo é R$ 10,00.")

    await typeInto(input(), "1000")
    expect(input().validationMessage).toBe("")

    await typeInto(input(), "999")
    expect(input().validationMessage).toBe("O valor mínimo é R$ 10,00.")

    const decimal = mountCurrencyInput({ modelValue: 0, min: 10.5 })
    await flush()
    expect(decimal.input().validationMessage).toBe("O valor mínimo é R$ 10,50.")
  })

  it("valida valor máximo com mensagem formatada em pt-BR", async () => {
    const { input } = mountCurrencyInput({ modelValue: 100, max: 100 })
    await flush()
    expect(input().validationMessage).toBe("")

    await typeInto(input(), "10001")
    expect(input().value).toBe("100,01")
    expect(input().validationMessage).toBe("O valor máximo é R$ 100,00.")

    await typeInto(input(), "10000")
    expect(input().validationMessage).toBe("")
  })

  it("não aplica min/max quando o valor é nulo e nullable é true", async () => {
    const { input } = mountCurrencyInput({ modelValue: null, nullable: true, min: 10, max: 100 })
    await flush()

    expect(input().validationMessage).toBe("")
  })

  it("não valida quando disabled ou readonly", async () => {
    const desabilitado = mountCurrencyInput({
      modelValue: null,
      nullable: true,
      required: true,
      allowZero: false,
      disabled: true,
    })
    const somenteLeitura = mountCurrencyInput({
      modelValue: 0,
      required: true,
      allowZero: false,
      readonly: true,
    })
    await flush()

    expect(desabilitado.input().validationMessage).toBe("")
    expect(somenteLeitura.input().validationMessage).toBe("")
  })

  it("revalida quando props reativas mudam", async () => {
    const { input, state } = mountCurrencyInput({ modelValue: 0 })
    await flush()
    expect(input().validationMessage).toBe("")

    state.allowZero = false
    await flush()
    expect(input().validationMessage).toBe("O valor deve ser maior que zero.")

    state.allowZero = true
    await flush()
    expect(input().validationMessage).toBe("")

    state.min = 5
    await flush()
    expect(input().validationMessage).toBe("O valor mínimo é R$ 5,00.")

    state.min = undefined
    await flush()
    expect(input().validationMessage).toBe("")

    state.max = 5
    await flush()
    expect(input().validationMessage).toBe("")

    const nulo = mountCurrencyInput({ modelValue: null, nullable: true })
    await flush()
    expect(nulo.input().validationMessage).toBe("")

    nulo.state.required = true
    await flush()
    expect(nulo.input().validationMessage).toBe("Informe um valor.")

    nulo.state.required = false
    await flush()
    expect(nulo.input().validationMessage).toBe("")
  })

  it("revalida quando modelValue muda externamente", async () => {
    const { input, model } = mountCurrencyInput({ modelValue: 0, min: 10 })
    await flush()
    expect(input().validationMessage).toBe("O valor mínimo é R$ 10,00.")

    model.value = 25
    await flush()
    expect(input().value).toBe("25,00")
    expect(input().validationMessage).toBe("")
  })

  it("dá prioridade a required sobre allowZero, min e max", async () => {
    const { input } = mountCurrencyInput({
      modelValue: null,
      nullable: true,
      required: true,
      allowZero: false,
      min: 10,
      max: 100,
    })
    await flush()

    expect(input().validationMessage).toBe("Informe um valor.")
  })
})
