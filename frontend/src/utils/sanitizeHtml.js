import DOMPurify from "dompurify"

const ALLOWED_TAGS = [
  "b", "strong", "i", "em", "u", "s", "strike", "br",
  "p", "div", "span", "ul", "ol", "li", "font", "blockquote",
  "h1", "h2", "h3", "h4",
]
const ALLOWED_ATTR = ["style", "color", "face", "size", "align"]

export function sanitizeRichHtml(dirtyHtml) {
  return DOMPurify.sanitize(dirtyHtml || "", {
    ALLOWED_TAGS,
    ALLOWED_ATTR,
    FORBID_TAGS: ["script", "iframe", "object", "embed", "img", "svg", "form", "input", "link", "style"],
    FORBID_ATTR: ["onerror", "onload", "onclick", "onmouseover", "onfocus", "href", "src"],
    ALLOW_DATA_ATTR: false,
  })
}
