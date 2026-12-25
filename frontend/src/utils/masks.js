/**
 * Utilitários de máscaras para inputs do formulário
 */

export function maskCPF(value) {
  if (!value) return ""
  const digits = value.replace(/\D/g, "").slice(0, 11)
  if (digits.length <= 3) return digits
  if (digits.length <= 6) return `${digits.slice(0, 3)}.${digits.slice(3)}`
  if (digits.length <= 9) return `${digits.slice(0, 3)}.${digits.slice(3, 6)}.${digits.slice(6)}`
  return `${digits.slice(0, 3)}.${digits.slice(3, 6)}.${digits.slice(6, 9)}-${digits.slice(9, 11)}`
}

export function maskCNPJ(value) {
  if (!value) return ""
  const digits = value.replace(/\D/g, "").slice(0, 14)
  if (digits.length <= 2) return digits
  if (digits.length <= 5) return `${digits.slice(0, 2)}.${digits.slice(2)}`
  if (digits.length <= 8) return `${digits.slice(0, 2)}.${digits.slice(2, 5)}.${digits.slice(5)}`
  if (digits.length <= 12) return `${digits.slice(0, 2)}.${digits.slice(2, 5)}.${digits.slice(5, 8)}/${digits.slice(8)}`
  return `${digits.slice(0, 2)}.${digits.slice(2, 5)}.${digits.slice(5, 8)}/${digits.slice(8, 12)}-${digits.slice(12, 14)}`
}

export function maskPhone(value) {
  if (!value) return ""
  const digits = value.replace(/\D/g, "").slice(0, 11)
  if (digits.length <= 2) return digits.length ? `(${digits}` : ""
  if (digits.length <= 6) return `(${digits.slice(0, 2)}) ${digits.slice(2)}`
  if (digits.length <= 10) {
    return `(${digits.slice(0, 2)}) ${digits.slice(2, 6)}-${digits.slice(6)}`
  }
  return `(${digits.slice(0, 2)}) ${digits.slice(2, 7)}-${digits.slice(7, 11)}`
}

export function maskCEP(value) {
  if (!value) return ""
  const digits = value.replace(/\D/g, "").slice(0, 8)
  if (digits.length <= 5) return digits
  return `${digits.slice(0, 5)}-${digits.slice(5, 8)}`
}

export function unmask(value) {
  return value ? value.replace(/\D/g, "") : ""
}

function normalizeMaxDigits(maxDigits) {
  if (typeof maxDigits !== "number" || !Number.isFinite(maxDigits) || maxDigits <= 0) {
    return 14
  }
  return Math.min(Math.floor(maxDigits), 15)
}

function maxCentsForDigits(maxDigits) {
  return Number("9".repeat(normalizeMaxDigits(maxDigits)))
}

function clampCents(cents, maxDigits) {
  const maxCents = maxCentsForDigits(maxDigits)
  if (!Number.isFinite(cents)) return maxCents
  if (cents <= 0) return 0
  return Math.min(Math.round(cents), maxCents)
}

/**
 * Formata um valor monetário no padrão pt-BR, sem o prefixo "R$".
 * @param {number|string|null|undefined} value
 * @param {{ allowNegative?: boolean, nullable?: boolean }} [options]
 * @returns {string}
 */
export function formatCurrencyInput(value, { allowNegative = false, nullable = false } = {}) {
  if (value === null || value === undefined || value === "") {
    return nullable ? "" : "0,00"
  }

  const parsed = parseCurrencyInput(value, { allowNegative, nullable })
  if (parsed === null) return ""

  const cents = Math.round(Math.abs(parsed) * 100)
  const isNegative = parsed < 0 && cents > 0
  const integerPart = Math.floor(cents / 100)
  const decimalPart = String(cents % 100).padStart(2, "0")
  const grouped = String(integerPart).replace(/\B(?=(\d{3})+(?!\d))/g, ".")

  return `${isNegative ? "-" : ""}${grouped},${decimalPart}`
}

/**
 * Interpreta a digitação incremental de moeda (estilo caixa eletrônico):
 * os dígitos são preenchidos da direita para a esquerda, sendo os 2 últimos centavos.
 * @param {string|number|null|undefined} rawValue
 * @param {{ allowNegative?: boolean, nullable?: boolean, maxDigits?: number }} [options]
 * @returns {number|null}
 */
export function parseCurrencyDigits(rawValue, { allowNegative = false, nullable = false, maxDigits = 14 } = {}) {
  const safeMaxDigits = normalizeMaxDigits(maxDigits)
  const text = rawValue === null || rawValue === undefined ? "" : String(rawValue)
  const negative = allowNegative === true && text.includes("-")
  const digits = text.replace(/\D/g, "").slice(0, safeMaxDigits)

  if (!digits) return nullable ? null : 0

  const cents = clampCents(Number(digits), safeMaxDigits)
  if (cents === 0) return 0

  const value = cents / 100
  return negative ? -value : value
}

/**
 * Interpreta valores monetários completos (colagem, valores iniciais da API/props).
 * Aceita formatos como "1.234,56", "1,234.56", "380,5", "380.50", "1.200" e "R$ 380".
 * @param {number|string|null|undefined} rawValue
 * @param {{ allowNegative?: boolean, nullable?: boolean, maxDigits?: number }} [options]
 * @returns {number|null}
 */
export function parseCurrencyInput(rawValue, { allowNegative = false, nullable = false, maxDigits = 14 } = {}) {
  const safeMaxDigits = normalizeMaxDigits(maxDigits)

  if (typeof rawValue === "number") {
    if (!Number.isFinite(rawValue)) return nullable ? null : 0
    const roundedCents = Math.round((Math.abs(rawValue) + Number.EPSILON) * 100)
    const cents = clampCents(roundedCents, safeMaxDigits)
    if (cents === 0) return 0
    const value = cents / 100
    return allowNegative && rawValue < 0 ? -value : value
  }

  if (rawValue === null || rawValue === undefined) return nullable ? null : 0

  const cleaned = String(rawValue)
    .replace(/R\$/gi, "")
    .replace(/[^\d.,-]/g, "")

  if (!/\d/.test(cleaned)) return nullable ? null : 0

  const negative = allowNegative === true && cleaned.includes("-")
  const numeric = cleaned.replace(/-/g, "")
  const lastComma = numeric.lastIndexOf(",")
  const lastDot = numeric.lastIndexOf(".")
  const hasComma = lastComma !== -1
  const hasDot = lastDot !== -1

  let decimalSep = null
  if (hasComma && hasDot) {
    decimalSep = lastComma > lastDot ? "," : "."
  } else if (hasComma) {
    decimalSep = ","
  } else if (hasDot) {
    const onlyOneDot = numeric.indexOf(".") === lastDot
    if (onlyOneDot && /\.\d{1,2}$/.test(numeric)) decimalSep = "."
  }

  let integerRaw = numeric
  let fractionRaw = ""
  if (decimalSep) {
    const index = numeric.lastIndexOf(decimalSep)
    integerRaw = numeric.slice(0, index)
    fractionRaw = numeric.slice(index + 1)
  }

  const integerDigits = integerRaw.replace(/\D/g, "").replace(/^0+(?=\d)/, "")
  const fractionDigits = fractionRaw.replace(/\D/g, "")
  const centsDigits = (integerDigits || "0") + `${fractionDigits}00`.slice(0, 2)

  let cents = Number(centsDigits)
  if (fractionDigits.length > 2 && Number(fractionDigits[2]) >= 5) cents += 1
  cents = clampCents(cents, safeMaxDigits)
  if (cents === 0) return 0

  const value = cents / 100
  return negative ? -value : value
}
