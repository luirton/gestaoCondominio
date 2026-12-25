import { readFileSync } from "node:fs"
import { fileURLToPath } from "node:url"
import { describe, expect, it, vi } from "vitest"
import { compile } from "@vue/compiler-dom"

const htmlPath = fileURLToPath(new URL("../../admin-painel/index.html", import.meta.url))
const html = readFileSync(htmlPath, "utf8")

function countMatches(source, pattern) {
  return [...source.matchAll(pattern)].length
}

function extractAppTemplate(source) {
  const inlineScriptIndex = source.indexOf("<script>")
  const beforeInlineScript =
    inlineScriptIndex === -1 ? source : source.slice(0, inlineScriptIndex)
  const openTag = beforeInlineScript.match(/<div\b[^>]*\bid="app"[^>]*>/)
  if (!openTag) return null
  const start = openTag.index + openTag[0].length
  const end = beforeInlineScript.lastIndexOf("</div>")
  if (end <= start) return null
  return beforeInlineScript.slice(start, end)
}

function extractInlineScript(source) {
  const match = source.match(/<script>([\s\S]*?)<\/script>/)
  return match ? match[1] : null
}

describe("admin-painel/index.html - integridade do template e do script", () => {
  it("compila o template do elemento #app com @vue/compiler-dom sem erros", () => {
    const template = extractAppTemplate(html)
    expect(template).toBeTruthy()

    const errors = []
    const result = compile(template, {
      mode: "module",
      onError: (error) => errors.push(error),
    })

    expect(errors).toHaveLength(0)
    expect(result.code.length).toBeGreaterThan(0)
  })

  it("mantém o script inline com sintaxe JavaScript válida", () => {
    const inlineScript = extractInlineScript(html)

    expect(inlineScript).toBeTruthy()
    expect(inlineScript.trim().length).toBeGreaterThan(0)
    expect(() => new Function(inlineScript)).not.toThrow()
  })
})

