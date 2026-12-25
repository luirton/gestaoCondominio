import { defineStore } from "pinia"
import apiClient, { API_BASE_URL, clearSessionAndRedirect } from "@/api/client"
import axios from "axios"
import { isJwtExpired } from "@/utils/jwt"

let tokenSyncListenerRegistered = false

function clearStoreSession(store) {
  store.user = null
  store.accessToken = null
  store.refreshToken = null
  store.activeProfile = null
  store.activeCondominioId = null
}

function setApiClientAuthorization(token) {
  const common = apiClient?.defaults?.headers?.common
  if (!common) return
  if (token) {
    common.Authorization = `Bearer ${token}`
  } else {
    delete common.Authorization
  }
}

function redirectToLoginIfNeeded() {
  if (typeof window === "undefined") return
  const { pathname } = window.location
  if (pathname !== "/login" && pathname !== "/redefinir-senha") {
    window.location.href = "/login"
  }
}

function registerTokenSyncListener() {
  if (tokenSyncListenerRegistered || typeof window === "undefined") return

  window.addEventListener("auth:tokens-updated", (event) => {
    const store = useAuthStore()
    const { access, refresh } = event.detail || {}
    if (access) store.accessToken = access
    if (refresh) store.refreshToken = refresh
  })

  window.addEventListener("auth:session-cleared", () => {
    clearStoreSession(useAuthStore())
  })

  // Mantém esta aba sincronizada quando outra aba faz login, renova ou encerra a sessão.
  window.addEventListener("storage", (event) => {
    if (event.key === "access_token") {
      const store = useAuthStore()
      if (event.newValue) {
        store.accessToken = event.newValue
        setApiClientAuthorization(event.newValue)
      } else if (event.newValue === null) {
        clearStoreSession(store)
        setApiClientAuthorization(null)
        redirectToLoginIfNeeded()
      }
      return
    }

    if (event.key === "refresh_token") {
      const store = useAuthStore()
      store.refreshToken = event.newValue || null
    }
  })

  tokenSyncListenerRegistered = true
}

