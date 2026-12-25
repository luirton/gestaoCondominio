// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"
import { createApp, h, nextTick, reactive, ref } from "vue"
import { createPinia, setActivePinia } from "pinia"
import PeriodoFormModal from "./PeriodoFormModal.vue"
import TabelaPeriodos from "./TabelaPeriodos.vue"
import BalanceteFolhaOficial from "./BalanceteFolhaOficial.vue"
import ConfiguracaoPeriodoView from "@/views/prestacao/ConfiguracaoPeriodoView.vue"

const mocks = vi.hoisted(() => ({
  getPeriodos: vi.fn(),
  getContasBancarias: vi.fn(),
  getSindicoAtivo: vi.fn(),
  getSaldosPeriodoAnterior: vi.fn(),
  updatePeriodo: vi.fn(),
  createPeriodo: vi.fn(),
  createContaBancaria: vi.fn(),
  deletePeriodo: vi.fn(),
  gerarCotas: vi.fn(),
  listAllCondominios: vi.fn(),
  toastSuccess: vi.fn(),
  toastError: vi.fn(),
  toastWarning: vi.fn(),
}))

vi.mock("@/api/financeiro", () => ({
  default: {
    getPeriodos: mocks.getPeriodos,
    getContasBancarias: mocks.getContasBancarias,
    getSindicoAtivo: mocks.getSindicoAtivo,
    getSaldosPeriodoAnterior: mocks.getSaldosPeriodoAnterior,
    updatePeriodo: mocks.updatePeriodo,
    createPeriodo: mocks.createPeriodo,
    createContaBancaria: mocks.createContaBancaria,
    deletePeriodo: mocks.deletePeriodo,
    gerarCotas: mocks.gerarCotas,
  },
}))

vi.mock("@/api/condominios", () => ({
  default: { listAll: mocks.listAllCondominios },
}))

vi.mock("@/composables/useToast", () => ({
  useToast: () => ({
    success: mocks.toastSuccess,
    error: mocks.toastError,
    warning: mocks.toastWarning,
    info: vi.fn(),
  }),
}))

const apps = []

function configurarSessao(perfil = "SINDICO", extras = {}) {
  localStorage.clear()
  localStorage.setItem("access_token", "token-de-teste")
  localStorage.setItem("active_profile", perfil)
  localStorage.setItem("active_condominio_id", "1")
  localStorage.setItem(
    "user_data",
    JSON.stringify({
      id: 1,
      username: "sindico_teste",
      perfil_principal: perfil,
      ...extras,
    })
  )
  setActivePinia(createPinia())
}

function montar(componente, propsIniciais = {}) {
  const container = document.createElement("div")
  document.body.appendChild(container)
  const estado = reactive(typeof propsIniciais === "function" ? propsIniciais() : { ...propsIniciais })
  const app = createApp({
    setup() {
      return () => h(componente, { ...estado })
    },
  })
  app.component("RouterLink", {
    props: ["to"],
    setup(componentProps, { slots }) {
      return () =>
        h(
          "a",
          { href: typeof componentProps.to === "string" ? componentProps.to : "#" },
          slots.default?.()
        )
    },
  })
  app.mount(container)
  apps.push({ app, container, estado })
  return { container, estado, app }
}

async function flush() {
  for (let i = 0; i < 8; i += 1) {
    await Promise.resolve()
  }
  await nextTick()
  for (let i = 0; i < 6; i += 1) {
    await Promise.resolve()
  }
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

function digitar(input, valor) {
  input.value = valor
  input.dispatchEvent(new Event("input", { bubbles: true }))
}

function submeter(form) {
  form.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }))
}

function criarFormPeriodo(overrides = {}) {
  return {
    condominio: 1,
    mes_referencia: "2026-12-31",
    mes_referencia_rotulo: "DEZEMBRO/2026",
    data_vencimento: "2027-01-05",
    mes_prox_vencimento: "JANEIRO",
    data_prox_vencimento: "2027-02-05",
    data_inicio_prestacao: "2026-12-01",
    data_fim_prestacao: "2026-12-31",
    valor_cota_padrao: 500,
    cota_extra: 50,
    saldo_anterior_cc: 0,
    saldo_anterior_aplicacao: 0,
    saldo_anterior_porquinho: 0,
    total_saldo_bancario: 600,
    data_saldo_bancario: "2026-12-31",
    sindico_nome: "Síndico Teste",
    sindico_cpf: "123.456.789-00",
    data_assinatura: "2026-12-31",
    status: "ABERTO",
    ...overrides,
  }
}

function criarSaldosIniciais() {
  return [
    {
      conta: 10,
      conta_id: 10,
      banco_nome: "Banco Inter",
      descricao: "Conta Corrente",
      tipo_display: "Conta Corrente",
      agencia: "0001",
      conta_num: "1234-5",
      saldo_anterior: 100,
      saldo_final: 250,
    },
    {
      conta: 11,
      conta_id: 11,
      banco_nome: "Banco Inter",
      descricao: "Aplicação CDB",
      tipo_display: "Aplicação Financeira",
      agencia: "0001",
      conta_num: "9999-0",
      saldo_anterior: 300,
      saldo_final: 400,
    },
  ]
}

function criarContasDisponiveis() {
  return [
    {
      id: 12,
      descricao: "Reserva Férias",
      banco_nome: "Caixa",
      tipo_display: "Conta Reserva",
      agencia: "0002",
      conta: "7777-1",
      ativo: true,
    },
    {
      id: 14,
      descricao: "Conta Secundária",
      banco_nome: "Nubank",
      tipo_display: "Conta Corrente",
      agencia: "0001",
      conta: "5555-2",
      ativo: true,
    },
  ]
}

