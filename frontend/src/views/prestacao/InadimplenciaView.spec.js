// @vitest-environment jsdom
import { afterAll, afterEach, beforeEach, describe, expect, it, vi } from "vitest"
import { createApp, h, nextTick } from "vue"
import { createPinia, setActivePinia } from "pinia"
import InadimplenciaView from "./InadimplenciaView.vue"

const mocks = vi.hoisted(() => ({
  getInadimplenciaGeral: vi.fn(),
  getAvisoDebitoPdf: vi.fn(),
  getAvisosDebitoLotePdf: vi.fn(),
  createCota: vi.fn(),
  deleteCota: vi.fn(),
  darBaixaCotaAtrasada: vi.fn(),
  darBaixaCotasAtrasadasLote: vi.fn(),
  enviarEmailCobranca: vi.fn(),
  enviarEmailsCobrancaLote: vi.fn(),
  getParametrosCobranca: vi.fn(),
  getHistoricoParametrosCobranca: vi.fn(),
  salvarParametrosCobranca: vi.fn(),
  listAllUnidades: vi.fn(),
  toastSuccess: vi.fn(),
  toastError: vi.fn(),
  toastWarning: vi.fn(),
}))

vi.mock("@/api/financeiro", () => ({
  financeiroApi: {
    getInadimplenciaGeral: mocks.getInadimplenciaGeral,
    getAvisoDebitoPdf: mocks.getAvisoDebitoPdf,
    getAvisosDebitoLotePdf: mocks.getAvisosDebitoLotePdf,
    createCota: mocks.createCota,
    deleteCota: mocks.deleteCota,
    darBaixaCotaAtrasada: mocks.darBaixaCotaAtrasada,
    darBaixaCotasAtrasadasLote: mocks.darBaixaCotasAtrasadasLote,
    enviarEmailCobranca: mocks.enviarEmailCobranca,
    enviarEmailsCobrancaLote: mocks.enviarEmailsCobrancaLote,
    getParametrosCobranca: mocks.getParametrosCobranca,
    getHistoricoParametrosCobranca: mocks.getHistoricoParametrosCobranca,
    salvarParametrosCobranca: mocks.salvarParametrosCobranca,
  },
}))

vi.mock("@/api/unidades", () => ({
  default: { listAll: mocks.listAllUnidades },
}))

vi.mock("@/composables/useToast", () => ({
  useToast: () => ({
    success: mocks.toastSuccess,
    error: mocks.toastError,
    warning: mocks.toastWarning,
    info: vi.fn(),
  }),
}))

