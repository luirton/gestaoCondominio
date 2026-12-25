// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"
import { createApp, h, nextTick } from "vue"
import { createMemoryHistory, createRouter, RouterView } from "vue-router"
import LoginView from "./LoginView.vue"

const mocks = vi.hoisted(() => ({
  state: { error: null, currentRole: "SINDICO" },
  login: vi.fn(),
  requestPasswordReset: vi.fn(),
}))

vi.mock("@/stores/auth", () => ({
  useAuthStore: () => ({
    login: mocks.login,
    get error() {
      return mocks.state.error
    },
    get currentRole() {
      return mocks.state.currentRole
    },
  }),
}))

vi.mock("@/api/auth", () => ({
  default: { requestPasswordReset: mocks.requestPasswordReset },
}))

const apps = []
const flushPromises = () => new Promise((resolve) => setTimeout(resolve, 0))

const TITULO_BANNER = "Sua sessão expirou por inatividade."
const DESCRICAO_BANNER =
  "Por segurança, encerramos o acesso após 30 minutos sem uso. Faça login novamente para continuar."

async function montarLogin(query = "") {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: "/login", name: "Login", component: LoginView },
      {
        path: "/",
        name: "Dashboard",
        component: { render: () => h("div", { class: "dashboard-stub" }, "dashboard") },
      },
    ],
  })
  await router.push(`/login${query}`)
  await router.isReady()

  const container = document.createElement("div")
  document.body.appendChild(container)
  const app = createApp({ render: () => h(RouterView) })
  app.use(router)
  app.mount(container)
  apps.push({ app, container })
  await flushPromises()
  await nextTick()
  return { app, container, router }
}

function getBanner(container) {
  return container.querySelector('[role="status"]')
}

function submeterFormulario(container) {
  const form = container.querySelector("form")
  form.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }))
}

function digitar(input, valor) {
  input.value = valor
  input.dispatchEvent(new Event("input", { bubbles: true }))
}

beforeEach(() => {
  vi.clearAllMocks()
  mocks.state.error = null
  mocks.state.currentRole = "SINDICO"
  mocks.login.mockResolvedValue(true)
  mocks.requestPasswordReset.mockResolvedValue({ data: {} })
})

afterEach(() => {
  while (apps.length) {
    const { app, container } = apps.pop()
    app.unmount()
    container.remove()
  }
  document.body.innerHTML = ""
})

