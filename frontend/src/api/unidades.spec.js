import { beforeEach, describe, expect, it, vi } from "vitest"
import apiClient from "./client"
import unidadesApi, { create, list, listAll, remove, update } from "./unidades"

vi.mock("./client", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}))

beforeEach(() => {
  vi.clearAllMocks()
  apiClient.get.mockResolvedValue({ data: { results: [], next: null } })
  apiClient.post.mockResolvedValue({ data: { id: 1 } })
  apiClient.put.mockResolvedValue({ data: { id: 1 } })
  apiClient.delete.mockResolvedValue({ data: {} })
})

describe("unidadesApi - CRUD e listagem paginada", () => {
  it("lista unidades repassando os parâmetros", () => {
    list({ condominio: 4 })

    expect(apiClient.get).toHaveBeenCalledWith("/unidades/", { params: { condominio: 4 } })
  })

  it("lista todas as páginas em listAll e retorna os itens agregados", async () => {
    apiClient.get
      .mockResolvedValueOnce({
        data: { results: [{ id: 1 }, { id: 2 }], next: "http://api/unidades/?page=2" },
      })
      .mockResolvedValueOnce({
        data: { results: [{ id: 3 }], next: null },
      })

    const unidades = await listAll({ condominio: 4 })

    expect(apiClient.get).toHaveBeenNthCalledWith(1, "/unidades/", {
      params: { condominio: 4, page: 1, page_size: 200 },
    })
    expect(apiClient.get).toHaveBeenNthCalledWith(2, "/unidades/", {
      params: { condominio: 4, page: 2, page_size: 200 },
    })
    expect(unidades).toEqual([{ id: 1 }, { id: 2 }, { id: 3 }])
  })

  it("retorna lista simples quando a API devolve um array direto", async () => {
    apiClient.get.mockResolvedValueOnce({ data: [{ id: 9 }] })

    await expect(listAll()).resolves.toEqual([{ id: 9 }])
    expect(apiClient.get).toHaveBeenCalledTimes(1)
  })

  it("cria unidade via POST /unidades/", () => {
    const payload = { identificador: "Casa 10", condominio: 2 }

    create(payload)

    expect(apiClient.post).toHaveBeenCalledWith("/unidades/", payload)
  })

  it("atualiza unidade via PUT /unidades/:id/", () => {
    const payload = { identificador: "Casa 11" }

    update(10, payload)

    expect(apiClient.put).toHaveBeenCalledWith("/unidades/10/", payload)
  })

  it("remove unidade via DELETE /unidades/:id/", () => {
    remove(10)

    expect(apiClient.delete).toHaveBeenCalledWith("/unidades/10/")
  })

  it("exporta todas as operações no objeto default", () => {
    expect(unidadesApi).toEqual({ list, listAll, create, update, remove })
  })
})
