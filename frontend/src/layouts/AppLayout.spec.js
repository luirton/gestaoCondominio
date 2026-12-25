// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"
import { createApp, h, nextTick } from "vue"
import { createPinia } from "pinia"
import { createMemoryHistory, createRouter } from "vue-router"
import apiClient from "@/api/client"
import { useAuthStore } from "@/stores/auth"
import AppLayout from "./AppLayout.vue"

vi.mock("@/api/client", () => ({
  default: { get: vi.fn(), post: vi.fn() },
  API_BASE_URL: "http://localhost:8000/api",
  clearSessionAndRedirect: vi.fn(),
}))

const apps = []
let matchMediaMock = null

const flushPromises = () => new Promise((resolve) => setTimeout(resolve, 0))

function createJwt(exp) {
  const encodeSegment = (value) =>
    btoa(JSON.stringify(value)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "")
  return `${encodeSegment({ alg: "HS256", typ: "JWT" })}.${encodeSegment({ exp, sub: "teste" })}.${encodeSegment("assinatura")}`
}

const StubView = { render: () => h("div", { class: "stub-view" }, "conteúdo") }
const ROUTES = [
  "/",
  "/prestacao",
  "/prestacao/periodos",
  "/prestacao/pagamentos",
  "/prestacao/despesas",
  "/prestacao/relatorio",
  "/boletos",
  "/inadimplencia",
  "/prestacao/morador",
  "/condominios",
  "/unidades",
  "/pessoas",
  "/vinculos",
  "/funcionarios",
  "/cargos",
  "/usuarios",
  "/configuracao-smtp",
  "/meu-espaco",
  "/minhas-financas",
  "/reservas",
  "/login",
].map((path, index) => ({ path, name: `rota-${index}`, component: StubView }))

function mockMatchMedia(desktop) {
  const listeners = new Set()
  const mql = {
    matches: desktop,
    media: "(min-width: 1024px)",
    addEventListener: vi.fn((type, callback) => {
      if (type === "change") listeners.add(callback)
    }),
    removeEventListener: vi.fn((type, callback) => {
      if (type === "change") listeners.delete(callback)
    }),
    addListener: vi.fn(),
    removeListener: vi.fn(),
    dispatchChange(matches) {
      mql.matches = matches
      listeners.forEach((callback) => callback({ matches, media: mql.media }))
    },
  }
  window.matchMedia = vi.fn(() => mql)
  matchMediaMock = mql
  return mql
}

function porLabel(root, label) {
  return [...root.querySelectorAll("[aria-label]")].find(
    (el) => el.getAttribute("aria-label") === label
  )
}

function botaoPorTexto(root, texto) {
  return [...root.querySelectorAll("button")].find(
    (button) => button.textContent.replace(/\s+/g, " ").trim() === texto
  )
}

function flyoutVisivel(id) {
  const el = document.getElementById(`nav-flyout-${id}`)
  if (!el) return false
  return el.style.display !== "none"
}

function desmontar({ app, container }) {
  const indice = apps.findIndex((item) => item.app === app)
  if (indice >= 0) apps.splice(indice, 1)
  app.unmount()
  container.remove()
}

async function montarLayout({
  desktop = true,
  collapsed = false,
  openSections = null,
  activeCondominioId = "10",
  userExtra = {},
} = {}) {
  localStorage.clear()
  mockMatchMedia(desktop)
  localStorage.setItem("sidebar_collapsed", String(collapsed))
  if (openSections !== null) localStorage.setItem("sidebar_sections_open", openSections)
  localStorage.setItem(
    "user_data",
    JSON.stringify({
      id: 1,
      username: "maylla.login",
      first_name: "MAYLLA",
      last_name: "ARAUJO AMANCIO GURGEL",
      pessoa_nome: "MAYLLA ARAUJO AMANCIO GURGEL",
      email: "maylla@example.com",
      perfil_principal: "SINDICO",
      perfis: ["SINDICO"],
      vinculos_condominios: [
        { condominio_id: 10, condominio_nome: "Condomínio Teste", perfil_codigo: "SINDICO" },
      ],
      is_superuser: false,
      ...userExtra,
    })
  )
  localStorage.setItem("active_profile", "SINDICO")
  if (activeCondominioId) localStorage.setItem("active_condominio_id", String(activeCondominioId))

  const pinia = createPinia()
  const router = createRouter({ history: createMemoryHistory(), routes: ROUTES })
  await router.push("/")
  await router.isReady()

  const container = document.createElement("div")
  document.body.appendChild(container)
  const app = createApp({ render: () => h(AppLayout) })
  app.use(pinia)
  app.use(router)
  app.mount(container)
  apps.push({ app, container })
  await flushPromises()
  await nextTick()
  return { app, container, router, pinia }
}

