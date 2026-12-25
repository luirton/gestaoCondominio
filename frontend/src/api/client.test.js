// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"
import axios from "axios"
import apiClient, {
  API_BASE_URL,
  adoptRenewedAccessToken,
  clearSessionAndRedirect,
} from "./client"

const originalAdapter = apiClient.defaults.adapter
const SESSION_KEYS = ["access_token", "refresh_token", "user_data", "active_profile", "active_condominio_id"]

function toBase64Url(value) {
  const json = typeof value === "string" ? value : JSON.stringify(value)
  return Buffer.from(json, "utf8").toString("base64").replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "")
}

function createJwt(payload, header = { alg: "HS256", typ: "JWT" }) {
  return `${toBase64Url(header)}.${toBase64Url(payload)}.${toBase64Url("signature")}`
}

function nowSeconds() {
  return Math.floor(Date.now() / 1000)
}

function getAuthHeader(config) {
  return config.headers?.get?.("Authorization") || config.headers?.Authorization || ""
}

function rejectUnauthorized(config) {
  const error = new Error("Unauthorized")
  error.config = config
  error.response = {
    status: 401,
    statusText: "Unauthorized",
    data: { detail: "Unauthorized" },
    headers: {},
    config,
  }
  return Promise.reject(error)
}

beforeEach(() => {
  localStorage.clear()
  delete apiClient.defaults.headers.common.Authorization
  window.history.replaceState({}, "", "/")
})

afterEach(() => {
  vi.restoreAllMocks()
  apiClient.defaults.adapter = originalAdapter
  localStorage.clear()
  delete apiClient.defaults.headers.common.Authorization
})

describe("apiClient refresh single-flight", () => {
  it("refreshes once, rotates tokens and replays all concurrent requests with the new Bearer", async () => {
    localStorage.setItem("access_token", "access-antigo")
    localStorage.setItem("refresh_token", "refresh-antigo")

    let resolveRefresh
    const refreshPromise = new Promise((resolve) => {
      resolveRefresh = resolve
    })
    const postSpy = vi.spyOn(axios, "post").mockReturnValue(refreshPromise)

    const seenAuthHeaders = []
    apiClient.defaults.adapter = async (config) => {
      const auth = getAuthHeader(config)
      seenAuthHeaders.push(auth)
      if (auth === "Bearer access-antigo") {
        return rejectUnauthorized(config)
      }
      return {
        data: { url: config.url, auth },
        status: 200,
        statusText: "OK",
        headers: {},
        config,
      }
    }

    const tokenEvents = []
    const onTokensUpdated = (event) => tokenEvents.push(event.detail)
    window.addEventListener("auth:tokens-updated", onTokensUpdated)

    try {
      const urls = ["/protegido/1", "/protegido/2", "/protegido/3", "/protegido/4"]
      const requests = urls.map((url) => apiClient.get(url))

      await vi.waitFor(() => {
        expect(postSpy).toHaveBeenCalledTimes(1)
        expect(seenAuthHeaders.filter((header) => header === "Bearer access-antigo")).toHaveLength(urls.length)
      })

      resolveRefresh({ data: { access: "access-novo", refresh: "refresh-novo" } })
      const responses = await Promise.all(requests)

      expect(postSpy).toHaveBeenCalledTimes(1)
      expect(postSpy).toHaveBeenCalledWith(`${API_BASE_URL}/token/refresh/`, { refresh: "refresh-antigo" })
      expect(localStorage.getItem("access_token")).toBe("access-novo")
      expect(localStorage.getItem("refresh_token")).toBe("refresh-novo")
      expect(apiClient.defaults.headers.common.Authorization).toBe("Bearer access-novo")
      expect(tokenEvents).toEqual([{ access: "access-novo", refresh: "refresh-novo" }])
      expect(responses.map((response) => response.data)).toEqual(
        urls.map((url) => ({ url, auth: "Bearer access-novo" })),
      )
      expect(seenAuthHeaders.filter((header) => header === "Bearer access-novo")).toHaveLength(urls.length)
    } finally {
      window.removeEventListener("auth:tokens-updated", onTokensUpdated)
    }
  })

  it("does not refresh on 401 responses from /token/ or /auth/logout/", async () => {
    localStorage.setItem("refresh_token", "refresh-valido")
    const postSpy = vi.spyOn(axios, "post").mockResolvedValue({ data: { access: "nao-deveria" } })
    apiClient.defaults.adapter = async (config) => rejectUnauthorized(config)

    await expect(apiClient.post("/token/", { username: "morador", password: "senha" }))
      .rejects.toMatchObject({ response: { status: 401 } })
    await expect(apiClient.post("/auth/logout/", { refresh: "refresh-valido" }))
      .rejects.toMatchObject({ response: { status: 401 } })

    expect(postSpy).not.toHaveBeenCalled()
    expect(localStorage.getItem("refresh_token")).toBe("refresh-valido")
  })

  it("rejects the whole pending queue and clears the session when refresh fails", async () => {
    window.history.replaceState({}, "", "/login")
    localStorage.setItem("access_token", "access-antigo")
    localStorage.setItem("refresh_token", "refresh-antigo")
    localStorage.setItem("user_data", '{"id":1}')
    localStorage.setItem("active_profile", "SINDICO")
    localStorage.setItem("active_condominio_id", "10")
    apiClient.defaults.headers.common.Authorization = "Bearer access-antigo"

    let rejectRefresh
    const refreshPromise = new Promise((_, reject) => {
      rejectRefresh = reject
    })
    const postSpy = vi.spyOn(axios, "post").mockReturnValue(refreshPromise)

    const seenAuthHeaders = []
    apiClient.defaults.adapter = async (config) => {
      const auth = getAuthHeader(config)
      seenAuthHeaders.push(auth)
      return rejectUnauthorized(config)
    }

    const requests = [1, 2, 3].map((id) => apiClient.get(`/protegido/${id}`))
    const settledPromise = Promise.allSettled(requests)

    await vi.waitFor(() => {
      expect(postSpy).toHaveBeenCalledTimes(1)
      expect(seenAuthHeaders).toHaveLength(requests.length)
    })

    const refreshError = new Error("refresh expirado")
    rejectRefresh(refreshError)
    const settled = await settledPromise

    expect(settled.every((result) => result.status === "rejected")).toBe(true)
    expect(settled.every((result) => result.reason === refreshError)).toBe(true)
    expect(postSpy).toHaveBeenCalledTimes(1)
    SESSION_KEYS.forEach((key) => expect(localStorage.getItem(key)).toBeNull())
    expect(apiClient.defaults.headers.common.Authorization).toBeFalsy()
  })
})