describe("admin-painel/index.html - regressões WCAG e integridade", () => {
  it("não utiliza confirm() nem alert() nativos", () => {
    expect(countMatches(html, /\bconfirm\s*\(/g)).toBe(0)
    expect(countMatches(html, /\balert\s*\(/g)).toBe(0)
  })

  it("não utiliza a classe backdrop-blur-xs", () => {
    expect(countMatches(html, /backdrop-blur-xs/g)).toBe(0)
  })

  it("possui ao menos três diálogos declarados com role dialog", () => {
    expect(countMatches(html, /role=["']dialog["']/g)).toBeGreaterThanOrEqual(3)
  })

  it("associa todos os elementos label a um campo via for", () => {
    const labels = [...html.matchAll(/<label\b[^>]*>/g)].map((match) => match[0])
    const labelsSemFor = labels.filter(
      (tag) => !/\s(?::|v-bind:)?for\s*=/.test(tag)
    )

    expect(labels.length).toBeGreaterThan(0)
    expect(labelsSemFor).toEqual([])
  })

  it("não possui IDs estáticos duplicados", () => {
    const staticIds = [...html.matchAll(/(?<![:\w-])id="([^"]+)"/g)].map(
      (match) => match[1]
    )
    const duplicados = [
      ...new Set(staticIds.filter((id, index) => staticIds.indexOf(id) !== index)),
    ]

    expect(staticIds.length).toBeGreaterThan(0)
    expect(duplicados).toEqual([])
  })
})

describe("admin-painel/index.html - sessão deslizante e expiração", () => {
  const inlineScript = extractInlineScript(html)

  function carregarGetJwtExpMs() {
    const match = inlineScript.match(/function getJwtExpMs\(rawToken\) \{[\s\S]*?\n    \}/)
    expect(match).toBeTruthy()
    return new Function(`${match[0]}; return getJwtExpMs`)()
  }

  it("getJwtExpMs decodifica exp de JWT base64url e retorna null para tokens inválidos", () => {
    const getJwtExpMs = carregarGetJwtExpMs()
    const encode = (value) => Buffer.from(JSON.stringify(value), "utf8").toString("base64url")
    const jwt = `${encode({ alg: "HS256", typ: "JWT" })}.${encode({ exp: 1700000000, sub: "admin" })}.${encode("sig")}`
    const jwtUtf8 = `${encode({ alg: "HS256" })}.${encode({ exp: 1700000500, x: "?😀" })}.${encode("sig")}`

    expect(getJwtExpMs(jwt)).toBe(1700000000000)
    expect(getJwtExpMs(jwtUtf8)).toBe(1700000500000)
    expect(getJwtExpMs(null)).toBeNull()
    expect(getJwtExpMs(undefined)).toBeNull()
    expect(getJwtExpMs("")).toBeNull()
    expect(getJwtExpMs("token-admin")).toBeNull()
    expect(
      getJwtExpMs(`${encode({ alg: "HS256" })}.${encode({ sub: "sem-exp" })}.${encode("sig")}`)
    ).toBeNull()
    expect(
      getJwtExpMs(`${encode({ alg: "HS256" })}.${encode({ exp: "1700000000" })}.${encode("sig")}`)
    ).toBeNull()
  })

  it("script registra o interceptor de sessão, adota x-session-access-token sem downgrade e encerra no 401", () => {
    expect(inlineScript).toContain("axios.interceptors.response.use")
    expect(inlineScript).toContain("adminSessionInterceptorInstalled")
    expect(inlineScript).toContain('"x-session-access-token"')
    expect(inlineScript).toContain('response.headers?.["x-session-access-token"]')
    expect(inlineScript).toContain('response.headers?.get?.("x-session-access-token")')
    expect(inlineScript).toContain("const currentExp = getJwtExpMs(currentToken)")
    expect(inlineScript).toContain("const candidateExp = getJwtExpMs(renewed)")
    expect(inlineScript).toContain("candidateExp > currentExp")
    expect(inlineScript).toContain('adminSessionBridge.token.value = renewed')
    expect(inlineScript).toContain('localStorage.setItem("admin_root_token", renewed)')
    expect(inlineScript).toContain("axios.defaults.headers.common.Authorization")
    expect(inlineScript).toContain("error?.config?.url")
    expect(inlineScript).toContain("error?.response?.status === 401")
    expect(inlineScript).toContain('!url.includes("/token/")')
    expect(inlineScript).toContain('!url.includes("/auth/logout/")')
    expect(inlineScript).toContain('adminSessionBridge.token.value = ""')
    expect(inlineScript).toContain("adminSessionBridge.user.value = null")
    expect(inlineScript).toContain(
      "Sessão expirada por inatividade (30 minutos). Faça login novamente."
    )
    expect(inlineScript).toContain("adminSessionBridge.loginError.value =")
    expect(inlineScript).toContain("delete axios.defaults.headers.common.Authorization")
    expect(inlineScript).toContain("const savedExp = getJwtExpMs(savedToken)")
    expect(inlineScript).toContain("savedExp <= Date.now()")
    for (const key of ["admin_root_token", "admin_root_refresh", "admin_root_user"]) {
      expect(inlineScript).toContain(`localStorage.removeItem("${key}")`)
    }
  })

  function montarRuntimeAdmin(initialStorage = {}, initialAuthHeader = undefined) {
    const store = new Map(Object.entries(initialStorage))
    const localStorageMock = {
      getItem: (key) => (store.has(key) ? store.get(key) : null),
      setItem: (key, value) => store.set(key, String(value)),
      removeItem: (key) => store.delete(key),
    }

    let onSuccess = null
    let onError = null
    const axiosMock = {
      defaults: {
        headers: {
          common: initialAuthHeader ? { Authorization: initialAuthHeader } : {},
        },
      },
      interceptors: {
        response: {
          use: (ok, err) => {
            onSuccess = ok
            onError = err
          },
        },
      },
      post: vi.fn().mockResolvedValue({ data: {} }),
      get: vi.fn().mockResolvedValue({ data: {} }),
    }

    let setupResult = null
    const vueMock = {
      createApp: (definition) => ({
        component: () => {},
        mount: () => {
          setupResult = definition.setup()
        },
      }),
      ref: (value) => ({ value }),
      computed: (getter) => ({
        get value() {
          return getter()
        },
      }),
      onMounted: () => {},
      onBeforeUnmount: () => {},
      nextTick: (cb) => Promise.resolve().then(() => cb?.()),
    }

    const windowMock = {
      location: { protocol: "http:", hostname: "localhost", port: "5174" },
      addEventListener: () => {},
      removeEventListener: () => {},
    }
    const documentMock = {
      querySelector: () => null,
      getElementById: () => null,
      activeElement: null,
    }

    new Function("Vue", "axios", "localStorage", "window", "document", inlineScript)(
      vueMock,
      axiosMock,
      localStorageMock,
      windowMock,
      documentMock
    )

    return {
      setupResult,
      store,
      axiosMock,
      get onSuccess() {
        return onSuccess
      },
      get onError() {
        return onError
      },
    }
  }

  function criarJwt(expSeconds) {
    const encode = (value) => Buffer.from(JSON.stringify(value), "utf8").toString("base64url")
    return `${encode({ alg: "HS256", typ: "JWT" })}.${encode({ exp: expSeconds, sub: "root" })}.${encode("sig")}`
  }

  it("não ressuscita sessão quando resposta atrasada traz x-session-access-token sem sessão ativa", () => {
    const futuro = criarJwt(Math.floor(Date.now() / 1000) + 600)

    // Sem sessão alguma
    const semSessao = montarRuntimeAdmin({})
    semSessao.onSuccess({ headers: { "x-session-access-token": futuro } })
    expect(semSessao.setupResult.token.value).toBe("")
    expect(semSessao.store.has("admin_root_token")).toBe(false)
    expect(semSessao.axiosMock.defaults.headers.common.Authorization).toBeUndefined()

    // Com token em memória, mas storage já limpo (ex.: logout em outra aba)
    const tokenAtivo = criarJwt(Math.floor(Date.now() / 1000) + 120)
    const aposLogoutOutraAba = montarRuntimeAdmin({
      admin_root_token: tokenAtivo,
      admin_root_user: JSON.stringify({ username: "root" }),
    })
    aposLogoutOutraAba.store.delete("admin_root_token")
    aposLogoutOutraAba.onSuccess({ headers: { "x-session-access-token": futuro } })
    expect(aposLogoutOutraAba.store.has("admin_root_token")).toBe(false)
    expect(aposLogoutOutraAba.setupResult.token.value).toBe(tokenAtivo)
    expect(aposLogoutOutraAba.axiosMock.defaults.headers.common.Authorization).toBeUndefined()

    // Com sessão ativa em memória e no storage: renova normalmente
    const sessaoAtiva = montarRuntimeAdmin({
      admin_root_token: tokenAtivo,
      admin_root_user: JSON.stringify({ username: "root" }),
    })
    sessaoAtiva.onSuccess({ headers: { "x-session-access-token": futuro } })
    expect(sessaoAtiva.setupResult.token.value).toBe(futuro)
    expect(sessaoAtiva.store.get("admin_root_token")).toBe(futuro)
    expect(sessaoAtiva.axiosMock.defaults.headers.common.Authorization).toBe(`Bearer ${futuro}`)
  })

  it("remove axios.defaults.headers.common.Authorization no 401 e no logout", async () => {
    const tokenValido = criarJwt(Math.floor(Date.now() / 1000) + 300)

    const ctx401 = montarRuntimeAdmin(
      {
        admin_root_token: tokenValido,
        admin_root_refresh: "refresh-1",
        admin_root_user: JSON.stringify({ username: "root" }),
      },
      `Bearer ${tokenValido}`
    )
    const erro401 = { config: { url: "/api/condominios/" }, response: { status: 401 } }
    await expect(ctx401.onError(erro401)).rejects.toBe(erro401)
    expect(ctx401.setupResult.token.value).toBe("")
    expect(ctx401.setupResult.user.value).toBeNull()
    expect(ctx401.store.has("admin_root_token")).toBe(false)
    expect(ctx401.store.has("admin_root_refresh")).toBe(false)
    expect(ctx401.store.has("admin_root_user")).toBe(false)
    expect("Authorization" in ctx401.axiosMock.defaults.headers.common).toBe(false)

    const ctxLogout = montarRuntimeAdmin(
      {
        admin_root_token: tokenValido,
        admin_root_refresh: "refresh-2",
        admin_root_user: JSON.stringify({ username: "root" }),
      },
      `Bearer ${tokenValido}`
    )
    await ctxLogout.setupResult.logout()
    expect(ctxLogout.setupResult.token.value).toBe("")
    expect(ctxLogout.setupResult.user.value).toBeNull()
    expect(ctxLogout.store.has("admin_root_token")).toBe(false)
    expect(ctxLogout.store.has("admin_root_refresh")).toBe(false)
    expect(ctxLogout.store.has("admin_root_user")).toBe(false)
    expect("Authorization" in ctxLogout.axiosMock.defaults.headers.common).toBe(false)
  })

  it("descarta token expirado no load inicial e preserva token mock sem exp", () => {
    const expirado = criarJwt(Math.floor(Date.now() / 1000) - 60)
    const ctxExpirado = montarRuntimeAdmin(
      {
        admin_root_token: expirado,
        admin_root_refresh: "refresh-exp",
        admin_root_user: JSON.stringify({ username: "root" }),
      },
      `Bearer ${expirado}`
    )
    expect(ctxExpirado.setupResult.token.value).toBe("")
    expect(ctxExpirado.setupResult.user.value).toBeNull()
    expect(ctxExpirado.store.has("admin_root_token")).toBe(false)
    expect(ctxExpirado.store.has("admin_root_refresh")).toBe(false)
    expect(ctxExpirado.store.has("admin_root_user")).toBe(false)
    expect("Authorization" in ctxExpirado.axiosMock.defaults.headers.common).toBe(false)

    const ctxMockSemExp = montarRuntimeAdmin({
      admin_root_token: "token-mock-legado",
      admin_root_user: JSON.stringify({ username: "root" }),
    })
    expect(ctxMockSemExp.setupResult.token.value).toBe("token-mock-legado")
    expect(ctxMockSemExp.setupResult.user.value).toEqual({ username: "root" })
  })
})
