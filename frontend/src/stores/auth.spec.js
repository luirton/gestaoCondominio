// @vitest-environment jsdom
import { beforeEach, describe, expect, it, vi } from "vitest"
import { createPinia, setActivePinia } from "pinia"
import axios from "axios"
import apiClient, { clearSessionAndRedirect } from "@/api/client"
import { useAuthStore } from "./auth"

vi.mock("axios", () => ({
  default: { post: vi.fn() },
}))

vi.mock("@/api/client", () => ({
  default: { get: vi.fn(), post: vi.fn(), defaults: { headers: { common: {} } } },
  API_BASE_URL: "http://localhost:8000/api",
  clearSessionAndRedirect: vi.fn(),
}))

const ROLES_RESTRITOS = ["CONSELHEIRO", "FUNCIONARIO", "CONDOMINO", "INQUILINO"]

function encodeSegment(value) {
  return btoa(JSON.stringify(value)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "")
}

function createJwt(exp) {
  return `${encodeSegment({ alg: "HS256", typ: "JWT" })}.${encodeSegment({ exp, sub: "teste" })}.${encodeSegment("assinatura")}`
}

function dispatchStorage(key, newValue, oldValue = null) {
  window.dispatchEvent(new StorageEvent("storage", { key, newValue, oldValue }))
}

function criarStoreComPerfil(perfil, userExtra = {}) {
  localStorage.setItem(
    "user_data",
    JSON.stringify({ perfil_principal: perfil, ...userExtra })
  )
  localStorage.setItem("active_profile", perfil)
  return useAuthStore()
}

beforeEach(() => {
  vi.clearAllMocks()
  localStorage.clear()
  setActivePinia(createPinia())
  window.history.replaceState({}, "", "/")
  delete apiClient.defaults.headers.common.Authorization
  clearSessionAndRedirect.mockImplementation((reason = null) => {
    window.dispatchEvent(new CustomEvent("auth:session-cleared", { detail: { reason } }))
  })
})

describe("useAuthStore - estado inicial e restauração", () => {
  it("inicia com estado limpo quando não há sessão salva", () => {
    const store = useAuthStore()

    expect(store.user).toBeNull()
    expect(store.accessToken).toBeNull()
    expect(store.refreshToken).toBeNull()
    expect(store.activeProfile).toBeNull()
    expect(store.activeCondominioId).toBeNull()
    expect(store.loading).toBe(false)
    expect(store.error).toBeNull()
    expect(store.isAuthenticated).toBe(false)
    expect(store.currentRole).toBe("CONDOMINO")
    expect(store.isSindico).toBe(false)
    expect(store.hasFullSindicoAccess).toBe(false)
    expect(store.canEdit).toBe(false)
    expect(store.canDelete).toBe(false)
    expect(store.isStaffManagement).toBe(false)
  })

  it("restaura usuário, tokens, perfil e condomínio do localStorage", () => {
    const user = {
      id: 7,
      username: "sindico",
      perfil_principal: "SINDICO",
      vinculos_condominios: [{ condominio_id: 3, perfil_codigo: "SINDICO" }],
    }
    localStorage.setItem("user_data", JSON.stringify(user))
    localStorage.setItem("access_token", "access-123")
    localStorage.setItem("refresh_token", "refresh-456")
    localStorage.setItem("active_profile", "SINDICO")
    localStorage.setItem("active_condominio_id", "3")

    const store = useAuthStore()

    expect(store.user).toEqual(user)
    expect(store.accessToken).toBe("access-123")
    expect(store.refreshToken).toBe("refresh-456")
    expect(store.activeProfile).toBe("SINDICO")
    expect(store.activeCondominioId).toBe("3")
    expect(store.isAuthenticated).toBe(true)
    expect(store.currentRole).toBe("SINDICO")
  })

  it("deriva currentRole do perfil principal quando não há perfil ativo", () => {
    localStorage.setItem("user_data", JSON.stringify({ perfil_principal: "CONSELHEIRO" }))

    const store = useAuthStore()

    expect(store.activeProfile).toBeNull()
    expect(store.currentRole).toBe("CONSELHEIRO")
  })

  it("usa CONDOMINO como fallback de currentRole sem usuário", () => {
    const store = useAuthStore()
    expect(store.currentRole).toBe("CONDOMINO")
  })
})

