import { describe, expect, it } from "vitest"
import {
  formatCurrencyInput,
  maskCEP,
  maskCNPJ,
  maskCPF,
  maskPhone,
  parseCurrencyDigits,
  parseCurrencyInput,
  unmask,
} from "./masks"

describe("máscaras existentes", () => {
  it("formata CPF", () => {
    expect(maskCPF("12345678901")).toBe("123.456.789-01")
    expect(maskCPF("123")).toBe("123")
    expect(maskCPF("")).toBe("")
    expect(maskCPF(null)).toBe("")
  })

  it("formata CNPJ", () => {
    expect(maskCNPJ("12345678000199")).toBe("12.345.678/0001-99")
    expect(maskCNPJ("12345")).toBe("12.345")
    expect(maskCNPJ("")).toBe("")
  })

  it("formata telefone", () => {
    expect(maskPhone("11987654321")).toBe("(11) 98765-4321")
    expect(maskPhone("1133334444")).toBe("(11) 3333-4444")
    expect(maskPhone("")).toBe("")
  })

  it("formata CEP", () => {
    expect(maskCEP("01001000")).toBe("01001-000")
    expect(maskCEP("010")).toBe("010")
    expect(maskCEP("")).toBe("")
  })

  it("remove a máscara", () => {
    expect(unmask("123.456.789-01")).toBe("12345678901")
    expect(unmask("(11) 98765-4321")).toBe("11987654321")
    expect(unmask(null)).toBe("")
  })
})

describe("parseCurrencyDigits (digitação incremental)", () => {
  it("preenche os dígitos da direita para a esquerda", () => {
    expect(parseCurrencyDigits("1")).toBe(0.01)
    expect(parseCurrencyDigits("15")).toBe(0.15)
    expect(parseCurrencyDigits("150")).toBe(1.5)
    expect(parseCurrencyDigits("1500")).toBe(15)
    expect(parseCurrencyDigits("15000")).toBe(150)
    expect(parseCurrencyDigits("123456")).toBe(1234.56)
  })

  it("ignora caracteres não numéricos da máscara", () => {
    expect(parseCurrencyDigits("0,01")).toBe(0.01)
    expect(parseCurrencyDigits("R$ 1.234,56")).toBe(1234.56)
    expect(parseCurrencyDigits("150,00")).toBe(150)
  })

  it("retorna 0 (ou null quando nullable) sem dígitos", () => {
    expect(parseCurrencyDigits("")).toBe(0)
    expect(parseCurrencyDigits(null)).toBe(0)
    expect(parseCurrencyDigits(undefined)).toBe(0)
    expect(parseCurrencyDigits("abc")).toBe(0)
    expect(parseCurrencyDigits("", { nullable: true })).toBeNull()
    expect(parseCurrencyDigits(null, { nullable: true })).toBeNull()
    expect(parseCurrencyDigits("abc", { nullable: true })).toBeNull()
  })

  it("mantém 0 numérico (não null) quando há dígito zero", () => {
    expect(parseCurrencyDigits("0")).toBe(0)
    expect(parseCurrencyDigits("0", { nullable: true })).toBe(0)
    expect(parseCurrencyDigits("000", { nullable: true })).toBe(0)
  })

  it("respeita allowNegative e evita -0", () => {
    expect(parseCurrencyDigits("-50,25", { allowNegative: true })).toBe(-50.25)
    expect(parseCurrencyDigits("-1", { allowNegative: true })).toBe(-0.01)
    expect(parseCurrencyDigits("-50,25")).toBe(50.25)
    expect(parseCurrencyDigits("50,25", { allowNegative: true })).toBe(50.25)

    const zeroNegativo = parseCurrencyDigits("-", { allowNegative: true })
    expect(zeroNegativo).toBe(0)
    expect(Object.is(zeroNegativo, -0)).toBe(false)

    const zerosNegativos = parseCurrencyDigits("-0", { allowNegative: true })
    expect(Object.is(zerosNegativos, -0)).toBe(false)
  })

  it("limita a quantidade de dígitos a maxDigits", () => {
    expect(parseCurrencyDigits("99999999999999")).toBe(999999999999.99)
    expect(parseCurrencyDigits("1234567890123456")).toBe(123456789012.34)
    expect(parseCurrencyDigits("1234567890123456", { allowNegative: true })).toBe(123456789012.34)
    expect(parseCurrencyDigits("12345", { maxDigits: 3 })).toBe(1.23)
    expect(parseCurrencyDigits("99999", { maxDigits: 4 })).toBe(99.99)
    expect(parseCurrencyDigits("1", { maxDigits: 2 })).toBe(0.01)
    expect(parseCurrencyDigits("999999999999999", { maxDigits: 15 })).toBe(9999999999999.99)
    expect(parseCurrencyDigits("99999999999999999999", { maxDigits: 300 })).toBe(9999999999999.99)
    expect(parseCurrencyDigits("12345678901234567890", { maxDigits: 20 })).toBe(1234567890123.45)
  })
})