function criarRelatorioMock() {
  return {
    condominio: { nome: "Residencial Horizonte" },
    data_atualizacao: "2026-12-22",
    total_inadimplentes: 2,
    taxa_inadimplencia_percentual: 12.5,
    totais_consolidados: {
      total_taxas: 600,
      total_titulos: 9,
      total_multas: 20,
      total_juros: 45,
      total_saldo_devedor: 665,
    },
    devedores: [
      {
        unidade: { id: 10, identificador: "Bloco A - 101" },
        responsavel: {
          nome: "João da Silva",
          email: "joao@example.com",
          telefone: "(85) 99999-8888",
          emails_todos: ["joao@example.com"],
          telefones_todos: ["85999998888"],
        },
        data_atualizacao: "2026-12-22",
        qtd_titulos: 2,
        sujeito_ajuizamento: false,
        aviso_debito_public_url: "https://condo.example/aviso/10",
        totais: { taxa: 100, multa: 10, juros: 5, total_geral: 115 },
        parametro: {
          tipo_multa: "FIXO",
          valor_multa: 10,
          percentual_juros_dia: 0.0024,
          mensagem_email_padrao: "Mensagem padrão do condomínio",
        },
        itens: [
          {
            cota_id: 101,
            item: 1,
            periodo_rotulo: "Janeiro/2026",
            vencimento: "2026-01-10",
            dias_atraso: 30,
            taxa: 50,
            multa: 5,
            juros: 2,
            total: 57,
            tipo_lancamento: "COTA",
            avulso: false,
            observacao: "Cota ordinária",
            parametro_utilizado: { tipo_multa: "FIXO", valor_multa: 10 },
          },
          {
            cota_id: 102,
            item: 2,
            periodo_rotulo: "Fevereiro/2026",
            vencimento: "2026-02-10",
            dias_atraso: 10,
            taxa: 50,
            multa: 5,
            juros: 3,
            total: 58,
            tipo_lancamento: "MULTA",
            avulso: true,
            observacao: "Multa avulsa",
            parametro_utilizado: { tipo_multa: "FIXO", valor_multa: 10 },
          },
        ],
      },
      {
        unidade: { id: 20, identificador: "Bloco B - 202" },
        responsavel: {
          nome: "Maria Souza",
          email: "",
          telefone: "",
          emails_todos: [],
          telefones_todos: [],
        },
        data_atualizacao: "2026-12-22",
        qtd_titulos: 7,
        sujeito_ajuizamento: true,
        aviso_debito_public_url: "",
        totais: { taxa: 500, multa: 10, juros: 40, total_geral: 550 },
        parametro: {
          tipo_multa: "PERCENTUAL",
          valor_multa: 2,
          percentual_juros_dia: 0.0033,
          mensagem_email_padrao: "Mensagem padrão do condomínio",
        },
        itens: [
          {
            cota_id: 201,
            item: 1,
            periodo_rotulo: "Março/2026",
            vencimento: "2026-03-10",
            dias_atraso: 200,
            taxa: 500,
            multa: 10,
            juros: 40,
            total: 550,
            tipo_lancamento: "COTA",
            avulso: false,
            observacao: "",
            parametro_utilizado: { tipo_multa: "PERCENTUAL", valor_multa: 2 },
          },
        ],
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

function configurarSessao(perfil = "SINDICO") {
  localStorage.clear()
  localStorage.setItem("access_token", "token-de-teste")
  localStorage.setItem("active_profile", perfil)
  localStorage.setItem(
    "user_data",
    JSON.stringify({
      id: 1,
      username: "sindico_teste",
      perfil_principal: perfil,
    })
  )
  setActivePinia(createPinia())
}

function montar() {
  const container = document.createElement("div")
  document.body.appendChild(container)
  const app = createApp({ render: () => h(InadimplenciaView) })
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

function dialogoPorTitulo(titulo) {
  return [...document.querySelectorAll('[role="dialog"]')].find(
    (dialogo) => normalizar(dialogo.querySelector("h2")?.textContent) === titulo
  )
}

function instalarAmbienteDeDownload() {
  ordemChamadas = []
  linksClicados = []
  criarUrl = vi.fn(() => {
    ordemChamadas.push("create")
    return `blob:mock-${ordemChamadas.length}`
  })
  revogarUrl = vi.fn((url) => {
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
  configurarSessao("SINDICO")
  vi.useFakeTimers()
  consoleError = vi.spyOn(console, "error").mockImplementation(() => {})
  instalarAmbienteDeDownload()
  mocks.getInadimplenciaGeral.mockResolvedValue({ data: criarRelatorioMock() })
  mocks.getAvisoDebitoPdf.mockResolvedValue({ data: "pdf-individual" })
  mocks.getAvisosDebitoLotePdf.mockResolvedValue({ data: "pdf-lote" })
  mocks.darBaixaCotaAtrasada.mockResolvedValue({ data: { ok: true } })
  mocks.darBaixaCotasAtrasadasLote.mockResolvedValue({ data: { ok: true } })
  mocks.deleteCota.mockResolvedValue({ data: {} })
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

describe("InadimplenciaView - carregamento, filtros e seleção", () => {
  it("carrega o relatório no mount e exibe devedores, totais e ações", async () => {
    const container = montar()
    await flush()

    expect(mocks.getInadimplenciaGeral).toHaveBeenCalledTimes(1)
    const texto = normalizar(container.textContent)
    expect(texto).toContain("Mostrando 2 de 2 inadimplentes")
    expect(texto).toContain("Bloco A - 101")
    expect(texto).toContain("Bloco B - 202")
    expect(texto).toContain("João da Silva")
    expect(texto).toContain("Maria Souza")
    expect(texto).toContain("Ajuizamento")
    expect(texto).toContain("2 cotas")
    expect(texto).toContain("7 cotas")
    expect(texto).toContain("R$ 115,00")
    expect(texto).toContain("R$ 550,00")
    expect(botaoPorTexto("Lançar Débito / Multa", container)).toBeTruthy()
    expect(botaoPorTexto("Baixar Todos (PDF)", container)).toBeTruthy()
    expect(container.querySelector('button[aria-label="Baixar aviso de débito em PDF"]')).not.toBeNull()
    expect(container.querySelector('input[aria-label="Selecionar unidade Bloco A - 101"]')).not.toBeNull()
  })

  it("filtra devedores por texto e por criticidade", async () => {
    const container = montar()
    await flush()

    const busca = container.querySelector("#inadimplencia-busca")
    busca.value = "maria"
    busca.dispatchEvent(new Event("input", { bubbles: true }))
    await nextTick()

    let texto = normalizar(container.textContent)
    expect(texto).toContain("Mostrando 1 de 2 inadimplentes")
    expect(texto).toContain("Bloco B - 202")
    expect(texto).not.toContain("Bloco A - 101")

    busca.value = ""
    busca.dispatchEvent(new Event("input", { bubbles: true }))
    const criticidade = container.querySelector("#inadimplencia-criticidade")
    criticidade.value = "AJUIZAMENTO"
    criticidade.dispatchEvent(new Event("change", { bubbles: true }))
    await nextTick()

    texto = normalizar(container.textContent)
    expect(texto).toContain("Mostrando 1 de 2 inadimplentes")
    expect(texto).toContain("Bloco B - 202")
    expect(texto).not.toContain("Bloco A - 101")

    criticidade.value = "ATE_3"
    criticidade.dispatchEvent(new Event("change", { bubbles: true }))
    await nextTick()

    texto = normalizar(container.textContent)
    expect(texto).toContain("Mostrando 1 de 2 inadimplentes")
    expect(texto).toContain("Bloco A - 101")
    expect(texto).not.toContain("Bloco B - 202")
  })

  it("marca e desmarca todas as unidades filtradas refletindo no botão de lote", async () => {
    const container = montar()
    await flush()

    const selecionarTodas = container.querySelector(
      'input[aria-label="Selecionar todas as unidades listadas"]'
    )
    selecionarTodas.click()
    await flush()

    expect(normalizar(container.textContent)).toContain("2 selecionada(s)")
    expect(botaoPorTexto("Baixar PDFs (2)", container)).toBeTruthy()
    expect(container.querySelector('input[aria-label="Selecionar unidade Bloco A - 101"]').checked).toBe(true)
    expect(container.querySelector('input[aria-label="Selecionar unidade Bloco B - 202"]').checked).toBe(true)

    selecionarTodas.click()
    await flush()

    expect(normalizar(container.textContent)).not.toContain("selecionada(s)")
    expect(botaoPorTexto("Baixar Todos (PDF)", container)).toBeTruthy()
  })
})

describe("InadimplenciaView - downloads de PDF", () => {
  it("baixa o PDF individual criando blob, clicando no link e revogando a URL após 10s", async () => {
    const container = montar()
    await flush()

    container.querySelector('button[aria-label="Baixar aviso de débito em PDF"]').click()
    await flush()

    expect(mocks.getAvisoDebitoPdf).toHaveBeenCalledWith(10)
    expect(criarUrl).toHaveBeenCalledTimes(1)
    const blob = criarUrl.mock.calls[0][0]
    expect(blob).toBeInstanceOf(Blob)
    expect(blob.type).toBe("application/pdf")
    expect(linksClicados).toEqual([
      { href: "blob:mock-1", download: "aviso_debito_bloco_a_-_101.pdf" },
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

  it("mostra toast de erro e não cria link quando o download individual falha", async () => {
    mocks.getAvisoDebitoPdf.mockRejectedValueOnce(new Error("falha no PDF"))
    const container = montar()
    await flush()

    container.querySelector('button[aria-label="Baixar aviso de débito em PDF"]').click()
    await flush()

    expect(mocks.toastError).toHaveBeenCalledWith("Erro ao gerar o PDF de aviso de débito.")
    expect(criarUrl).not.toHaveBeenCalled()
    expect(linksClicados).toEqual([])
    expect(consoleError).toHaveBeenCalled()
  })

  it("baixa PDF em lote de todos os devedores filtrados quando não há seleção", async () => {
    const container = montar()
    await flush()

    botaoPorTexto("Baixar Todos (PDF)", container).click()
    await flush()

    expect(mocks.getAvisosDebitoLotePdf).toHaveBeenCalledWith([10, 20])
    expect(linksClicados).toEqual([
      { href: "blob:mock-1", download: "avisos_debito_lote_2_unidades.pdf" },
    ])
    expect(revogarUrl).not.toHaveBeenCalled()

    await vi.advanceTimersByTimeAsync(10000)
    expect(revogarUrl).toHaveBeenCalledWith("blob:mock-1")
  })

  it("baixa PDF em lote somente das unidades selecionadas", async () => {
    const container = montar()
    await flush()

    container.querySelector('input[aria-label="Selecionar unidade Bloco B - 202"]').click()
    await flush()
    expect(botaoPorTexto("Baixar PDFs (1)", container)).toBeTruthy()

    botaoPorTexto("Baixar PDFs (1)", container).click()
    await flush()

    expect(mocks.getAvisosDebitoLotePdf).toHaveBeenCalledWith([20])
    expect(linksClicados).toEqual([
      { href: "blob:mock-1", download: "avisos_debito_lote_1_unidades.pdf" },
    ])
    expect(revogarUrl).not.toHaveBeenCalled()
    await vi.advanceTimersByTimeAsync(10000)
    expect(revogarUrl).toHaveBeenCalledWith("blob:mock-1")
  })

  it("mostra toast de erro quando o download em lote falha", async () => {
    mocks.getAvisosDebitoLotePdf.mockRejectedValueOnce(new Error("falha no lote"))
    const container = montar()
    await flush()

    botaoPorTexto("Baixar Todos (PDF)", container).click()
    await flush()

    expect(mocks.toastError).toHaveBeenCalledWith(
      "Erro ao gerar o PDF consolidado com todos os avisos de débito."
    )
    expect(criarUrl).not.toHaveBeenCalled()
    expect(linksClicados).toEqual([])
    expect(consoleError).toHaveBeenCalled()
  })
})

describe("InadimplenciaView - integração com UnidadeDetalheModal e ações", () => {
  async function abrirDetalhesDaPrimeiraUnidade(container) {
    container.querySelector('button[aria-label="Visualizar espelho dos débitos"]').click()
    await flush()
    return dialogoPorTitulo("Aviso de Débito em Atraso")
  }

  it("abre o modal com os dados da unidade e dispara o PDF oficial", async () => {
    const container = montar()
    await flush()

    const modal = await abrirDetalhesDaPrimeiraUnidade(container)

    expect(modal).toBeTruthy()
    const textoModal = normalizar(modal.textContent)
    expect(textoModal).toContain("Bloco A - 101 - João da Silva")
    expect(textoModal).toContain("22/12/2026")
    expect(textoModal).toContain("Janeiro/2026")
    expect(textoModal).toContain("R$ 57,00")
    expect(textoModal).toContain("0,24% ao dia")
    expect(textoModal).toContain("R$ 10,00")

    botaoPorTexto("Baixar PDF Oficial", modal).click()
    await flush()

    expect(mocks.getAvisoDebitoPdf).toHaveBeenCalledWith(10)
    expect(linksClicados).toEqual([
      { href: "blob:mock-1", download: "aviso_debito_bloco_a_-_101.pdf" },
    ])
    expect(revogarUrl).not.toHaveBeenCalled()
    await vi.advanceTimersByTimeAsync(10000)
    expect(revogarUrl).toHaveBeenCalledWith("blob:mock-1")
    expect(dialogoPorTitulo("Aviso de Débito em Atraso")).toBeTruthy()
  })

  it("seleciona cotas no modal, abre baixa em lote e envia a baixa da cota", async () => {
    const container = montar()
    await flush()

    const modal = await abrirDetalhesDaPrimeiraUnidade(container)
    modal.querySelector('input[aria-label="Selecionar cota da competência Janeiro/2026"]').click()
    await flush()

    expect(normalizar(modal.textContent)).toContain("1 cota(s) selecionada(s)")
    expect(normalizar(modal.textContent)).toContain("R$ 57,00")

    botaoPorTexto("Baixar Cotas Selecionadas", modal).click()
    await flush()

    const modalBaixa = dialogoPorTitulo("Dar Baixa em Cota em Atraso")
    expect(modalBaixa).toBeTruthy()
    const textoBaixa = normalizar(modalBaixa.textContent)
    expect(textoBaixa).toContain("1 parcela(s)")
    expect(textoBaixa).toContain("Janeiro/2026")
    expect(textoBaixa).toContain("R$ 57,00")

    modalBaixa
      .querySelector("#baixa-cota-form")
      .dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }))
    await flush()

    expect(mocks.darBaixaCotaAtrasada).toHaveBeenCalledTimes(1)
    const [cotaId, payload] = mocks.darBaixaCotaAtrasada.mock.calls[0]
    expect(cotaId).toBe(101)
    expect(payload).toMatchObject({ valor_pago: 57, observacao: "" })
    expect(typeof payload.data_pagamento).toBe("string")
    expect(mocks.toastSuccess).toHaveBeenCalledWith(
      "Baixa registrada com sucesso! Cota liquidada no sistema."
    )
    expect(mocks.getInadimplenciaGeral).toHaveBeenCalledTimes(2)
    expect(dialogoPorTitulo("Dar Baixa em Cota em Atraso")).toBeUndefined()
  })

  it("abre a baixa individual pelo botão Baixar da linha no modal", async () => {
    const container = montar()
    await flush()

    const modal = await abrirDetalhesDaPrimeiraUnidade(container)
    const botaoBaixarLinha = botaoPorTexto("Baixar", modal)
    expect(botaoBaixarLinha).toBeTruthy()

    botaoBaixarLinha.click()
    await flush()

    const modalBaixa = dialogoPorTitulo("Dar Baixa em Cota em Atraso")
    expect(modalBaixa).toBeTruthy()
    expect(normalizar(modalBaixa.textContent)).toContain("Janeiro/2026")
    expect(normalizar(modalBaixa.textContent)).toContain("1 parcela(s)")
    expect(normalizar(modalBaixa.textContent)).toContain("R$ 57,00")
    expect(mocks.darBaixaCotaAtrasada).not.toHaveBeenCalled()
  })

  it("exibe e exclui lançamento avulso após confirmação acessível", async () => {
    const container = montar()
    await flush()

    const modal = await abrirDetalhesDaPrimeiraUnidade(container)
    const botaoExcluir = modal.querySelector(
      'button[aria-label="Excluir débito avulso Fevereiro/2026"]'
    )
    expect(botaoExcluir).not.toBeNull()

    botaoExcluir.click()
    await flush()

    const confirmacao = dialogoPorTitulo("Excluir lançamento avulso")
    expect(confirmacao).toBeTruthy()
    expect(normalizar(confirmacao.textContent)).toContain(
      'Deseja excluir o lançamento avulso "Fevereiro/2026"?'
    )

    botaoPorTexto("Excluir", confirmacao).click()
    await flush()

    expect(mocks.deleteCota).toHaveBeenCalledWith(102)
    expect(mocks.toastSuccess).toHaveBeenCalledWith("Lançamento avulso excluído.")
    expect(mocks.getInadimplenciaGeral).toHaveBeenCalledTimes(2)
    expect(dialogoPorTitulo("Excluir lançamento avulso")).toBeUndefined()
  })

  it("envia aviso de débito por WhatsApp apenas para unidade com telefone válido", async () => {
    const abrirJanela = vi.spyOn(window, "open").mockImplementation(() => null)
    const container = montar()
    await flush()

    const botoesWhatsApp = () =>
      [...container.querySelectorAll("button")].filter(
        (botao) =>
          normalizar(botao.textContent) === "Enviar WhatsApp" ||
          normalizar(botao.textContent) === "WhatsApp"
      )

    const botoes = botoesWhatsApp()
    expect(botoes).toHaveLength(2)
    expect(botoes[0].disabled).toBe(false)
    expect(botoes[1].disabled).toBe(true)

    botoes[0].click()
    await flush()

    expect(abrirJanela).toHaveBeenCalledTimes(1)
    const [url, alvo, recursos] = abrirJanela.mock.calls[0]
    const mensagemDecodificada = normalizar(decodeURIComponent(url))
    expect(url.startsWith("https://wa.me/5585999998888?text=")).toBe(true)
    expect(mensagemDecodificada).toContain("Olá, João!")
    expect(mensagemDecodificada).toContain("Bloco A - 101")
    expect(mensagemDecodificada).toContain("R$ 115,00")
    expect(mensagemDecodificada).toContain("https://condo.example/aviso/10")
    expect(alvo).toBe("_blank")
    expect(recursos).toBe("noopener,noreferrer")
    expect(botoesWhatsApp()[0].textContent.trim()).toBe("WhatsApp")
  })

  it(
    "exibe o botão Enviar WhatsApp no UnidadeDetalheModal para unidade com telefone válido",
    async () => {
      const container = montar()
      await flush()

      const modal = await abrirDetalhesDaPrimeiraUnidade(container)

      expect(modal).toBeTruthy()
      expect(botaoPorTexto("Enviar WhatsApp", modal)).toBeTruthy()
    }
  )
})

describe("InadimplenciaView - CurrencyInput nos modais de inadimplência", () => {
  async function abrirDebitoAvulso(container) {
    mocks.listAllUnidades.mockResolvedValue([{ id: 10, identificador: "Bloco A - 101" }])
    botaoPorTexto("Lançar Débito / Multa", container).click()
    await flush()
    return dialogoPorTitulo("Lançar Débito / Multa Avulsa")
  }

  function preencherUnidadeEVencimento(modal) {
    const unidade = modal.querySelector("#debito-unidade")
    unidade.value = "10"
    unidade.dispatchEvent(new Event("change", { bubbles: true }))
    const vencimento = modal.querySelector("#debito-vencimento")
    vencimento.value = "2026-12-31"
    vencimento.dispatchEvent(new Event("input", { bubbles: true }))
  }

  function digitarNoCurrencyInput(input, digitos) {
    input.value = digitos
    input.dispatchEvent(new Event("input", { bubbles: true }))
  }

  it("DebitoAvulsoModal usa CurrencyInput no valor do título e envia número arredondado", async () => {
    const container = montar()
    await flush()

    const modal = await abrirDebitoAvulso(container)
    expect(modal).toBeTruthy()

    const inputValor = modal.querySelector("#debito-valor")
    expect(inputValor).toBeTruthy()
    expect(inputValor.getAttribute("type")).toBe("text")
    expect(inputValor.getAttribute("inputmode")).toBe("numeric")
    expect(inputValor.getAttribute("placeholder")).toBe("0,00")
    expect(inputValor.value).toBe("")
    expect(inputValor.classList.contains("pl-9")).toBe(true)
    expect(inputValor.parentElement.textContent).toContain("R$")
    expect(modal.querySelector('input[type="number"]')).toBeNull()

    preencherUnidadeEVencimento(modal)
    digitarNoCurrencyInput(inputValor, "123456")
    await nextTick()
    expect(inputValor.value).toBe("1.234,56")

    modal
      .querySelector("#debito-avulso-form")
      .dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }))
    await flush()

    expect(mocks.createCota).toHaveBeenCalledTimes(1)
    const payload = mocks.createCota.mock.calls[0][0]
    expect(payload).toMatchObject({
      unidade: 10,
      tipo_lancamento: "COTA",
      mes_referencia: "2026-12-01",
      data_vencimento: "2026-12-31",
      valor_titulo: 1234.56,
      status: "PENDENTE",
    })
    expect(typeof payload.valor_titulo).toBe("number")
    expect(mocks.toastSuccess).toHaveBeenCalledWith("Débito avulso lançado com sucesso.")
    expect(dialogoPorTitulo("Lançar Débito / Multa Avulsa")).toBeUndefined()
  })

  it("DebitoAvulsoModal bloqueia valor vazio ou zero e exibe mensagem clara", async () => {
    const container = montar()
    await flush()

    const modal = await abrirDebitoAvulso(container)
    preencherUnidadeEVencimento(modal)
    const inputValor = modal.querySelector("#debito-valor")
    const submit = () =>
      modal
        .querySelector("#debito-avulso-form")
        .dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }))

    submit()
    await flush()
    expect(mocks.createCota).not.toHaveBeenCalled()
    let alerta = modal.querySelector('[role="alert"]')
    expect(alerta).toBeTruthy()
    expect(normalizar(alerta.textContent)).toContain("Informe um valor maior que zero para o título.")

    digitarNoCurrencyInput(inputValor, "0")
    await nextTick()
    expect(inputValor.value).toBe("0,00")
    submit()
    await flush()
    expect(mocks.createCota).not.toHaveBeenCalled()
    alerta = modal.querySelector('[role="alert"]')
    expect(alerta).toBeTruthy()
    expect(normalizar(alerta.textContent)).toContain("Informe um valor maior que zero para o título.")
  })

  it("BaixaCotaModal usa CurrencyInput, mantém o aviso de desconto e envia número arredondado no JSON", async () => {
    const container = montar()
    await flush()

    container.querySelector('button[aria-label="Visualizar espelho dos débitos"]').click()
    await flush()
    const modalDetalhes = dialogoPorTitulo("Aviso de Débito em Atraso")
    modalDetalhes
      .querySelector('input[aria-label="Selecionar cota da competência Janeiro/2026"]')
      .click()
    await flush()
    botaoPorTexto("Baixar Cotas Selecionadas", modalDetalhes).click()
    await flush()

    const modal = dialogoPorTitulo("Dar Baixa em Cota em Atraso")
    expect(modal).toBeTruthy()
    const inputValor = modal.querySelector("#baixa-valor-pago")
    expect(inputValor).toBeTruthy()
    expect(inputValor.getAttribute("type")).toBe("text")
    expect(inputValor.getAttribute("inputmode")).toBe("numeric")
    expect(inputValor.classList.contains("pl-9")).toBe(true)
    expect(modal.querySelector('input[type="number"]')).toBeNull()
    expect(inputValor.value).toBe("57,00")
    expect(normalizar(modal.textContent)).not.toContain("O valor informado é menor que o total com encargos")

    digitarNoCurrencyInput(inputValor, "5000")
    await nextTick()
    expect(inputValor.value).toBe("50,00")
    expect(normalizar(modal.textContent)).toContain("O valor informado é menor que o total com encargos")

    modal
      .querySelector("#baixa-cota-form")
      .dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }))
    await flush()

    expect(mocks.darBaixaCotaAtrasada).toHaveBeenCalledTimes(1)
    const [cotaId, payload] = mocks.darBaixaCotaAtrasada.mock.calls[0]
    expect(cotaId).toBe(101)
    expect(payload).toMatchObject({ valor_pago: 50, observacao: "" })
    expect(typeof payload.valor_pago).toBe("number")
  })

  it("BaixaCotaModal envia valor formatado com duas casas no FormData quando há comprovante", async () => {
    const container = montar()
    await flush()

    container.querySelector('button[aria-label="Visualizar espelho dos débitos"]').click()
    await flush()
    const modalDetalhes = dialogoPorTitulo("Aviso de Débito em Atraso")
    botaoPorTexto("Baixar", modalDetalhes).click()
    await flush()

    const modal = dialogoPorTitulo("Dar Baixa em Cota em Atraso")
    expect(modal).toBeTruthy()
    const inputValor = modal.querySelector("#baixa-valor-pago")
    expect(inputValor.getAttribute("type")).toBe("text")
    expect(inputValor.value).toBe("57,00")

    digitarNoCurrencyInput(inputValor, "5055")
    await nextTick()
    expect(inputValor.value).toBe("50,55")

    const arquivo = new File(["comprovante"], "recibo.pdf", { type: "application/pdf" })
    const inputArquivo = modal.querySelector("#baixa-comprovante")
    Object.defineProperty(inputArquivo, "files", { value: [arquivo], configurable: true })
    inputArquivo.dispatchEvent(new Event("change", { bubbles: true }))
    await nextTick()

    modal
      .querySelector("#baixa-cota-form")
      .dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }))
    await flush()

    expect(mocks.darBaixaCotaAtrasada).toHaveBeenCalledTimes(1)
    const [cotaId, payload] = mocks.darBaixaCotaAtrasada.mock.calls[0]
    expect(cotaId).toBe(101)
    expect(payload).toBeInstanceOf(FormData)
    expect(payload.get("valor_pago")).toBe("50.55")
    expect(payload.get("data_pagamento")).toBeTruthy()
    expect(payload.get("observacao")).toBe("")
    expect(payload.get("comprovante").name).toBe("recibo.pdf")
  })
})