function montarModal(overrides = {}) {
  const saldos = overrides.saldosContasForm ?? criarSaldosIniciais()
  const props = {
    modelValue: true,
    editingId: 55,
    form: criarFormPeriodo(),
    seletorMesAno: "2026-12",
    condominiosList: [{ id: 1, nome: "Condomínio Teste", cidade: "Fortaleza" }],
    saldosContasForm: saldos,
    sindicosAtivos: [],
    loadingSaldosAnt: false,
    saving: false,
    savingConta: false,
    errorMessage: "",
    contaError: "",
    canCreateConta: true,
    isSubSindico: false,
    contasDisponiveis: criarContasDisponiveis(),
    ultimaContaRemovida: null,
    canEditPeriodo: true,
    totalContasCondominio: 4,
    ...overrides,
    saldosContasForm: saldos,
  }
  return { ...montar(PeriodoFormModal, props), saldos }
}

beforeEach(() => {
  vi.clearAllMocks()
  configurarSessao("SINDICO")
})

afterEach(() => {
  while (apps.length) {
    const { app, container } = apps.pop()
    app.unmount()
    container.remove()
  }
  document.body.innerHTML = ""
  vi.restoreAllMocks()
})

describe("PeriodoFormModal — contas vinculadas, exclusão e desfazer", () => {
  it("exibe somente as contas vinculadas e oferece 'Incluir conta existente (N)' para as demais", async () => {
    const onIncluir = vi.fn()
    const onIncluirTodas = vi.fn()
    const { estado } = montarModal({
      saldosContasForm: criarSaldosIniciais(),
      contasDisponiveis: criarContasDisponiveis(),
      "onIncluir-conta": onIncluir,
      "onIncluir-todas-contas": onIncluirTodas,
    })
    await flush()

    const modal = dialogoPorTitulo("Editar Parâmetros do Período")
    expect(modal).toBeTruthy()

    const linhas = [...modal.querySelectorAll("tbody tr")]
    expect(linhas).toHaveLength(2)
    const textoLinhas = normalizar(linhas.map((tr) => tr.textContent).join(" | "))
    expect(textoLinhas).toContain("Conta Corrente")
    expect(textoLinhas).toContain("Aplicação CDB")
    expect(textoLinhas).not.toContain("Reserva Férias")
    expect(textoLinhas).not.toContain("Conta Secundária")

    const botaoIncluir = botaoPorTexto("Incluir conta existente (2)", modal)
    expect(botaoIncluir).toBeTruthy()
    expect(botaoIncluir.getAttribute("aria-expanded")).toBe("false")
    expect(modal.querySelector("#incluir-conta-inline")).toBeNull()

    botaoIncluir.click()
    await nextTick()

    expect(botaoIncluir.getAttribute("aria-expanded")).toBe("true")
    const painel = modal.querySelector("#incluir-conta-inline")
    expect(painel).toBeTruthy()
    const select = painel.querySelector("#periodo-incluir-conta")
    expect(select).toBeTruthy()
    const opcoes = [...select.querySelectorAll("option")].map((option) => normalizar(option.textContent))
    expect(opcoes).toContain("Reserva Férias — Caixa (Conta Reserva)")
    expect(opcoes).toContain("Conta Secundária — Nubank (Conta Corrente)")

    const botaoConfirmar = botaoPorTexto("Incluir", painel)
    expect(botaoConfirmar).toBeTruthy()
    expect(botaoConfirmar.disabled).toBe(true)

    select.value = "12"
    select.dispatchEvent(new Event("change", { bubbles: true }))
    await nextTick()
    expect(botaoConfirmar.disabled).toBe(false)

    botaoConfirmar.click()
    await nextTick()
    expect(onIncluir).toHaveBeenCalledTimes(1)
    expect(onIncluir).toHaveBeenCalledWith(12)

    const botaoTodas = botaoPorTexto("Incluir todas", painel)
    expect(botaoTodas).toBeTruthy()
    botaoTodas.click()
    await nextTick()
    expect(onIncluirTodas).toHaveBeenCalledTimes(1)

    const recolher = painel.querySelector('button[aria-label="Recolher inclusão de conta existente"]')
    expect(recolher).toBeTruthy()
    recolher.click()
    await nextTick()
    expect(modal.querySelector("#incluir-conta-inline")).toBeNull()
    expect(estado.ultimaContaRemovida).toBeNull()
  })

  it("remove a conta com um clique, exibe a faixa âmbar de Desfazer e restaura conta e valores", async () => {
    const saldos = reactive(criarSaldosIniciais())
    const ultimaContaRemovida = ref(null)
    const onRemover = vi.fn((contaId) => {
      const index = saldos.findIndex((s) => Number(s.conta) === Number(contaId))
      if (index === -1) return
      const [item] = saldos.splice(index, 1)
      ultimaContaRemovida.value = { ...item, index }
    })
    const onDesfazer = vi.fn(() => {
      const ultima = ultimaContaRemovida.value
      if (!ultima) return
      const { index, ...item } = ultima
      saldos.splice(index, 0, { ...item })
      ultimaContaRemovida.value = null
    })

    const container = document.createElement("div")
    document.body.appendChild(container)
    const app = createApp({
      setup() {
        return () =>
          h(PeriodoFormModal, {
            modelValue: true,
            editingId: 55,
            form: criarFormPeriodo(),
            seletorMesAno: "2026-12",
            condominiosList: [],
            saldosContasForm: saldos,
            sindicosAtivos: [],
            contasDisponiveis: criarContasDisponiveis(),
            ultimaContaRemovida: ultimaContaRemovida.value,
            canEditPeriodo: true,
            canCreateConta: true,
            totalContasCondominio: 4,
            "onRemover-conta": onRemover,
            "onDesfazer-remocao-conta": onDesfazer,
          })
      },
    })
    app.mount(container)
    apps.push({ app, container })
    await flush()

    const modal = dialogoPorTitulo("Editar Parâmetros do Período")
    expect(modal.querySelectorAll("tbody tr")).toHaveLength(2)

    const botaoRemover = modal.querySelector(
      'button[aria-label="Remover conta Conta Corrente deste período"]'
    )
    expect(botaoRemover).toBeTruthy()
    expect(botaoRemover.getAttribute("title")).toContain("Remove apenas deste período")

    botaoRemover.click()
    await flush()

    expect(onRemover).toHaveBeenCalledTimes(1)
    expect(onRemover).toHaveBeenCalledWith(10)
    expect(saldos.map((s) => s.conta)).toEqual([11])

    const linhasAposRemocao = [...modal.querySelectorAll("tbody tr")]
    expect(linhasAposRemocao).toHaveLength(1)
    expect(normalizar(linhasAposRemocao[0].textContent)).toContain("Aplicação CDB")

    const faixa = modal.querySelector('[role="status"]')
    expect(faixa).toBeTruthy()
    expect(faixa.getAttribute("aria-live")).toBe("polite")
    expect(normalizar(faixa.textContent)).toContain(
      'Conta "Conta Corrente" removida deste período. A alteração só será gravada ao clicar em "Salvar Período".'
    )
    const botaoDesfazer = botaoPorTexto("Desfazer", faixa)
    expect(botaoDesfazer).toBeTruthy()

    botaoDesfazer.click()
    await flush()

    expect(onDesfazer).toHaveBeenCalledTimes(1)
    expect(saldos.map((s) => s.conta)).toEqual([10, 11])
    expect(saldos[0].saldo_anterior).toBe(100)
    expect(saldos[0].saldo_final).toBe(250)
    expect(modal.querySelector('[role="status"]')).toBeNull()

    const linhasRestauradas = [...modal.querySelectorAll("tbody tr")]
    expect(linhasRestauradas).toHaveLength(2)
    expect(normalizar(linhasRestauradas[0].textContent)).toContain("Conta Corrente")
    expect(
      modal.querySelector('input[aria-label="Saldo anterior — Conta Corrente"]').value
    ).toBe("100,00")
    expect(
      modal.querySelector('input[aria-label="Saldo final bancário — Conta Corrente"]').value
    ).toBe("250,00")
  })
})

