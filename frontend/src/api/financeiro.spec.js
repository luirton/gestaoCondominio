import { beforeEach, describe, expect, it, vi } from "vitest"
import apiClient from "./client"
import financeiroApi from "./financeiro"

vi.mock("./client", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    patch: vi.fn(),
    delete: vi.fn(),
  },
}))

beforeEach(() => {
  vi.clearAllMocks()
  apiClient.get.mockResolvedValue({ data: { ok: true } })
  apiClient.post.mockResolvedValue({ data: { ok: true } })
})

describe("financeiroApi - preparação e envio de boletos", () => {
  it("prepara links do WhatsApp enviando FormData como multipart", () => {
    const formData = new FormData()
    formData.append("arquivo", "conteudo")

    financeiroApi.prepararLinksWhatsAppBoletos(formData)

    expect(apiClient.post).toHaveBeenCalledWith(
      "/financeiro/boletos/preparar-links-whatsapp/",
      formData,
      { headers: { "Content-Type": "multipart/form-data" } }
    )
  })

  it("prepara links do WhatsApp com payload comum sem cabeçalho multipart", () => {
    const payload = { condominio_id: 12, unidades: [1, 2] }

    financeiroApi.prepararLinksWhatsAppBoletos(payload)

    expect(apiClient.post).toHaveBeenCalledWith(
      "/financeiro/boletos/preparar-links-whatsapp/",
      payload,
      { headers: {} }
    )
  })

  it("envia boletos em lote com FormData como multipart", () => {
    const formData = new FormData()
    formData.append("arquivo", "boletos.pdf")

    financeiroApi.enviarBoletosLote(formData)

    expect(apiClient.post).toHaveBeenCalledWith(
      "/financeiro/boletos/enviar-lote/",
      formData,
      { headers: { "Content-Type": "multipart/form-data" } }
    )
  })

  it("envia boletos em lote com objeto comum sem cabeçalho multipart", () => {
    const payload = { condominio_id: 3, enviar_whatsapp: true }

    financeiroApi.enviarBoletosLote(payload)

    expect(apiClient.post).toHaveBeenCalledWith(
      "/financeiro/boletos/enviar-lote/",
      payload,
      { headers: {} }
    )
  })
})

describe("financeiroApi - baixa de cotas em atraso", () => {
  it("dá baixa em uma cota atrasada com FormData multipart", () => {
    const formData = new FormData()
    formData.append("data_pagamento", "2026-12-23")

    financeiroApi.darBaixaCotaAtrasada(42, formData)

    expect(apiClient.post).toHaveBeenCalledWith(
      "/financeiro/cotas/42/dar-baixa-atrasada/",
      formData,
      { headers: { "Content-Type": "multipart/form-data" } }
    )
  })

  it("dá baixa em uma cota atrasada com objeto JSON", () => {
    const payload = { data_pagamento: "2026-12-23", valor_pago: "380.00" }

    financeiroApi.darBaixaCotaAtrasada(42, payload)

    expect(apiClient.post).toHaveBeenCalledWith(
      "/financeiro/cotas/42/dar-baixa-atrasada/",
      payload,
      { headers: {} }
    )
  })

  it("dá baixa em uma cota atrasada sem payload usando objeto vazio de cabeçalhos", () => {
    financeiroApi.darBaixaCotaAtrasada(7)

    expect(apiClient.post).toHaveBeenCalledWith(
      "/financeiro/cotas/7/dar-baixa-atrasada/",
      undefined,
      { headers: {} }
    )
  })

  it("dá baixa em cotas atrasadas em lote via POST na URL correta", () => {
    const payload = { cotas_ids: [1, 2, 3], data_pagamento: "2026-12-23" }

    financeiroApi.darBaixaCotasAtrasadasLote(payload)

    expect(apiClient.post).toHaveBeenCalledWith(
      "/financeiro/cotas/dar-baixa-atrasadas-lote/",
      payload
    )
    expect(apiClient.post.mock.calls[0]).toHaveLength(2)
  })

  it("propaga a resposta da API na baixa em lote", async () => {
    apiClient.post.mockResolvedValueOnce({ data: { baixadas: 3 } })

    await expect(financeiroApi.darBaixaCotasAtrasadasLote({ cotas_ids: [1] })).resolves.toEqual({
      data: { baixadas: 3 },
    })
  })
})

describe("financeiroApi - inadimplência e área do morador", () => {
  it("consulta a inadimplência geral sem filtros usando params vazio", () => {
    financeiroApi.getInadimplenciaGeral()

    expect(apiClient.get).toHaveBeenCalledWith("/financeiro/inadimplencia/", { params: {} })
  })

  it("consulta a inadimplência geral repassando os filtros", () => {
    const params = { condominio_id: 3, search: "Apto 101", page: 2 }

    financeiroApi.getInadimplenciaGeral(params)

    expect(apiClient.get).toHaveBeenCalledWith("/financeiro/inadimplencia/", { params })
  })

  it("consulta a área do morador sem filtros usando params vazio", () => {
    financeiroApi.getAreaMorador()

    expect(apiClient.get).toHaveBeenCalledWith("/financeiro/morador/", { params: {} })
  })

  it("consulta a área do morador repassando os filtros", () => {
    const params = { condominio_id: 8, unidade_id: 21 }

    financeiroApi.getAreaMorador(params)

    expect(apiClient.get).toHaveBeenCalledWith("/financeiro/morador/", { params })
  })

  it("baixa o aviso de débito em PDF com responseType blob", async () => {
    apiClient.get.mockResolvedValueOnce({ data: new Blob(["pdf"]) })

    const resposta = await financeiroApi.getAvisoDebitoPdf(15)

    expect(apiClient.get).toHaveBeenCalledWith(
      "/financeiro/inadimplencia/unidade/15/pdf/",
      { responseType: "blob" }
    )
    expect(resposta.data).toBeInstanceOf(Blob)
  })
})
