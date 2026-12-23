import { beforeEach, describe, expect, it, vi } from "vitest"
import apiClient from "./client"
import reservasApi, {
  aprovarReserva,
  cancelarOuRecusarReserva,
  createBloqueio,
  createEspaco,
  createReserva,
  listBloqueios,
  listEspacos,
  listReservas,
  reagendarReserva,
  removeBloqueio,
  updateEspaco,
} from "./reservas"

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
  apiClient.get.mockResolvedValue({ data: { results: [] } })
  apiClient.post.mockResolvedValue({ data: { id: 1 } })
  apiClient.patch.mockResolvedValue({ data: { id: 1 } })
  apiClient.delete.mockResolvedValue({ data: {} })
})

describe("api/reservas - espaços comuns", () => {
  it("lista espaços comuns com params padrão e repassando filtros", () => {
    listEspacos()
    expect(apiClient.get).toHaveBeenCalledWith("/espacos-comuns/", { params: {} })

    const params = { condominio_id: 4, ativo: true }
    listEspacos(params)
    expect(apiClient.get).toHaveBeenCalledWith("/espacos-comuns/", { params })
  })

  it("cria um espaço comum via POST com o payload recebido", () => {
    const payload = { nome: "Salão de Festas", condominio: 4, capacidade: 80 }

    createEspaco(payload)

    expect(apiClient.post).toHaveBeenCalledWith("/espacos-comuns/", payload)
  })

  it("atualiza um espaço comum via PATCH na URL do recurso", () => {
    const payload = { nome: "Salão Principal", permite_turnos: true }

    updateEspaco(12, payload)

    expect(apiClient.patch).toHaveBeenCalledWith("/espacos-comuns/12/", payload)
  })
})

describe("api/reservas - reservas de espaços", () => {
  it("lista reservas com params padrão e repassando filtros", () => {
    listReservas()
    expect(apiClient.get).toHaveBeenCalledWith("/reservas-espacos/", { params: {} })

    const params = { data_inicio: "2026-12-01", data_fim: "2026-12-31", espaco: 3 }
    listReservas(params)
    expect(apiClient.get).toHaveBeenCalledWith("/reservas-espacos/", { params })
  })

  it("cria uma reserva via POST e retorna a promessa da API", async () => {
    const payload = { espaco: 3, data_reserva: "2026-12-20", turno: "DIURNO" }
    apiClient.post.mockResolvedValueOnce({ data: { id: 77, status: "PENDENTE" } })

    await expect(createReserva(payload)).resolves.toEqual({
      data: { id: 77, status: "PENDENTE" },
    })
    expect(apiClient.post).toHaveBeenCalledWith("/reservas-espacos/", payload)
  })

  it("reagenda uma reserva via POST no endpoint específico", () => {
    const payload = { data_reserva: "2026-12-22", turno: "NOTURNO" }

    reagendarReserva(77, payload)

    expect(apiClient.post).toHaveBeenCalledWith(
      "/reservas-espacos/77/reagendar/",
      payload
    )
  })

  it("cancela uma reserva via POST no endpoint cancelar com o payload", () => {
    const payload = { motivo: "Mudança de data" }

    cancelarOuRecusarReserva(77, "cancelar", payload)

    expect(apiClient.post).toHaveBeenCalledWith(
      "/reservas-espacos/77/cancelar/",
      payload
    )
  })

  it("recusa uma reserva via POST no endpoint recusar com o payload", () => {
    const payload = { motivo: "Espaço em manutenção" }

    cancelarOuRecusarReserva(88, "recusar", payload)

    expect(apiClient.post).toHaveBeenCalledWith(
      "/reservas-espacos/88/recusar/",
      payload
    )
  })

  it("aprova uma reserva via POST sem payload adicional", () => {
    aprovarReserva(77)

    expect(apiClient.post).toHaveBeenCalledWith("/reservas-espacos/77/aprovar/")
    expect(apiClient.post.mock.calls[0]).toHaveLength(1)
  })
})

describe("api/reservas - bloqueios de espaços", () => {
  it("lista bloqueios com params padrão e repassando filtros", () => {
    listBloqueios()
    expect(apiClient.get).toHaveBeenCalledWith("/bloqueios-espacos/", { params: {} })

    const params = { espaco: 3, data_inicio: "2026-12-01" }
    listBloqueios(params)
    expect(apiClient.get).toHaveBeenCalledWith("/bloqueios-espacos/", { params })
  })

  it("cria um bloqueio via POST com o payload recebido", () => {
    const payload = {
      espaco: 3,
      data: "2026-12-24",
      turno: "DIA_INTEIRO",
      motivo: "Manutenção",
    }

    createBloqueio(payload)

    expect(apiClient.post).toHaveBeenCalledWith("/bloqueios-espacos/", payload)
  })

  it("remove um bloqueio via DELETE na URL do recurso sem payload", () => {
    removeBloqueio(55)

    expect(apiClient.delete).toHaveBeenCalledWith("/bloqueios-espacos/55/")
    expect(apiClient.delete.mock.calls[0]).toHaveLength(1)
  })
})

describe("api/reservas - export default", () => {
  it("expõe todos os contratos no objeto reservasApi", () => {
    expect(reservasApi).toEqual({
      listEspacos,
      createEspaco,
      updateEspaco,
      listReservas,
      createReserva,
      reagendarReserva,
      cancelarOuRecusarReserva,
      aprovarReserva,
      listBloqueios,
      createBloqueio,
      removeBloqueio,
    })
  })
})