describe("useAuthStore - getters RBAC", () => {
  it("concede permissões totais ao SINDICO", () => {
    const store = criarStoreComPerfil("SINDICO")

    expect(store.currentRole).toBe("SINDICO")
    expect(store.isSindico).toBe(true)
    expect(store.hasFullSindicoAccess).toBe(true)
    expect(store.isPureSindico).toBe(true)
    expect(store.isSubSindico).toBe(false)
    expect(store.canEdit).toBe(true)
    expect(store.canDelete).toBe(true)
    expect(store.isStaffManagement).toBe(true)
    expect(store.isConselheiro).toBe(false)
    expect(store.isFuncionario).toBe(false)
    expect(store.isCondomino).toBe(false)
    expect(store.isInquilino).toBe(false)
  })

  it("permite edição ao SUBSINDICO, mas restringe exclusão sem acesso total", () => {
    const store = criarStoreComPerfil("SUBSINDICO", {
      vinculos_condominios: [
        { condominio_id: 1, perfil_codigo: "SUBSINDICO", acesso_total_sindico: false },
      ],
    })
    store.setActiveCondominio(1)

    expect(store.isSubSindico).toBe(true)
    expect(store.isPureSindico).toBe(false)
    expect(store.isSubSindicoAcessoTotal).toBe(false)
    expect(store.isSindico).toBe(false)
    expect(store.hasFullSindicoAccess).toBe(false)
    expect(store.canEdit).toBe(true)
    expect(store.canDelete).toBe(false)
    expect(store.isStaffManagement).toBe(true)
  })

  it("concede acesso total ao SUBSINDICO conforme o condomínio ativo", () => {
    const store = criarStoreComPerfil("SUBSINDICO", {
      vinculos_condominios: [
        { condominio_id: 10, perfil_codigo: "SUBSINDICO", acesso_total_sindico: false },
        { condominio_id: 20, perfil_codigo: "SUBSINDICO", acesso_total_sindico: true },
      ],
    })

    store.setActiveCondominio(20)
    expect(store.activeCondominioId).toBe("20")
    expect(localStorage.getItem("active_condominio_id")).toBe("20")
    expect(store.isSubSindicoAcessoTotal).toBe(true)
    expect(store.isSindico).toBe(true)
    expect(store.hasFullSindicoAccess).toBe(true)
    expect(store.canDelete).toBe(true)

    store.setActiveCondominio(10)
    expect(store.isSubSindicoAcessoTotal).toBe(false)
    expect(store.isSindico).toBe(false)
    expect(store.hasFullSindicoAccess).toBe(false)
    expect(store.canDelete).toBe(false)
    expect(store.canEdit).toBe(true)
  })

  it("considera acesso total herdado do usuário ou de vínculo SUBSINDICO", () => {
    const storeHerdado = criarStoreComPerfil("SUBSINDICO", {
      subsindico_acesso_total: true,
    })
    expect(storeHerdado.isSubSindicoAcessoTotal).toBe(true)
    expect(storeHerdado.isSindico).toBe(true)
    expect(storeHerdado.canDelete).toBe(true)

    setActivePinia(createPinia())
    const storeVinculo = criarStoreComPerfil("SUBSINDICO", {
      vinculos_condominios: [
        { condominio_id: 5, perfil_codigo: "SUBSINDICO", acesso_total_sindico: true },
      ],
    })
    expect(storeVinculo.isSubSindicoAcessoTotal).toBe(true)
    expect(storeVinculo.isSindico).toBe(true)
  })

  it("prioriza o vínculo do condomínio ativo quando ele nega acesso total", () => {
    const store = criarStoreComPerfil("SUBSINDICO", {
      subsindico_acesso_total: true,
      vinculos_condominios: [
        { condominio_id: 8, perfil: "SUBSINDICO", acesso_total_sindico: false },
      ],
    })
    store.setActiveCondominio(8)

    expect(store.isSubSindicoAcessoTotal).toBe(false)
    expect(store.isSindico).toBe(false)
  })

  for (const perfil of ROLES_RESTRITOS) {
    it(`aplica permissões restritas para ${perfil}`, () => {
      const store = criarStoreComPerfil(perfil)

      expect(store.currentRole).toBe(perfil)
      expect(store.isSindico).toBe(false)
      expect(store.hasFullSindicoAccess).toBe(false)
      expect(store.isPureSindico).toBe(false)
      expect(store.isSubSindico).toBe(false)
      expect(store.canEdit).toBe(false)
      expect(store.canDelete).toBe(false)
      expect(store.isStaffManagement).toBe(false)
      expect(store.isConselheiro).toBe(perfil === "CONSELHEIRO")
      expect(store.isFuncionario).toBe(perfil === "FUNCIONARIO")
      expect(store.isCondomino).toBe(perfil === "CONDOMINO")
      expect(store.isInquilino).toBe(perfil === "INQUILINO")
    })
  }

  it("concede acesso total ao superuser sem perfil ativo", () => {
    localStorage.setItem(
      "user_data",
      JSON.stringify({ is_superuser: true, perfil_principal: "CONDOMINO" })
    )

    const store = useAuthStore()

    expect(store.activeProfile).toBeNull()
    expect(store.currentRole).toBe("CONDOMINO")
    expect(store.isSindico).toBe(true)
    expect(store.hasFullSindicoAccess).toBe(true)
    expect(store.isPureSindico).toBe(true)
    expect(store.canEdit).toBe(true)
    expect(store.canDelete).toBe(true)
    expect(store.isStaffManagement).toBe(true)
  })

  it("respeita o perfil ativo mesmo para superuser", () => {
    const store = criarStoreComPerfil("CONDOMINO", { is_superuser: true })

    expect(store.isSindico).toBe(false)
    expect(store.hasFullSindicoAccess).toBe(false)
    expect(store.isPureSindico).toBe(false)
    expect(store.canEdit).toBe(false)
    expect(store.canDelete).toBe(false)
    expect(store.isStaffManagement).toBe(false)
  })

  it("alterna o perfil ativo via setActiveProfile e persiste a escolha", () => {
    const store = criarStoreComPerfil("CONDOMINO")

    expect(store.isCondomino).toBe(true)
    expect(store.canEdit).toBe(false)

    store.setActiveProfile("SUBSINDICO")

    expect(store.activeProfile).toBe("SUBSINDICO")
    expect(localStorage.getItem("active_profile")).toBe("SUBSINDICO")
    expect(store.isSubSindico).toBe(true)
    expect(store.canEdit).toBe(true)

    store.setActiveProfile("SINDICO")

    expect(store.activeProfile).toBe("SINDICO")
    expect(store.isSindico).toBe(true)
    expect(store.canDelete).toBe(true)
  })

  it("sincroniza tokens recebidos pelo evento auth:tokens-updated", () => {
    const store = useAuthStore()

    window.dispatchEvent(
      new CustomEvent("auth:tokens-updated", {
        detail: { access: "novo-access", refresh: "novo-refresh" },
      })
    )

    expect(store.accessToken).toBe("novo-access")
    expect(store.refreshToken).toBe("novo-refresh")

    window.dispatchEvent(
      new CustomEvent("auth:tokens-updated", { detail: { access: "", refresh: null } })
    )

    expect(store.accessToken).toBe("novo-access")
    expect(store.refreshToken).toBe("novo-refresh")
  })
})