describe("PeriodoFormModal — CurrencyInput e suporte a saldo negativo", () => {
  it("migra os 4 campos monetários para CurrencyInput e aceita saldo bancário negativo", async () => {
    const { saldos, estado } = montarModal({
      form: criarFormPeriodo({ valor_cota_padrao: 500, cota_extra: 50 }),
    })
    await flush()

    const modal = dialogoPorTitulo("Editar Parâmetros do Período")
    expect(modal).toBeTruthy()
    expect(modal.querySelector('input[type="number"]')).toBeNull()

    const inputCotaPadrao = modal.querySelector("#periodo-cota-padrao")
    const inputCotaExtra = modal.querySelector("#periodo-cota-extra")
    expect(inputCotaPadrao).toBeTruthy()
    expect(inputCotaPadrao.getAttribute("type")).toBe("text")
    expect(inputCotaPadrao.getAttribute("inputmode")).toBe("numeric")
    expect(inputCotaPadrao.value).toBe("500,00")
    expect(inputCotaPadrao.parentElement.textContent).toContain("R$")
    expect(inputCotaExtra.getAttribute("type")).toBe("text")
    expect(inputCotaExtra.value).toBe("50,00")
    expect(inputCotaExtra.getAttribute("placeholder")).toBe("0,00 (Opcional)")

    digitar(inputCotaPadrao, "75050")
    await nextTick()
    expect(inputCotaPadrao.value).toBe("750,50")
    expect(estado.form.valor_cota_padrao).toBe(750.5)

    digitar(inputCotaExtra, "")
    await nextTick()
    expect(inputCotaExtra.value).toBe("")
    expect(estado.form.cota_extra).toBeNull()

    const inputSaldoAnterior = modal.querySelector('input[aria-label="Saldo anterior — Conta Corrente"]')
    const inputSaldoFinal = modal.querySelector('input[aria-label="Saldo final bancário — Conta Corrente"]')
    expect(inputSaldoAnterior).toBeTruthy()
    expect(inputSaldoAnterior.getAttribute("type")).toBe("text")
    expect(inputSaldoAnterior.getAttribute("inputmode")).toBe("numeric")
    expect(inputSaldoAnterior.value).toBe("100,00")
    expect(inputSaldoFinal.value).toBe("250,00")

    inputSaldoAnterior.dispatchEvent(
      new KeyboardEvent("keydown", { key: "-", bubbles: true, cancelable: true })
    )
    await nextTick()
    expect(inputSaldoAnterior.value).toBe("-100,00")

    digitar(inputSaldoAnterior, "5000")
    await nextTick()
    expect(inputSaldoAnterior.value).toBe("-50,00")
    expect(saldos[0].saldo_anterior).toBe(-50)
    expect(saldos[1].saldo_anterior).toBe(300)
    expect(normalizar(modal.querySelector("tfoot").textContent)).toContain("R$ 250,00")

    inputSaldoFinal.dispatchEvent(
      new KeyboardEvent("keydown", { key: "-", bubbles: true, cancelable: true })
    )
    await nextTick()
    digitar(inputSaldoFinal, "2550")
    await nextTick()
    expect(inputSaldoFinal.value).toBe("-25,50")
    expect(saldos[0].saldo_final).toBe(-25.5)
  })
})

