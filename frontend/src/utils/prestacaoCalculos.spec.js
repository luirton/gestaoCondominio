import { describe, it, expect } from "vitest"
import {
  calcularJurosMulta,
  formatarObservacaoDiferenca,
  calcularTotaisPrestacao,
} from "./prestacaoCalculos"

describe("Cálculos e Regras de Negócio da Prestação de Contas", () => {
  it("deve calcular juros e multa quando o valor pago for maior que a cota", () => {
    expect(calcularJurosMulta(390.25, 380)).toBe(10.25)
    expect(calcularJurosMulta(397.04, 380)).toBe(17.04)
    expect(calcularJurosMulta(380, 380)).toBe(0)
    expect(calcularJurosMulta(350, 380)).toBe(0)
  })

  it("deve manter a observação da diferença desabilitada temporariamente", () => {
    const obs = formatarObservacaoDiferenca(46881.93, 46881.93, 380, "OUTUBRO", "05/11/2026")
    expect(obs).toBe("")
  })

  it("deve calcular com precisão de 100% o cenário real de Setembro/2026 da planilha", () => {
    // 45 cotas pagas a 380
    const cotas = Array.from({ length: 45 }, (_, i) => ({
      data_pagamento: "2026-10-05",
      cota: 380,
      valor_titulo: 380,
    }))
    // 7 cotas pendentes
    for (let i = 0; i < 7; i++) {
      cotas.push({ data_pagamento: null, cota: null, valor_titulo: 380 })
    }

    const receitasExtras = [
      { valor: 395.83 }, // casa 05
      { valor: 10.25 },  // casa 19
      { valor: 10.25 },  // casa 38
      { valor: 10.25 },  // casa 12
      { valor: 10.51 },  // casa 29
      { valor: 17.04 },  // casa 14
      { valor: 15.82 },  // casa 48
      { valor: 100.0 },  // vaga 23
      { valor: 100.0 },  // vaga 14
      { valor: 0.0 },    // CDB
    ]

    const despesas = [
      // Fixas (total 13429.82)
      { tipo: "FIXA", valor: 4474.54 },
      { tipo: "FIXA", valor: 1945.20 },
      { tipo: "FIXA", valor: 380.00 },
      { tipo: "FIXA", valor: 334.80 },
      { tipo: "FIXA", valor: 1040.00 },
      { tipo: "FIXA", valor: 700.00 },
      { tipo: "FIXA", valor: 2502.08 },
      { tipo: "FIXA", valor: 780.29 },
      { tipo: "FIXA", valor: 802.91 },
      { tipo: "FIXA", valor: 340.00 },
      { tipo: "FIXA", valor: 130.00 },

      // Variáveis (total 2460.16)
      { tipo: "VARIAVEL", valor: 134.00 },
      { tipo: "VARIAVEL", valor: 250.00 },
      { tipo: "VARIAVEL", valor: 300.00 },
      { tipo: "VARIAVEL", valor: 1389.01 },
      { tipo: "VARIAVEL", valor: 220.00 },
      { tipo: "VARIAVEL", valor: 83.59 },
      { tipo: "VARIAVEL", valor: 83.56 },
    ]

    const resultado = calcularTotaisPrestacao({
      cotas,
      receitasExtras,
      despesas,
      saldoAnteriorCC: 525.74,
      saldoAnteriorAplicacao: 41362.52,
      saldoAnteriorPorquinho: 3113.70,
      totalSaldoBancario: 46881.93,
      valorCotaPadrao: 380,
      mesProx: "OUTUBRO",
      dataProx: "05/11/2026",
    })

    expect(resultado.totalCotasRegulares).toBe(17100.00)
    expect(resultado.totalReceitasExtras).toBe(669.95)
    expect(resultado.totalReceitas).toBe(17769.95)
    expect(resultado.totalDespesasFixas).toBe(13429.82)
    expect(resultado.totalDespesasVariaveis).toBe(2460.16)
    expect(resultado.totalDespesas).toBe(15889.98)
    expect(resultado.saldoAnteriorTotal).toBe(45001.96)
    expect(resultado.subtotal).toBe(62771.91)
    expect(resultado.saldoMes).toBe(46881.93)
    expect(resultado.diferencaSaldo).toBe(0.00)
    expect(resultado.observacaoDiferenca).toBe("")
  })
})


