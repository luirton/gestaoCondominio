// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"
import { createApp, h, nextTick, ref } from "vue"
import DespesaFormModal from "@/components/prestacao/DespesaFormModal.vue"
import ReceitaExtraModal from "@/components/prestacao/ReceitaExtraModal.vue"
import LancamentoPagamentosView from "./LancamentoPagamentosView.vue"

const mocks = vi.hoisted(() => ({
  createDespesa: vi.fn(),
  updateDespesa: vi.fn(),
  createReceitaExtra: vi.fn(),
  updateReceitaExtra: vi.fn(),
  getPeriodos: vi.fn(),
  getCotas: vi.fn(),
  getReceitasExtras: vi.fn(),
  getTotais: vi.fn(),
  updateCota: vi.fn(),
  listAllUnidades: vi.fn(),
  toastSuccess: vi.fn(),
  toastError: vi.fn(),
  toastWarning: vi.fn(),
}))

const routeMock = vi.hoisted(() => ({ params: { periodoId: "7" } }))
const routerMock = vi.hoisted(() => ({ push: vi.fn() }))

vi.mock("vue-router", () => ({
  useRoute: () => routeMock,
  useRouter: () => routerMock,
}))

vi.mock("@/api/financeiro", () => ({
  default: {
    createDespesa: mocks.createDespesa,
    updateDespesa: mocks.updateDespesa,
    createReceitaExtra: mocks.createReceitaExtra,
    updateReceitaExtra: mocks.updateReceitaExtra,
    getPeriodos: mocks.getPeriodos,
    getCotas: mocks.getCotas,
    getReceitasExtras: mocks.getReceitasExtras,
    getTotais: mocks.getTotais,
    updateCota: mocks.updateCota,
  },
}))

