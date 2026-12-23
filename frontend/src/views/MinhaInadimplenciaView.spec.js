// @vitest-environment jsdom
import { afterAll, afterEach, beforeEach, describe, expect, it, vi } from "vitest"
import { createApp, h, nextTick } from "vue"
import MinhaInadimplenciaView from "./MinhaInadimplenciaView.vue"

const mocks = vi.hoisted(() => ({
  getMe: vi.fn(),
  getInadimplenciaUnidade: vi.fn(),
  getAvisoDebitoPdf: vi.fn(),
  emitirNadaConsta: vi.fn(),
  getNadaConstaPdf: vi.fn(),
  toastSuccess: vi.fn(),
  toastError: vi.fn(),
  toastWarning: vi.fn(),
}))

vi.mock("@/api/auth", () => ({
  default: { getMe: mocks.getMe },
}))

vi.mock("@/api/financeiro", () => ({
  financeiroApi: {
    getInadimplenciaUnidade: mocks.getInadimplenciaUnidade,
    getAvisoDebitoPdf: mocks.getAvisoDebitoPdf,
    emitirNadaConsta: mocks.emitirNadaConsta,
    getNadaConstaPdf: mocks.getNadaConstaPdf,
  },
}))

vi.mock("@/composables/useToast", () => ({
  useToast: () => ({
    success: mocks.toastSuccess,
    error: mocks.toastError,
    warning: mocks.toastWarning,
    info: vi.fn(),
  }),
}))

function criarUnidades() {
  return [
    { unidade_id: 7, identificador: "Casa 7", condominio_nome: "Residencial Horizonte" },
  ]
}

function criarExtrato({ emDia = false, identificador = "Casa 7" } = {}) {
  if (emDia) {
    return {
      unidade: { identificador },
      data_atualizacao: "2026-12-22",
      esta_em_dia: true,
      qtd_titulos: 0,
      totais: { taxa: 0, multa: 0, juros: 0, total_geral: 0 },
      itens: [],
    }
  }
  return {
    unidade: { identificador },
    data_atualizacao: "2026-12-22",
    esta_em_dia: false,
    qtd_titulos: 1,
    totais: { taxa: 100, multa: 10, juros: 5, total_geral: 115 },
    itens: [
      {
        cota_id: 1,
        item: 1,
        periodo_rotulo: "Janeiro/2026",
        vencimento: "2026-01-10",
        dias_atraso: 30,
        taxa: 100,
        multa: 10,
        juros: 5,
        total: 115,
        observacao: "",
      },
    ],
  }
}

const urlOriginal = {
  createObjectURL: URL.createObjectURL,
  revokeObjectURL: URL.revokeObjectURL,
}
const apps = []
let criarUrl
let revogarUrl
let ordemChamadas
let linksClicados
let consoleError

function montar() {
  const container = document.createElement("div")
  document.body.appendChild(container)
  const app = createApp({ render: () => h(MinhaInadimplenciaView) })
  app.mount(container)
  apps.push({ app, container })
  return container
}

async function flush() {
  for (let i = 0; i < 5; i += 1) {
    await Promise.resolve()
  }
  await nextTick()
  for (let i = 0; i < 5; i += 1) {
    await Promise.resolve()
  }
  await vi.advanceTimersByTimeAsync(0)
  await nextTick()
}

function normalizar(valor) {
  return String(valor ?? "")
    .replace(/\u00a0/g, " ")
    .replace(/\s+/g, " ")
    .trim()
}

function botaoPorTexto(texto, raiz = document) {
  return [...raiz.querySelectorAll("button")].find(
    (botao) => normalizar(botao.textContent) === texto
  )
}

function instalarAmbienteDeDownload() {
  ordemChamadas = []
  linksClicados = []
  criarUrl = vi.fn(() => {
    ordemChamadas.push("create")
    return `blob:mock-${ordemChamadas.length}`
  })
  revogarUrl = vi.fn(() => {
    ordemChamadas.push("revoke")
  })
  Object.defineProperty(URL, "createObjectURL", {
    configurable: true,
    writable: true,
    value: criarUrl,
  })
  Object.defineProperty(URL, "revokeObjectURL", {
    configurable: true,
    writable: true,
    value: revogarUrl,
  })
  vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(function () {
    ordemChamadas.push("click")
    linksClicados.push({
      href: this.getAttribute("href"),
      download: this.download,
    })
  })
}

beforeEach(() => {
  vi.clearAllMocks()
  vi.useFakeTimers()
  consoleError = vi.spyOn(console, "error").mockImplementation(() => {})
  instalarAmbienteDeDownload()
  mocks.getMe.mockResolvedValue({ data: { unidades_vinculadas: criarUnidades() } })
  mocks.getInadimplenciaUnidade.mockResolvedValue({ data: criarExtrato() })
  mocks.getAvisoDebitoPdf.mockResolvedValue({ data: "pdf-aviso" })
  mocks.emitirNadaConsta.mockResolvedValue({
    data: { sucesso: true, certidao: { id: 55 } },
  })
  mocks.getNadaConstaPdf.mockResolvedValue({ data: "pdf-certidao" })
})