describe("useAuthStore - actions de sessão", () => {
  it("faz login, persiste tokens/usuário e define perfil e condomínio iniciais", async () => {
    const user = {
      id: 1,
      username: "maria",
      perfil_principal: "SUBSINDICO",
      perfis: ["SUBSINDICO"],
      vinculos_condominios: [
        { condominio_id: 15, perfil_codigo: "SUBSINDICO", acesso_total_sindico: true },
      ],
    }
    axios.post.mockResolvedValue({
      data: { access: "jwt-access", refresh: "jwt-refresh", user },
    })
    const store = useAuthStore()

    const resultado = await store.login("maria", "senha123")

    expect(resultado).toBe(true)
    expect(axios.post).toHaveBeenCalledWith("http://localhost:8000/api/token/", {
      username: "maria",
      password: "senha123",
    })
    expect(store.accessToken).toBe("jwt-access")
    expect(store.refreshToken).toBe("jwt-refresh")
    expect(store.user).toEqual(user)
    expect(store.activeProfile).toBe("SUBSINDICO")
    expect(store.activeCondominioId).toBe("15")
    expect(store.loading).toBe(false)
    expect(store.error).toBeNull()
    expect(localStorage.getItem("access_token")).toBe("jwt-access")
    expect(localStorage.getItem("refresh_token")).toBe("jwt-refresh")
    expect(JSON.parse(localStorage.getItem("user_data"))).toEqual(user)
    expect(localStorage.getItem("active_profile")).toBe("SUBSINDICO")
    expect(localStorage.getItem("active_condominio_id")).toBe("15")
  })

  it("define perfil inicial a partir de perfis[0] e ignora condomínio sem vínculos", async () => {
    const user = { id: 2, username: "carlos", perfis: ["CONSELHEIRO"] }
    axios.post.mockResolvedValue({
      data: { access: "access-c", refresh: "refresh-c", user },
    })
    const store = useAuthStore()

    await store.login("carlos", "senha")

    expect(store.activeProfile).toBe("CONSELHEIRO")
    expect(localStorage.getItem("active_profile")).toBe("CONSELHEIRO")
    expect(store.activeCondominioId).toBeNull()
    expect(localStorage.getItem("active_condominio_id")).toBeNull()
  })

  it("registra erro de login com mensagem do backend e encerra o loading", async () => {
    const erro = { response: { data: { detail: "Credenciais inválidas." } } }
    axios.post.mockRejectedValue(erro)
    const store = useAuthStore()

    await expect(store.login("x", "y")).rejects.toBe(erro)

    expect(store.error).toBe("Credenciais inválidas.")
    expect(store.loading).toBe(false)
    expect(store.accessToken).toBeNull()
    expect(store.isAuthenticated).toBe(false)
  })

  it("usa mensagem padrão de erro de login quando o backend não envia detalhe", async () => {
    axios.post.mockRejectedValue(new Error("network error"))
    const store = useAuthStore()

    await expect(store.login("x", "y")).rejects.toThrow("network error")

    expect(store.error).toBe("Erro ao realizar login. Verifique seu usuário e senha.")
    expect(store.loading).toBe(false)
  })

  it("busca usuário atual com fetchCurrentUser e persiste os dados", async () => {
    localStorage.setItem("access_token", "token-valido")
    const userAtual = { id: 9, username: "ana", perfil_principal: "CONDOMINO" }
    apiClient.get.mockResolvedValue({ data: userAtual })
    const store = useAuthStore()

    const resultado = await store.fetchCurrentUser()

    expect(resultado).toEqual(userAtual)
    expect(apiClient.get).toHaveBeenCalledWith("/auth/me/")
    expect(store.user).toEqual(userAtual)
    expect(JSON.parse(localStorage.getItem("user_data"))).toEqual(userAtual)
    expect(store.activeProfile).toBe("CONDOMINO")
    expect(localStorage.getItem("active_profile")).toBe("CONDOMINO")
  })

  it("não sobrescreve o perfil ativo existente ao atualizar o usuário", async () => {
    localStorage.setItem("access_token", "token-valido")
    localStorage.setItem("active_profile", "SINDICO")
    const userAtual = { id: 9, username: "ana", perfil_principal: "CONDOMINO" }
    apiClient.get.mockResolvedValue({ data: userAtual })
    const store = useAuthStore()

    await store.fetchCurrentUser()

    expect(store.activeProfile).toBe("SINDICO")
    expect(localStorage.getItem("active_profile")).toBe("SINDICO")
  })

  it("fetchCurrentUser retorna null sem token ou quando a API falha", async () => {
    const store = useAuthStore()

    expect(await store.fetchCurrentUser()).toBeNull()
    expect(apiClient.get).not.toHaveBeenCalled()

    store.accessToken = "token-invalido"
    const consoleError = vi.spyOn(console, "error").mockImplementation(() => {})
    apiClient.get.mockRejectedValue(new Error("500"))

    expect(await store.fetchCurrentUser()).toBeNull()
    expect(consoleError).toHaveBeenCalled()
    consoleError.mockRestore()
  })

  it("faz logout, envia refresh à API e limpa estado e localStorage", async () => {
    const store = criarStoreComPerfil("SINDICO", {
      vinculos_condominios: [{ condominio_id: 4, perfil_codigo: "SINDICO" }],
    })
    store.accessToken = "access-ativo"
    store.refreshToken = "refresh-ativo"
    store.setActiveCondominio(4)
    localStorage.setItem("access_token", "access-ativo")
    localStorage.setItem("refresh_token", "refresh-ativo")
    apiClient.post.mockResolvedValue({ data: {} })

    await store.logout()

    expect(apiClient.post).toHaveBeenCalledWith("/auth/logout/", {
      refresh: "refresh-ativo",
    })
    expect(store.user).toBeNull()
    expect(store.accessToken).toBeNull()
    expect(store.refreshToken).toBeNull()
    expect(store.activeProfile).toBeNull()
    expect(store.activeCondominioId).toBeNull()
    expect(store.isAuthenticated).toBe(false)
    expect(localStorage.getItem("access_token")).toBeNull()
    expect(localStorage.getItem("refresh_token")).toBeNull()
    expect(localStorage.getItem("user_data")).toBeNull()
    expect(localStorage.getItem("active_profile")).toBeNull()
    expect(localStorage.getItem("active_condominio_id")).toBeNull()
  })

  it("limpa a sessão mesmo quando a API de logout falha", async () => {
    const store = criarStoreComPerfil("CONDOMINO")
    store.accessToken = "access-ativo"
    store.refreshToken = "refresh-ativo"
    apiClient.post.mockRejectedValue(new Error("falha de rede"))

    await expect(store.logout()).resolves.toBeUndefined()

    expect(store.user).toBeNull()
    expect(store.accessToken).toBeNull()
    expect(store.activeProfile).toBeNull()
    expect(localStorage.getItem("user_data")).toBeNull()
  })

  it("não chama a API de logout quando não há refresh token", async () => {
    const store = criarStoreComPerfil("CONDOMINO")
    store.accessToken = "access-ativo"

    await store.logout()

    expect(apiClient.post).not.toHaveBeenCalled()
    expect(store.accessToken).toBeNull()
    expect(store.activeProfile).toBeNull()
  })

  it("usa refresh token persistido no localStorage ao fazer logout", async () => {
    const store = criarStoreComPerfil("CONDOMINO")
    store.refreshToken = null
    localStorage.setItem("refresh_token", "refresh-persistido")
    apiClient.post.mockResolvedValue({ data: {} })

    await store.logout()

    expect(apiClient.post).toHaveBeenCalledWith("/auth/logout/", {
      refresh: "refresh-persistido",
    })
    expect(localStorage.getItem("refresh_token")).toBeNull()
  })

  it("limpa apiClient.defaults.headers.common.Authorization ao fazer logout", async () => {
    const store = criarStoreComPerfil("SINDICO")
    store.accessToken = "access-ativo"
    store.refreshToken = "refresh-ativo"
    localStorage.setItem("access_token", "access-ativo")
    localStorage.setItem("refresh_token", "refresh-ativo")
    apiClient.defaults.headers.common.Authorization = "Bearer access-ativo"
    apiClient.post.mockResolvedValue({ data: {} })

    await store.logout()

    expect(apiClient.defaults.headers.common.Authorization).toBeUndefined()
    expect("Authorization" in apiClient.defaults.headers.common).toBe(false)
  })
})