describe("PeriodoFormModal — proteção somente leitura", () => {
  it("exibe banner de período FECHADO e oculta ações, inclusão, cadastro e Salvar", async () => {
    montarModal({
      editingId: 55,
      canEditPeriodo: false,
      form: criarFormPeriodo({ status: "FECHADO" }),
      saldosContasForm: criarSaldosIniciais(),
      contasDisponiveis: criarContasDisponiveis(),
      canCreateConta: true,
      totalContasCondominio: 4,
    })
    await flush()

    const modal = dialogoPorTitulo("Editar Parâmetros do Período")
    expect(modal).toBeTruthy()
    const texto = normalizar(modal.textContent)
    expect(texto).toContain(
      "Período com status FECHADO em modo somente leitura. Para editar parâmetros, saldos ou contas, reabra o período na tela de Prestação."
    )

    const bannerTexto = [...modal.querySelectorAll("span")].find((span) =>
      normalizar(span.textContent).startsWith("Período com status FECHADO")
    )
    expect(bannerTexto).toBeTruthy()
    expect(bannerTexto.closest("div").querySelector("svg")).toBeTruthy()

    const cabecalhos = [...modal.querySelectorAll("thead th")].map((th) => normalizar(th.textContent))
    expect(cabecalhos).not.toContain("Ações")
    expect(cabecalhos).toContain("Saldo Anterior (R$)")
    expect(cabecalhos).toContain("Saldo Final Bancário (R$)")

    expect(botaoPorTexto("Carregar da Prestação Anterior", modal)).toBeUndefined()
    expect(botaoPorTexto("Incluir conta existente (2)", modal)).toBeUndefined()
    expect(botaoPorTexto("Cadastrar Tipo de Conta", modal)).toBeUndefined()
    expect(botaoPorTexto("Salvar Período", modal)).toBeUndefined()
    expect(botaoPorTexto("Cancelar", modal)).toBeUndefined()
    expect(botaoPorTexto("Fechar", modal)).toBeTruthy()
    expect(modal.querySelector('button[aria-label^="Remover conta"]')).toBeNull()
    expect(modal.querySelector("#incluir-conta-inline")).toBeNull()
    expect(modal.querySelector("#conta-bancaria-inline")).toBeNull()

    for (const id of ["#periodo-cota-padrao", "#periodo-cota-extra"]) {
      const input = modal.querySelector(id)
      expect(input).toBeTruthy()
      expect(input.hasAttribute("readonly")).toBe(true)
      expect(input.disabled).toBe(false)
    }
    for (const rotulo of ["Saldo anterior — Conta Corrente", "Saldo final bancário — Conta Corrente"]) {
      const input = modal.querySelector(`input[aria-label="${rotulo}"]`)
      expect(input).toBeTruthy()
      expect(input.hasAttribute("readonly")).toBe(true)
    }

    for (const id of [
      "#periodo-condominio",
      "#periodo-mes-ano",
      "#periodo-rotulo",
      "#periodo-mes-ref",
      "#periodo-vencimento",
      "#periodo-inicio",
      "#periodo-fim",
      "#periodo-saldo-data",
      "#periodo-mes-prox",
      "#periodo-data-prox",
    ]) {
      const campo = modal.querySelector(id)
      expect(campo, id).toBeTruthy()
      expect(campo.disabled).toBe(true)
    }
  })

  it("exibe a mensagem de perfil somente leitura quando não há status FECHADO/PUBLICADO", async () => {
    montarModal({
      editingId: null,
      canEditPeriodo: false,
      form: criarFormPeriodo({ valor_cota_padrao: 0, cota_extra: null }),
      saldosContasForm: [],
      contasDisponiveis: criarContasDisponiveis(),
    })
    await flush()

    const modal = dialogoPorTitulo("Novo Período de Prestação")
    expect(modal).toBeTruthy()
    expect(normalizar(modal.textContent)).toContain(
      "Seu perfil possui acesso somente leitura para configuração de períodos."
    )
    expect(botaoPorTexto("Salvar Período", modal)).toBeUndefined()
    expect(botaoPorTexto("Fechar", modal)).toBeTruthy()
  })
})