describe("parseCurrencyInput (valores completos e colagem)", () => {
  it("interpreta números com arredondamento de 2 casas", () => {
    expect(parseCurrencyInput(1234.5)).toBe(1234.5)
    expect(parseCurrencyInput(1234.567)).toBe(1234.57)
    expect(parseCurrencyInput(0.005)).toBe(0.01)
    expect(parseCurrencyInput(0.004)).toBe(0)
    expect(parseCurrencyInput(0)).toBe(0)
  })

  it("trata números inválidos conforme nullable", () => {
    expect(parseCurrencyInput(Number.NaN)).toBe(0)
    expect(parseCurrencyInput(Number.POSITIVE_INFINITY)).toBe(0)
    expect(parseCurrencyInput(Number.NaN, { nullable: true })).toBeNull()
    expect(parseCurrencyInput(Number.POSITIVE_INFINITY, { nullable: true })).toBeNull()
  })

  it("aplica sinal negativo apenas com allowNegative e evita -0", () => {
    expect(parseCurrencyInput(-50.25)).toBe(50.25)
    expect(parseCurrencyInput(-50.25, { allowNegative: true })).toBe(-50.25)
    expect(parseCurrencyInput(-0.004, { allowNegative: true })).toBe(0)
    expect(Object.is(parseCurrencyInput(-0.004, { allowNegative: true }), -0)).toBe(false)
    expect(Object.is(parseCurrencyInput(-0, { allowNegative: true }), -0)).toBe(false)
  })

  it("retorna 0 (ou null quando nullable) para entradas vazias ou sem dígitos", () => {
    expect(parseCurrencyInput("")).toBe(0)
    expect(parseCurrencyInput(null)).toBe(0)
    expect(parseCurrencyInput(undefined)).toBe(0)
    expect(parseCurrencyInput("abc")).toBe(0)
    expect(parseCurrencyInput("-")).toBe(0)

    expect(parseCurrencyInput("", { nullable: true })).toBeNull()
    expect(parseCurrencyInput(null, { nullable: true })).toBeNull()
    expect(parseCurrencyInput(undefined, { nullable: true })).toBeNull()
    expect(parseCurrencyInput("abc", { nullable: true })).toBeNull()
    expect(parseCurrencyInput("-", { nullable: true })).toBeNull()
  })

  it("resolve vírgula e ponto no padrão pt-BR e en-US", () => {
    expect(parseCurrencyInput("1.234,56")).toBe(1234.56)
    expect(parseCurrencyInput("1,234.56")).toBe(1234.56)
    expect(parseCurrencyInput("1,234,567.89")).toBe(1234567.89)
    expect(parseCurrencyInput("1.234.567,89")).toBe(1234567.89)
    expect(parseCurrencyInput("1234,56")).toBe(1234.56)
    expect(parseCurrencyInput("380,5")).toBe(380.5)
    expect(parseCurrencyInput(",50")).toBe(0.5)
    expect(parseCurrencyInput("000123,45")).toBe(123.45)
  })

  it("trata ponto único como decimal somente com 1 ou 2 dígitos finais", () => {
    expect(parseCurrencyInput("380.50")).toBe(380.5)
    expect(parseCurrencyInput("380.5")).toBe(380.5)
    expect(parseCurrencyInput("1234.56")).toBe(1234.56)
    expect(parseCurrencyInput("1.200")).toBe(1200)
    expect(parseCurrencyInput("1.000.000")).toBe(1000000)
    expect(parseCurrencyInput("12.34")).toBe(12.34)
    expect(parseCurrencyInput("1.234")).toBe(1234)
  })

  it("interpreta apenas dígitos como reais inteiros", () => {
    expect(parseCurrencyInput("380")).toBe(380)
    expect(parseCurrencyInput("150")).toBe(150)
    expect(parseCurrencyInput("R$ 380")).toBe(380)
    expect(parseCurrencyInput("R$380,00")).toBe(380)
    expect(parseCurrencyInput("  R$ 1.234,56  ")).toBe(1234.56)
  })

  it("arredonda casas decimais extras", () => {
    expect(parseCurrencyInput("10,019")).toBe(10.02)
    expect(parseCurrencyInput("10,014")).toBe(10.01)
    expect(parseCurrencyInput("10,015")).toBe(10.02)
    expect(parseCurrencyInput("1.234,567")).toBe(1234.57)
    expect(parseCurrencyInput("1,234.567")).toBe(1234.57)
  })

  it("aplica allowNegative em strings", () => {
    expect(parseCurrencyInput("-50,25", { allowNegative: true })).toBe(-50.25)
    expect(parseCurrencyInput("-50,25")).toBe(50.25)
    expect(parseCurrencyInput("R$ -1.250,50", { allowNegative: true })).toBe(-1250.5)
    expect(parseCurrencyInput("R$ -1.250,50")).toBe(1250.5)
    expect(Object.is(parseCurrencyInput("-0,00", { allowNegative: true }), -0)).toBe(false)
  })

  it("limita ao teto de maxDigits", () => {
    expect(parseCurrencyInput("999999999999.99")).toBe(999999999999.99)
    expect(parseCurrencyInput("9999999999999,99")).toBe(999999999999.99)
    expect(parseCurrencyInput(1e15)).toBe(999999999999.99)
    expect(parseCurrencyInput("1234,56", { maxDigits: 4 })).toBe(99.99)
    expect(parseCurrencyInput("123.45", { maxDigits: 4 })).toBe(99.99)
    expect(parseCurrencyInput("12,34", { maxDigits: 4 })).toBe(12.34)
    expect(parseCurrencyInput("9999999999999,99", { maxDigits: 15 })).toBe(9999999999999.99)
    expect(parseCurrencyInput("99999999999999999,99", { maxDigits: 300 })).toBe(9999999999999.99)
    expect(parseCurrencyInput(Number.MAX_SAFE_INTEGER, { maxDigits: 300 })).toBe(9999999999999.99)
  })
})