describe("useAuthStore - displayName", () => {
  it("prioriza pessoa_nome e normaliza espaços extras", () => {
    const store = criarStoreComPerfil("CONDOMINO", {
      pessoa_nome: "  MAYLLA ARAUJO   AMANCIO GURGEL  ",
      first_name: "OUTRO",
      last_name: "NOME",
      username: "maylla",
    })

    expect(store.displayName).toBe("MAYLLA ARAUJO AMANCIO GURGEL")
  })

  it("usa first_name + last_name quando pessoa_nome está ausente ou em branco", () => {
    const store = criarStoreComPerfil("CONDOMINO", {
      pessoa_nome: "   ",
      first_name: "MAYLLA",
      last_name: "ARAUJO AMANCIO GURGEL",
      username: "maylla",
    })

    expect(store.displayName).toBe("MAYLLA ARAUJO AMANCIO GURGEL")
  })

  it("cai para username quando não há pessoa_nome nem first_name/last_name", () => {
    const store = criarStoreComPerfil("CONDOMINO", {
      first_name: "",
      last_name: null,
      username: "  maylla.login  ",
    })

    expect(store.displayName).toBe("maylla.login")
  })

  it("ignora partes de nome que não são strings", () => {
    const store = criarStoreComPerfil("CONDOMINO", {
      pessoa_nome: null,
      first_name: 123,
      last_name: "SILVA",
      username: "x",
    })

    expect(store.displayName).toBe("SILVA")
  })

  it("retorna string vazia sem usuário ou sem nenhum dado de nome", () => {
    const semUsuario = useAuthStore()
    expect(semUsuario.displayName).toBe("")

    const semNome = criarStoreComPerfil("CONDOMINO", {})
    expect(semNome.displayName).toBe("")
  })
})