afterEach(() => {
  while (apps.length) {
    const { app, container } = apps.pop()
    app.unmount()
    container.remove()
  }
  vi.clearAllTimers()
  vi.useRealTimers()
  vi.restoreAllMocks()
  document.body.innerHTML = ""
})

afterAll(() => {
  if (urlOriginal.createObjectURL === undefined) {
    delete URL.createObjectURL
  } else {
    URL.createObjectURL = urlOriginal.createObjectURL
  }
  if (urlOriginal.revokeObjectURL === undefined) {
    delete URL.revokeObjectURL
  } else {
    URL.revokeObjectURL = urlOriginal.revokeObjectURL
  }
})

describe("MinhaInadimplenciaView - carregamento e estados", () => {
  it("carrega unidades no mount e consulta o extrato da primeira unidade", async () => {
    const container = montar()
    await flush()

    expect(mocks.getMe).toHaveBeenCalledTimes(1)
    expect(mocks.getInadimplenciaUnidade).toHaveBeenCalledWith(7)
    const texto = normalizar(container.textContent)
    expect(texto).toContain("Casa 7 - Débitos Pendentes em Atraso")
    expect(texto).toContain("Inadimplente")
    expect(texto).toContain("Janeiro/2026")
    expect(texto).toContain("Demonstrativo Detalhado de Títulos Vencidos")
    expect(botaoPorTexto("Baixar Aviso de Débito em PDF", container)).toBeTruthy()
  })

  it("exibe erro de unidades e permite tentar novamente", async () => {
    mocks.getMe.mockRejectedValueOnce({
      response: { data: { detail: "Falha ao listar unidades" } },
    })
    const container = montar()
    await flush()

    let texto = normalizar(container.textContent)
    expect(texto).toContain("Não foi possível carregar suas unidades")
    expect(texto).toContain("Falha ao listar unidades")
    expect(consoleError).toHaveBeenCalled()

    botaoPorTexto("Tentar novamente", container).click()
    await flush()

    expect(mocks.getMe).toHaveBeenCalledTimes(2)
    expect(mocks.getInadimplenciaUnidade).toHaveBeenCalledWith(7)
    texto = normalizar(container.textContent)
    expect(texto).toContain("Casa 7 - Débitos Pendentes em Atraso")
  })

  it("exibe erro do extrato e permite tentar novamente", async () => {
    mocks.getInadimplenciaUnidade.mockRejectedValueOnce({
      response: { data: { detail: "Falha ao consultar extrato" } },
    })
    const container = montar()
    await flush()

    let texto = normalizar(container.textContent)
    expect(texto).toContain("Não foi possível carregar o extrato da unidade")
    expect(texto).toContain("Falha ao consultar extrato")
    expect(consoleError).toHaveBeenCalled()

    botaoPorTexto("Tentar novamente", container).click()
    await flush()

    expect(mocks.getInadimplenciaUnidade).toHaveBeenCalledTimes(2)
    texto = normalizar(container.textContent)
    expect(texto).toContain("Casa 7 - Débitos Pendentes em Atraso")
  })

  it("exibe estado vazio quando o morador não possui unidades vinculadas", async () => {
    mocks.getMe.mockResolvedValueOnce({ data: { unidades_vinculadas: [] } })
    const container = montar()
    await flush()

    expect(normalizar(container.textContent)).toContain("Nenhuma unidade vinculada")
    expect(mocks.getInadimplenciaUnidade).not.toHaveBeenCalled()
  })

  it("recarrega o extrato ao trocar a unidade no seletor", async () => {
    mocks.getMe.mockResolvedValueOnce({
      data: {
        unidades_vinculadas: [
          { unidade_id: 7, identificador: "Casa 7", condominio_nome: "Residencial Horizonte" },
          { unidade_id: 8, identificador: "Casa 8", condominio_nome: "Residencial Horizonte" },
        ],
      },
    })
    mocks.getInadimplenciaUnidade.mockImplementation((id) =>
      Promise.resolve({
        data: criarExtrato({
          emDia: id === 8,
          identificador: id === 8 ? "Casa 8" : "Casa 7",
        }),
      })
    )
    const container = montar()
    await flush()

    expect(mocks.getInadimplenciaUnidade).toHaveBeenCalledWith(7)
    const select = container.querySelector("#minha-inad-unidade")
    expect(select).not.toBeNull()

    select.value = "8"
    select.dispatchEvent(new Event("change", { bubbles: true }))
    await flush()

    expect(mocks.getInadimplenciaUnidade).toHaveBeenCalledWith(8)
    const texto = normalizar(container.textContent)
    expect(texto).toContain("Casa 8 - Situação Regular (Adimplente)")
    expect(botaoPorTexto("Emitir Declaração de Nada Consta (PDF)", container)).toBeTruthy()
    expect(botaoPorTexto("Baixar Aviso de Débito em PDF", container)).toBeUndefined()
  })
})