beforeEach(() => {
  vi.clearAllMocks()
  apiClient.get.mockResolvedValue({
    data: { results: [{ id: 10, nome: "Condomínio Teste" }] },
  })
})

afterEach(() => {
  vi.useRealTimers()
  while (apps.length) {
    const { app, container } = apps.pop()
    app.unmount()
    container.remove()
  }
  document.body.innerHTML = ""
  localStorage.clear()
})

describe("AppLayout - modo completo no desktop", () => {
  it("exibe a sidebar completa com o toggle na marca, seções expansíveis e o nome completo na topbar", async () => {
    const { container } = await montarLayout({ desktop: true, collapsed: false })
    const aside = container.querySelector("#app-sidebar")
    expect(aside.classList.contains("lg:w-64")).toBe(true)
    expect(aside.classList.contains("lg:w-20")).toBe(false)

    const toggle = porLabel(container, "Recolher menu lateral")
    expect(toggle).toBeTruthy()
    expect(toggle.closest("#app-sidebar")).toBe(aside)
    expect(toggle.parentElement.textContent).toContain("CondoGestão")
    expect(toggle.classList.contains("lg:inline-flex")).toBe(true)
    expect(toggle.classList.contains("ml-1")).toBe(true)
    expect(toggle.getAttribute("aria-controls")).toBe("app-sidebar-nav")
    expect(toggle.getAttribute("aria-expanded")).toBe("true")
    expect(toggle.querySelector("svg")).toBeTruthy()

    const header = container.querySelector("header")
    expect(porLabel(header, "Recolher menu lateral")).toBeUndefined()
    expect(porLabel(header, "Expandir menu lateral")).toBeUndefined()
    const hamburger = porLabel(header, "Abrir menu de navegação")
    expect(hamburger).toBeTruthy()
    expect(hamburger.classList.contains("lg:hidden")).toBe(true)

    const nav = container.querySelector("#app-sidebar-nav")
    expect(nav.classList.contains("overflow-y-auto")).toBe(true)
    expect(nav.classList.contains("overflow-visible")).toBe(false)

    // Nome completo vem do getter displayName (pessoa_nome).
    expect(porLabel(container, "Menu do usuário MAYLLA ARAUJO AMANCIO GURGEL")).toBeTruthy()
    expect(header.textContent).toContain("MAYLLA ARAUJO AMANCIO GURGEL")

    const rotulos = {
      financeiro: "Financeiro & Prestação",
      cadastros: "Cadastros",
      morador: "Área do Morador",
    }
    for (const [id, rotulo] of Object.entries(rotulos)) {
      const grupo = botaoPorTexto(container, rotulo)
      expect(grupo).toBeTruthy()
      expect(grupo.getAttribute("aria-expanded")).toBe("true")
      expect(grupo.getAttribute("aria-controls")).toBe(`nav-section-${id}`)
      const lista = document.getElementById(`nav-section-${id}`)
      expect(lista).toBeTruthy()
      expect(lista.style.display).not.toBe("none")
    }
    expect(document.getElementById("nav-flyout-financeiro")).toBeNull()

    const linkDashboard = [...container.querySelectorAll("#app-sidebar-nav a")].find(
      (a) => a.getAttribute("href") === "/" && a.textContent.trim() === "Dashboard"
    )
    expect(linkDashboard).toBeTruthy()
    expect(linkDashboard.getAttribute("aria-current")).toBe("page")
    expect(linkDashboard.classList.contains("bg-brand-600/20")).toBe(true)
    expect(container.querySelectorAll("#app-sidebar-nav a[aria-current='page']")).toHaveLength(1)
  })

  it("alterna completa ↔ mini pelo toggle da marca, persiste sidebar_collapsed e mantém o foco no toggle", async () => {
    const { container } = await montarLayout({ desktop: true, collapsed: false })
    let toggle = porLabel(container, "Recolher menu lateral")
    toggle.focus()
    toggle.click()
    await nextTick()
    expect(localStorage.getItem("sidebar_collapsed")).toBe("true")
    let aside = container.querySelector("#app-sidebar")
    expect(aside.classList.contains("lg:w-20")).toBe(true)
    expect(aside.classList.contains("lg:w-64")).toBe(false)
    const expandir = porLabel(container, "Expandir menu lateral")
    expect(expandir).toBeTruthy()
    expect(expandir.getAttribute("aria-expanded")).toBe("false")
    expect(expandir.parentElement.textContent).toContain("CG")
    expect(document.activeElement).toBe(expandir)

    expandir.click()
    await nextTick()
    expect(localStorage.getItem("sidebar_collapsed")).toBe("false")
    aside = container.querySelector("#app-sidebar")
    expect(aside.classList.contains("lg:w-64")).toBe(true)
    toggle = porLabel(container, "Recolher menu lateral")
    expect(toggle.getAttribute("aria-expanded")).toBe("true")
    expect(document.activeElement).toBe(toggle)
  })

  it("recolhe e expande seções no modo completo e persiste o estado em sidebar_sections_open", async () => {
    const { container } = await montarLayout({ desktop: true, collapsed: false })
    const grupo = botaoPorTexto(container, "Financeiro & Prestação")
    grupo.click()
    await nextTick()
    expect(grupo.getAttribute("aria-expanded")).toBe("false")
    expect(document.getElementById("nav-section-financeiro").style.display).toBe("none")
    expect(JSON.parse(localStorage.getItem("sidebar_sections_open"))).toEqual({
      geral: true,
      financeiro: false,
      cadastros: true,
      morador: true,
    })

    grupo.click()
    await nextTick()
    expect(grupo.getAttribute("aria-expanded")).toBe("true")
    expect(document.getElementById("nav-section-financeiro").style.display).not.toBe("none")
    expect(JSON.parse(localStorage.getItem("sidebar_sections_open")).financeiro).toBe(true)
  })

  it("restaura seções fechadas do localStorage e ignora JSON inválido", async () => {
    const primeiro = await montarLayout({
      desktop: true,
      collapsed: false,
      openSections: JSON.stringify({ financeiro: false }),
    })
    expect(botaoPorTexto(primeiro.container, "Financeiro & Prestação").getAttribute("aria-expanded")).toBe("false")
    expect(document.getElementById("nav-section-cadastros").style.display).not.toBe("none")
    desmontar(primeiro)

    const segundo = await montarLayout({
      desktop: true,
      collapsed: false,
      openSections: "{inválido",
    })
    expect(botaoPorTexto(segundo.container, "Financeiro & Prestação").getAttribute("aria-expanded")).toBe("true")
  })

  it("Escape fecha o menu do usuário e devolve o foco ao gatilho", async () => {
    const { container } = await montarLayout({ desktop: true, collapsed: false })
    const botao = document.getElementById("user-menu-button")
    botao.click()
    await nextTick()
    await nextTick()
    expect(document.getElementById("user-menu-dropdown")).toBeTruthy()
    window.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }))
    await nextTick()
    await nextTick()
    expect(document.getElementById("user-menu-dropdown")).toBeNull()
    expect(document.activeElement).toBe(botao)
  })
})

