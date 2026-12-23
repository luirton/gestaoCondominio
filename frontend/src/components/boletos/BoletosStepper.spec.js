// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from "vitest"
import { createApp, defineComponent, h, nextTick, ref } from "vue"
import BoletosStepper from "./BoletosStepper.vue"

const apps = []

function mount(Component, props = {}) {
  const container = document.createElement("div")
  document.body.appendChild(container)
  const app = createApp({ render: () => h(Component, props) })
  app.mount(container)
  apps.push({ app, container })
  return { app, container }
}

function normalizarTexto(valor) {
  return String(valor ?? "")
    .replace(/\u00a0/g, " ")
    .replace(/\s+/g, " ")
    .trim()
}

function getNavButtons(container) {
  return [
    ...container.querySelectorAll(
      'nav[aria-label="Etapas do envio de boletos"] ol > li > button'
    ),
  ]
}

function findButtonByText(container, text) {
  return [...container.querySelectorAll("button")].find(
    (button) => normalizarTexto(button.textContent) === text
  )
}

afterEach(() => {
  while (apps.length) {
    const { app, container } = apps.pop()
    app.unmount()
    container.remove()
  }
  document.body.innerHTML = ""
})

function mountStepper({ etapaInicial = 1, ...props } = {}) {
  const etapa = ref(etapaInicial)
  const onUpdateEtapa = vi.fn((numero) => {
    etapa.value = numero
  })
  const Wrapper = defineComponent({
    setup() {
      return () =>
        h(BoletosStepper, {
          etapaAtiva: etapa.value,
          "onUpdate:etapaAtiva": onUpdateEtapa,
          ...props,
        })
    },
  })
  const { app, container } = mount(Wrapper)
  return { app, container, etapa, onUpdateEtapa }
}

const CENARIOS_ETAPA = [
  {
    etapa: 1,
    secao: "Etapa 1: competência e vencimento",
    textos: [
      "1. Competência e Vencimento",
      "Mês de Referência",
      "Data de Vencimento",
      "Anexar Aviso de Débito se houver inadimplência",
    ],
  },
  {
    etapa: 2,
    secao: "Etapa 2: pasta de boletos",
    textos: [
      "2. Pasta com os Boletos em PDF",
      "Selecionar Pasta de Boletos",
      "Selecionar PDFs Avulsos",
      "Boletos vinculados: 0",
    ],
  },
  {
    etapa: 3,
    secao: "Etapa 3: revisão e disparo",
    textos: [
      "3. Revisão & Disparo",
      "Não informada",
      "Nenhuma pasta selecionada",
      "0 boleto(s) vinculado(s)",
      "0 link(s) gerado(s)",
    ],
  },
]

describe("BoletosStepper.vue - renderização das etapas", () => {
  for (const cenario of CENARIOS_ETAPA) {
    it(`renderiza a etapa ${cenario.etapa}, os três passos e marca aria-current apenas no ativo`, () => {
      const { container } = mountStepper({ etapaInicial: cenario.etapa })
      const passos = getNavButtons(container)

      expect(passos).toHaveLength(3)

      const rotulos = ["Competência", "Pasta de Boletos", "Revisão & Disparo"]
      passos.forEach((passo, indice) => {
        const numero = passo.querySelector('span[aria-hidden="true"]')
        expect(normalizarTexto(numero?.textContent)).toBe(String(indice + 1))
        expect(normalizarTexto(passo.textContent)).toContain(rotulos[indice])
      })

      for (const passo of passos) {
        expect(passo.tagName).toBe("BUTTON")
        expect(passo.getAttribute("type")).toBe("button")
        expect(passo.disabled).toBe(false)
      }

      passos.forEach((passo, indice) => {
        if (indice === cenario.etapa - 1) {
          expect(passo.getAttribute("aria-current")).toBe("step")
        } else {
          expect(passo.hasAttribute("aria-current")).toBe(false)
        }
      })

      const secoes = container.querySelectorAll('section[aria-label^="Etapa "]')
      expect(secoes).toHaveLength(1)
      expect(secoes[0].getAttribute("aria-label")).toBe(cenario.secao)

      const textoSecao = normalizarTexto(secoes[0].textContent)
      for (const texto of cenario.textos) {
        expect(textoSecao).toContain(texto)
      }
    })
  }
})

