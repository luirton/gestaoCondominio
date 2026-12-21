/**
 * Utilitários para formatação de número de telefone brasileiro (DDI 55)
 * e abertura de conversa direta via wa.me (WhatsApp Web / App) a custo zero.
 */

export function normalizarTelefoneWhatsApp(telefoneRaw) {
  if (!telefoneRaw) return ""
  let digitos = String(telefoneRaw).replace(/\D/g, "")
  if (!digitos) return ""

  // Remove zero inicial de DDD (ex: 085999998888 -> 85999998888)
  if (digitos.length === 11 || digitos.length === 12) {
    if (digitos.startsWith("0")) {
      digitos = digitos.slice(1)
    }
  }

  // Se tiver 10 ou 11 dígitos (DDD + número brasileiro), prefixa DDI 55
  if (digitos.length === 10 || digitos.length === 11) {
    digitos = `55${digitos}`
  }

  // Validação mínima (ex: 55 + 2 DDD + 8 ou 9 dígitos = 12 ou 13 dígitos)
  if (digitos.length < 12) return ""
  return digitos
}

export function formatarTelefoneExibicao(telefoneRaw) {
  if (!telefoneRaw) return ""
  let d = String(telefoneRaw).replace(/\D/g, "")
  if (d.startsWith("55") && (d.length === 12 || d.length === 13)) {
    d = d.slice(2)
  }
  if (d.length === 11) {
    return `(${d.slice(0, 2)}) ${d.slice(2, 7)}-${d.slice(7)}`
  }
  if (d.length === 10) {
    return `(${d.slice(0, 2)}) ${d.slice(2, 6)}-${d.slice(6)}`
  }
  return String(telefoneRaw).trim()
}

export function primeiroNome(nomeCompleto) {
  if (!nomeCompleto) return "Condômino(a)"
  const limpo = String(nomeCompleto).trim()
  if (!limpo) return "Condômino(a)"
  const partes = limpo.split(/\s+/)
  const p = partes[0]
  return p.charAt(0).toUpperCase() + p.slice(1).toLowerCase()
}

export function montarUrlWaMe(telefoneRaw, mensagem) {
  const fone = normalizarTelefoneWhatsApp(telefoneRaw)
  if (!fone) return ""
  const textoCodificado = encodeURIComponent(mensagem || "")
  return `https://wa.me/${fone}?text=${textoCodificado}`
}