describe("formatCurrencyInput", () => {
  it("formata em pt-BR sem o prefixo R$", () => {
    expect(formatCurrencyInput(1234.5)).toBe("1.234,50")
    expect(formatCurrencyInput(0)).toBe("0,00")
    expect(formatCurrencyInput(1234567.89)).toBe("1.234.567,89")
    expect(formatCurrencyInput("1234,5")).toBe("1.234,50")
    expect(formatCurrencyInput("R$ 380,00")).toBe("380,00")
    expect(formatCurrencyInput("1.234,56")).toBe("1.234,56")
    expect(formatCurrencyInput("1,234.56")).toBe("1.234,56")
    expect(formatCurrencyInput(1234.567)).toBe("1.234,57")
  })

  it("retorna 0,00 para vazio quando não nullable e string vazia quando nullable", () => {
    expect(formatCurrencyInput(null)).toBe("0,00")
    expect(formatCurrencyInput(undefined)).toBe("0,00")
    expect(formatCurrencyInput("")).toBe("0,00")
    expect(formatCurrencyInput(null, { nullable: true })).toBe("")
    expect(formatCurrencyInput(undefined, { nullable: true })).toBe("")
    expect(formatCurrencyInput("", { nullable: true })).toBe("")
    expect(formatCurrencyInput("abc", { nullable: true })).toBe("")
  })

  it("lida com valores inválidos e negativos", () => {
    expect(formatCurrencyInput(Number.NaN)).toBe("0,00")
    expect(formatCurrencyInput(Number.NaN, { nullable: true })).toBe("")
    expect(formatCurrencyInput(Number.POSITIVE_INFINITY)).toBe("0,00")
    expect(formatCurrencyInput(-50.25)).toBe("50,25")
    expect(formatCurrencyInput(-50.25, { allowNegative: true })).toBe("-50,25")
    expect(formatCurrencyInput("-50,25", { allowNegative: true })).toBe("-50,25")
    expect(formatCurrencyInput(-0.001, { allowNegative: true })).toBe("0,00")
  })

  it("respeita o teto de dígitos", () => {
    expect(formatCurrencyInput(999999999999.99)).toBe("999.999.999.999,99")
    expect(formatCurrencyInput("9999999999999.99")).toBe("999.999.999.999,99")
  })
})
