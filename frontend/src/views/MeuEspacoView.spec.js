// @vitest-environment jsdom
import { afterAll, afterEach, beforeEach, describe, expect, it, vi } from "vitest"
import { createApp, h, nextTick } from "vue"
import { createPinia, setActivePinia } from "pinia"
import MeuEspacoView from "./MeuEspacoView.vue"

const mocks = vi.hoisted(() => ({
  getMe: vi.fn(),
  getAreaMorador: vi.fn(),
  getInadimplenciaUnidade: vi.fn(),
  getInadimplenciaConsolidadaMorador: vi.fn(),
  getAvisoDebitoPdf: vi.fn(),
  getAvisoDebitoConsolidadoPdf: vi.fn(),
  emitirNadaConsta: vi.fn(),
  getNadaConstaPdf: vi.fn(),
  emitirNadaConstaConsolidado: vi.fn(),
  getNadaConstaConsolidadoPdf: vi.fn(),
  toastSuccess: vi.fn(),
  toastError: vi.fn(),
  toastWarning: vi.fn(),
}))

vi.mock("@/api/auth", () => ({
  default: { getMe: mocks.getMe },
}))

vi.mock("@/api/financeiro", () => ({
  financeiroApi: {
    getAreaMorador: mocks.getAreaMorador,
    getInadimplenciaUnidade: mocks.getInadimplenciaUnidade,
    getInadimplenciaConsolidadaMorador: mocks.getInadimplenciaConsolidadaMorador,
    getAvisoDebitoPdf: mocks.getAvisoDebitoPdf,
    getAvisoDebitoConsolidadoPdf: mocks.getAvisoDebitoConsolidadoPdf,
    emitirNadaConsta: mocks.emitirNadaConsta,
    getNadaConstaPdf: mocks.getNadaConstaPdf,
    emitirNadaConstaConsolidado: mocks.emitirNadaConstaConsolidado,
    getNadaConstaConsolidadoPdf: mocks.getNadaConstaConsolidadoPdf,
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

const UNIDADES = [
  {
    unidade_id: 7,
    vinculo_id: 1,
    identificador: "Casa 7",
    condominio_nome: "Residencial Horizonte",
    tipo: "CASA",
    bloco: "",
    responsavel: true,
  },
]

const COTAS = [
  {
    id: 1,
    unidade: "Casa 7",
    unidade_id: 7,
    periodo_rotulo: "Janeiro/2026",
    data_vencimento: "2026-01-10",
    valor_titulo: "120.00",
    data_pagamento: null,
    valor_pago: null,
    status: "ABERTO",
    isento: false,
  },
  {
    id: 2,
    unidade: "Casa 7",
    unidade_id: 7,
    periodo_rotulo: "Dezembro/2025",
    data_vencimento: "2025-12-10",
    valor_titulo: "120.00",
    data_pagamento: "2025-12-08",
    valor_pago: "120.00",
    status: "PAGO",
    isento: false,
  },
  {
    id: 3,
    unidade: "Casa 7",
    unidade_id: 7,
    periodo_rotulo: "Novembro/2025",
    data_vencimento: "2025-11-10",
    valor_titulo: "120.00",
    data_pagamento: null,
    valor_pago: null,
    status: "ISENTO",
    isento: true,
  },
]

function criarExtrato({ emDia = false } = {}) {
  if (emDia) {
    return {
      unidade: { identificador: "Casa 7" },
      data_atualizacao: "2026-12-22",
      esta_em_dia: true,
      qtd_titulos: 0,
      qtd_unidades_em_dia: 1,
      unidades_em_dia_nomes: "Casa 7",
      unidades_com_debito_nomes: "",
      parametro: { email_cobranca: "cobranca@condo.example" },
      totais: { taxa: 0, multa: 0, juros: 0, total_geral: 0 },
      itens: [],
    }
  }
  return {
    unidade: { identificador: "Casa 7" },
    data_atualizacao: "2026-12-22",
    esta_em_dia: false,
    qtd_titulos: 1,
    qtd_unidades_em_dia: 0,
    unidades_em_dia_nomes: "",
    unidades_com_debito_nomes: "Casa 7",
    parametro: { email_cobranca: "cobranca@condo.example" },
    totais: { taxa: 120, multa: 12, juros: 6, total_geral: 138 },
    itens: [
      {
        cota_id: 1,
        item: 1,
        periodo_rotulo: "Janeiro/2026",
        vencimento: "2026-01-10",
        dias_atraso: 30,
        taxa: 120,
        multa: 12,
        juros: 6,
        total: 138,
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

function configurarSessao() {
  localStorage.clear()
  localStorage.setItem("access_token", "token-de-teste")
  localStorage.setItem("active_profile", "CONDOMINO")
  localStorage.setItem(
    "user_data",
    JSON.stringify({ id: 1, username: "morador.teste", perfil_principal: "CONDOMINO" })
  )
  setActivePinia(createPinia())
}

function montar() {
  const container = document.createElement("div")
  document.body.appendChild(container)
  const app = createApp({ render: () => h(MeuEspacoView) })
  app.component("router-link", {
    props: { to: { type: [String, Object], default: "" } },
    setup(props, { slots }) {
      return () =>
        h(
          "a",
          { href: typeof props.to === "string" ? props.to : "#" },
          slots.default ? slots.default() : []
        )
    },
  })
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
  configurarSessao()
  vi.useFakeTimers()
  consoleError = vi.spyOn(console, "error").mockImplementation(() => {})
  instalarAmbienteDeDownload()
  mocks.getMe.mockResolvedValue({ data: { unidades_vinculadas: UNIDADES } })
  mocks.getAreaMorador.mockResolvedValue({
    data: { minhas_cotas: COTAS, minhas_unidades: [{ id: 7, identificador: "Casa 7" }] },
  })
  mocks.getInadimplenciaUnidade.mockResolvedValue({ data: criarExtrato() })
  mocks.getInadimplenciaConsolidadaMorador.mockResolvedValue({ data: criarExtrato() })
  mocks.getAvisoDebitoPdf.mockResolvedValue({ data: "pdf-aviso" })
  mocks.getAvisoDebitoConsolidadoPdf.mockResolvedValue({ data: "pdf-consolidado" })
  mocks.emitirNadaConsta.mockResolvedValue({
    data: { sucesso: true, certidao: { id: 55 } },
  })
  mocks.getNadaConstaPdf.mockResolvedValue({ data: "pdf-certidao" })
  mocks.emitirNadaConstaConsolidado.mockResolvedValue({
    data: { sucesso: true, ids: [1, 2], unidades_adimplentes: ["Casa 7"] },
  })
  mocks.getNadaConstaConsolidadoPdf.mockResolvedValue({ data: "pdf-certidao-consolidada" })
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

describe("MeuEspacoView - carregamento e filtros de cotas", () => {
  it("carrega unidades, situação financeira e histórico de cotas no mount", async () => {
    const container = montar()
    await flush()

    expect(mocks.getMe).toHaveBeenCalledTimes(1)
    expect(mocks.getInadimplenciaUnidade).toHaveBeenCalledWith(7)
    expect(mocks.getAreaMorador).toHaveBeenCalledWith({})
    const texto = normalizar(container.textContent)
    expect(texto).toContain("Casa 7")
    expect(texto).toContain("1 aberta")
    expect(texto).toContain("1 quitada")
    expect(texto).toContain("1 isenta")
    expect(texto).toContain("Janeiro/2026")
    expect(texto).toContain("Dezembro/2025")
    expect(texto).toContain("Novembro/2025")
    expect(texto).toContain("Aguardando Baixa")
    expect(texto).toContain("Quitada")
    expect(texto).toContain("Isento (Mandato)")
  })

  it("filtra cotas por status PAGAS e ABERTAS pelos botões de resumo", async () => {
    const container = montar()
    await flush()

    const secaoCotas = () => container.querySelector("#cotas-titulo").closest("section")

    botaoPorTexto("1 quitada", container).click()
    await flush()

    let texto = normalizar(secaoCotas().textContent)
    expect(texto).toContain("Dezembro/2025")
    expect(texto).not.toContain("Janeiro/2026")
    expect(texto).not.toContain("Novembro/2025")
    expect(botaoPorTexto("1 quitada", container).getAttribute("aria-pressed")).toBe("true")

    botaoPorTexto("1 aberta", container).click()
    await flush()

    texto = normalizar(secaoCotas().textContent)
    expect(texto).toContain("Janeiro/2026")
    expect(texto).not.toContain("Dezembro/2025")
    expect(texto).not.toContain("Novembro/2025")
  })

  it("filtra cotas pela unidade selecionada no seletor quando há mais de uma unidade", async () => {
    mocks.getAreaMorador.mockResolvedValueOnce({
      data: {
        minhas_cotas: [
          ...COTAS,
          {
            id: 4,
            unidade: "Casa 8",
            unidade_id: 8,
            periodo_rotulo: "Janeiro/2026",
            data_vencimento: "2026-01-10",
            valor_titulo: "90.00",
            data_pagamento: null,
            valor_pago: null,
            status: "VENCIDO",
            isento: false,
          },
        ],
        minhas_unidades: [
          { id: 7, identificador: "Casa 7" },
          { id: 8, identificador: "Casa 8" },
        ],
      },
    })
    const container = montar()
    await flush()

    const select = container.querySelector("#cotas-unidade")
    expect(select).not.toBeNull()

    select.value = "8"
    select.dispatchEvent(new Event("change", { bubbles: true }))
    await flush()

    const texto = normalizar(container.textContent)
    expect(texto).toContain("Casa 8")
    expect(texto).not.toContain("Dezembro/2025")
    expect(texto).not.toContain("Novembro/2025")
  })

  it("exibe estado vazio quando não há cotas condominiais", async () => {
    mocks.getAreaMorador.mockResolvedValueOnce({
      data: { minhas_cotas: [], minhas_unidades: [] },
    })
    const container = montar()
    await flush()

    expect(normalizar(container.textContent)).toContain("Nenhuma cota condominial encontrada")
  })
})

describe("MeuEspacoView - downloads com revogação adiada", () => {
  it("baixa o aviso de débito individual e revoga a URL após 10s", async () => {
    const container = montar()
    await flush()

    botaoPorTexto("Baixar Aviso de Débito (PDF)", container).click()
    await flush()

    expect(mocks.getAvisoDebitoPdf).toHaveBeenCalledWith(7)
    expect(mocks.getAvisoDebitoConsolidadoPdf).not.toHaveBeenCalled()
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

  it("baixa o aviso consolidado com nome de arquivo baseado no usuário", async () => {
    mocks.getMe.mockResolvedValue({
      data: {
        unidades_vinculadas: [
          ...UNIDADES,
          {
            unidade_id: 8,
            vinculo_id: 2,
            identificador: "Casa 8",
            condominio_nome: "Residencial Horizonte",
            tipo: "CASA",
            bloco: "",
            responsavel: false,
          },
        ],
      },
    })
    const container = montar()
    await flush()

    const seletor = container.querySelector("#meu-espaco-visao")
    expect(seletor).not.toBeNull()
    seletor.value = "CONSOLIDADO"
    seletor.dispatchEvent(new Event("change", { bubbles: true }))
    await flush()

    expect(mocks.getInadimplenciaConsolidadaMorador).toHaveBeenCalledTimes(1)
    botaoPorTexto("Baixar Débitos Tudo Junto (PDF)", container).click()
    await flush()

    expect(mocks.getAvisoDebitoConsolidadoPdf).toHaveBeenCalledTimes(1)
    expect(mocks.getAvisoDebitoPdf).not.toHaveBeenCalled()
    expect(linksClicados).toEqual([
      { href: "blob:mock-1", download: "aviso_debito_consolidado_morador.teste.pdf" },
    ])
    expect(revogarUrl).not.toHaveBeenCalled()
    expect(ordemChamadas).toEqual(["create", "click"])

    await vi.advanceTimersByTimeAsync(10000)
    expect(revogarUrl).toHaveBeenCalledWith("blob:mock-1")
    expect(ordemChamadas).toEqual(["create", "click", "revoke"])
  })

  it("mostra toast de erro e não cria link quando o aviso individual falha", async () => {
    mocks.getAvisoDebitoPdf.mockRejectedValueOnce(new Error("falha no PDF"))
    const container = montar()
    await flush()

    botaoPorTexto("Baixar Aviso de Débito (PDF)", container).click()
    await flush()

    expect(mocks.toastError).toHaveBeenCalledWith("Erro ao gerar o PDF de aviso de débito.")
    expect(criarUrl).not.toHaveBeenCalled()
    expect(linksClicados).toEqual([])
    expect(consoleError).toHaveBeenCalled()
  })

  it("emite e baixa o Nada Consta individual revogando a URL após 10s", async () => {
    mocks.getInadimplenciaUnidade.mockResolvedValueOnce({ data: criarExtrato({ emDia: true }) })
    const container = montar()
    await flush()

    botaoPorTexto("Emitir Declaração de Nada Consta (PDF)", container).click()
    await flush()

    expect(mocks.emitirNadaConsta).toHaveBeenCalledWith(7)
    expect(mocks.getNadaConstaPdf).toHaveBeenCalledWith(55)
    expect(linksClicados).toEqual([
      { href: "blob:mock-1", download: "nada_consta_casa_7.pdf" },
    ])
    expect(revogarUrl).not.toHaveBeenCalled()
    expect(ordemChamadas).toEqual(["create", "click"])

    await vi.advanceTimersByTimeAsync(10000)
    expect(revogarUrl).toHaveBeenCalledWith("blob:mock-1")
    expect(ordemChamadas).toEqual(["create", "click", "revoke"])
  })

  it("emite e baixa o Nada Consta consolidado das casas adimplentes", async () => {
    mocks.getMe.mockResolvedValue({
      data: {
        unidades_vinculadas: [
          ...UNIDADES,
          {
            unidade_id: 8,
            vinculo_id: 2,
            identificador: "Casa 8",
            condominio_nome: "Residencial Horizonte",
            tipo: "CASA",
            bloco: "",
            responsavel: false,
          },
        ],
      },
    })
    mocks.getInadimplenciaConsolidadaMorador.mockResolvedValueOnce({
      data: { ...criarExtrato(), qtd_unidades_em_dia: 1, unidades_em_dia_nomes: "Casa 7" },
    })
    const container = montar()
    await flush()

    const seletor = container.querySelector("#meu-espaco-visao")
    seletor.value = "CONSOLIDADO"
    seletor.dispatchEvent(new Event("change", { bubbles: true }))
    await flush()

    botaoPorTexto("Nada Consta (Casas em Dia: Casa 7)", container).click()
    await flush()

    expect(mocks.emitirNadaConstaConsolidado).toHaveBeenCalledTimes(1)
    expect(mocks.getNadaConstaConsolidadoPdf).toHaveBeenCalledWith("1,2")
    expect(linksClicados).toEqual([
      { href: "blob:mock-1", download: "nada_consta_consolidado_casa7.pdf" },
    ])
    expect(revogarUrl).not.toHaveBeenCalled()
    expect(ordemChamadas).toEqual(["create", "click"])

    await vi.advanceTimersByTimeAsync(10000)
    expect(revogarUrl).toHaveBeenCalledWith("blob:mock-1")
    expect(ordemChamadas).toEqual(["create", "click", "revoke"])
  })

  it("mostra toast com detalhe da API quando a emissão do Nada Consta falha", async () => {
    mocks.getInadimplenciaUnidade.mockResolvedValueOnce({ data: criarExtrato({ emDia: true }) })
    mocks.emitirNadaConsta.mockRejectedValueOnce({
      response: { data: { detail: "Certidão indisponível" } },
    })
    const container = montar()
    await flush()

    botaoPorTexto("Emitir Declaração de Nada Consta (PDF)", container).click()
    await flush()

    expect(mocks.toastError).toHaveBeenCalledWith("Certidão indisponível")
    expect(mocks.getNadaConstaPdf).not.toHaveBeenCalled()
    expectCreatedUrlToBeReleasedImmediately(false)
  })
})

function expectCreatedUrlToBeReleasedImmediately(shouldHaveCreated) {
  expect(criarUrl).toHaveBeenCalledTimes(shouldHaveCreated ? 1 : 0)
  expect(linksClicados).toEqual([])
}

describe("MeuEspacoView - nome completo e banner padrão", () => {
  function configurarUsuario(user) {
    localStorage.setItem("user_data", JSON.stringify(user))
    setActivePinia(createPinia())
  }

  it("exibe o nome completo no título e no card Nome Completo sobre o banner azul", async () => {
    configurarUsuario({
      id: 1,
      username: "morador.teste",
      first_name: "MAYLLA",
      last_name: "ARAUJO AMANCIO GURGEL",
      pessoa_nome: "MAYLLA ARAUJO AMANCIO GURGEL",
      perfil_principal: "CONDOMINO",
    })
    const container = montar()
    await flush()

    const titulo = container.querySelector("h1")
    expect(titulo.textContent).toBe("Meu Espaço • MAYLLA ARAUJO AMANCIO GURGEL")
    expect(titulo.className).toContain("break-words")
    const banner = titulo.closest("section")
    expect(banner.className).toContain("from-shell-900")
    expect(banner.className).toContain("via-brand-800")
    expect(banner.className).toContain("to-brand-600")
    expect(banner.innerHTML).not.toContain("text-white/80")
    expect(banner.innerHTML).not.toContain("opacity-80")

    const label = [...container.querySelectorAll("span")].find(
      (el) => el.textContent.trim() === "Nome Completo"
    )
    expect(label).toBeTruthy()
    expect(label.nextElementSibling.textContent.trim()).toBe("MAYLLA ARAUJO AMANCIO GURGEL")
  })

  it("usa username como fallback quando não há nome cadastrado", async () => {
    configurarUsuario({
      id: 1,
      username: "morador.teste",
      perfil_principal: "CONDOMINO",
    })
    const container = montar()
    await flush()

    expect(container.querySelector("h1").textContent).toBe("Meu Espaço • morador.teste")
    const label = [...container.querySelectorAll("span")].find(
      (el) => el.textContent.trim() === "Nome Completo"
    )
    expect(label.nextElementSibling.textContent.trim()).toBe("morador.teste")
  })
})