describe("MinhaInadimplenciaView - downloads", () => {
  it("baixa o aviso de débito em PDF com blob, clique no link e revogação após 10s", async () => {
    const container = montar()
    await flush()

    botaoPorTexto("Baixar Aviso de Débito em PDF", container).click()
    await flush()

    expect(mocks.getAvisoDebitoPdf).toHaveBeenCalledWith(7)
    expect(criarUrl).toHaveBeenCalledTimes(1)
    const blob = criarUrl.mock.calls[0][0]
    expect(blob).toBeInstanceOf(Blob)
    expect(blob.type).toBe("application/pdf")
    expect(linksClicados).toEqual([
      { href: "blob:mock-1", download: "aviso_debito_casa_7.pdf" },
    ])
    expect(revogarUrl).not.toHaveBeenCalled()
    expect(ordemChamadas).toEqual(["create", "click"])

    await vi.advanceTimersByTimeAsync(9999)
    expect(revogarUrl).not.toHaveBeenCalled()

    await vi.advanceTimersByTimeAsync(1)
    expect(revogarUrl).toHaveBeenCalledTimes(1)
    expect(revogarUrl).toHaveBeenCalledWith("blob:mock-1")
    expect(ordemChamadas).toEqual(["create", "click", "revoke"])
  })

  it("mostra toast de erro e não cria link quando o download do aviso falha", async () => {
    mocks.getAvisoDebitoPdf.mockRejectedValueOnce(new Error("falha no PDF"))
    const container = montar()
    await flush()

    botaoPorTexto("Baixar Aviso de Débito em PDF", container).click()
    await flush()

    expect(mocks.toastError).toHaveBeenCalledWith(
      "Erro ao gerar o PDF de aviso de débito."
    )
    expect(criarUrl).not.toHaveBeenCalled()
    expect(linksClicados).toEqual([])
    expect(consoleError).toHaveBeenCalled()
  })

  it("emite e baixa a Certidão de Nada Consta quando a unidade está adimplente", async () => {
    mocks.getInadimplenciaUnidade.mockResolvedValueOnce({
      data: criarExtrato({ emDia: true }),
    })
    const container = montar()
    await flush()

    const botao = botaoPorTexto("Emitir Declaração de Nada Consta (PDF)", container)
    expect(botao).toBeTruthy()

    botao.click()
    await flush()

    expect(mocks.emitirNadaConsta).toHaveBeenCalledWith(7)
    expect(mocks.getNadaConstaPdf).toHaveBeenCalledWith(55)
    expect(criarUrl).toHaveBeenCalledTimes(1)
    expect(linksClicados).toEqual([
      { href: "blob:mock-1", download: "nada_consta_casa_7.pdf" },
    ])
    expect(revogarUrl).not.toHaveBeenCalled()

    await vi.advanceTimersByTimeAsync(10000)
    expect(revogarUrl).toHaveBeenCalledWith("blob:mock-1")
  })

  it("não baixa a certidão quando o backend responde sucesso falso", async () => {
    mocks.getInadimplenciaUnidade.mockResolvedValueOnce({
      data: criarExtrato({ emDia: true }),
    })
    mocks.emitirNadaConsta.mockResolvedValueOnce({ data: { sucesso: false } })
    const container = montar()
    await flush()

    botaoPorTexto("Emitir Declaração de Nada Consta (PDF)", container).click()
    await flush()

    expect(mocks.emitirNadaConsta).toHaveBeenCalledWith(7)
    expect(mocks.getNadaConstaPdf).not.toHaveBeenCalled()
    expect(criarUrl).not.toHaveBeenCalled()
    expect(linksClicados).toEqual([])
    expect(botaoPorTexto("Emitir Declaração de Nada Consta (PDF)", container).disabled).toBe(false)
  })

  it("mostra toast com detalhe da API quando a emissão da certidão falha", async () => {
    mocks.getInadimplenciaUnidade.mockResolvedValueOnce({
      data: criarExtrato({ emDia: true }),
    })
    mocks.emitirNadaConsta.mockRejectedValueOnce({
      response: { data: { detail: "Certidão indisponível" } },
    })
    const container = montar()
    await flush()

    botaoPorTexto("Emitir Declaração de Nada Consta (PDF)", container).click()
    await flush()

    expect(mocks.toastError).toHaveBeenCalledWith("Certidão indisponível")
    expect(mocks.getNadaConstaPdf).not.toHaveBeenCalled()
    expect(criarUrl).not.toHaveBeenCalled()
    expect(consoleError).toHaveBeenCalled()
    expect(botaoPorTexto("Emitir Declaração de Nada Consta (PDF)", container).disabled).toBe(false)
  })

  it("mostra mensagem padrão de erro quando a falha da certidão não traz detail", async () => {
    mocks.getInadimplenciaUnidade.mockResolvedValueOnce({
      data: criarExtrato({ emDia: true }),
    })
    mocks.emitirNadaConsta.mockRejectedValueOnce(new Error("falha de rede"))
    const container = montar()
    await flush()

    botaoPorTexto("Emitir Declaração de Nada Consta (PDF)", container).click()
    await flush()

    expect(mocks.toastError).toHaveBeenCalledWith(
      "Não foi possível emitir a Certidão de Nada Consta."
    )
    expect(criarUrl).not.toHaveBeenCalled()
  })
})