describe("apiClient renovação por header e expiração de sessão", () => {
  it("adota o header x-session-access-token de uma resposta bem-sucedida", async () => {
    const inicial = createJwt({ exp: nowSeconds() + 100 })
    const renovado = createJwt({ exp: nowSeconds() + 200 })
    localStorage.setItem("access_token", inicial)
    localStorage.setItem("refresh_token", "refresh-preservado")
    apiClient.defaults.headers.common.Authorization = `Bearer ${inicial}`

    const tokenEvents = []
    const onTokensUpdated = (event) => tokenEvents.push(event.detail)
    window.addEventListener("auth:tokens-updated", onTokensUpdated)

    try {
      apiClient.defaults.adapter = async (config) => ({
        data: { ok: true },
        status: 200,
        statusText: "OK",
        headers: { "x-session-access-token": renovado },
        config,
      })

      const response = await apiClient.get("/recurso-protegido")

      expect(response.data).toEqual({ ok: true })
      expect(localStorage.getItem("access_token")).toBe(renovado)
      expect(localStorage.getItem("refresh_token")).toBe("refresh-preservado")
      expect(apiClient.defaults.headers.common.Authorization).toBe(`Bearer ${renovado}`)
      expect(tokenEvents).toEqual([{ access: renovado }])
    } finally {
      window.removeEventListener("auth:tokens-updated", onTokensUpdated)
    }
  })

  it("lê o header x-session-access-token de um AxiosHeaders via get", async () => {
    const base = nowSeconds() + 100
    const inicial = createJwt({ exp: base })
    const renovado = createJwt({ exp: base + 200 })
    localStorage.setItem("access_token", inicial)
    apiClient.defaults.headers.common.Authorization = `Bearer ${inicial}`

    apiClient.defaults.adapter = async (config) => ({
      data: { ok: true },
      status: 200,
      statusText: "OK",
      headers: new axios.AxiosHeaders({ "x-session-access-token": renovado }),
      config,
    })

    await apiClient.get("/recurso-protegido")

    expect(localStorage.getItem("access_token")).toBe(renovado)
    expect(apiClient.defaults.headers.common.Authorization).toBe(`Bearer ${renovado}`)
  })

  it("não rebaixa o access token quando o header traz exp menor ou igual", async () => {
    const base = nowSeconds() + 300
    const atual = createJwt({ exp: base })
    const menor = createJwt({ exp: base - 100 })
    const igual = createJwt({ exp: base })
    localStorage.setItem("access_token", atual)
    apiClient.defaults.headers.common.Authorization = `Bearer ${atual}`

    const tokenEvents = []
    const onTokensUpdated = (event) => tokenEvents.push(event.detail)
    window.addEventListener("auth:tokens-updated", onTokensUpdated)

    try {
      let headerToken = menor
      apiClient.defaults.adapter = async (config) => ({
        data: { ok: true },
        status: 200,
        statusText: "OK",
        headers: { "x-session-access-token": headerToken },
        config,
      })

      await apiClient.get("/recurso-1")
      expect(localStorage.getItem("access_token")).toBe(atual)
      expect(apiClient.defaults.headers.common.Authorization).toBe(`Bearer ${atual}`)
      expect(tokenEvents).toEqual([])

      headerToken = igual
      await apiClient.get("/recurso-2")
      expect(localStorage.getItem("access_token")).toBe(atual)
      expect(apiClient.defaults.headers.common.Authorization).toBe(`Bearer ${atual}`)
      expect(tokenEvents).toEqual([])

      expect(adoptRenewedAccessToken(menor)).toBe(false)
      expect(adoptRenewedAccessToken(igual)).toBe(false)
      expect(adoptRenewedAccessToken("")).toBe(false)
      expect(adoptRenewedAccessToken(null)).toBe(false)
      expect(adoptRenewedAccessToken(undefined)).toBe(false)
      expect(localStorage.getItem("access_token")).toBe(atual)
    } finally {
      window.removeEventListener("auth:tokens-updated", onTokensUpdated)
    }
  })

  it("mantém o token de maior exp quando respostas concorrentes chegam fora de ordem", async () => {
    const base = nowSeconds() + 100
    const inicial = createJwt({ exp: base })
    const media = createJwt({ exp: base + 300 })
    const alta = createJwt({ exp: base + 600 })
    const antiga = createJwt({ exp: base + 200 })
    localStorage.setItem("access_token", inicial)
    apiClient.defaults.headers.common.Authorization = `Bearer ${inicial}`

    const pending = new Map()
    apiClient.defaults.adapter = (config) =>
      new Promise((resolve) => {
        pending.set(config.url, (token) =>
          resolve({
            data: { url: config.url },
            status: 200,
            statusText: "OK",
            headers: { "x-session-access-token": token },
            config,
          }),
        )
      })

    const tokenEvents = []
    const onTokensUpdated = (event) => tokenEvents.push(event.detail)
    window.addEventListener("auth:tokens-updated", onTokensUpdated)

    try {
      const reqMedia = apiClient.get("/concorrente/media")
      const reqAlta = apiClient.get("/concorrente/alta")
      const reqAntiga = apiClient.get("/concorrente/antiga")

      await vi.waitFor(() => {
        expect(pending.has("/concorrente/media")).toBe(true)
        expect(pending.has("/concorrente/alta")).toBe(true)
        expect(pending.has("/concorrente/antiga")).toBe(true)
      })

      // Resposta de exp intermediário chega primeiro e é adotada.
      pending.get("/concorrente/media")(media)
      await reqMedia
      expect(localStorage.getItem("access_token")).toBe(media)
      expect(apiClient.defaults.headers.common.Authorization).toBe(`Bearer ${media}`)
      expect(tokenEvents).toEqual([{ access: media }])

      // Depois chega a de maior exp e substitui.
      pending.get("/concorrente/alta")(alta)
      await reqAlta
      expect(localStorage.getItem("access_token")).toBe(alta)
      expect(apiClient.defaults.headers.common.Authorization).toBe(`Bearer ${alta}`)
      expect(tokenEvents).toEqual([{ access: media }, { access: alta }])

      // Por último chega uma resposta atrasada com exp menor: é ignorada.
      pending.get("/concorrente/antiga")(antiga)
      await reqAntiga
      expect(localStorage.getItem("access_token")).toBe(alta)
      expect(apiClient.defaults.headers.common.Authorization).toBe(`Bearer ${alta}`)
      expect(tokenEvents).toEqual([{ access: media }, { access: alta }])
    } finally {
      window.removeEventListener("auth:tokens-updated", onTokensUpdated)
    }
  })

  it("adota token legado (não-JWT) quando há sessão ativa", () => {
    localStorage.setItem("access_token", "access-legado-anterior")
    const tokenEvents = []
    const onTokensUpdated = (event) => tokenEvents.push(event.detail)
    window.addEventListener("auth:tokens-updated", onTokensUpdated)

    try {
      expect(adoptRenewedAccessToken("access-novo")).toBe(true)
      expect(localStorage.getItem("access_token")).toBe("access-novo")
      expect(apiClient.defaults.headers.common.Authorization).toBe("Bearer access-novo")
      expect(tokenEvents).toEqual([{ access: "access-novo" }])
    } finally {
      window.removeEventListener("auth:tokens-updated", onTokensUpdated)
    }
  })

  it("não ressuscita sessão quando resposta atrasada traz x-session-access-token após logout", async () => {
    window.history.replaceState({}, "", "/login")
    const base = nowSeconds() + 100
    const inicial = createJwt({ exp: base })
    const renovado = createJwt({ exp: base + 600 })
    localStorage.setItem("access_token", inicial)
    apiClient.defaults.headers.common.Authorization = `Bearer ${inicial}`

    let resolveInFlight
    apiClient.defaults.adapter = (config) =>
      new Promise((resolve) => {
        resolveInFlight = () =>
          resolve({
            data: { ok: true },
            status: 200,
            statusText: "OK",
            headers: { "x-session-access-token": renovado },
            config,
          })
      })

    const tokenEvents = []
    const onTokensUpdated = (event) => tokenEvents.push(event.detail)
    window.addEventListener("auth:tokens-updated", onTokensUpdated)

    try {
      const req = apiClient.get("/recurso-em-voo")
      await vi.waitFor(() => {
        expect(typeof resolveInFlight).toBe("function")
      })

      // Simula logout antes da resposta atrasada chegar
      clearSessionAndRedirect()
      expect(localStorage.getItem("access_token")).toBeNull()
      expect(apiClient.defaults.headers.common.Authorization).toBeUndefined()

      resolveInFlight()
      await req

      expect(localStorage.getItem("access_token")).toBeNull()
      expect(apiClient.defaults.headers.common.Authorization).toBeUndefined()
      expect(tokenEvents).toEqual([])
      expect(adoptRenewedAccessToken(renovado)).toBe(false)
      expect(localStorage.getItem("access_token")).toBeNull()
    } finally {
      window.removeEventListener("auth:tokens-updated", onTokensUpdated)
    }
  })

  it("encerra a sessão sem chamar /token/refresh/ quando o refresh JWT já expirou", async () => {
    window.history.replaceState({}, "", "/login")
    const access = createJwt({ exp: nowSeconds() - 10 })
    const refreshExpirado = createJwt({ exp: nowSeconds() - 3600 })
    localStorage.setItem("access_token", access)
    localStorage.setItem("refresh_token", refreshExpirado)
    localStorage.setItem("user_data", '{"id":1}')
    localStorage.setItem("active_profile", "SINDICO")
    localStorage.setItem("active_condominio_id", "10")
    apiClient.defaults.headers.common.Authorization = `Bearer ${access}`

    const postSpy = vi.spyOn(axios, "post").mockResolvedValue({ data: { access: "nao-deveria" } })
    apiClient.defaults.adapter = async (config) => rejectUnauthorized(config)

    const clearedEvents = []
    const onSessionCleared = (event) => clearedEvents.push(event.detail)
    window.addEventListener("auth:session-cleared", onSessionCleared)

    try {
      await expect(apiClient.get("/protegido/1")).rejects.toMatchObject({
        response: { status: 401 },
      })

      expect(postSpy).not.toHaveBeenCalled()
      SESSION_KEYS.forEach((key) => expect(localStorage.getItem(key)).toBeNull())
      expect(apiClient.defaults.headers.common.Authorization).toBeFalsy()
      expect(clearedEvents).toEqual([{ reason: "sessao_expirada" }])
    } finally {
      window.removeEventListener("auth:session-cleared", onSessionCleared)
    }
  })

  it("encerra a sessão sem chamar /token/refresh/ quando não há refresh token", async () => {
    window.history.replaceState({}, "", "/login")
    localStorage.setItem("access_token", "access-sem-refresh")
    localStorage.setItem("user_data", '{"id":1}')
    apiClient.defaults.headers.common.Authorization = "Bearer access-sem-refresh"

    const postSpy = vi.spyOn(axios, "post").mockResolvedValue({ data: { access: "nao-deveria" } })
    apiClient.defaults.adapter = async (config) => rejectUnauthorized(config)

    const clearedEvents = []
    const onSessionCleared = (event) => clearedEvents.push(event.detail)
    window.addEventListener("auth:session-cleared", onSessionCleared)

    try {
      await expect(apiClient.get("/protegido/1")).rejects.toMatchObject({
        response: { status: 401 },
      })

      expect(postSpy).not.toHaveBeenCalled()
      expect(localStorage.getItem("access_token")).toBeNull()
      expect(localStorage.getItem("user_data")).toBeNull()
      expect(apiClient.defaults.headers.common.Authorization).toBeFalsy()
      expect(clearedEvents).toEqual([{ reason: "sessao_expirada" }])
    } finally {
      window.removeEventListener("auth:session-cleared", onSessionCleared)
    }
  })

  it("dispara auth:session-cleared com motivo sessao_expirada quando o refresh falha", async () => {
    window.history.replaceState({}, "", "/login")
    localStorage.setItem("access_token", "access-antigo")
    localStorage.setItem("refresh_token", "refresh-antigo")
    localStorage.setItem("user_data", '{"id":1}')
    apiClient.defaults.headers.common.Authorization = "Bearer access-antigo"

    const refreshError = new Error("refresh recusado")
    const postSpy = vi.spyOn(axios, "post").mockRejectedValue(refreshError)
    apiClient.defaults.adapter = async (config) => rejectUnauthorized(config)

    const clearedEvents = []
    const onSessionCleared = (event) => clearedEvents.push(event.detail)
    window.addEventListener("auth:session-cleared", onSessionCleared)

    try {
      await expect(apiClient.get("/protegido/1")).rejects.toBe(refreshError)

      expect(postSpy).toHaveBeenCalledTimes(1)
      expect(postSpy).toHaveBeenCalledWith(`${API_BASE_URL}/token/refresh/`, {
        refresh: "refresh-antigo",
      })
      SESSION_KEYS.forEach((key) => expect(localStorage.getItem(key)).toBeNull())
      expect(apiClient.defaults.headers.common.Authorization).toBeFalsy()
      expect(clearedEvents).toEqual([{ reason: "sessao_expirada" }])
    } finally {
      window.removeEventListener("auth:session-cleared", onSessionCleared)
    }
  })

  it("clearSessionAndRedirect limpa as 5 chaves, remove Authorization e notifica o motivo", () => {
    window.history.replaceState({}, "", "/login")
    SESSION_KEYS.forEach((key) => localStorage.setItem(key, `valor-${key}`))
    apiClient.defaults.headers.common.Authorization = "Bearer token-qualquer"

    const clearedEvents = []
    const onSessionCleared = (event) => clearedEvents.push(event.detail)
    window.addEventListener("auth:session-cleared", onSessionCleared)

    try {
      clearSessionAndRedirect("sessao_expirada")

      SESSION_KEYS.forEach((key) => expect(localStorage.getItem(key)).toBeNull())
      expect(apiClient.defaults.headers.common.Authorization).toBeUndefined()
      expect(clearedEvents).toEqual([{ reason: "sessao_expirada" }])

      clearSessionAndRedirect()
      expect(clearedEvents).toEqual([{ reason: "sessao_expirada" }, { reason: null }])
    } finally {
      window.removeEventListener("auth:session-cleared", onSessionCleared)
    }
  })
})
