// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"
import axios from "axios"
import apiClient, { API_BASE_URL } from "./client"

const originalAdapter = apiClient.defaults.adapter
const SESSION_KEYS = ["access_token", "refresh_token", "user_data", "active_profile", "active_condominio_id"]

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