describe("ConfiguracaoPeriodoView — fluxo integrado de contas do período", () => {
  const contasBancarias = [
    {
      id: 10,
      condominio: 1,
      ativo: true,
      descricao: "Conta Corrente",
      banco_nome: "Banco Inter",
      tipo_display: "Conta Corrente",
      agencia: "0001",
      conta: "1234-5",
    },
    {
      id: 11,
      condominio: 1,
      ativo: true,
      descricao: "Aplicação CDB",
      banco_nome: "Banco Inter",
      tipo_display: "Aplicação Financeira",
      agencia: "0001",
      conta: "9999-0",
    },
    {
      id: 12,
      condominio: 1,
      ativo: true,
      descricao: "Reserva Férias",
      banco_nome: "Caixa",
      tipo_display: "Conta Reserva",
      agencia: "0002",
      conta: "7777-1",
    },
    {
      id: 13,
      condominio: 1,
      ativo: false,
      descricao: "Conta Inativa",
      banco_nome: "Banco Antigo",
      tipo_display: "Conta Corrente",
      agencia: "0003",
      conta: "1111-1",
    },
    {
      id: 14,
      condominio: 1,
      ativo: true,
      descricao: "Conta Secundária",
      banco_nome: "Nubank",
      tipo_display: "Conta Corrente",
      agencia: "0001",
      conta: "5555-2",
    },
  ]

  function criarPeriodoStored(overrides = {}) {
    return {
      id: 55,
      condominio: 1,
      status: "ABERTO",
      mes_referencia: "2026-12-31",
      mes_referencia_rotulo: "DEZEMBRO/2026",
      data_inicio_prestacao: "2026-12-01",
      data_fim_prestacao: "2026-12-31",
      data_vencimento: "2027-01-05",
      data_saldo_bancario: "2026-12-31",
      mes_prox_vencimento: "JANEIRO",
      data_prox_vencimento: "2027-02-05",
      valor_cota_padrao: 500,
      cota_extra: 50,
      saldo_anterior_cc: 0,
      saldo_anterior_aplicacao: 0,
      saldo_anterior_porquinho: 0,
      total_saldo_bancario: 650,
      sindico_nome: "Síndico Teste",
      sindico_cpf: "123.456.789-00",
      data_assinatura: "2026-12-31",
      qtd_cotas_pagas: 0,
      qtd_cotas_total: 0,
      totais: { saldo_mes: 0 },
      saldos_contas: [
        { id: 1, conta: 10, saldo_anterior: 100, saldo_final: 250 },
        { id: 2, conta: 11, saldo_anterior: 300, saldo_final: 400 },
      ],
      ...overrides,
    }
  }

  function configurarApiIntegracao(periodoInicial) {
    let storedPeriodo = periodoInicial
    mocks.getPeriodos.mockImplementation(async () => ({
      data: { results: [JSON.parse(JSON.stringify(storedPeriodo))] },
    }))
    mocks.getContasBancarias.mockResolvedValue({ data: { results: contasBancarias } })
    mocks.getSindicoAtivo.mockResolvedValue({
      data: { sindicos: [], nome: "Síndico Teste", cpf: "123.456.789-00" },
    })
    mocks.getSaldosPeriodoAnterior.mockResolvedValue({ data: { encontrado: false } })
    mocks.updatePeriodo.mockImplementation(async (id, payload) => {
      storedPeriodo = { ...storedPeriodo, ...payload }
      return { data: storedPeriodo }
    })
    mocks.createPeriodo.mockResolvedValue({ data: { id: 56 } })
    mocks.createContaBancaria.mockResolvedValue({ data: {} })
    mocks.deletePeriodo.mockResolvedValue({ data: {} })
    mocks.gerarCotas.mockResolvedValue({ data: { message: "Cotas geradas." } })
    mocks.listAllCondominios.mockResolvedValue([{ id: 1, nome: "Condomínio Teste", cidade: "Fortaleza" }])
    return {
      getPeriodoAtual: () => storedPeriodo,
    }
  }

  it("edita somente contas vinculadas, desfaz remoção com valores e ao salvar/reabrir a conta removida não volta", async () => {
    configurarSessao("SINDICO")
    configurarApiIntegracao(criarPeriodoStored())
    montar(ConfiguracaoPeriodoView)
    await flush()

    const botaoEditar = botaoPorTexto("Editar")
    expect(botaoEditar).toBeTruthy()
    botaoEditar.click()
    await flush()

    let modal = dialogoPorTitulo("Editar Parâmetros do Período")
    expect(modal).toBeTruthy()
    let linhas = [...modal.querySelectorAll("tbody tr")]
    expect(linhas).toHaveLength(2)
    let textoLinhas = normalizar(linhas.map((tr) => tr.textContent).join(" | "))
    expect(textoLinhas).toContain("Conta Corrente")
    expect(textoLinhas).toContain("Aplicação CDB")
    expect(textoLinhas).not.toContain("Reserva Férias")
    expect(textoLinhas).not.toContain("Conta Secundária")
    expect(textoLinhas).not.toContain("Conta Inativa")
    expect(botaoPorTexto("Incluir conta existente (2)", modal)).toBeTruthy()

    modal.querySelector('button[aria-label="Remover conta Conta Corrente deste período"]').click()
    await flush()
    expect([...modal.querySelectorAll("tbody tr")]).toHaveLength(1)
    let faixa = modal.querySelector('[role="status"]')
    expect(faixa).toBeTruthy()
    expect(normalizar(faixa.textContent)).toContain('Conta "Conta Corrente" removida deste período.')

    botaoPorTexto("Desfazer", faixa).click()
    await flush()
    modal = dialogoPorTitulo("Editar Parâmetros do Período")
    expect(modal.querySelector('[role="status"]')).toBeNull()
    linhas = [...modal.querySelectorAll("tbody tr")]
    expect(linhas).toHaveLength(2)
    expect(normalizar(linhas[0].textContent)).toContain("Conta Corrente")
    expect(
      modal.querySelector('input[aria-label="Saldo anterior — Conta Corrente"]').value
    ).toBe("100,00")
    expect(
      modal.querySelector('input[aria-label="Saldo final bancário — Conta Corrente"]').value
    ).toBe("250,00")
    expect(mocks.updatePeriodo).not.toHaveBeenCalled()

    modal.querySelector('button[aria-label="Remover conta Conta Corrente deste período"]').click()
    await flush()
    expect([...modal.querySelectorAll("tbody tr")]).toHaveLength(1)

    submeter(modal.querySelector("#periodo-form"))
    await flush()

    expect(mocks.updatePeriodo).toHaveBeenCalledTimes(1)
    const [periodoId, payload] = mocks.updatePeriodo.mock.calls[0]
    expect(periodoId).toBe(55)
    expect(payload.saldos_contas).toEqual([
      { conta: 11, saldo_anterior: 300, saldo_final: 400 },
    ])
    expect(payload.total_saldo_bancario).toBe(400)
    expect(mocks.updatePeriodo.mock.calls[0][1].saldos_contas.some((s) => s.conta === 10)).toBe(false)
    expect(dialogoPorTitulo("Editar Parâmetros do Período")).toBeUndefined()

    botaoPorTexto("Editar").click()
    await flush()

    modal = dialogoPorTitulo("Editar Parâmetros do Período")
    expect(modal).toBeTruthy()
    linhas = [...modal.querySelectorAll("tbody tr")]
    expect(linhas).toHaveLength(1)
    expect(normalizar(linhas[0].textContent)).toContain("Aplicação CDB")
    expect(normalizar(linhas[0].textContent)).not.toContain("Conta Corrente")
    expect(botaoPorTexto("Incluir conta existente (3)", modal)).toBeTruthy()

    botaoPorTexto("Incluir conta existente (3)", modal).click()
    await nextTick()
    const painel = modal.querySelector("#incluir-conta-inline")
    expect(painel).toBeTruthy()
    const opcoes = [...painel.querySelectorAll("option")].map((option) => normalizar(option.textContent))
    expect(opcoes).toContain("Conta Corrente — Banco Inter (Conta Corrente)")
    expect(opcoes.join(" | ")).not.toContain("Conta Inativa")

    botaoPorTexto("Incluir todas", painel).click()
    await flush()
    linhas = [...modal.querySelectorAll("tbody tr")]
    expect(linhas).toHaveLength(4)
    textoLinhas = normalizar(linhas.map((tr) => tr.textContent).join(" | "))
    expect(textoLinhas).toContain("Conta Corrente")
    expect(textoLinhas).toContain("Reserva Férias")
    expect(textoLinhas).toContain("Conta Secundária")
    expect(textoLinhas).not.toContain("Conta Inativa")
    expect(botaoPorTexto("Incluir conta existente (3)", modal)).toBeUndefined()
  })

  it("omite saldos_contas ao salvar período legado sem contas vinculadas e sem alterações", async () => {
    configurarSessao("SINDICO")
    configurarApiIntegracao(
      criarPeriodoStored({
        saldos_contas: [],
        saldo_anterior_cc: 555,
        saldo_anterior_aplicacao: 222,
        saldo_anterior_porquinho: 111,
        total_saldo_bancario: 888,
      })
    )
    montar(ConfiguracaoPeriodoView)
    await flush()

    botaoPorTexto("Editar").click()
    await flush()

    const modal = dialogoPorTitulo("Editar Parâmetros do Período")
    expect(modal).toBeTruthy()
    let linhasVazias = [...modal.querySelectorAll("tbody tr")]
    expect(linhasVazias).toHaveLength(1)
    expect(normalizar(linhasVazias[0].textContent)).toContain(
      'Nenhuma conta vinculada a este período. Use "Incluir conta existente" acima para adicionar uma conta do condomínio.'
    )

    submeter(modal.querySelector("#periodo-form"))
    await flush()

    expect(mocks.updatePeriodo).toHaveBeenCalledTimes(1)
    const payload = mocks.updatePeriodo.mock.calls[0][1]
    expect("saldos_contas" in payload).toBe(false)
    expect(payload.saldo_anterior_cc).toBe(555)
    expect(payload.saldo_anterior_aplicacao).toBe(222)
    expect(payload.saldo_anterior_porquinho).toBe(111)
    expect(payload.total_saldo_bancario).toBe(888)
  })

  it("envia saldos_contas vazio e zera saldos legados quando todas as contas vinculadas são removidas", async () => {
    configurarSessao("SINDICO")
    configurarApiIntegracao(
      criarPeriodoStored({
        saldo_anterior_cc: 111,
        saldo_anterior_aplicacao: 222,
        saldo_anterior_porquinho: 333,
        saldo_anterior_total: 666,
      })
    )
    montar(ConfiguracaoPeriodoView)
    await flush()

    botaoPorTexto("Editar").click()
    await flush()
    const modal = dialogoPorTitulo("Editar Parâmetros do Período")

    modal.querySelector('button[aria-label="Remover conta Conta Corrente deste período"]').click()
    await flush()
    modal.querySelector('button[aria-label="Remover conta Aplicação CDB deste período"]').click()
    await flush()
    const linhasVazias = [...modal.querySelectorAll("tbody tr")]
    expect(linhasVazias).toHaveLength(1)
    expect(normalizar(linhasVazias[0].textContent)).toContain("Nenhuma conta vinculada a este período.")

    submeter(modal.querySelector("#periodo-form"))
    await flush()

    expect(mocks.updatePeriodo).toHaveBeenCalledTimes(1)
    const payload = mocks.updatePeriodo.mock.calls[0][1]
    expect(payload.saldos_contas).toEqual([])
    expect(payload.saldo_anterior_cc).toBe(0)
    expect(payload.saldo_anterior_aplicacao).toBe(0)
    expect(payload.saldo_anterior_porquinho).toBe(0)
    expect(payload.total_saldo_bancario).toBe(0)
  })

  it("exibe Visualizar na tabela e abre o modal em modo somente leitura para período FECHADO", async () => {
    configurarSessao("SINDICO")
    configurarApiIntegracao(criarPeriodoStored({ status: "FECHADO" }))
    montar(ConfiguracaoPeriodoView)
    await flush()

    expect(botaoPorTexto("Editar")).toBeUndefined()
    const botaoVisualizar = botaoPorTexto("Visualizar")
    expect(botaoVisualizar).toBeTruthy()
    expect(botaoVisualizar.querySelector("svg")).toBeTruthy()

    botaoVisualizar.click()
    await flush()

    const modal = dialogoPorTitulo("Editar Parâmetros do Período")
    expect(modal).toBeTruthy()
    expect(normalizar(modal.textContent)).toContain(
      "Período com status FECHADO em modo somente leitura. Para editar parâmetros, saldos ou contas, reabra o período na tela de Prestação."
    )
    expect(botaoPorTexto("Salvar Período", modal)).toBeUndefined()
    expect(botaoPorTexto("Fechar", modal)).toBeTruthy()
    expect(modal.querySelector('button[aria-label^="Remover conta"]')).toBeNull()
  })

  it("oculta 'Novo Período', 'Gerar Cotas' e 'Excluir' para perfil CONSELHEIRO e mantém 'Visualizar'", async () => {
    configurarSessao("CONSELHEIRO")
    configurarApiIntegracao(
      criarPeriodoStored({
        status: "ABERTO",
        qtd_cotas_unidades: 0,
        qtd_cotas_total: 0,
        qtd_cotas_isentas: 0,
      })
    )
    montar(ConfiguracaoPeriodoView)
    await flush()

    expect(botaoPorTexto("Novo Período")).toBeUndefined()
    expect(botaoPorTexto("Gerar Cotas")).toBeUndefined()
    expect(botaoPorTexto("Excluir")).toBeUndefined()
    expect(botaoPorTexto("Editar")).toBeUndefined()

    const botaoVisualizar = botaoPorTexto("Visualizar")
    expect(botaoVisualizar).toBeTruthy()
    botaoVisualizar.click()
    await flush()

    const modal = dialogoPorTitulo("Editar Parâmetros do Período")
    expect(modal).toBeTruthy()
    expect(botaoPorTexto("Salvar Período", modal)).toBeUndefined()
    expect(botaoPorTexto("Fechar", modal)).toBeTruthy()
  })
})

