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

/**
 * Helper de pr?-visualiza??o. Totais persistidos t?m como fonte oficial o backend (Decimal).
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
  const totalExtras = receitasExtras.reduce((sum, e) => sum + cents(e.valor), 0)
  const fixas = despesas.filter(d => d.tipo === "FIXA").reduce((sum, d) => sum + cents(d.valor), 0)
  const variaveis = despesas.filter(d => d.tipo === "VARIAVEL").reduce((sum, d) => sum + cents(d.valor), 0)
  const anterior = cents(saldoAnteriorCC) + cents(saldoAnteriorAplicacao) + cents(saldoAnteriorPorquinho)
  const receitas = totalCotas + totalExtras
  const despesasTotal = fixas + variaveis
  const subtotal = anterior + receitas
  const saldoMes = subtotal - despesasTotal
  const bancario = cents(totalSaldoBancario)
  const observacaoDiferenca = formatarObservacaoDiferenca(saldoMes / 100, bancario / 100, valorCotaPadrao, mesProx, dataProx)
  return {
    totalCotasRegulares: totalCotas / 100, totalReceitasExtras: totalExtras / 100, totalReceitas: receitas / 100,
    totalDespesasFixas: fixas / 100, totalDespesasVariaveis: variaveis / 100, totalDespesas: despesasTotal / 100,
    saldoAnteriorTotal: anterior / 100, subtotal: subtotal / 100, saldoMes: saldoMes / 100,
    totalSaldoBancario: bancario / 100, diferencaSaldo: (saldoMes - bancario) / 100, observacaoDiferenca,
  }
}