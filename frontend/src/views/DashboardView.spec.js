// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"
import { createApp, h, nextTick } from "vue"
import { createPinia, setActivePinia } from "pinia"
import DashboardView from "./DashboardView.vue"

const mocks = vi.hoisted(() => ({ getStats: vi.fn() }))

vi.mock("@/api/dashboard", () => ({
  default: { getStats: mocks.getStats },
}))

const apps = []

function montar() {
  const container = document.createElement("div")
  document.body.appendChild(container)
  const app = createApp({ render: () => h(DashboardView) })
  app.component("router-link", {
    props: { to: { type: [String, Object], default: "" } },
    setup(props, { slots }) {
      return () =>
        h(
          "a",
          { href: typeof props.to === "string" ? props.to : "#" },
          slots.default ? slots.default() : []
        )
    },
  })
  app.mount(container)
  apps.push({ app, container })
  return container
}

async function flush() {
  for (let i = 0; i < 5; i += 1) await Promise.resolve()
  await nextTick()
  for (let i = 0; i < 5; i += 1) await Promise.resolve()
  await nextTick()
}

function configurarSessao(user, perfil = "SINDICO") {
  localStorage.clear()
  localStorage.setItem("access_token", "token-de-teste")
  localStorage.setItem("active_profile", perfil)
  localStorage.setItem(
    "user_data",
    JSON.stringify({ id: 1, username: "usuario.teste", perfil_principal: perfil, ...user })
  )
  setActivePinia(createPinia())
}

function linkNoBanner(container, texto) {
  const banner = container.querySelector("h1").closest("section")
  return [...banner.querySelectorAll("a")].find(
    (a) => a.textContent.replace(/\s+/g, " ").trim() === texto
  )
}

beforeEach(() => {
  vi.clearAllMocks()
  mocks.getStats.mockResolvedValue({ data: {} })
})

afterEach(() => {
  while (apps.length) {
    const { app, container } = apps.pop()
    app.unmount()
    container.remove()
  }
  document.body.innerHTML = ""
  localStorage.clear()
})

describe("DashboardView - nome completo e banner padrão", () => {
  it("saudação usa displayName com pessoa_nome e renderiza o banner azul com um único h1", async () => {
    configurarSessao({
      first_name: "MAYLLA",
      last_name: "ARAUJO AMANCIO GURGEL",
      pessoa_nome: "MAYLLA ARAUJO AMANCIO GURGEL",
    })
    const container = montar()
    await flush()

    const titulos = container.querySelectorAll("h1")
    expect(titulos).toHaveLength(1)
    expect(titulos[0].textContent).toBe("Olá, MAYLLA ARAUJO AMANCIO GURGEL!")
    expect(titulos[0].className).toContain("break-words")
    const banner = titulos[0].closest("section")
    expect(banner.className).toContain("from-shell-900")
    expect(banner.className).toContain("via-brand-800")
    expect(banner.className).toContain("to-brand-600")
  })

  it("ações do banner usam as classes on-banner e on-banner-secondary", async () => {
    configurarSessao({ pessoa_nome: "MAYLLA ARAUJO AMANCIO GURGEL" })
    const container = montar()
    await flush()

    const periodos = linkNoBanner(container, "Períodos de Prestação")
    const cargos = linkNoBanner(container, "Mandatos & Cargos")
    expect(periodos).toBeTruthy()
    expect(periodos.className).toContain("bg-shell-900/35")
    expect(periodos.className).toContain("text-white")
    expect(periodos.className).toContain("outline-white")
    expect(cargos).toBeTruthy()
    expect(cargos.className).toContain("bg-white")
    expect(cargos.className).toContain("text-brand-800")
    expect(cargos.className).not.toContain("bg-shell-900/35")
  })

  it("usa first_name + last_name na falta de pessoa_nome e username na falta de ambos", async () => {
    configurarSessao({ first_name: "MAYLLA", last_name: "GURGEL" })
    let container = montar()
    await flush()
    expect(container.querySelector("h1").textContent).toBe("Olá, MAYLLA GURGEL!")
    apps.pop().app.unmount()
    container.remove()

    configurarSessao({ username: "usuario.teste" }, "CONDOMINO")
    container = montar()
    await flush()
    expect(container.querySelector("h1").textContent).toBe("Olá, usuario.teste!")
    expect(linkNoBanner(container, "Meu Espaço").className).toContain("bg-white")
  })

  it("cai para Usuário quando não há nenhum nome", async () => {
    configurarSessao({ username: "   " })
    const container = montar()
    await flush()

    expect(container.querySelector("h1").textContent).toBe("Olá, Usuário!")
  })
})