describe("TabelaPeriodos — permissões de edição", () => {
  const periodoAberto = {
    id: 1,
    mes_referencia_rotulo: "DEZEMBRO/2026",
    data_inicio_prestacao: "2026-12-01",
    data_fim_prestacao: "2026-12-31",
    data_vencimento: "2027-01-05",
    status: "ABERTO",
    qtd_cotas_pagas: 0,
    qtd_cotas_total: 0,
    qtd_cotas_unidades: 0,
    qtd_cotas_isentas: 0,
    totais: { saldo_mes: 0 },
    valor_cota_padrao: 500,
    valor_cota_total: 500,
  }

  it("usa Editar quando o período está ABERTO e o usuário pode editar", async () => {
    montar(TabelaPeriodos, { periodos: [periodoAberto], canEdit: true, isSuperuser: false })
    await flush()
    const botao = botaoPorTexto("Editar")
    expect(botao).toBeTruthy()
    expect(botaoPorTexto("Visualizar")).toBeUndefined()
    expect(botao.querySelector("svg")).toBeTruthy()
  })

  it("usa Visualizar quando o período está FECHADO sem superusuário e Editar para superusuário", async () => {
    montar(TabelaPeriodos, {
      periodos: [{ ...periodoAberto, status: "FECHADO" }],
      canEdit: true,
      isSuperuser: false,
    })
    await flush()
    let botao = botaoPorTexto("Visualizar")
    expect(botao).toBeTruthy()
    expect(botao.querySelector("svg")).toBeTruthy()
    expect(botaoPorTexto("Editar")).toBeUndefined()

    botao.click()
    await nextTick()
    expect(apps[apps.length - 1].estado).toBeTruthy()

    const appAnterior = apps.pop()
    appAnterior.app.unmount()
    appAnterior.container.remove()

    montar(TabelaPeriodos, {
      periodos: [{ ...periodoAberto, status: "FECHADO" }],
      canEdit: true,
      isSuperuser: true,
    })
    await flush()
    botao = botaoPorTexto("Editar")
    expect(botao).toBeTruthy()
    expect(botaoPorTexto("Visualizar")).toBeUndefined()
  })

  it("oculta 'Gerar Cotas' e 'Excluir' e exibe 'Visualizar' quando canEdit é falso", async () => {
    montar(TabelaPeriodos, { periodos: [periodoAberto], canEdit: false, isSuperuser: false })
    await flush()
    expect(botaoPorTexto("Editar")).toBeUndefined()
    expect(botaoPorTexto("Gerar Cotas")).toBeUndefined()
    expect(botaoPorTexto("Excluir")).toBeUndefined()
    expect(botaoPorTexto("Visualizar")).toBeTruthy()
  })

  it("oculta 'Excluir' em período PUBLICADO para não-superuser e exibe para superuser", async () => {
    montar(TabelaPeriodos, {
      periodos: [{ ...periodoAberto, status: "PUBLICADO" }],
      canEdit: true,
      isSuperuser: false,
    })
    await flush()
    expect(botaoPorTexto("Excluir")).toBeUndefined()
    expect(botaoPorTexto("Visualizar")).toBeTruthy()

    const appAnterior = apps.pop()
    appAnterior.app.unmount()
    appAnterior.container.remove()

    montar(TabelaPeriodos, {
      periodos: [{ ...periodoAberto, status: "PUBLICADO" }],
      canEdit: true,
      isSuperuser: true,
    })
    await flush()
    expect(botaoPorTexto("Excluir")).toBeTruthy()
    expect(botaoPorTexto("Editar")).toBeTruthy()
  })
})