export const useAuthStore = defineStore("auth", {
  state: () => {
    registerTokenSyncListener()
    return {
      user: JSON.parse(localStorage.getItem("user_data") || "null"),
      accessToken: localStorage.getItem("access_token") || null,
      refreshToken: localStorage.getItem("refresh_token") || null,
      activeProfile: localStorage.getItem("active_profile") || null,
      activeCondominioId: localStorage.getItem("active_condominio_id") || null,
      loading: false,
      error: null,
    }
  },

  getters: {
    isAuthenticated: (state) => !!state.accessToken,
    currentRole: (state) => state.activeProfile || state.user?.perfil_principal || "CONDOMINO",

    // Fonte única do nome exibido: pessoa_nome -> first_name + last_name -> username.
    displayName: (state) => {
      const user = state.user
      if (!user) return ""
      const pessoaNome = typeof user.pessoa_nome === "string" ? user.pessoa_nome.trim() : ""
      if (pessoaNome) return pessoaNome.replace(/\s+/g, " ")
      const nomeCompleto = [user.first_name, user.last_name]
        .filter((parte) => typeof parte === "string" && parte.trim())
        .join(" ")
        .trim()
      if (nomeCompleto) return nomeCompleto.replace(/\s+/g, " ")
      return typeof user.username === "string" ? user.username.trim() : ""
    },

    isSubSindicoAcessoTotal: (state) => {
      const cid = state.activeCondominioId ? Number(state.activeCondominioId) : null
      const vinculos = state.user?.vinculos_condominios || []
      if (cid && vinculos.length > 0) {
        const vinculoCondo = vinculos.find((v) => Number(v.condominio_id || v.condominio) === cid)
        if (vinculoCondo) {
          return (vinculoCondo.perfil_codigo || vinculoCondo.perfil) === "SUBSINDICO" && !!vinculoCondo.acesso_total_sindico
        }
      }
      if (vinculos.some((v) => (v.perfil_codigo || v.perfil) === "SUBSINDICO" && !!v.acesso_total_sindico)) {
        return true
      }
      return !!state.user?.subsindico_acesso_total
    },

    hasFullSindicoAccess() {
      const role = this.currentRole
      if (this.activeProfile) {
        if (this.activeProfile === "SINDICO") return true
        if (this.activeProfile === "SUBSINDICO") return this.isSubSindicoAcessoTotal
        return false
      }
      if (this.user?.is_superuser) return true
      if (role === "SINDICO") return true
      if (role === "SUBSINDICO") return this.isSubSindicoAcessoTotal
      return false
    },

    // Mantém compatibilidade com todas as telas que verificam permissão total de Síndico,
    // enquanto currentRole / isSubSindico preservam o nome de Subsíndico na interface.
    isSindico() {
      return this.hasFullSindicoAccess
    },
    isPureSindico: (state) => {
      if (state.activeProfile) return state.activeProfile === "SINDICO"
      return state.user?.is_superuser || state.user?.perfil_principal === "SINDICO"
    },
    isSubSindico: (state) => (state.activeProfile ? state.activeProfile === "SUBSINDICO" : state.currentRole === "SUBSINDICO"),
    isConselheiro: (state) => (state.activeProfile ? state.activeProfile === "CONSELHEIRO" : state.currentRole === "CONSELHEIRO"),
    isCondomino: (state) => (state.activeProfile ? state.activeProfile === "CONDOMINO" : state.currentRole === "CONDOMINO"),
    isInquilino: (state) => (state.activeProfile ? state.activeProfile === "INQUILINO" : state.currentRole === "INQUILINO"),
    isFuncionario: (state) => (state.activeProfile ? state.activeProfile === "FUNCIONARIO" : state.currentRole === "FUNCIONARIO"),

    // Permissões granulares
    canEdit: (state) => {
      if (state.activeProfile) {
        return ["SINDICO", "SUBSINDICO"].includes(state.activeProfile)
      }
      if (state.user?.is_superuser) return true
      return ["SINDICO", "SUBSINDICO"].includes(state.currentRole)
    },
    canDelete() {
      return this.hasFullSindicoAccess
    },
    isStaffManagement: (state) => {
      if (state.activeProfile) {
        return ["SINDICO", "SUBSINDICO"].includes(state.activeProfile)
      }
      if (state.user?.is_superuser) return true
      return ["SINDICO", "SUBSINDICO"].includes(state.currentRole)
    },
  },

  actions: {
    async login(username, password) {
      this.loading = true
      this.error = null
      try {
        const response = await axios.post(`${API_BASE_URL}/token/`, {
          username,
          password,
        })

        const { access, refresh, user } = response.data
        this.accessToken = access
        this.refreshToken = refresh
        this.user = user

        localStorage.setItem("access_token", access)
        localStorage.setItem("refresh_token", refresh)
        localStorage.setItem("user_data", JSON.stringify(user))

        // Define perfil ativo inicial
        const perfilInicial = user.perfil_principal || (user.perfis?.length ? user.perfis[0] : "CONDOMINO")
        this.activeProfile = perfilInicial
        localStorage.setItem("active_profile", perfilInicial)

        // Define condomínio ativo inicial caso exista
        if (user.vinculos_condominios?.length > 0) {
          const condId = String(user.vinculos_condominios[0].condominio_id)
          this.activeCondominioId = condId
          localStorage.setItem("active_condominio_id", condId)
        }

        return true
      } catch (err) {
        this.error = err.response?.data?.detail || "Erro ao realizar login. Verifique seu usuário e senha."
        throw err
      } finally {
        this.loading = false
      }
    },

    async fetchCurrentUser() {
      if (!this.accessToken) return null
      try {
        const res = await apiClient.get("/auth/me/")
        this.user = res.data
        localStorage.setItem("user_data", JSON.stringify(res.data))
        if (!this.activeProfile) {
          this.activeProfile = res.data.perfil_principal
          localStorage.setItem("active_profile", res.data.perfil_principal)
        }
        return res.data
      } catch (err) {
        console.error("Erro ao buscar dados do usuário atual:", err)
        return null
      }
    },

    setActiveProfile(perfilCodigo) {
      this.activeProfile = perfilCodigo
      localStorage.setItem("active_profile", perfilCodigo)
    },

    setActiveCondominio(condominioId) {
      this.activeCondominioId = String(condominioId)
      localStorage.setItem("active_condominio_id", String(condominioId))
    },

    checkSessionExpiration() {
      const access = this.accessToken || localStorage.getItem("access_token")
      const refresh = this.refreshToken || localStorage.getItem("refresh_token")
      if (!access) return false

      if (isJwtExpired(access) && (!refresh || isJwtExpired(refresh))) {
        clearSessionAndRedirect("sessao_expirada")
        return true
      }

      return false
    },

    async logout() {
      const refresh = this.refreshToken || localStorage.getItem("refresh_token")
      if (refresh) {
        await apiClient.post("/auth/logout/", { refresh }).catch(() => {})
      }
      this.user = null
      this.accessToken = null
      this.refreshToken = null
      this.activeProfile = null
      this.activeCondominioId = null
      localStorage.removeItem("access_token")
      localStorage.removeItem("refresh_token")
      localStorage.removeItem("user_data")
      localStorage.removeItem("active_profile")
      localStorage.removeItem("active_condominio_id")
      setApiClientAuthorization(null)
    },
  },
})
