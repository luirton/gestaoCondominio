// @vitest-environment jsdom
import { beforeEach, describe, expect, it } from "vitest"
import { createPinia, setActivePinia } from "pinia"
import router from "./index"
import { PASSWORD_RESET_PATH } from "@/config/appPaths"
import { useAuthStore } from "@/stores/auth"

const SESSION_KEYS = ["access_token", "refresh_token", "user_data", "active_profile", "active_condominio_id"]

function encodeSegment(value) {
  return btoa(JSON.stringify(value)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "")
}

function createJwt(payload) {
  return `${encodeSegment({ alg: "HS256", typ: "JWT" })}.${encodeSegment(payload)}.${encodeSegment("assinatura")}`
}

function configurarSessaoJwt({ accessExp, refreshExp, perfil = "SINDICO" }) {
  localStorage.clear()
  const access = createJwt({ exp: accessExp, sub: "usuario_teste" })
  const refresh = createJwt({ exp: refreshExp, sub: "usuario_teste" })
  localStorage.setItem("access_token", access)
  localStorage.setItem("refresh_token", refresh)
  localStorage.setItem(
    "user_data",
    JSON.stringify({ id: 1, username: "usuario_teste", perfil_principal: perfil })
  )
  localStorage.setItem("active_profile", perfil)
  localStorage.setItem("active_condominio_id", "10")
  setActivePinia(createPinia())
  return { access, refresh }
}

function configurarAnonimo() {
  localStorage.clear()
  setActivePinia(createPinia())
}

function configurarAutenticado(perfil, userExtra = {}, { activeProfile = perfil } = {}) {
  localStorage.clear()
  localStorage.setItem("access_token", "token-de-teste")
  localStorage.setItem("refresh_token", "refresh-de-teste")
  localStorage.setItem(
    "user_data",
    JSON.stringify({
      id: 1,
      username: "usuario_teste",
      perfil_principal: perfil,
      ...userExtra,
    })
  )
  if (activeProfile !== null) {
    localStorage.setItem("active_profile", activeProfile)
  }
  setActivePinia(createPinia())
}

async function navegar(path) {
  await router.push(path)
  return router.currentRoute.value
}

beforeEach(async () => {
  configurarAnonimo()
  if (router.currentRoute.value.path !== PASSWORD_RESET_PATH) {
    await router.replace(PASSWORD_RESET_PATH)
  }
})

describe("router - rotas públicas e redirecionamento de não autenticados", () => {
  it("permite acesso anônimo à rota pública de redefinição de senha", async () => {
    configurarAnonimo()
    await router.replace("/login")

    const rota = await navegar(PASSWORD_RESET_PATH)

    expect(rota.path).toBe(PASSWORD_RESET_PATH)
    expect(rota.name).toBe("RedefinirSenha")
  })

  it("mantém a rota pública de redefinição de senha acessível com sessão autenticada", async () => {
    configurarAutenticado("SINDICO")
    expect((await navegar("/")).name).toBe("Dashboard")

    const rota = await navegar(PASSWORD_RESET_PATH)

    expect(rota.path).toBe(PASSWORD_RESET_PATH)
    expect(rota.name).toBe("RedefinirSenha")
  })

  it("redireciona visitante não autenticado de rota protegida para /login", async () => {
    configurarAnonimo()

    const rota = await navegar("/inadimplencia")

    expect(rota.path).toBe("/login")
    expect(rota.name).toBe("Login")
  })

  it("redireciona visitante não autenticado da raiz para /login", async () => {
    configurarAnonimo()

    const rota = await navegar("/")

    expect(rota.path).toBe("/login")
    expect(rota.name).toBe("Login")
  })

  it("redireciona rota inexistente de visitante não autenticado para /login", async () => {
    configurarAnonimo()

    const rota = await navegar("/rota-que-nao-existe")

    expect(rota.path).toBe("/login")
    expect(rota.name).toBe("Login")
  })

  it("redireciona rota inexistente de usuário autenticado para o dashboard", async () => {
    configurarAutenticado("SINDICO")

    const rota = await navegar("/rota-que-nao-existe")

    expect(rota.path).toBe("/")
    expect(rota.name).toBe("Dashboard")
  })

  it("redireciona usuário autenticado que tenta acessar /login para a raiz", async () => {
    configurarAutenticado("SINDICO")

    const rota = await navegar("/login")

    expect(rota.path).toBe("/")
    expect(rota.name).toBe("Dashboard")
  })

  it("redireciona INQUILINO autenticado que tenta /login para /meu-espaco", async () => {
    configurarAutenticado("INQUILINO")

    const rota = await navegar("/login")

    expect(rota.path).toBe("/meu-espaco")
    expect(rota.name).toBe("MeuEspaco")
  })
})