describe("LoginView - banner de sessão expirada", () => {
  it("exibe o banner âmbar acessível com motivo=sessao_expirada e limpa apenas o motivo da query", async () => {
    const { container, router } = await montarLogin("?motivo=sessao_expirada&cpf=52998224725")

    const banner = getBanner(container)
    expect(banner).toBeTruthy()
    expect(banner.getAttribute("aria-live")).toBe("polite")
    expect(banner.getAttribute("aria-atomic")).toBe("true")
    expect(banner.classList.contains("flex")).toBe(true)
    expect(banner.classList.contains("items-start")).toBe(true)
    expect(banner.classList.contains("gap-2.5")).toBe(true)
    expect(banner.classList.contains("rounded-xl")).toBe(true)
    expect(banner.classList.contains("border-amber-200")).toBe(true)
    expect(banner.classList.contains("bg-amber-50")).toBe(true)
    expect(banner.classList.contains("p-3.5")).toBe(true)
    expect(banner.classList.contains("text-amber-900")).toBe(true)
    expect(banner.textContent).toContain(TITULO_BANNER)
    expect(banner.textContent).toContain(DESCRICAO_BANNER)

    const iconeRelogio = banner.querySelector("svg.text-amber-700")
    expect(iconeRelogio).toBeTruthy()
    expect(iconeRelogio.getAttribute("aria-hidden")).toBe("true")
    expect(iconeRelogio.classList.contains("h-4")).toBe(true)
    expect(iconeRelogio.classList.contains("w-4")).toBe(true)
    expect(iconeRelogio.classList.contains("shrink-0")).toBe(true)

    const titulo = [...banner.querySelectorAll("p")].find((p) => p.textContent === TITULO_BANNER)
    expect(titulo).toBeTruthy()
    expect(titulo.classList.contains("font-semibold")).toBe(true)
    expect(titulo.classList.contains("leading-snug")).toBe(true)
    expect(titulo.classList.contains("text-amber-900")).toBe(true)

    const descricao = [...banner.querySelectorAll("p")].find((p) => p.textContent === DESCRICAO_BANNER)
    expect(descricao).toBeTruthy()
    expect(descricao.classList.contains("mt-0.5")).toBe(true)
    expect(descricao.classList.contains("text-xs")).toBe(true)
    expect(descricao.classList.contains("leading-relaxed")).toBe(true)
    expect(descricao.classList.contains("text-amber-800")).toBe(true)

    const fechar = banner.querySelector('[aria-label="Fechar aviso de sessão expirada"]')
    expect(fechar).toBeTruthy()
    expect(fechar.getAttribute("type")).toBe("button")
    expect(fechar.classList.contains("rounded-lg")).toBe(true)
    expect(fechar.classList.contains("text-amber-800")).toBe(true)
    expect(fechar.classList.contains("hover:bg-amber-100")).toBe(true)
    expect(fechar.classList.contains("focus-visible:outline-brand-600")).toBe(true)
    expect(fechar.querySelector("svg")).toBeTruthy()

    expect(router.currentRoute.value.path).toBe("/login")
    expect(router.currentRoute.value.query).toEqual({ cpf: "52998224725" })
    expect(container.querySelector("#login-username").value).toBe("529.982.247-25")
  })

  it("não exibe banner sem motivo=sessao_expirada", async () => {
    const { container } = await montarLogin()

    expect(getBanner(container)).toBeNull()
    expect(container.querySelector('[aria-label="Fechar aviso de sessão expirada"]')).toBeNull()
  })

  it("fecha o banner ao clicar no botão X", async () => {
    const { container } = await montarLogin("?motivo=sessao_expirada")
    expect(getBanner(container)).toBeTruthy()

    container.querySelector('[aria-label="Fechar aviso de sessão expirada"]').click()
    await nextTick()

    expect(getBanner(container)).toBeNull()
  })

  it("oculta o banner ao submeter o formulário", async () => {
    const { container, router } = await montarLogin("?motivo=sessao_expirada")
    expect(getBanner(container)).toBeTruthy()

    submeterFormulario(container)
    await flushPromises()
    await nextTick()

    expect(mocks.login).toHaveBeenCalledTimes(1)
    expect(getBanner(container)).toBeNull()
    await vi.waitFor(() => expect(router.currentRoute.value.path).toBe("/"))
  })

  it("mantém o banner enquanto o usuário digita no usuário ou na senha", async () => {
    const { container } = await montarLogin("?motivo=sessao_expirada")
    const username = container.querySelector("#login-username")
    const password = container.querySelector("#login-password")

    digitar(username, "52998224725")
    await nextTick()
    expect(username.value).toBe("529.982.247-25")
    expect(getBanner(container)).toBeTruthy()

    digitar(password, "segredo")
    await nextTick()
    expect(getBanner(container)).toBeTruthy()
  })

  it("oculta o banner e mostra o alerta de erro quando o login falha (nunca empilha os dois)", async () => {
    mocks.login.mockRejectedValueOnce(new Error("401"))
    const { container } = await montarLogin("?motivo=sessao_expirada")
    expect(getBanner(container)).toBeTruthy()

    submeterFormulario(container)
    await flushPromises()
    await nextTick()

    expect(getBanner(container)).toBeNull()
    const alerta = container.querySelector('[role="alert"]')
    expect(alerta).toBeTruthy()
    expect(alerta.textContent).toContain("Falha na autenticação. Verifique suas credenciais.")
  })

  it("limpa a mensagem de erro ao digitar no usuário e na senha", async () => {
    mocks.login.mockRejectedValue(new Error("401"))
    const { container } = await montarLogin("?motivo=sessao_expirada")
    const username = container.querySelector("#login-username")
    const password = container.querySelector("#login-password")

    submeterFormulario(container)
    await flushPromises()
    await nextTick()
    expect(container.querySelector('[role="alert"]')).toBeTruthy()

    digitar(username, "joao")
    await nextTick()
    expect(container.querySelector('[role="alert"]')).toBeNull()
    expect(getBanner(container)).toBeNull()

    submeterFormulario(container)
    await flushPromises()
    await nextTick()
    expect(container.querySelector('[role="alert"]')).toBeTruthy()

    digitar(password, "nova-senha")
    await nextTick()
    expect(container.querySelector('[role="alert"]')).toBeNull()
    expect(getBanner(container)).toBeNull()
  })
})