describe("precisão monetária da pré-visualização", () => {
  it("ignora cota isenta mesmo quando paga", () => {
    const r = calcularTotaisPrestacao({ cotas: [{ isento: true, data_pagamento: "2026-01-01", cota: 380 }] })
    expect(r.totalCotasRegulares).toBe(0)
  })
  it("preserva cota zero sem recorrer ao valor do título", () => {
    const r = calcularTotaisPrestacao({ cotas: [{ data_pagamento: "2026-01-01", cota: 0, valor_titulo: 380 }] })
    expect(r.totalCotasRegulares).toBe(0)
  })
  it("soma valores decimais em centavos inteiros", () => {
    const r = calcularTotaisPrestacao({ receitasExtras: [{ valor: 0.10 }, { valor: 0.20 }, { valor: 19.99 }, { valor: 10.01 }] })
    expect(r.totalReceitasExtras).toBe(30.3)
  })
  it("arredonda cotas, receitas extras, despesas e saldos em centavos inteiros", () => {
    const r = calcularTotaisPrestacao({
      cotas: [
        { data_pagamento: "2026-10-05", cota: 0.10, valor_titulo: 999 },
        { data_pagamento: "2026-10-05", cota: 0.20, valor_titulo: 999 },
        { data_pagamento: "2026-10-05", cota: 19.99, valor_titulo: 999 },
        { data_pagamento: "2026-10-05", cota: 10.01, valor_titulo: 999 },
      ],
      receitasExtras: [{ valor: 0.10 }, { valor: 0.20 }],
      despesas: [
        { tipo: "FIXA", valor: 0.10 },
        { tipo: "FIXA", valor: 0.20 },
        { tipo: "VARIAVEL", valor: 0.15 },
        { tipo: "VARIAVEL", valor: 0.05 },
      ],
      saldoAnteriorCC: 0.10,
      saldoAnteriorAplicacao: 0.20,
      saldoAnteriorPorquinho: 0.30,
      totalSaldoBancario: 30.70,
    })
    expect(r.totalCotasRegulares).toBe(30.3)
    expect(r.totalReceitasExtras).toBe(0.3)
    expect(r.totalReceitas).toBe(30.6)
    expect(r.totalDespesasFixas).toBe(0.3)
    expect(r.totalDespesasVariaveis).toBe(0.2)
    expect(r.totalDespesas).toBe(0.5)
    expect(r.saldoAnteriorTotal).toBe(0.6)
    expect(r.subtotal).toBe(31.2)
    expect(r.saldoMes).toBe(30.7)
    expect(r.diferencaSaldo).toBe(0)
  })
  it("considera cota paga com valor zero e faz fallback ao valor do título quando cota é nula ou vazia", () => {
    const r = calcularTotaisPrestacao({
      cotas: [
        { data_pagamento: "2026-01-01", cota: "0", valor_titulo: 380 },
        { data_pagamento: "2026-01-01", cota: null, valor_titulo: 380 },
        { data_pagamento: "2026-01-01", cota: "", valor_titulo: 100 },
        { data_pagamento: null, cota: 380, valor_titulo: 380 },
      ],
    })
    expect(r.totalCotasRegulares).toBe(480)
  })

  it("exclui antecipações das receitas do mês, soma em totalAntecipacoes/totalSaldoConciliado e concilia diferencaSaldo", () => {
    const r = calcularTotaisPrestacao({
      cotas: [{ data_pagamento: "2026-12-05", cota: 500, valor_titulo: 500 }],
      receitasExtras: [
        { tipo: "ALUGUEL_VAGA", valor: 100 },
        { tipo: "RENDIMENTO_CDB", valor: 25.5 },
        { tipo: "ALUGUEL_VAGA_ANTECIPADA", valor: 200 },
        { tipo: "ALUGUEL_VAGA_ANTECIPADA", valor: 100 },
        { tipo: "COTA_ANTECIPADA", valor: 500 },
      ],
      despesas: [{ tipo: "FIXA", valor: 225.5 }],
      saldoAnteriorCC: 1000,
      totalSaldoBancario: 2200,
    })

    expect(r.totalCotasRegulares).toBe(500)
    expect(r.totalReceitasExtras).toBe(125.5)
    expect(r.totalReceitas).toBe(625.5)
    expect(r.subtotal).toBe(1625.5)
    expect(r.saldoMes).toBe(1400)
    expect(r.totalAluguelVagaAntecipada).toBe(300)
    expect(r.totalCotasAntecipadas).toBe(500)
    expect(r.totalAntecipacoes).toBe(800)
    expect(r.totalSaldoConciliado).toBe(2200)
    expect(r.diferencaSaldo).toBe(0)
  })
})