describe("AppLayout - mini rail com flyouts", () => {
  it("mostra 4 grupos por ícone, abre o flyout no hover e fecha ao sair após 120 ms", async () => {
    const { container } = await montarLayout({ desktop: true, collapsed: true })
    const aside = container.querySelector("#app-sidebar")
    expect(aside.classList.contains("lg:w-20")).toBe(true)
    const nav = container.querySelector("#app-sidebar-nav")
    expect(nav.classList.contains("overflow-visible")).toBe(true)
    expect(nav.classList.contains("overflow-y-auto")).toBe(false)

    const dashboard = porLabel(container, "Dashboard")
    expect(dashboard.tagName).toBe("A")
    expect(dashboard.getAttribute("title")).toBe("Dashboard")
    expect(dashboard.getAttribute("aria-current")).toBe("page")
    expect(dashboard.classList.contains("h-11")).toBe(true)
    expect(dashboard.classList.contains("w-11")).toBe(true)
    expect(dashboard.classList.contains("mx-auto")).toBe(true)
    expect(dashboard.textContent.trim()).toBe("")

    const trigger = document.getElementById("nav-group-financeiro")
    expect(trigger).toBeTruthy()
    expect(trigger.tagName).toBe("BUTTON")
    expect(trigger.getAttribute("aria-label")).toBe("Abrir submenu Financeiro & Prestação")
    expect(trigger.getAttribute("aria-haspopup")).toBe("true")
    expect(trigger.getAttribute("aria-expanded")).toBe("false")
    expect(trigger.getAttribute("aria-controls")).toBe("nav-flyout-financeiro")
    expect(trigger.classList.contains("h-11")).toBe(true)
    expect(trigger.classList.contains("w-11")).toBe(true)
    expect(document.getElementById("nav-group-cadastros")).toBeTruthy()
    expect(document.getElementById("nav-group-morador")).toBeTruthy()
    expect(document.getElementById("nav-flyout-cadastros")).toBeTruthy()
    expect(document.getElementById("nav-flyout-morador")).toBeTruthy()
    expect(flyoutVisivel("financeiro")).toBe(false)

    const item = trigger.closest("li")
    vi.useFakeTimers()
    item.dispatchEvent(new MouseEvent("mouseenter"))
    await nextTick()
    expect(flyoutVisivel("financeiro")).toBe(true)
    expect(trigger.getAttribute("aria-expanded")).toBe("true")

    const flyout = document.getElementById("nav-flyout-financeiro")
    expect(flyout.getAttribute("role")).toBe("region")
    expect(flyout.getAttribute("aria-labelledby")).toBe("nav-flyout-title-financeiro")
    expect(flyout.classList.contains("left-full")).toBe(true)
    expect(flyout.classList.contains("pl-2")).toBe(true)
    expect(document.getElementById("nav-flyout-title-financeiro").textContent.trim()).toBe(
      "Financeiro & Prestação"
    )
    const links = [...flyout.querySelectorAll("a")]
    expect(links.map((a) => a.textContent.replace(/\s+/g, " ").trim())).toEqual([
      "Dashboard Financeiro",
      "Períodos de Prestação",
      "Lançar Pagamentos",
      "Despesas (Fixas/Var.)",
      "Prestação de Contas",
      "Envio de Boletos",
      "Inadimplência e Nada Consta",
      "Prestações Publicadas",
    ])
    for (const link of links) {
      expect(link.classList.contains("min-h-[40px]")).toBe(true)
      expect(link.classList.contains("focus-visible:outline-brand-600")).toBe(true)
    }
    expect(links[0].getAttribute("aria-current")).toBeNull()

    item.dispatchEvent(new MouseEvent("mouseleave"))
    vi.advanceTimersByTime(119)
    await nextTick()
    expect(flyoutVisivel("financeiro")).toBe(true)
    vi.advanceTimersByTime(1)
    await nextTick()
    expect(flyoutVisivel("financeiro")).toBe(false)
    expect(trigger.getAttribute("aria-expanded")).toBe("false")
    vi.useRealTimers()
  })

  it("clique no grupo abre/pina, segundo clique fecha e clique fora fecha via pointerdown", async () => {
    await montarLayout({ desktop: true, collapsed: true })
    const trigger = document.getElementById("nav-group-cadastros")
    trigger.click()
    await nextTick()
    expect(flyoutVisivel("cadastros")).toBe(true)
    expect(trigger.getAttribute("aria-expanded")).toBe("true")
    expect(trigger.classList.contains("bg-shell-800")).toBe(true)
    expect(trigger.classList.contains("text-white")).toBe(true)

    trigger.click()
    await nextTick()
    expect(flyoutVisivel("cadastros")).toBe(false)

    trigger.click()
    await nextTick()
    expect(flyoutVisivel("cadastros")).toBe(true)
    document.body.dispatchEvent(new Event("pointerdown", { bubbles: true }))
    await nextTick()
    expect(flyoutVisivel("cadastros")).toBe(false)
    expect(trigger.getAttribute("aria-expanded")).toBe("false")
  })

  it("ArrowDown abre o flyout e foca o primeiro link; Escape fecha e devolve o foco ao grupo sem reabrir", async () => {
    await montarLayout({ desktop: true, collapsed: true })
    const trigger = document.getElementById("nav-group-morador")
    trigger.focus()
    trigger.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowDown", bubbles: true, cancelable: true }))
    await nextTick()
    await nextTick()
    expect(flyoutVisivel("morador")).toBe(true)
    const firstLink = document.querySelector("#nav-flyout-morador a")
    expect(document.activeElement).toBe(firstLink)
    expect(firstLink.textContent.replace(/\s+/g, " ").trim()).toBe("Meu Espaço")

    window.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true, cancelable: true }))
    await nextTick()
    await nextTick()
    expect(flyoutVisivel("morador")).toBe(false)
    expect(trigger.getAttribute("aria-expanded")).toBe("false")
    expect(document.activeElement).toBe(trigger)
  })

  it("focusout para fora do grupo fecha o flyout", async () => {
    await montarLayout({ desktop: true, collapsed: true })
    const trigger = document.getElementById("nav-group-financeiro")
    trigger.focus()
    await nextTick()
    expect(flyoutVisivel("financeiro")).toBe(true)

    document.getElementById("user-menu-button").focus()
    await nextTick()
    expect(flyoutVisivel("financeiro")).toBe(false)
  })

  it("mudança de breakpoint fecha o flyout, atualiza o modo e remove o listener ao desmontar", async () => {
    const montado = await montarLayout({ desktop: true, collapsed: true })
    const mql = matchMediaMock
    expect(mql.addEventListener).toHaveBeenCalledWith("change", expect.any(Function))
    const trigger = document.getElementById("nav-group-financeiro")
    trigger.closest("li").dispatchEvent(new MouseEvent("mouseenter"))
    await nextTick()
    expect(flyoutVisivel("financeiro")).toBe(true)

    mql.dispatchChange(false)
    await nextTick()
    const aside = montado.container.querySelector("#app-sidebar")
    expect(aside.classList.contains("lg:w-64")).toBe(true)
    expect(aside.classList.contains("lg:w-20")).toBe(false)
    expect(document.getElementById("nav-flyout-financeiro")).toBeNull()
    expect(botaoPorTexto(montado.container, "Financeiro & Prestação")).toBeTruthy()

    montado.app.unmount()
    apps.pop()
    expect(mql.removeEventListener).toHaveBeenCalledWith("change", expect.any(Function))
  })
})