describe("BalanceteFolhaOficial — saldos anteriores sem contas", () => {
  function criarProps(overrides = {}) {
    const { periodo: periodoOverrides = {}, totais: totaisOverrides = {} } = overrides
    return {
      currentPeriodo: {
        condominio_nome: "CONDOMÍNIO TESTE",
        mes_referencia_rotulo: "DEZEMBRO/2026",
        data_inicio_prestacao: "2026-12-01",
        data_fim_prestacao: "2026-12-31",
        data_vencimento: "2027-01-05",
        data_saldo_bancario: "2026-12-31",
        status: "ABERTO",
        saldos_contas: [],
        ...periodoOverrides,
      },
      totais: {
        saldo_anterior_cc: 0,
        saldo_anterior_aplicacao: 0,
        saldo_anterior_porquinho: 0,
        saldo_anterior_total: 0,
        total_cotas_regulares: 0,
        total_receitas_extras_sem_cdb: 0,
        total_rendimento_cdb: 0,
        total_receitas: 0,
        total_despesas_fixas: 0,
        total_despesas_variaveis: 0,
        total_despesas: 0,
        subtotal: 0,
        saldo_mes: 0,
        total_saldo_bancario: 0,
        ...totaisOverrides,
      },
      despesasFixas: [],
      despesasVariaveis: [],
    }
  }

  it("exibe linha única 'Nenhuma conta bancária vinculada a este período' com R$ 0,00 quando não há contas nem legados", async () => {
    montar(BalanceteFolhaOficial, criarProps())
    await flush()

    const artigo = document.querySelector('article[aria-label="Folha oficial da prestação de contas"]')
    expect(artigo).toBeTruthy()
    const texto = normalizar(artigo.textContent)
    expect(texto).toContain("Nenhuma conta bancária vinculada a este período")
    expect(texto).not.toContain("SALDO ANTERIOR INTER (CONTA CORRENTE)")
    expect(texto).not.toContain("SALDO ANTERIOR INTER (APLICAÇÃO CDB)")
    expect(texto).not.toContain("SALDO PORQUINHO (FÉRIAS/13º)")

    const linhas = [...artigo.querySelectorAll("tr")]
    const linhaVazia = linhas.find((tr) =>
      normalizar(tr.textContent).includes("Nenhuma conta bancária vinculada a este período")
    )
    expect(linhaVazia).toBeTruthy()
    expect(normalizar(linhaVazia.textContent)).toContain("R$ 0,00")
  })

  it("mantém as 3 linhas legadas quando há saldo legado diferente de zero", async () => {
    montar(
      BalanceteFolhaOficial,
      criarProps({
        totais: {
          saldo_anterior_cc: 150.5,
          saldo_anterior_aplicacao: 0,
          saldo_anterior_porquinho: 0,
          saldo_anterior_total: 150.5,
        },
      })
    )
    await flush()

    const artigo = document.querySelector('article[aria-label="Folha oficial da prestação de contas"]')
    const texto = normalizar(artigo.textContent)
    expect(texto).toContain("SALDO ANTERIOR INTER (CONTA CORRENTE)")
    expect(texto).toContain("R$ 150,50")
    expect(texto).toContain("SALDO ANTERIOR INTER (APLICAÇÃO CDB)")
    expect(texto).toContain("SALDO PORQUINHO (FÉRIAS/13º)")
    expect(texto).not.toContain("Nenhuma conta bancária vinculada a este período")
  })

  it("sem antecipações oculta linhas de antecipação, remove '/ ANTECIPAÇÃO' do Bloco 1 e exibe saldo_mes no total conciliado", async () => {
    montar(
      BalanceteFolhaOficial,
      criarProps({
        totais: {
          saldo_mes: 1250.75,
          total_saldo_bancario: 9999.99,
        },
      })
    )
    await flush()

    const artigo = document.querySelector('article[aria-label="Folha oficial da prestação de contas"]')
    const texto = normalizar(artigo.textContent)
    expect(texto).toContain("COTAS – (RECEBIMENTO EM ATRASO / ACORDO / OUTROS)")
    expect(texto).not.toContain("/ ANTECIPAÇÃO")
    expect(texto).not.toContain("ALUGUEL DE VAGAS ANTECIPADAS")
    expect(texto).not.toContain("COTAS ANTECIPADAS")

    const linhas = [...artigo.querySelectorAll("tr")].map((tr) => normalizar(tr.textContent))
    const linhaSaldoMes = linhas.find((t) => t.startsWith("SALDO CONTÁBIL DO MÊS"))
    const linhaConciliado = linhas.find((t) => t.startsWith("TOTAL DO SALDO BANCÁRIO CONCILIADO EM"))
    expect(linhaSaldoMes).toContain("R$ 1.250,75")
    expect(linhaConciliado).toContain("R$ 1.250,75")
    expect(linhaConciliado).not.toContain("R$ 9.999,99")
  })

  it("com antecipações exibe ambas as linhas com contagem entre saldo contábil e total conciliado", async () => {
    montar(
      BalanceteFolhaOficial,
      criarProps({
        totais: {
          saldo_mes: 1200,
          total_aluguel_vaga_antecipada: 300,
          qtd_aluguel_vaga_antecipada: 3,
          total_cotas_antecipadas: 760,
          qtd_cotas_antecipadas: 2,
          total_antecipacoes: 1060,
          total_saldo_conciliado: 2260,
          total_saldo_bancario: 9999,
        },
      })
    )
    await flush()

    const artigo = document.querySelector('article[aria-label="Folha oficial da prestação de contas"]')
    const linhas = [...artigo.querySelectorAll("tr")].map((tr) => normalizar(tr.textContent))

    const idxSaldoMes = linhas.findIndex((t) => t.startsWith("SALDO CONTÁBIL DO MÊS"))
    const idxVagas = linhas.findIndex((t) => t.includes("ALUGUEL DE VAGAS ANTECIPADAS (3 UN.) (+)"))
    const idxCotas = linhas.findIndex((t) => t.includes("COTAS ANTECIPADAS (2 UN.) (+)"))
    const idxConciliado = linhas.findIndex((t) => t.startsWith("TOTAL DO SALDO BANCÁRIO CONCILIADO EM"))

    expect(idxSaldoMes).toBeGreaterThan(-1)
    expect(idxVagas).toBeGreaterThan(idxSaldoMes)
    expect(idxCotas).toBeGreaterThan(idxVagas)
    expect(idxConciliado).toBeGreaterThan(idxCotas)

    expect(linhas[idxVagas]).toContain("R$ 300,00")
    expect(linhas[idxCotas]).toContain("R$ 760,00")
    expect(linhas[idxConciliado]).toContain("R$ 2.260,00")
    expect(linhas[idxConciliado]).not.toContain("R$ 9.999,00")
  })
})
