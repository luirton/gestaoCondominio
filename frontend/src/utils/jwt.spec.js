import { afterEach, describe, expect, it, vi } from "vitest"
import { decodeJwtPayload, getJwtExpMs, isJwtExpired, shouldAdoptAccessToken } from "./jwt"

function toBase64Url(value, { padded = false } = {}) {
  const json = typeof value === "string" ? value : JSON.stringify(value)
  let encoded = Buffer.from(json, "utf8").toString("base64").replace(/\+/g, "-").replace(/\//g, "_")
  if (!padded) encoded = encoded.replace(/=+$/, "")
  return encoded
}

function createJwt(payload, header = { alg: "HS256", typ: "JWT" }) {
  return `${toBase64Url(header)}.${toBase64Url(payload)}.${toBase64Url("signature")}`
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe("decodeJwtPayload", () => {
  it("decodifica o payload de um JWT base64url", () => {
    const payload = { sub: "usuario-123", exp: 1700000000, roles: ["SINDICO"], ativo: true }
    const token = createJwt(payload)

    expect(decodeJwtPayload(token)).toEqual(payload)
  })

  it("suporta os caracteres base64url - e _ e UTF-8 no payload", () => {
    const payload = { exp: 1700000000, x: "?😀", nome: "João" }
    const token = createJwt(payload)
    const segment = token.split(".")[1]

    expect(segment).toMatch(/[-_]/)
    expect(decodeJwtPayload(token)).toEqual(payload)
  })

  it("aceita payload base64url com padding =", () => {
    const payload = { exp: 1700000000, sub: "a" }
    const paddedSegment = toBase64Url(payload, { padded: true })
    expect(paddedSegment.endsWith("=")).toBe(true)

    const token = `${toBase64Url({ alg: "HS256", typ: "JWT" })}.${paddedSegment}.${toBase64Url("sig")}`
    expect(decodeJwtPayload(token)).toEqual(payload)
  })

  it("retorna null para entradas que não são strings", () => {
    expect(decodeJwtPayload(null)).toBeNull()
    expect(decodeJwtPayload(undefined)).toBeNull()
    expect(decodeJwtPayload(123)).toBeNull()
    expect(decodeJwtPayload({})).toBeNull()
  })

  it("retorna null para tokens sem exatamente 3 segmentos", () => {
    const payload = toBase64Url({ exp: 1700000000 })
    const header = toBase64Url({ alg: "HS256" })

    expect(decodeJwtPayload("")).toBeNull()
    expect(decodeJwtPayload("token-de-teste")).toBeNull()
    expect(decodeJwtPayload(`${header}.${payload}`)).toBeNull()
    expect(decodeJwtPayload(`${header}.${payload}.sig.extra`)).toBeNull()
    expect(decodeJwtPayload(`.${payload}.sig`)).toBeNull()
    expect(decodeJwtPayload(`${header}..sig`)).toBeNull()
    expect(decodeJwtPayload(`${header}.${payload}.`)).toBeNull()
  })

  it("retorna null para segmentos com caracteres inválidos", () => {
    const payload = toBase64Url({ exp: 1700000000 })
    expect(decodeJwtPayload(`he@der.${payload}.sig`)).toBeNull()
    expect(decodeJwtPayload(`header.${payload}.si g`)).toBeNull()
    expect(decodeJwtPayload(`header.${payload}.sig*`)).toBeNull()
  })

  it("retorna null para payload que não é JSON ou não é objeto", () => {
    const header = toBase64Url({ alg: "HS256" })
    const comPayload = (raw) => `${header}.${toBase64Url(raw)}.sig`

    expect(decodeJwtPayload(comPayload("isto-nao-e-json"))).toBeNull()
    expect(decodeJwtPayload(comPayload("[1,2,3]"))).toBeNull()
    expect(decodeJwtPayload(comPayload('"texto"'))).toBeNull()
    expect(decodeJwtPayload(comPayload("123"))).toBeNull()
    expect(decodeJwtPayload(comPayload("null"))).toBeNull()
  })
})

describe("getJwtExpMs", () => {
  it("retorna payload.exp multiplicado por 1000", () => {
    expect(getJwtExpMs(createJwt({ exp: 1700000000 }))).toBe(1700000000000)
    expect(getJwtExpMs(createJwt({ exp: 0 }))).toBe(0)
    expect(getJwtExpMs(createJwt({ exp: 1700000000.5 }))).toBe(1700000000500)
  })

  it("funciona com payload base64url padding", () => {
    const payload = { exp: 1700000000, sub: "a" }
    const paddedSegment = toBase64Url(payload, { padded: true })
    const token = `${toBase64Url({ alg: "HS256" })}.${paddedSegment}.${toBase64Url("sig")}`

    expect(paddedSegment.endsWith("=")).toBe(true)
    expect(getJwtExpMs(token)).toBe(1700000000000)
  })

  it("retorna null sem exp numérico", () => {
    expect(getJwtExpMs(createJwt({ sub: "sem-exp" }))).toBeNull()
    expect(getJwtExpMs(createJwt({ exp: "1700000000" }))).toBeNull()
    expect(getJwtExpMs(createJwt({ exp: null }))).toBeNull()
    expect(getJwtExpMs(createJwt({ exp: true }))).toBeNull()
    expect(getJwtExpMs(createJwt({ exp: [1700000000] }))).toBeNull()
    expect(getJwtExpMs(createJwt('{"exp":1e308}'))).toBeNull()
  })

  it("retorna null para tokens que não são JWT estruturado", () => {
    expect(getJwtExpMs(null)).toBeNull()
    expect(getJwtExpMs(undefined)).toBeNull()
    expect(getJwtExpMs("token-de-teste")).toBeNull()
    expect(getJwtExpMs("a.b")).toBeNull()
    expect(getJwtExpMs("a.b.c.d")).toBeNull()
  })
})

describe("isJwtExpired", () => {
  const NOW_MS = 1_700_000_000_000
  const NOW_SECONDS = NOW_MS / 1000

  it("trata token ausente ou vazio como expirado", () => {
    expect(isJwtExpired(null)).toBe(true)
    expect(isJwtExpired(undefined)).toBe(true)
    expect(isJwtExpired("")).toBe(true)
  })

  it("mantém compatibilidade com tokens mock não-JWT retornando false", () => {
    expect(isJwtExpired("token-de-teste")).toBe(false)
    expect(isJwtExpired("refresh-antigo")).toBe(false)
    expect(isJwtExpired(createJwt({ sub: "sem-exp" }))).toBe(false)
    expect(isJwtExpired(createJwt({ exp: "1700000000" }))).toBe(false)
  })

  it("retorna true quando exp é menor ou igual ao instante atual", () => {
    vi.spyOn(Date, "now").mockReturnValue(NOW_MS)

    expect(isJwtExpired(createJwt({ exp: NOW_SECONDS - 1 }))).toBe(true)
    expect(isJwtExpired(createJwt({ exp: NOW_SECONDS }))).toBe(true)
    expect(isJwtExpired(createJwt({ exp: NOW_SECONDS + 1 }))).toBe(false)
  })

  it("aplica skewSeconds na comparação", () => {
    vi.spyOn(Date, "now").mockReturnValue(NOW_MS)

    const expiraEm30s = createJwt({ exp: NOW_SECONDS + 30 })

    expect(isJwtExpired(expiraEm30s)).toBe(false)
    expect(isJwtExpired(expiraEm30s, 10)).toBe(false)
    expect(isJwtExpired(expiraEm30s, 30)).toBe(true)
    expect(isJwtExpired(expiraEm30s, 60)).toBe(true)
    expect(isJwtExpired(createJwt({ exp: NOW_SECONDS - 1 }), -5)).toBe(false)
  })
})

describe("shouldAdoptAccessToken", () => {
  it("rejeita candidato ausente, vazio ou não string", () => {
    const valido = createJwt({ exp: 200 })

    expect(shouldAdoptAccessToken(null, null)).toBe(false)
    expect(shouldAdoptAccessToken(null, undefined)).toBe(false)
    expect(shouldAdoptAccessToken(null, "")).toBe(false)
    expect(shouldAdoptAccessToken(valido, null)).toBe(false)
    expect(shouldAdoptAccessToken(valido, 123)).toBe(false)
    expect(shouldAdoptAccessToken(valido, {})).toBe(false)
    expect(shouldAdoptAccessToken(valido, [])).toBe(false)
  })

  it("aceita candidato quando não há token atual", () => {
    const candidato = createJwt({ exp: 200 })

    expect(shouldAdoptAccessToken(null, candidato)).toBe(true)
    expect(shouldAdoptAccessToken(undefined, candidato)).toBe(true)
    expect(shouldAdoptAccessToken("", candidato)).toBe(true)
    expect(shouldAdoptAccessToken(null, "access-novo")).toBe(true)
  })

  it("aceita candidato quando algum dos tokens não tem exp legível (legado)", () => {
    const jwt = createJwt({ exp: 100 })

    expect(shouldAdoptAccessToken("access-antigo", "access-novo")).toBe(true)
    expect(shouldAdoptAccessToken("access-antigo", jwt)).toBe(true)
    expect(shouldAdoptAccessToken(jwt, "access-novo")).toBe(true)
  })

  it("aceita somente candidato com exp estritamente maior entre JWTs", () => {
    const atual = createJwt({ exp: 100 })
    const maior = createJwt({ exp: 200 })
    const menor = createJwt({ exp: 50 })
    const igual = createJwt({ exp: 100 })

    expect(shouldAdoptAccessToken(atual, maior)).toBe(true)
    expect(shouldAdoptAccessToken(atual, menor)).toBe(false)
    expect(shouldAdoptAccessToken(atual, igual)).toBe(false)
    expect(shouldAdoptAccessToken(maior, atual)).toBe(false)
  })
})