vi.mock("@/api/unidades", () => ({
  default: {
    listAll: mocks.listAllUnidades,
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

const apps = []

function montar(componente, props = {}) {
  const container = document.createElement("div")
  document.body.appendChild(container)
  const app = createApp({ render: () => h(componente, props) })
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
  apps.push({ app, container })
  return container
}

async function flush() {  for (let i = 0; i < 6; i += 1) {
    await Promise.resolve()
  }
  await nextTick()
  for (let i = 0; i < 4; i += 1) {
    await Promise.resolve()
  }
  await nextTick()
}

function digitar(input, digitos) {
  input.value = digitos
  input.dispatchEvent(new Event("input", { bubbles: true }))
}

function submeter(form) {
  form.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }))
}

function dialogoPorTitulo(titulo) {
  return [...document.querySelectorAll('[role="dialog"]')].find(
    (dialogo) => (dialogo.querySelector("h2")?.textContent || "").trim() === titulo
  )
}

beforeEach(() => {
  vi.clearAllMocks()
  routeMock.params.periodoId = "7"
  mocks.createDespesa.mockResolvedValue({ data: { id: 1 } })
  mocks.updateDespesa.mockResolvedValue({ data: { id: 1 } })
  mocks.createReceitaExtra.mockResolvedValue({ data: { id: 2 } })
  mocks.updateReceitaExtra.mockResolvedValue({ data: { id: 2 } })
  mocks.updateCota.mockResolvedValue({ data: {} })
  mocks.listAllUnidades.mockResolvedValue([])
})

afterEach(() => {
  while (apps.length) {
    const { app, container } = apps.pop()
    app.unmount()
    container.remove()
  }
  document.body.innerHTML = ""
})

describe("DespesaFormModal - CurrencyInput", () => {
  it("renderiza CurrencyInput sem type=number, formata a digitação e envia FormData com 2 casas", async () => {
    montar(DespesaFormModal, { modelValue: true, periodoId: 7 })
    await flush()

    const modal = dialogoPorTitulo("Nova Despesa")
    expect(modal).toBeTruthy()
    const inputValor = modal.querySelector("#despesa-valor")
    expect(inputValor).toBeTruthy()
    expect(inputValor.getAttribute("type")).toBe("text")
    expect(inputValor.getAttribute("inputmode")).toBe("numeric")
    expect(inputValor.getAttribute("placeholder")).toBe("0,00")
    expect(inputValor.value).toBe("0,00")
    expect(inputValor.parentElement.textContent).toContain("R$")
    expect(modal.querySelector('input[type="number"]')).toBeNull()

    digitar(inputValor, "12345")
    await nextTick()
    expect(inputValor.value).toBe("123,45")

    modal.querySelector("#despesa-descricao").value = "Conta de luz"
    modal.querySelector("#despesa-descricao").dispatchEvent(new Event("input", { bubbles: true }))
    await nextTick()

    submeter(modal.querySelector("#despesa-form"))
    await flush()

    expect(mocks.createDespesa).toHaveBeenCalledTimes(1)
    const formData = mocks.createDespesa.mock.calls[0][0]
    expect(formData).toBeInstanceOf(FormData)
    expect(formData.get("valor")).toBe("123.45")
    expect(formData.get("descricao")).toBe("Conta de luz")
    expect(mocks.toastSuccess).toHaveBeenCalledWith("Despesa cadastrada com sucesso.")
  })

  it("carrega despesa existente no CurrencyInput e envia FormData atualizado", async () => {
    const container = document.createElement("div")
    document.body.appendChild(container)
    const aberto = ref(false)
    const app = createApp({
      setup() {
        return () =>
          h(DespesaFormModal, {
            modelValue: aberto.value,
            "onUpdate:modelValue": (valor) => {
              aberto.value = valor
            },
            periodoId: 7,
            despesa: {
              id: 33,
              tipo: "VARIAVEL",
              categoria: "AGUA_CAGECE",
              descricao: "Conta de água",
              fornecedor: "Cagece",
              numero_documento: "NF 10",
              valor: "250.5",
              data_pagamento: "2026-12-10",
            },
          })
      },
    })
    app.mount(container)
    apps.push({ app, container })
    aberto.value = true
    await flush()

    const modal = dialogoPorTitulo("Editar Despesa")
    expect(modal).toBeTruthy()
    const inputValor = modal.querySelector("#despesa-valor")
    expect(inputValor.value).toBe("250,50")

    digitar(inputValor, "30075")
    await nextTick()
    expect(inputValor.value).toBe("300,75")

    submeter(modal.querySelector("#despesa-form"))
    await flush()

    expect(mocks.updateDespesa).toHaveBeenCalledTimes(1)
    const [id, formData] = mocks.updateDespesa.mock.calls[0]
    expect(id).toBe(33)
    expect(formData).toBeInstanceOf(FormData)
    expect(formData.get("valor")).toBe("300.75")
  })
})

describe("ReceitaExtraModal - CurrencyInput", () => {
  it("renderiza CurrencyInput sem type=number, formata a digitação e envia número arredondado", async () => {
    montar(ReceitaExtraModal, { modelValue: true, periodoId: 7 })
    await flush()

    const modal = dialogoPorTitulo("Nova Receita Extra")
    expect(modal).toBeTruthy()
    const inputValor = modal.querySelector("#receita-valor")
    expect(inputValor).toBeTruthy()
    expect(inputValor.getAttribute("type")).toBe("text")
    expect(inputValor.getAttribute("inputmode")).toBe("numeric")
    expect(inputValor.getAttribute("placeholder")).toBe("0,00")
    expect(inputValor.value).toBe("100,00")
    expect(inputValor.parentElement.textContent).toContain("R$")
    expect(modal.querySelector('input[type="number"]')).toBeNull()

    digitar(inputValor, "98765")
    await nextTick()
    expect(inputValor.value).toBe("987,65")

    modal.querySelector("#receita-descricao").value = "Aluguel de vaga"
    modal.querySelector("#receita-descricao").dispatchEvent(new Event("input", { bubbles: true }))
    await nextTick()

    submeter(modal.querySelector("#receita-extra-form"))
    await flush()

    expect(mocks.createReceitaExtra).toHaveBeenCalledTimes(1)
    const payload = mocks.createReceitaExtra.mock.calls[0][0]
    expect(payload).toMatchObject({
      periodo: 7,
      descricao: "Aluguel de vaga",
      valor: 987.65,
      unidade: null,
    })
    expect(typeof payload.valor).toBe("number")
    expect(mocks.toastSuccess).toHaveBeenCalledWith("Receita extra cadastrada com sucesso.")
  })

  it("exige unidade e valor > 0 em ALUGUEL_VAGA_ANTECIPADA e COTA_ANTECIPADA e mantém unidade opcional em OUTRO", async () => {
    const unidades = [
      { id: 12, identificador: "Apto 102", bloco_torre: "Torre A" },
      { id: 15, identificador: "Casa 23", bloco_torre: "" },
    ]
    montar(ReceitaExtraModal, { modelValue: true, periodoId: 7, unidades })
    await flush()

    const modal = dialogoPorTitulo("Nova Receita Extra")
    const selectTipo = modal.querySelector("#receita-tipo")
    const selectUnidade = modal.querySelector("#receita-unidade")
    const inputValor = modal.querySelector("#receita-valor")
    const inputDescricao = modal.querySelector("#receita-descricao")
    const form = modal.querySelector("#receita-extra-form")

    const opcoesTipo = [...selectTipo.querySelectorAll("option")].map((opt) => opt.value)
    expect(opcoesTipo).toContain("ALUGUEL_VAGA_ANTECIPADA")
    expect(opcoesTipo).toContain("COTA_ANTECIPADA")

    const opcoesUnidade = [...selectUnidade.querySelectorAll("option")].map((opt) =>
      opt.textContent.trim()
    )
    expect(opcoesUnidade).toEqual(["Nenhuma (Geral)", "Torre A - Apto 102", "Casa 23"])

    // Seleciona ALUGUEL_VAGA_ANTECIPADA sem unidade: deve bloquear e exibir erro
    selectTipo.value = "ALUGUEL_VAGA_ANTECIPADA"
    selectTipo.dispatchEvent(new Event("change", { bubbles: true }))
    await nextTick()

    expect(modal.querySelector('[role="note"]')?.textContent).toContain(
      "Não entra nas receitas do mês; será somado ao Saldo Contábil do Mês na conciliação bancária."
    )
    expect(selectUnidade.querySelector("option").textContent.trim()).toBe("Selecione a unidade...")
    expect(selectUnidade.querySelector("option").disabled).toBe(true)

    inputDescricao.value = "Vaga antecipada 2027"
    inputDescricao.dispatchEvent(new Event("input", { bubbles: true }))
    await nextTick()

    submeter(form)
    await flush()
    expect(mocks.createReceitaExtra).not.toHaveBeenCalled()
    expect(modal.querySelector('[role="alert"]')?.textContent).toContain(
      "Selecione a unidade relacionada para lançamentos antecipados."
    )

    // Seleciona unidade, mas valor zero: deve bloquear e exibir erro de valor > 0
    selectUnidade.value = "12"
    selectUnidade.dispatchEvent(new Event("change", { bubbles: true }))
    digitar(inputValor, "0")
    await nextTick()

    submeter(form)
    await flush()
    expect(mocks.createReceitaExtra).not.toHaveBeenCalled()
    expect(modal.querySelector('[role="alert"]')?.textContent).toContain(
      "Informe um valor maior que zero para lançamentos antecipados."
    )

    // Informa valor > 0 e envia unidade numérica
    digitar(inputValor, "25000")
    await nextTick()
    submeter(form)
    await flush()

    expect(mocks.createReceitaExtra).toHaveBeenCalledTimes(1)
    let payload = mocks.createReceitaExtra.mock.calls[0][0]
    expect(payload).toMatchObject({
      periodo: 7,
      tipo: "ALUGUEL_VAGA_ANTECIPADA",
      unidade: 12,
      valor: 250,
    })
    expect(typeof payload.unidade).toBe("number")

    // Testa COTA_ANTECIPADA
    mocks.createReceitaExtra.mockClear()
    selectTipo.value = "COTA_ANTECIPADA"
    selectTipo.dispatchEvent(new Event("change", { bubbles: true }))
    selectUnidade.value = "15"
    selectUnidade.dispatchEvent(new Event("change", { bubbles: true }))
    digitar(inputValor, "50000")
    await nextTick()

    submeter(form)
    await flush()
    expect(mocks.createReceitaExtra).toHaveBeenCalledTimes(1)
    payload = mocks.createReceitaExtra.mock.calls[0][0]
    expect(payload).toMatchObject({
      periodo: 7,
      tipo: "COTA_ANTECIPADA",
      unidade: 15,
      valor: 500,
    })
    expect(typeof payload.unidade).toBe("number")

    // Testa OUTRO sem unidade (unidade: null aceito)
    mocks.createReceitaExtra.mockClear()
    selectTipo.value = "OUTRO"
    selectTipo.dispatchEvent(new Event("change", { bubbles: true }))
    await nextTick()
    selectUnidade.selectedIndex = 0
    selectUnidade.dispatchEvent(new Event("change", { bubbles: true }))
    await nextTick()

    submeter(form)
    await flush()
    expect(mocks.createReceitaExtra).toHaveBeenCalledTimes(1)
    expect(mocks.createReceitaExtra.mock.calls[0][0]).toMatchObject({
      tipo: "OUTRO",
      unidade: null,
    })
  })

  it("preserva unidade selecionada ao editar uma antecipação existente", async () => {
    montar(ReceitaExtraModal, {
      modelValue: true,
      periodoId: 7,
      unidades: [{ id: 15, identificador: "Casa 23", bloco_torre: "" }],
      receita: {
        id: 88,
        descricao: "Cota antecipada",
        tipo: "COTA_ANTECIPADA",
        unidade: 15,
        valor: "450.00",
        data: "2026-12-20",
      },
    })
    await flush()

    const modal = dialogoPorTitulo("Editar Receita Extra")
    expect(modal.querySelector("#receita-unidade").value).toBe("15")
    submeter(modal.querySelector("#receita-extra-form"))
    await flush()

    expect(mocks.updateReceitaExtra).toHaveBeenCalledTimes(1)
    expect(mocks.updateReceitaExtra.mock.calls[0][1]).toMatchObject({
      tipo: "COTA_ANTECIPADA",
      unidade: 15,
      valor: 450,
    })
  })
})

describe("LancamentoPagamentosView - CurrencyInput nas cotas", () => {
  function configurarApi(statusPeriodo = "ABERTO") {
    mocks.getPeriodos.mockResolvedValue({
      data: [{ id: 7, mes_referencia_rotulo: "Dezembro/2026", status: statusPeriodo }],
    })
    mocks.getCotas.mockResolvedValue({
      data: [
        {
          id: 101,
          numero_ordem: 1,
          unidade_identificador: "Bloco A - 101",
          mes_referencia: "2026-12-01",
          data_vencimento: "2026-12-10",
          valor_titulo: 500,
          data_pagamento: "2026-12-15",
          cota: 500,
          valor_pago: 520,
          juros_multa: 20,
          isento: false,
          observacao: "",
          status: "PAGO",
        },
      ],
    })
    mocks.getReceitasExtras.mockResolvedValue({ data: [] })
    mocks.getTotais.mockResolvedValue({
      data: { total_cotas_regulares: 500, total_receitas_extras: 0, total_receitas: 500 },
    })
  }

  it("usa CurrencyInput em cota e valor pago, recalcula ao sair e envia número no PATCH", async () => {
    configurarApi("ABERTO")
    montar(LancamentoPagamentosView)
    await flush()

    const inputCota = document.querySelector('input[aria-label="Cota base da unidade Bloco A - 101"]')
    const inputPago = document.querySelector('input[aria-label="Valor pago da unidade Bloco A - 101"]')
    expect(inputCota).toBeTruthy()
    expect(inputPago).toBeTruthy()
    expect(inputCota.getAttribute("type")).toBe("text")
    expect(inputCota.getAttribute("inputmode")).toBe("numeric")
    expect(inputPago.getAttribute("type")).toBe("text")
    expect(inputPago.getAttribute("inputmode")).toBe("numeric")
    expect(document.querySelector('input[type="number"]')).toBeNull()
    expect(inputCota.value).toBe("500,00")
    expect(inputPago.value).toBe("520,00")
    expect(inputCota.disabled).toBe(false)
    expect(inputPago.disabled).toBe(false)

    digitar(inputCota, "60000")
    await nextTick()
    expect(inputCota.value).toBe("600,00")
    inputCota.dispatchEvent(new Event("blur", { bubbles: true }))
    await flush()

    expect(mocks.updateCota).toHaveBeenCalledTimes(1)
    let [id, payload] = mocks.updateCota.mock.calls[0]
    expect(id).toBe(101)
    expect(payload).toMatchObject({ cota: 600, valor_pago: 520, juros_multa: 0, status: "PAGO" })
    expect(typeof payload.cota).toBe("number")
    expect(typeof payload.valor_pago).toBe("number")

    mocks.updateCota.mockClear()
    digitar(inputPago, "")
    await nextTick()
    expect(inputPago.value).toBe("")
    inputPago.dispatchEvent(new Event("blur", { bubbles: true }))
    await flush()

    expect(mocks.updateCota).toHaveBeenCalledTimes(1)
    ;[id, payload] = mocks.updateCota.mock.calls[0]
    expect(id).toBe(101)
    expect(payload.cota).toBe(600)
    expect(payload.valor_pago).toBeNull()
  })

  it("mantém os campos monetários desabilitados quando o período não está aberto", async () => {
    configurarApi("FECHADO")
    montar(LancamentoPagamentosView)
    await flush()

    const inputCota = document.querySelector('input[aria-label="Cota base da unidade Bloco A - 101"]')
    const inputPago = document.querySelector('input[aria-label="Valor pago da unidade Bloco A - 101"]')
    expect(inputCota).toBeTruthy()
    expect(inputPago).toBeTruthy()
    expect(inputCota.disabled).toBe(true)
    expect(inputPago.disabled).toBe(true)
  })

  it("exibe TOTAL ANTECIPAÇÕES (CONCILIAÇÃO BANCÁRIA) sem somá-las em TOTAL OUTRAS RECEITAS (MÊS)", async () => {
    mocks.getPeriodos.mockResolvedValue({
      data: [{ id: 7, condominio: 42, mes_referencia_rotulo: "Dezembro/2026", status: "ABERTO" }],
    })
    mocks.getCotas.mockResolvedValue({ data: [] })
    mocks.getReceitasExtras.mockResolvedValue({
      data: [
        {
          id: 1,
          descricao: "Aluguel de vaga mensal",
          tipo: "ALUGUEL_VAGA",
          tipo_display: "Aluguel de Vaga de Estacionamento",
          unidade: null,
          unidade_identificador: null,
          data: "2026-12-05",
          valor: 100,
        },
        {
          id: 2,
          descricao: "Vaga antecipada 2027",
          tipo: "ALUGUEL_VAGA_ANTECIPADA",
          tipo_display: "Aluguel de Vagas Antecipadas",
          unidade: 12,
          unidade_identificador: "Torre A - Apto 102",
          data: "2026-12-10",
          valor: 200,
        },
        {
          id: 3,
          descricao: "Cota antecipada Jan/2027",
          tipo: "COTA_ANTECIPADA",
          tipo_display: "Cotas Antecipadas",
          unidade: 15,
          unidade_identificador: "Casa 23",
          data: "2026-12-12",
          valor: 500,
        },
      ],
    })
    mocks.getTotais.mockResolvedValue({
      data: {
        total_cotas_regulares: 500,
        total_receitas_extras: 100,
        total_receitas: 600,
        total_antecipacoes: 700,
      },
    })
    mocks.listAllUnidades.mockResolvedValue([
      { id: 12, identificador: "Apto 102", bloco_torre: "Torre A" },
      { id: 15, identificador: "Casa 23", bloco_torre: "" },
    ])

    montar(LancamentoPagamentosView)
    await flush()

    expect(mocks.listAllUnidades).toHaveBeenCalledTimes(1)
    expect(mocks.listAllUnidades).toHaveBeenCalledWith({ condominio: 42 })

    // Rodapé escuro da aba Cotas mantém totais do mês e exibe antecipações separadas
    const painelCotas = document.querySelector("#panel-cotas")
    expect(painelCotas.textContent).toContain("Outras Receitas (Extras):")
    expect(painelCotas.textContent).toContain("R$ 100,00")
    expect(painelCotas.textContent).toContain("Total Geral das Receitas:")
    expect(painelCotas.textContent).toContain("R$ 600,00")
    expect(painelCotas.textContent).toContain("Antecipações (Conciliação):")
    expect(painelCotas.textContent).toContain("R$ 700,00")

    // Alterna para aba Receitas Extras
    document.querySelector("#tab-extras").click()
    await flush()

    const painelExtras = document.querySelector("#panel-extras")
    expect(painelExtras).toBeTruthy()
    expect(painelExtras.textContent).toContain("Conciliação")

    const linhasRodape = [...painelExtras.querySelectorAll("tfoot tr")]
    expect(linhasRodape).toHaveLength(2)
    expect(linhasRodape[0].textContent).toContain("TOTAL OUTRAS RECEITAS (MÊS):")
    expect(linhasRodape[0].textContent).toContain("R$ 100,00")
    expect(linhasRodape[1].textContent).toContain("TOTAL ANTECIPAÇÕES (CONCILIAÇÃO BANCÁRIA):")
    expect(linhasRodape[1].textContent).toContain("R$ 700,00")

    // Abre o modal de Nova Receita Extra e verifica que as unidades carregadas foram repassadas
    const botaoNova = [...painelExtras.querySelectorAll("button")].find((btn) =>
      btn.textContent.includes("Nova Receita Extra")
    )
    botaoNova.click()
    await flush()

    const modal = dialogoPorTitulo("Nova Receita Extra")
    expect(modal).toBeTruthy()
    const opcoesUnidade = [...modal.querySelectorAll("#receita-unidade option")].map((opt) =>
      opt.textContent.trim()
    )
    expect(opcoesUnidade).toContain("Torre A - Apto 102")
    expect(opcoesUnidade).toContain("Casa 23")
  })
})
