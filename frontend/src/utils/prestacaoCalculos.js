/**
 * Utilitários de regras de negócio e cálculos do módulo de prestação de contas.
 * Utilitários de regras de negócio e cálculos do módulo de prestação de contas.
 */

export function calcularJurosMulta(valorPago, cotaBase) {
  const pago = Number(valorPago) || 0
  const cota = Number(cotaBase) || 0
  if (pago > cota) {
    return Number((pago - cota).toFixed(2))
  }
  return 0
}

export function formatarObservacaoDiferenca(_saldoMes, _totalSaldoBancario, _valorCotaPadrao, _mesProx, _dataProx) {
  // Temporariamente desabilitado até a revisão da regra de cálculo da diferença
  return ""
}

const TIPOS_ANTECIPACAO = new Set(["ALUGUEL_VAGA_ANTECIPADA", "COTA_ANTECIPADA"])

/**
 * Helper de pré-visualização. Totais persistidos têm como fonte oficial o backend (Decimal).
 */
export function calcularTotaisPrestacao({
  cotas = [], receitasExtras = [], despesas = [], saldoAnteriorCC = 0,
  saldoAnteriorAplicacao = 0, saldoAnteriorPorquinho = 0, totalSaldoBancario = 0,
  valorCotaPadrao = 0, mesProx = "", dataProx = "",
}) {
  const cents = (v) => Math.round(Number(v || 0) * 100)
  const totalCotas = cotas.reduce((sum, c) => {
    if (!c.data_pagamento || Boolean(c.isento)) return sum
    const base = (c.cota !== null && c.cota !== undefined && c.cota !== "") ? c.cota : c.valor_titulo
    return sum + cents(base)
  }, 0)
  const totalExtras = receitasExtras
    .filter(e => !TIPOS_ANTECIPACAO.has(e.tipo))
    .reduce((sum, e) => sum + cents(e.valor), 0)
  const aluguelVagaAntecipada = receitasExtras
    .filter(e => e.tipo === "ALUGUEL_VAGA_ANTECIPADA")
    .reduce((sum, e) => sum + cents(e.valor), 0)
  const cotasAntecipadas = receitasExtras
    .filter(e => e.tipo === "COTA_ANTECIPADA")
    .reduce((sum, e) => sum + cents(e.valor), 0)
  const totalAntecipacoes = aluguelVagaAntecipada + cotasAntecipadas
  const fixas = despesas.filter(d => d.tipo === "FIXA").reduce((sum, d) => sum + cents(d.valor), 0)
  const variaveis = despesas.filter(d => d.tipo === "VARIAVEL").reduce((sum, d) => sum + cents(d.valor), 0)
  const anterior = cents(saldoAnteriorCC) + cents(saldoAnteriorAplicacao) + cents(saldoAnteriorPorquinho)
  const receitas = totalCotas + totalExtras
  const despesasTotal = fixas + variaveis
  const subtotal = anterior + receitas
  const saldoMes = subtotal - despesasTotal
  const totalSaldoConciliado = saldoMes + totalAntecipacoes
  const bancario = cents(totalSaldoBancario)
  const observacaoDiferenca = formatarObservacaoDiferenca(totalSaldoConciliado / 100, bancario / 100, valorCotaPadrao, mesProx, dataProx)
  return {
    totalCotasRegulares: totalCotas / 100,
    totalReceitasExtras: totalExtras / 100,
    totalReceitas: receitas / 100,
    totalDespesasFixas: fixas / 100,
    totalDespesasVariaveis: variaveis / 100,
    totalDespesas: despesasTotal / 100,
    saldoAnteriorTotal: anterior / 100,
    subtotal: subtotal / 100,
    saldoMes: saldoMes / 100,
    totalAluguelVagaAntecipada: aluguelVagaAntecipada / 100,
    totalCotasAntecipadas: cotasAntecipadas / 100,
    totalAntecipacoes: totalAntecipacoes / 100,
    totalSaldoConciliado: totalSaldoConciliado / 100,
    totalSaldoBancario: bancario / 100,
    diferencaSaldo: (totalSaldoConciliado - bancario) / 100,
    observacaoDiferenca,
  }
}