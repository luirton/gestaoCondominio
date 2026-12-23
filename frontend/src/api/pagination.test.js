import { describe, expect, it, vi } from "vitest"
import { extractResults, fetchAllPages } from "./pagination"

describe("extractResults", () => {
  it("retorna o próprio array quando a resposta já é uma lista", () => {
    const data = [{ id: 1 }, { id: 2 }]
    expect(extractResults(data)).toBe(data)
  })

  it("extrai results de uma resposta paginada", () => {
    const results = [{ id: 1 }, { id: 2 }]
    expect(extractResults({ count: 2, next: null, previous: null, results })).toBe(results)
  })

  it("retorna lista vazia para null, undefined, objeto vazio ou sem results", () => {
    expect(extractResults(null)).toEqual([])
    expect(extractResults(undefined)).toEqual([])
    expect(extractResults({})).toEqual([])
    expect(extractResults({ results: null })).toEqual([])
    expect(extractResults([])).toEqual([])
  })
})

describe("fetchAllPages", () => {
  it("retorna diretamente uma resposta em array sem tentar paginar", async () => {
    const data = [{ id: 1 }, { id: 2 }]
    const fetcher = vi.fn().mockResolvedValue({ data })

    const result = await fetchAllPages(fetcher)

    expect(result).toBe(data)
    expect(fetcher).toHaveBeenCalledTimes(1)
    expect(fetcher).toHaveBeenCalledWith({ page: 1, page_size: 200 })
  })

  it("busca uma única página paginada quando next é null", async () => {
    const results = [{ id: 1 }, { id: 2 }]
    const fetcher = vi.fn().mockResolvedValue({
      data: { count: 2, next: null, previous: null, results },
    })

    const result = await fetchAllPages(fetcher)

    expect(result).toEqual(results)
    expect(fetcher).toHaveBeenCalledTimes(1)
    expect(fetcher).toHaveBeenCalledWith({ page: 1, page_size: 200 })
  })

  it("segue next por três páginas incrementando page e mantendo page_size e params", async () => {
    const params = { search: "casa 10", condominio: 7 }
    const pages = [
      [{ id: 1 }, { id: 2 }],
      [{ id: 3 }, { id: 4 }],
      [{ id: 5 }],
    ]
    const fetcher = vi.fn(async ({ page }) => ({
      data: {
        results: pages[page - 1],
        next: page < 3 ? `https://api.exemplo.test/itens/?page=${page + 1}` : null,
      },
    }))

    const result = await fetchAllPages(fetcher, params, { pageSize: 200 })

    expect(result).toEqual([{ id: 1 }, { id: 2 }, { id: 3 }, { id: 4 }, { id: 5 }])
    expect(fetcher).toHaveBeenCalledTimes(3)
    expect(fetcher.mock.calls.map(([arg]) => arg)).toEqual([
      { search: "casa 10", condominio: 7, page: 1, page_size: 200 },
      { search: "casa 10", condominio: 7, page: 2, page_size: 200 },
      { search: "casa 10", condominio: 7, page: 3, page_size: 200 },
    ])
    expect(params).toEqual({ search: "casa 10", condominio: 7 })
  })

  it("respeita estritamente o teto maxPages e evita loop infinito", async () => {
    const fetcher = vi.fn(async ({ page }) => ({
      data: {
        results: [{ id: page }],
        next: `https://api.exemplo.test/itens/?page=${page + 1}`,
      },
    }))

    const result = await fetchAllPages(fetcher, {}, { pageSize: 50, maxPages: 3 })

    expect(result).toEqual([{ id: 1 }, { id: 2 }, { id: 3 }])
    expect(fetcher).toHaveBeenCalledTimes(3)
    expect(fetcher.mock.calls.map(([arg]) => arg.page)).toEqual([1, 2, 3])
    expect(fetcher.mock.calls.every(([arg]) => arg.page_size === 50)).toBe(true)
  })

  it("não chama o fetcher quando maxPages é zero", async () => {
    const fetcher = vi.fn()

    const result = await fetchAllPages(fetcher, {}, { maxPages: 0 })

    expect(result).toEqual([])
    expect(fetcher).not.toHaveBeenCalled()
  })
})
