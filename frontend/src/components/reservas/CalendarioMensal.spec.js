// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from "vitest"
import { createApp, defineComponent, h, nextTick, ref } from "vue"
import CalendarioMensal from "./CalendarioMensal.vue"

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

afterEach(() => {
  while (apps.length) {
    const { app, container } = apps.pop()
    app.unmount()
    container.remove()
  }
  document.body.innerHTML = ""
})

const celulasPadrao = [
  {
    chave: "2026-11-30",
    iso: "2026-11-30",
    dia: 30,
    mesAtual: false,
    ehHoje: false,
    passado: true,
    reservasAtivas: [],
    bloqueios: [],
  },
  {
    chave: "2026-12-01",
    iso: "2026-12-01",
    dia: 1,
    mesAtual: true,
    ehHoje: false,
    passado: true,
    reservasAtivas: [],
    bloqueios: [],
  },
  {
    chave: "2026-12-15",
    iso: "2026-12-15",
    dia: 15,
    mesAtual: true,
    ehHoje: true,
    passado: false,
    reservasAtivas: [],
    bloqueios: [],
  },
  {
    chave: "2026-12-20",
    iso: "2026-12-20",
    dia: 20,
    mesAtual: true,
    ehHoje: false,
    passado: false,
    reservasAtivas: [],
    bloqueios: [],
  },
  {
    chave: "2026-12-31",
    iso: "2026-12-31",
    dia: 31,
    mesAtual: true,
    ehHoje: false,
    passado: false,
    reservasAtivas: [],
    bloqueios: [],
  },
  {
    chave: "2027-01-01",
    iso: "2027-01-01",
    dia: 1,
    mesAtual: false,
    ehHoje: false,
    passado: false,
    reservasAtivas: [],
    bloqueios: [],
  },
]

function getSecaoCalendario(container) {
  const secao = container.querySelector(
    'section[aria-label="Calendário mensal de reservas"]'
  )
  expect(secao).not.toBeNull()
  return secao
}

function getGradeDias(container) {
  const secao = getSecaoCalendario(container)
  const grade = secao.querySelector("div.auto-rows-fr")
  expect(grade).not.toBeNull()
  return { secao, grade }
}

function getCelulas(container) {
  const { grade } = getGradeDias(container)
  return [...grade.children]
}

function mountCalendario({ diaSelecionadoInicial = "2026-12-20", ...props } = {}) {
  const diaSelecionado = ref(diaSelecionadoInicial)
  const onSelecionarDia = vi.fn((iso) => {
    diaSelecionado.value = iso
  })
  const onMudarMes = vi.fn()
  const onIrHoje = vi.fn()
  const Wrapper = defineComponent({
    setup() {
      return () =>
        h(CalendarioMensal, {
          tituloMes: "Dezembro 2026",
          diasCalendario: celulasPadrao,
          diaSelecionadoIso: diaSelecionado.value,
          "onSelecionar-dia": onSelecionarDia,
          "onMudar-mes": onMudarMes,
          "onIr-hoje": onIrHoje,
          ...props,
        })
    },
  })
  const { app, container } = mount(Wrapper)
  return { app, container, diaSelecionado, onSelecionarDia, onMudarMes, onIrHoje }
}

describe("CalendarioMensal.vue - células de dia", () => {
  it("renderiza cada célula de dia como button type button e nunca como div", () => {
    const { container } = mountCalendario()
    const { secao, grade } = getGradeDias(container)
    const celulas = [...grade.children]

    expect(normalizarTexto(secao.querySelector("h2").textContent)).toBe("Dezembro 2026")
    expect(celulas).toHaveLength(celulasPadrao.length)
    expect(celulas.every((celula) => celula.tagName === "BUTTON")).toBe(true)
    expect([...grade.children].filter((el) => el.tagName === "DIV")).toHaveLength(0)

    celulas.forEach((celula, indice) => {
      expect(celula.getAttribute("type")).toBe("button")
      expect(normalizarTexto(celula.textContent).startsWith(String(celulasPadrao[indice].dia))).toBe(true)
    })
  })

  it("desabilita dias fora do mês atual e não emite seleção ao clicá-los", async () => {
    const { container, onSelecionarDia } = mountCalendario()
    const celulas = getCelulas(container)

    expect(celulas[0].disabled).toBe(true)
    expect(celulas[0].hasAttribute("disabled")).toBe(true)
    expect(celulas[5].disabled).toBe(true)
    expect(celulas[5].hasAttribute("disabled")).toBe(true)

    for (const indice of [1, 2, 3, 4]) {
      expect(celulas[indice].disabled).toBe(false)
      expect(celulas[indice].hasAttribute("disabled")).toBe(false)
    }

    celulas[0].click()
    celulas[5].click()
    await nextTick()

    expect(onSelecionarDia).not.toHaveBeenCalled()
  })

  it("marca aria-pressed apenas no dia selecionado e atualiza ao selecionar outro dia", async () => {
    const { container, onSelecionarDia } = mountCalendario({
      diaSelecionadoInicial: "2026-12-20",
    })
    let celulas = getCelulas(container)

    expect(celulas[3].getAttribute("aria-pressed")).toBe("true")
    celulas.forEach((celula, indice) => {
      if (indice !== 3) {
        expect(celula.getAttribute("aria-pressed")).toBe("false")
      }
    })

    celulas[2].click()
    await nextTick()

    expect(onSelecionarDia).toHaveBeenCalledTimes(1)
    expect(onSelecionarDia).toHaveBeenCalledWith("2026-12-15")

    celulas = getCelulas(container)
    expect(celulas[2].getAttribute("aria-pressed")).toBe("true")
    expect(celulas[3].getAttribute("aria-pressed")).toBe("false")
  })

  it("inicia com aria-pressed false em todas as células quando não há dia selecionado", () => {
    const { container } = mountCalendario({ diaSelecionadoInicial: "" })
    const celulas = getCelulas(container)

    expect(celulas.every((celula) => celula.getAttribute("aria-pressed") === "false")).toBe(true)
  })
})

describe("CalendarioMensal.vue - eventos", () => {
  it("emite selecionar-dia, mudar-mes e ir-hoje nas ações do calendário", async () => {
    const { container, onSelecionarDia, onMudarMes, onIrHoje } = mountCalendario()
    const celulas = getCelulas(container)

    celulas[1].click()
    await nextTick()

    expect(onSelecionarDia).toHaveBeenCalledTimes(1)
    expect(onSelecionarDia).toHaveBeenCalledWith("2026-12-01")

    const mesAnterior = container.querySelector('button[aria-label="Mês anterior"]')
    const proximoMes = container.querySelector('button[aria-label="Próximo mês"]')
    expect(mesAnterior).not.toBeNull()
    expect(proximoMes).not.toBeNull()

    mesAnterior.click()
    proximoMes.click()
    await nextTick()

    expect(onMudarMes.mock.calls).toEqual([[-1], [1]])

    const botaoHoje = [...container.querySelectorAll("button")].find(
      (botao) => normalizarTexto(botao.textContent) === "Hoje"
    )
    expect(botaoHoje).not.toBeUndefined()

    botaoHoje.click()
    await nextTick()

    expect(onIrHoje).toHaveBeenCalledTimes(1)
    expect(onIrHoje.mock.calls[0]).toHaveLength(0)
  })
})