describe("AppLayout - drawer mobile e contexto", () => {
  it("em mobile o drawer começa fechado, abre sempre completo pelo hambúrguer (mesmo com sidebar_collapsed=true) e fecha por X, Escape, overlay e rota", async () => {
    const { container, router } = await montarLayout({ desktop: false, collapsed: true })
    const aside = container.querySelector("#app-sidebar")
    expect(aside.classList.contains("-translate-x-full")).toBe(true)
    expect(aside.classList.contains("lg:w-64")).toBe(true)
    expect(aside.classList.contains("lg:w-20")).toBe(false)
    expect(aside.textContent).toContain("CondoGestão")

    // Sem modo mini no mobile: grupos completos e nenhum flyout renderizado.
    expect(document.getElementById("nav-flyout-financeiro")).toBeNull()
    const grupo = botaoPorTexto(container, "Financeiro & Prestação")
    expect(grupo.getAttribute("aria-controls")).toBe("nav-section-financeiro")
    expect(container.querySelector("#app-sidebar-nav").classList.contains("overflow-y-auto")).toBe(true)

    const hamburger = porLabel(container, "Abrir menu de navegação")
    expect(hamburger.tagName).toBe("BUTTON")
    expect(hamburger.getAttribute("aria-controls")).toBe("app-sidebar")
    expect(hamburger.getAttribute("aria-expanded")).toBe("false")
    expect(hamburger.classList.contains("lg:hidden")).toBe(true)

    const closeButton = porLabel(container, "Fechar menu de navegação")
    expect(closeButton).toBeTruthy()
    expect(closeButton.classList.contains("lg:hidden")).toBe(true)

    hamburger.focus()
    hamburger.click()
    await nextTick()
    await nextTick()
    expect(aside.classList.contains("translate-x-0")).toBe(true)
    expect(aside.classList.contains("-translate-x-full")).toBe(false)
    expect(hamburger.getAttribute("aria-expanded")).toBe("true")
    expect(container.querySelector(".fixed.inset-0.z-40")).toBeTruthy()
    expect(document.activeElement).toBe(closeButton)

    closeButton.click()
    await nextTick()
    await nextTick()
    expect(aside.classList.contains("-translate-x-full")).toBe(true)
    expect(hamburger.getAttribute("aria-expanded")).toBe("false")
    expect(document.activeElement).toBe(hamburger)

    hamburger.click()
    await nextTick()
    await nextTick()
    expect(aside.classList.contains("translate-x-0")).toBe(true)
    window.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }))
    await nextTick()
    await nextTick()
    expect(aside.classList.contains("-translate-x-full")).toBe(true)
    expect(document.activeElement).toBe(hamburger)

    hamburger.click()
    await nextTick()
    await nextTick()
    container.querySelector(".fixed.inset-0.z-40").click()
    await nextTick()
    expect(aside.classList.contains("-translate-x-full")).toBe(true)

    hamburger.click()
    await nextTick()
    await nextTick()
    expect(aside.classList.contains("translate-x-0")).toBe(true)
    await router.push("/prestacao")
    await nextTick()
    await nextTick()
    expect(aside.classList.contains("-translate-x-full")).toBe(true)
  })

  it("preserva fetchCondos, condoContextReady e o fallback para o primeiro condomínio da lista", async () => {
    apiClient.get.mockResolvedValueOnce({
      data: [{ id: 77, nome: "Primeiro Condomínio" }],
    })
    const { container, pinia } = await montarLayout({
      desktop: true,
      collapsed: false,
      activeCondominioId: null,
    })
    expect(apiClient.get).toHaveBeenCalledWith("/condominios/")
    expect(useAuthStore(pinia).activeCondominioId).toBe("77")
    expect(container.querySelector(".stub-view")).toBeTruthy()
    expect(container.querySelector("[role='status']")).toBeNull()
  })
})