describe("BoletosStepper.vue - navegação entre etapas", () => {
  it("permite navegar pelos botões das três etapas emitindo update:etapaAtiva", async () => {
    const { container, etapa, onUpdateEtapa } = mountStepper()

    getNavButtons(container)[1].click()
    await nextTick()

    expect(onUpdateEtapa).toHaveBeenLastCalledWith(2)
    expect(etapa.value).toBe(2)
    expect(getNavButtons(container)[1].getAttribute("aria-current")).toBe("step")
    expect(getNavButtons(container)[0].hasAttribute("aria-current")).toBe(false)
    expect(
      container.querySelector('section[aria-label="Etapa 2: pasta de boletos"]')
    ).not.toBeNull()

    getNavButtons(container)[2].click()
    await nextTick()

    expect(onUpdateEtapa).toHaveBeenLastCalledWith(3)
    expect(etapa.value).toBe(3)
    expect(getNavButtons(container)[2].getAttribute("aria-current")).toBe("step")
    expect(
      container.querySelector('section[aria-label="Etapa 3: revisão e disparo"]')
    ).not.toBeNull()

    getNavButtons(container)[0].click()
    await nextTick()

    expect(onUpdateEtapa).toHaveBeenLastCalledWith(1)
    expect(etapa.value).toBe(1)
    expect(getNavButtons(container)[0].getAttribute("aria-current")).toBe("step")
    expect(
      container.querySelector('section[aria-label="Etapa 1: competência e vencimento"]')
    ).not.toBeNull()

    expect(onUpdateEtapa.mock.calls.map(([numero]) => numero)).toEqual([2, 3, 1])
  })

  it("navega para a revisão sem pasta selecionada e sem bloquear etapas", async () => {
    const { container, etapa, onUpdateEtapa } = mountStepper({
      nomePastaSelecionada: "",
      totalBoletosVinculados: 0,
    })

    expect(getNavButtons(container).every((passo) => !passo.disabled)).toBe(true)

    getNavButtons(container)[2].click()
    await nextTick()

    expect(onUpdateEtapa).toHaveBeenLastCalledWith(3)
    expect(etapa.value).toBe(3)

    const textoRevisao = normalizarTexto(container.textContent)
    expect(textoRevisao).toContain("Nenhuma pasta selecionada")
    expect(textoRevisao).toContain("0 boleto(s) vinculado(s)")
    expect(textoRevisao).toContain("0 link(s) gerado(s)")
    expect(textoRevisao).not.toContain("Trocar Pasta de Boletos")

    getNavButtons(container)[1].click()
    await nextTick()

    expect(onUpdateEtapa).toHaveBeenLastCalledWith(2)
    const textoPasta = normalizarTexto(container.textContent)
    expect(textoPasta).toContain("Selecionar Pasta de Boletos")
    expect(textoPasta).toContain("Boletos vinculados: 0")
    expect(textoPasta).not.toContain("Trocar Pasta de Boletos")
    expect(findButtonByText(container, "Selecionar Pasta de Boletos").disabled).toBe(false)
  })

  it("exibe pasta selecionada e total de boletos vinculados", () => {
    const { container } = mountStepper({
      etapaInicial: 2,
      nomePastaSelecionada: "Boletos Dezembro",
      totalBoletosVinculados: 12,
    })

    const texto = normalizarTexto(container.textContent)
    expect(texto).toContain("Boletos Dezembro")
    expect(texto).toContain("Boletos vinculados: 12")
    expect(findButtonByText(container, "Trocar Pasta de Boletos")).not.toBeUndefined()
  })

  it("emite update:etapaAtiva pelos atalhos de revisão da etapa 3", async () => {
    const { container, etapa, onUpdateEtapa } = mountStepper({ etapaInicial: 3 })

    findButtonByText(container, "Revisar Pasta de Boletos").click()
    await nextTick()

    expect(onUpdateEtapa).toHaveBeenLastCalledWith(2)
    expect(etapa.value).toBe(2)

    getNavButtons(container)[2].click()
    await nextTick()

    findButtonByText(container, "Revisar Competência").click()
    await nextTick()

    expect(onUpdateEtapa.mock.calls.map(([numero]) => numero)).toEqual([2, 3, 1])
    expect(etapa.value).toBe(1)
    expect(
      container.querySelector('section[aria-label="Etapa 1: competência e vencimento"]')
    ).not.toBeNull()
  })
})