describe("router - controle de acesso por perfil (RBAC)", () => {
  it.each([
    ["/", "Dashboard"],
    ["/condominios", "Condominios"],
    ["/unidades", "Unidades"],
    ["/pessoas", "Pessoas"],
    ["/vinculos", "Vinculos"],
    ["/funcionarios", "Funcionarios"],
    ["/cargos", "Cargos"],
    ["/usuarios", "Usuarios"],
    ["/configuracao-smtp", "ConfiguracaoSmtp"],
    ["/inadimplencia", "Inadimplencia"],
    ["/boletos", "EnvioBoletos"],
    ["/prestacao", "PrestacaoDashboard"],
    ["/prestacao/periodos", "PrestacaoPeriodos"],
    ["/prestacao/pagamentos/42", "PrestacaoPagamentos"],
    ["/prestacao/despesas/42", "PrestacaoDespesas"],
    ["/prestacao/relatorio/42", "PrestacaoRelatorio"],
    ["/prestacao/morador", "PrestacaoMorador"],
  ])("permite SINDICO acessar %s", async (path, name) => {
    configurarAutenticado("SINDICO")

    const rota = await navegar(path)

    expect(rota.path).toBe(path)
    expect(rota.name).toBe(name)
  })

  it("permite SUBSINDICO acessar gestão de usuários e configuração de SMTP", async () => {
    configurarAutenticado("SUBSINDICO")

    expect((await navegar("/usuarios")).name).toBe("Usuarios")
    expect((await navegar("/configuracao-smtp")).name).toBe("ConfiguracaoSmtp")
    expect((await navegar("/prestacao/periodos")).name).toBe("PrestacaoPeriodos")
  })

  it("permite CONSELHEIRO nas rotas de prestação, mas o redireciona ao tentar /usuarios", async () => {
    configurarAutenticado("CONSELHEIRO")

    expect((await navegar("/prestacao")).name).toBe("PrestacaoDashboard")
    expect((await navegar("/prestacao/morador")).name).toBe("PrestacaoMorador")
    expect((await navegar("/reservas")).name).toBe("ReservasDeck")

    const bloqueada = await navegar("/usuarios")

    expect(bloqueada.path).toBe("/")
    expect(bloqueada.name).toBe("Dashboard")
  })

  it("permite CONDOMINO nas rotas do morador e o redireciona de rota administrativa para /meu-espaco", async () => {
    configurarAutenticado("CONDOMINO")

    expect((await navegar("/minhas-financas")).name).toBe("MinhasFinancas")
    expect((await navegar("/prestacao/relatorio/3")).name).toBe("PrestacaoRelatorio")
    expect((await navegar("/meu-espaco")).name).toBe("MeuEspaco")

    const bloqueada = await navegar("/inadimplencia")

    expect(bloqueada.path).toBe("/meu-espaco")
    expect(bloqueada.name).toBe("MeuEspaco")
  })

  it("redireciona INQUILINO de rota administrativa para /meu-espaco", async () => {
    configurarAutenticado("INQUILINO")

    const rota = await navegar("/inadimplencia")

    expect(rota.path).toBe("/meu-espaco")
    expect(rota.name).toBe("MeuEspaco")
  })

  it("redireciona INQUILINO da raiz (dashboard não permitido) para /meu-espaco", async () => {
    configurarAutenticado("INQUILINO")

    const rota = await navegar("/")

    expect(rota.path).toBe("/meu-espaco")
    expect(rota.name).toBe("MeuEspaco")
  })

  it("permite INQUILINO nas rotas do morador e de reservas", async () => {
    configurarAutenticado("INQUILINO")

    expect((await navegar("/meu-espaco")).name).toBe("MeuEspaco")
    expect((await navegar("/minhas-financas")).name).toBe("MinhasFinancas")
    expect((await navegar("/reservas")).name).toBe("ReservasDeck")
  })

  it("permite FUNCIONARIO no dashboard e reservas, mas bloqueia inadimplência e meu-espaco", async () => {
    configurarAutenticado("FUNCIONARIO")

    expect((await navegar("/")).name).toBe("Dashboard")
    expect((await navegar("/reservas")).name).toBe("ReservasDeck")

    const inadimplencia = await navegar("/inadimplencia")
    expect(inadimplencia.path).toBe("/")
    expect(inadimplencia.name).toBe("Dashboard")

    const meuEspaco = await navegar("/meu-espaco")
    expect(meuEspaco.path).toBe("/")
    expect(meuEspaco.name).toBe("Dashboard")
  })
})