describe("AppLayout - verificação proativa de expiração de sessão", () => {
  it("reagenda o timer quando o accessToken muda e verifica a sessão no vencimento", async () => {
    const montado = await montarLayout({ desktop: true, collapsed: false })
    const store = useAuthStore(montado.pinia)
    const spy = vi.spyOn(store, "checkSessionExpiration")
    vi.useFakeTimers()
    vi.setSystemTime(new Date("2026-01-01T00:00:00.000Z"))
    try {
      const agora = Math.floor(Date.now() / 1000)
      store.accessToken = createJwt(agora + 30)
      await nextTick()

      vi.advanceTimersByTime(10_000)
      expect(spy).not.toHaveBeenCalled()

      // Novo token reagenda o timer e descarta o vencimento anterior.
      store.accessToken = createJwt(agora + 60)
      await nextTick()

      vi.advanceTimersByTime(50_999)
      expect(spy).not.toHaveBeenCalled()

      vi.advanceTimersByTime(1)
      expect(spy).toHaveBeenCalledTimes(1)
    } finally {
      vi.useRealTimers()
    }
  })

  it("verifica a sessão em visibilitychange visível e em focus, ignorando hidden, e limpa listeners no unmount", async () => {
    const montado = await montarLayout({ desktop: true, collapsed: false })
    const store = useAuthStore(montado.pinia)
    const spy = vi.spyOn(store, "checkSessionExpiration")
    try {
      Object.defineProperty(document, "visibilityState", {
        configurable: true,
        get: () => "hidden",
      })
      document.dispatchEvent(new Event("visibilitychange"))
      expect(spy).not.toHaveBeenCalled()

      Object.defineProperty(document, "visibilityState", {
        configurable: true,
        get: () => "visible",
      })
      document.dispatchEvent(new Event("visibilitychange"))
      expect(spy).toHaveBeenCalledTimes(1)

      window.dispatchEvent(new Event("focus"))
      expect(spy).toHaveBeenCalledTimes(2)

      desmontar(montado)
      document.dispatchEvent(new Event("visibilitychange"))
      window.dispatchEvent(new Event("focus"))
      expect(spy).toHaveBeenCalledTimes(2)
    } finally {
      delete document.visibilityState
    }
  })

  it("não agenda timer para token mock não-JWT", async () => {
    const montado = await montarLayout({ desktop: true, collapsed: false })
    const store = useAuthStore(montado.pinia)
    const spy = vi.spyOn(store, "checkSessionExpiration")
    vi.useFakeTimers()
    try {
      store.accessToken = "access-mock"
      await nextTick()

      vi.advanceTimersByTime(2_147_483_647)
      expect(spy).not.toHaveBeenCalled()
    } finally {
      vi.useRealTimers()
    }
  })
})
