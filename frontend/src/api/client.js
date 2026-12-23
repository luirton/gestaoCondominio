import axios from "axios"

export const API_BASE_URL = import.meta.env.VITE_API_URL || "/api"

let isRefreshing = false
let pendingQueue = []

function processQueue(err, token = null) {
  const queue = pendingQueue
  pendingQueue = []
  queue.forEach(({ resolve, reject }) => {
    if (err) {
      reject(err)
    } else {
      resolve(token)
    }
  })
}

function clearSessionAndRedirect() {
  localStorage.removeItem("access_token")
  localStorage.removeItem("refresh_token")
  localStorage.removeItem("user_data")
  localStorage.removeItem("active_profile")
  localStorage.removeItem("active_condominio_id")
  delete apiClient.defaults.headers.common.Authorization
  if (typeof window !== "undefined" && window.location.pathname !== "/login") {
    window.location.href = "/login"
  }
}

function isAuthBypassUrl(url = "") {
  const target = String(url)
  return target.includes("/token/") || target.includes("/auth/logout/") || target.includes("/auth/password-reset")
}

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
})

// Intercepta requisições para anexar o token JWT e condomínio ativo
apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem("access_token")
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    const condId = localStorage.getItem("active_condominio_id")
    if (condId) {
      config.headers["X-Condominio-Id"] = condId
    }
    const activeRole = localStorage.getItem("active_profile")
    if (activeRole) {
      config.headers["X-Active-Role"] = activeRole
      if (!config.params) {
        config.params = {}
      }
      if (!config.params.active_role) {
        config.params.active_role = activeRole
      }
    }
    return config
  },
  (error) => Promise.reject(error)
)

// Intercepta respostas para renovar token se receber 401
apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config

    if (error.response?.status !== 401) {
      return Promise.reject(error)
    }

    if (!originalRequest || originalRequest._retry || isAuthBypassUrl(originalRequest.url)) {
      return Promise.reject(error)
    }

    if (isRefreshing) {
      return new Promise((resolve, reject) => pendingQueue.push({ resolve, reject })).then((newAccess) => {
        originalRequest._retry = true
        originalRequest.headers = originalRequest.headers || {}
        originalRequest.headers.Authorization = `Bearer ${newAccess}`
        return apiClient(originalRequest)
      })
    }

    originalRequest._retry = true
    isRefreshing = true
    const refresh = localStorage.getItem("refresh_token")
    if (!refresh) {
      isRefreshing = false
      clearSessionAndRedirect()
      return Promise.reject(error)
    }

    try {
      const res = await axios.post(`${API_BASE_URL}/token/refresh/`, { refresh })
      const newAccess = res.data?.access
      const newRefresh = res.data?.refresh
      if (!newAccess) {
        throw new Error("Access token ausente")
      }

      localStorage.setItem("access_token", newAccess)
      if (newRefresh) {
        localStorage.setItem("refresh_token", newRefresh)
      }
      apiClient.defaults.headers.common.Authorization = `Bearer ${newAccess}`
      originalRequest.headers = originalRequest.headers || {}
      originalRequest.headers.Authorization = `Bearer ${newAccess}`
      if (typeof window !== "undefined") {
        window.dispatchEvent(new CustomEvent("auth:tokens-updated", {
          detail: { access: newAccess, refresh: newRefresh || refresh },
        }))
      }
      processQueue(null, newAccess)
      return apiClient(originalRequest)
    } catch (refreshErr) {
      processQueue(refreshErr, null)
      clearSessionAndRedirect()
      return Promise.reject(refreshErr)
    } finally {
      isRefreshing = false
    }
  }
)

export default apiClient