describe("router - regra especial de superusuário", () => {
  it("libera superusuário sem perfil ativo mesmo quando o perfil principal é restrito", async () => {
    configurarAutenticado(
      "CONDOMINO",
      { is_superuser: true },
      { activeProfile: null }
    )

    const rota = await navegar("/inadimplencia")

    expect(rota.path).toBe("/inadimplencia")
    expect(rota.name).toBe("Inadimplencia")
  })

  it("não ignora allowedRoles quando o superusuário está simulando um perfil restrito", async () => {
    configurarAutenticado(
      "CONDOMINO",
      { is_superuser: true, perfil_principal: "SINDICO" },
      { activeProfile: "CONDOMINO" }
    )

    const rota = await navegar("/inadimplencia")

    expect(rota.path).toBe("/meu-espaco")
    expect(rota.name).toBe("MeuEspaco")
  })

  it("libera rotas administrativas quando o superusuário simula o perfil SINDICO", async () => {
    configurarAutenticado(
      "CONDOMINO",
      { is_superuser: true, perfil_principal: "CONDOMINO" },
      { activeProfile: "SINDICO" }
    )

    const rota = await navegar("/usuarios")

    expect(rota.path).toBe("/usuarios")
    expect(rota.name).toBe("Usuarios")
  })
})

describe("router - sessão expirada e janela deslizante", () => {
  it("limpa a sessão expirada e redireciona rota protegida para /login?motivo=sessao_expirada", async () => {
    const agora = Math.floor(Date.now() / 1000)
    configurarSessaoJwt({ accessExp: agora - 3600, refreshExp: agora - 60 })
    const store = useAuthStore()
    expect(store.isAuthenticated).toBe(true)

    const rota = await navegar("/inadimplencia")

    expect(rota.path).toBe("/login")
    expect(rota.name).toBe("Login")
    expect(rota.query).toEqual({ motivo: "sessao_expirada" })
    SESSION_KEYS.forEach((key) => expect(localStorage.getItem(key)).toBeNull())
    expect(store.user).toBeNull()
    expect(store.accessToken).toBeNull()
    expect(store.refreshToken).toBeNull()
    expect(store.activeProfile).toBeNull()
    expect(store.activeCondominioId).toBeNull()
    expect(store.isAuthenticated).toBe(false)
  })

  it("não entra em loop no guestOnly de /login com access e refresh expirados", async () => {
    const agora = Math.floor(Date.now() / 1000)
    configurarSessaoJwt({ accessExp: agora - 10, refreshExp: agora - 60 })

    const rota = await navegar("/login?motivo=sessao_expirada")

    expect(rota.path).toBe("/login")
    expect(rota.name).toBe("Login")
    expect(rota.query).toEqual({ motivo: "sessao_expirada" })
    SESSION_KEYS.forEach((key) => expect(localStorage.getItem(key)).toBeNull())

    const novamente = await navegar("/login")
    expect(novamente.path).toBe("/login")
    expect(novamente.name).toBe("Login")
  })

  it("mantém autenticado com access JWT válido mesmo quando o refresh expirou", async () => {
    const agora = Math.floor(Date.now() / 1000)
    const { access, refresh } = configurarSessaoJwt({
      accessExp: agora + 1800,
      refreshExp: agora - 60,
    })
    const store = useAuthStore()

    const rota = await navegar("/inadimplencia")

    expect(rota.path).toBe("/inadimplencia")
    expect(rota.name).toBe("Inadimplencia")
    expect(localStorage.getItem("access_token")).toBe(access)
    expect(localStorage.getItem("refresh_token")).toBe(refresh)
    expect(store.accessToken).toBe(access)
    expect(store.refreshToken).toBe(refresh)
  })

  it("mantém autenticado com access expirado quando o refresh ainda é válido", async () => {
    const agora = Math.floor(Date.now() / 1000)
    const { access, refresh } = configurarSessaoJwt({
      accessExp: agora - 10,
      refreshExp: agora + 86400,
    })
    const store = useAuthStore()

    const rota = await navegar("/login")

    expect(rota.path).toBe("/")
    expect(rota.name).toBe("Dashboard")
    expect(localStorage.getItem("access_token")).toBe(access)
    expect(localStorage.getItem("refresh_token")).toBe(refresh)
    expect(store.accessToken).toBe(access)
    expect(store.isAuthenticated).toBe(true)
  })
})