describe("useAuthStore - sessão deslizante e sincronização entre abas", () => {
  it("zera o estado da store ao receber auth:session-cleared", () => {
    const store = criarStoreComPerfil("SINDICO", {
      vinculos_condominios: [{ condominio_id: 4, perfil_codigo: "SINDICO" }],
    })
    store.accessToken = "access-ativo"
    store.refreshToken = "refresh-ativo"
    store.setActiveCondominio(4)

    window.dispatchEvent(
      new CustomEvent("auth:session-cleared", { detail: { reason: "sessao_expirada" } })
    )

    expect(store.user).toBeNull()
    expect(store.accessToken).toBeNull()
    expect(store.refreshToken).toBeNull()
    expect(store.activeProfile).toBeNull()
    expect(store.activeCondominioId).toBeNull()
    expect(store.isAuthenticated).toBe(false)
  })

  it("sincroniza access_token e Authorization recebidos de outra aba", () => {
    const store = useAuthStore()

    dispatchStorage("access_token", "access-outra-aba")
    expect(store.accessToken).toBe("access-outra-aba")
    expect(apiClient.defaults.headers.common.Authorization).toBe("Bearer access-outra-aba")

    dispatchStorage("access_token", "access-mais-novo", "access-outra-aba")
    expect(store.accessToken).toBe("access-mais-novo")
    expect(apiClient.defaults.headers.common.Authorization).toBe("Bearer access-mais-novo")
    expect(store.refreshToken).toBeNull()
  })

  it("sincroniza refresh_token recebido de outra aba, inclusive a remoção", () => {
    const store = useAuthStore()

    dispatchStorage("refresh_token", "refresh-outra-aba")
    expect(store.refreshToken).toBe("refresh-outra-aba")

    dispatchStorage("refresh_token", null, "refresh-outra-aba")
    expect(store.refreshToken).toBeNull()
  })

  it("ignora eventos storage de outras chaves", () => {
    const store = criarStoreComPerfil("SINDICO")
    store.accessToken = "access-atual"
    store.refreshToken = "refresh-atual"

    dispatchStorage("user_data", '{"id":99}')
    dispatchStorage("active_profile", "CONDOMINO")
    dispatchStorage("outra_chave", "valor")

    expect(store.accessToken).toBe("access-atual")
    expect(store.refreshToken).toBe("refresh-atual")
    expect(store.user.perfil_principal).toBe("SINDICO")
    expect(store.activeProfile).toBe("SINDICO")
  })

  it("limpa a sessão da aba quando access_token é removido em outra aba", () => {
    window.history.replaceState({}, "", "/login")
    const store = criarStoreComPerfil("SINDICO", {
      vinculos_condominios: [{ condominio_id: 4, perfil_codigo: "SINDICO" }],
    })
    store.accessToken = "access-ativo"
    store.refreshToken = "refresh-ativo"
    store.setActiveCondominio(4)
    apiClient.defaults.headers.common.Authorization = "Bearer access-ativo"

    dispatchStorage("access_token", null, "access-ativo")

    expect(store.user).toBeNull()
    expect(store.accessToken).toBeNull()
    expect(store.refreshToken).toBeNull()
    expect(store.activeProfile).toBeNull()
    expect(store.activeCondominioId).toBeNull()
    expect(store.isAuthenticated).toBe(false)
    expect(apiClient.defaults.headers.common.Authorization).toBeUndefined()
    expect(window.location.pathname).toBe("/login")
  })

  it("limpa a sessão sem redirecionar quando está em /redefinir-senha", () => {
    window.history.replaceState({}, "", "/redefinir-senha")
    const store = criarStoreComPerfil("CONDOMINO")
    store.accessToken = "access-ativo"
    store.refreshToken = "refresh-ativo"

    dispatchStorage("access_token", null, "access-ativo")

    expect(store.user).toBeNull()
    expect(store.accessToken).toBeNull()
    expect(store.refreshToken).toBeNull()
    expect(store.activeProfile).toBeNull()
    expect(store.activeCondominioId).toBeNull()
    expect(window.location.pathname).toBe("/redefinir-senha")
  })

  it("checkSessionExpiration retorna false para sessão ativa", () => {
    const base = Math.floor(Date.now() / 1000)
    localStorage.setItem("access_token", createJwt(base + 3600))
    localStorage.setItem("refresh_token", createJwt(base + 86400))
    const store = useAuthStore()

    expect(store.checkSessionExpiration()).toBe(false)
    expect(clearSessionAndRedirect).not.toHaveBeenCalled()
    expect(store.isAuthenticated).toBe(true)
    expect(store.accessToken).toBe(localStorage.getItem("access_token"))
  })

  it("checkSessionExpiration retorna false para tokens mock legados não-JWT", () => {
    localStorage.setItem("access_token", "access-123")
    localStorage.setItem("refresh_token", "refresh-456")
    const store = useAuthStore()

    expect(store.checkSessionExpiration()).toBe(false)
    expect(clearSessionAndRedirect).not.toHaveBeenCalled()
    expect(store.accessToken).toBe("access-123")
    expect(store.refreshToken).toBe("refresh-456")
  })

  it("checkSessionExpiration retorna false quando não há access token", () => {
    const base = Math.floor(Date.now() / 1000)
    localStorage.setItem("refresh_token", createJwt(base - 60))
    const store = useAuthStore()

    expect(store.checkSessionExpiration()).toBe(false)
    expect(clearSessionAndRedirect).not.toHaveBeenCalled()
  })

  it("checkSessionExpiration encerra a sessão quando access e refresh expiraram", () => {
    const base = Math.floor(Date.now() / 1000)
    localStorage.setItem("user_data", JSON.stringify({ id: 1, perfil_principal: "SINDICO" }))
    localStorage.setItem("active_profile", "SINDICO")
    localStorage.setItem("active_condominio_id", "3")
    localStorage.setItem("access_token", createJwt(base - 3600))
    localStorage.setItem("refresh_token", createJwt(base - 60))
    const store = useAuthStore()

    expect(store.checkSessionExpiration()).toBe(true)
    expect(clearSessionAndRedirect).toHaveBeenCalledTimes(1)
    expect(clearSessionAndRedirect).toHaveBeenCalledWith("sessao_expirada")
    expect(store.user).toBeNull()
    expect(store.accessToken).toBeNull()
    expect(store.refreshToken).toBeNull()
    expect(store.activeProfile).toBeNull()
    expect(store.activeCondominioId).toBeNull()
    expect(store.isAuthenticated).toBe(false)
  })

  it("checkSessionExpiration encerra a sessão quando access expirou e não há refresh", () => {
    const base = Math.floor(Date.now() / 1000)
    localStorage.setItem("access_token", createJwt(base - 10))
    const store = useAuthStore()

    expect(store.checkSessionExpiration()).toBe(true)
    expect(clearSessionAndRedirect).toHaveBeenCalledTimes(1)
    expect(clearSessionAndRedirect).toHaveBeenCalledWith("sessao_expirada")
    expect(store.accessToken).toBeNull()
    expect(store.isAuthenticated).toBe(false)
  })

  it("checkSessionExpiration retorna false quando access expirou mas o refresh ainda é válido", () => {
    const base = Math.floor(Date.now() / 1000)
    localStorage.setItem("access_token", createJwt(base - 10))
    localStorage.setItem("refresh_token", createJwt(base + 3600))
    const store = useAuthStore()

    expect(store.checkSessionExpiration()).toBe(false)
    expect(clearSessionAndRedirect).not.toHaveBeenCalled()
    expect(store.accessToken).toBe(localStorage.getItem("access_token"))
  })
})
