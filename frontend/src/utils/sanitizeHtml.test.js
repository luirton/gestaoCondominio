// @vitest-environment jsdom
import { describe, expect, it } from "vitest"
import { sanitizeRichHtml } from "./sanitizeHtml"

describe("sanitizeRichHtml", () => {
  it("preserves the supported formatting tags", () => {
    const result = sanitizeRichHtml("<b>bold</b><p>text</p><ul><li>item</li></ul><i>italic</i><br>")

    expect(result).toContain("<b>bold</b>")
    expect(result).toContain("<p>text</p>")
    expect(result).toContain("<ul><li>item</li></ul>")
    expect(result).toContain("<i>italic</i>")
    expect(result).toContain("<br>")
  })

  it("removes executable tags, embedded content, unsafe attributes and data attributes", () => {
    const result = sanitizeRichHtml(
      '<script>alert(1)</script><img src="x" onerror="alert(1)"><iframe>bad</iframe>' +
      '<svg onload="alert(1)"><circle></circle></svg><p onclick="alert(1)" data-secret="x">safe</p>' +
      '<a href="javascript:alert(1)" src="x">link</a>',
    )

    expect(result).not.toMatch(/script|iframe|img|svg|onerror|onload|onclick|href=|src=|data-secret/i)
    expect(result).toContain("safe")
    expect(result).toContain("link")
  })
})
