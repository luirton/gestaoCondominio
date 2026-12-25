/**
 * Utilitários para leitura e expiração de tokens JWT (access/refresh).
 * Tokens fora do formato JWT (ex.: strings fixas em testes legados) são tratados
 * como não expirados para preservar compatibilidade.
 */

const BASE64URL_SEGMENT = /^[A-Za-z0-9_-]+={0,2}$/

function decodeBase64UrlToString(segment) {
  const normalized = segment.replace(/-/g, "+").replace(/_/g, "/").replace(/=+$/, "")
  const padded = normalized + "=".repeat((4 - (normalized.length % 4)) % 4)

  if (typeof atob === "function") {
    const binary = atob(padded)
    try {
      return decodeURIComponent(
        Array.from(binary, (char) => `%${char.charCodeAt(0).toString(16).padStart(2, "0")}`).join(""),
      )
    } catch {
      return binary
    }
  }

  if (typeof Buffer !== "undefined") {
    return Buffer.from(padded, "base64").toString("utf-8")
  }

  return null
}

/**
 * Decodifica o payload (2º segmento base64url) de um JWT.
 * @param {string} token
 * @returns {Record<string, unknown> | null}
 */
export function decodeJwtPayload(token) {
  if (typeof token !== "string") return null

  const segments = token.split(".")
  if (segments.length !== 3) return null
  if (!segments.every((segment) => BASE64URL_SEGMENT.test(segment))) return null

  try {
    const decoded = decodeBase64UrlToString(segments[1])
    if (typeof decoded !== "string") return null

    const payload = JSON.parse(decoded)
    if (!payload || typeof payload !== "object" || Array.isArray(payload)) return null
    return payload
  } catch {
    return null
  }
}

/**
 * Retorna a expiração do JWT em milissegundos (payload.exp * 1000) ou null
 * quando o token não é um JWT estruturado ou não possui exp numérico.
 * @param {string} token
 * @returns {number | null}
 */
export function getJwtExpMs(token) {
  const payload = decodeJwtPayload(token)
  if (!payload) return null

  const exp = payload.exp
  if (typeof exp !== "number" || !Number.isFinite(exp)) return null

  const expMs = exp * 1000
  return Number.isFinite(expMs) ? expMs : null
}

/**
 * Informa se o token deve ser considerado expirado.
 * Tokens sem exp numérico legível (ex.: mocks legados) retornam false.
 * @param {string} token
 * @param {number} [skewSeconds]
 * @returns {boolean}
 */
export function isJwtExpired(token, skewSeconds = 0) {
  if (!token) return true

  const expMs = getJwtExpMs(token)
  if (expMs === null) return false

  const skewMs = (Number.isFinite(skewSeconds) ? skewSeconds : 0) * 1000
  return expMs <= Date.now() + skewMs
}

/**
 * Decide se um novo access token recebido deve substituir o atual.
 * Quando ambos têm exp legível, nunca aceita um token com exp menor ou igual,
 * evitando rebaixamento por respostas concorrentes fora de ordem.
 * @param {string | null | undefined} currentToken
 * @param {string | null | undefined} candidateToken
 * @returns {boolean}
 */
export function shouldAdoptAccessToken(currentToken, candidateToken) {
  if (!candidateToken || typeof candidateToken !== "string") return false
  if (!currentToken) return true

  const currentExp = getJwtExpMs(currentToken)
  const candidateExp = getJwtExpMs(candidateToken)
  if (currentExp === null || candidateExp === null) return true

  return candidateExp > currentExp
}
