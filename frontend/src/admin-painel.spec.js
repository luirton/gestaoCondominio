import { readFileSync } from "node:fs"
import { fileURLToPath } from "node:url"
import { describe, expect, it } from "vitest"
import { compile } from "@vue/compiler-dom"

const htmlPath = fileURLToPath(new URL("../../admin-painel/index.html", import.meta.url))
const html = readFileSync(htmlPath, "utf8")

function countMatches(source, pattern) {
  return [...source.matchAll(pattern)].length
}

function extractAppTemplate(source) {
  const inlineScriptIndex = source.indexOf("<script>")
  const beforeInlineScript =
    inlineScriptIndex === -1 ? source : source.slice(0, inlineScriptIndex)
  const openTag = beforeInlineScript.match(/<div\b[^>]*\bid="app"[^>]*>/)
  if (!openTag) return null
  const start = openTag.index + openTag[0].length
  const end = beforeInlineScript.lastIndexOf("</div>")
  if (end <= start) return null
  return beforeInlineScript.slice(start, end)
}

function extractInlineScript(source) {
  const match = source.match(/<script>([\s\S]*?)<\/script>/)
  return match ? match[1] : null
}

describe("admin-painel/index.html - integridade do template e do script", () => {
  it("compila o template do elemento #app com @vue/compiler-dom sem erros", () => {
    const template = extractAppTemplate(html)
    expect(template).toBeTruthy()

    const errors = []
    const result = compile(template, {
      mode: "module",
      onError: (error) => errors.push(error),
    })

    expect(errors).toHaveLength(0)
    expect(result.code.length).toBeGreaterThan(0)
  })

  it("mantém o script inline com sintaxe JavaScript válida", () => {
    const inlineScript = extractInlineScript(html)

    expect(inlineScript).toBeTruthy()
    expect(inlineScript.trim().length).toBeGreaterThan(0)
    expect(() => new Function(inlineScript)).not.toThrow()
  })
})

describe("admin-painel/index.html - regressões WCAG e integridade", () => {
  it("não utiliza confirm() nem alert() nativos", () => {
    expect(countMatches(html, /\bconfirm\s*\(/g)).toBe(0)
    expect(countMatches(html, /\balert\s*\(/g)).toBe(0)
  })

  it("não utiliza a classe backdrop-blur-xs", () => {
    expect(countMatches(html, /backdrop-blur-xs/g)).toBe(0)
  })

  it("possui ao menos três diálogos declarados com role dialog", () => {
    expect(countMatches(html, /role=["']dialog["']/g)).toBeGreaterThanOrEqual(3)
  })

  it("associa todos os elementos label a um campo via for", () => {
    const labels = [...html.matchAll(/<label\b[^>]*>/g)].map((match) => match[0])
    const labelsSemFor = labels.filter(
      (tag) => !/\s(?::|v-bind:)?for\s*=/.test(tag)
    )

    expect(labels.length).toBeGreaterThan(0)
    expect(labelsSemFor).toEqual([])
  })

  it("não possui IDs estáticos duplicados", () => {
    const staticIds = [...html.matchAll(/(?<![:\w-])id="([^"]+)"/g)].map(
      (match) => match[1]
    )
    const duplicados = [
      ...new Set(staticIds.filter((id, index) => staticIds.indexOf(id) !== index)),
    ]

    expect(staticIds.length).toBeGreaterThan(0)
    expect(duplicados).toEqual([])
  })
})
