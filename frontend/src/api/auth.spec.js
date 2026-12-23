import { beforeEach, describe, expect, it, vi } from "vitest"
import apiClient from "./client"
import authApi, {
  confirmPasswordReset,
  getMe,
  requestPasswordReset,
  validatePasswordReset,
} from "./auth"

vi.mock("./client", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
  },
}))

beforeEach(() => {
  vi.clearAllMocks()
  apiClient.get.mockResolvedValue({ data: { ok: true } })
  apiClient.post.mockResolvedValue({ data: { ok: true } })
})

describe("authApi - sessão e recuperação de senha", () => {
  it("busca o usuário autenticado em GET /auth/me/", () => {
    const retorno = getMe()

    expect(apiClient.get).toHaveBeenCalledWith("/auth/me/")
    return expect(retorno).resolves.toEqual({ data: { ok: true } })
  })

  it("solicita redefinição de senha com o payload informado", () => {
    const payload = { cpf: "123.456.789-00" }

    requestPasswordReset(payload)

    expect(apiClient.post).toHaveBeenCalledWith("/auth/password-reset/", payload)
  })

  it("valida token de redefinição enviando os parâmetros na query string", () => {
    const params = { uidb64: "abc", token: "xyz" }

    validatePasswordReset(params)

    expect(apiClient.get).toHaveBeenCalledWith("/auth/password-reset-confirm/", { params })
  })

  it("confirma redefinição de senha com o payload informado", () => {
    const payload = { uidb64: "abc", token: "xyz", password: "nova-senha-forte" }

    confirmPasswordReset(payload)

    expect(apiClient.post).toHaveBeenCalledWith("/auth/password-reset-confirm/", payload)
  })

  it("exporta as quatro operações no objeto default", () => {
    expect(authApi).toEqual({
      getMe,
      requestPasswordReset,
      validatePasswordReset,
      confirmPasswordReset,
    })
  })

  it("propaga erros da API sem engolir a rejeição", async () => {
    const erro = new Error("falha de rede")
    apiClient.get.mockRejectedValueOnce(erro)

    await expect(getMe()).rejects.toBe(erro)
  })
})
