<template>
  <div class="space-y-6">
    <PageHeader
      title="Envio de Boletos"
      subtitle="Selecione a pasta de boletos do mês para vincular automaticamente pelo número da unidade, agrupar proprietários com múltiplas unidades e anexar avisos de inadimplência quando houver."
    >
      <template #actions>
        <div class="flex flex-wrap items-center gap-2.5">
          <BaseButton
            v-if="prontosParaDisparoLote.length > 0"
            variant="on-banner"
            @click="abrirModalLote"
          >
            <template #icon-left><Mail class="h-4 w-4" aria-hidden="true" /></template>
            {{ gruposSelecionadosIds.length > 0 ? `Enviar Selecionados (${prontosParaDisparoLote.length})` : `Enviar Todos os Boletos (${prontosParaDisparoLote.length})` }}
          </BaseButton>

          <BaseButton variant="on-banner-secondary" @click="carregarDestinatarios">
            <template #icon-left><RefreshCw class="h-4 w-4" aria-hidden="true" /></template>
            Atualizar
          </BaseButton>
        </div>
      </template>
    </PageHeader>

    <!-- Cards de Resumo -->
    <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <KpiCard label="Proprietários / Grupos" :value="String(destinatarios.length)" :subtitle="`${totalUnidades} unidades`" tone="brand">
        <template #icon><Users class="h-5 w-5" aria-hidden="true" /></template>
      </KpiCard>

      <KpiCard label="Boletos Vinculados" :value="String(totalBoletosVinculados)" :subtitle="`em ${gruposComBoletoCount} grupo(s)`" tone="brand">
        <template #icon><Paperclip class="h-5 w-5" aria-hidden="true" /></template>
      </KpiCard>

      <KpiCard label="Prontos p/ E-mail" :value="String(gruposProntosCount)" :subtitle="`boleto + e-mail ok • ${gruposInadimplentesCount} c/ inadimplência`" tone="success">
        <template #icon><CheckCircle2 class="h-5 w-5" aria-hidden="true" /></template>
      </KpiCard>

      <KpiCard label="Enviados / Abertos" :value="String(disparadosCount)" subtitle="nesta sessão" tone="danger">
        <template #icon><AlertTriangle class="h-5 w-5" aria-hidden="true" /></template>
      </KpiCard>
    </div>

    <!-- Stepper: Competência, Pasta de Boletos e Revisão -->
    <BoletosStepper
      v-model:etapa-ativa="etapaAtiva"
      :periodos="periodos"
      v-model:periodo-selecionado-id="periodoSelecionadoId"
      v-model:mes-referencia="mesReferencia"
      v-model:data-vencimento-texto="dataVencimentoTexto"
      v-model:anexar-inadimplencia-global="anexarInadimplenciaGlobal"
      :nome-pasta-selecionada="nomePastaSelecionada"
      :total-boletos-vinculados="totalBoletosVinculados"
      :arquivos-nao-reconhecidos="arquivosNaoReconhecidos"
      :sincronizando-links-whats-app="sincronizandoLinksWhatsApp"
      :total-links-whats-app-gerados="totalLinksWhatsAppGerados"
      :erro-links-whats-app="erroLinksWhatsApp"
      :grupos-prontos-count="gruposProntosCount"
      @periodo-change="onPeriodoChange"
      @arquivos-selecionados="processarArquivosSelecionadosList"
      @limpar-pasta="limparPastaBoletos"
    />

    <!-- Tabela de Destinatários, Busca e Filtros -->
    <TabelaDestinatarios
      :destinatarios="destinatarios"
      :total-destinatarios="destinatarios.length"
      :carregando="carregando"
      v-model:filtro-texto="filtroTexto"
      v-model:filtro-status="filtroStatus"
      v-model:grupos-selecionados-ids="gruposSelecionadosIds"
      :todos-filtrados-selecionados="todosFiltradosSelecionados"
      :anexar-inadimplencia-global="anexarInadimplenciaGlobal"
      :total-boletos-vinculados="totalBoletosVinculados"
      :status-envio-por-grupo="statusEnvioPorGrupo"
      :whatsapp-aberto-por-grupo="whatsappAbertoPorGrupo"
      :gerando-link-grupo-id="gerandoLinkGrupoId"
      :boletos-por-grupo-fn="obterBoletosDoGrupo"
      :emails-por-grupo-fn="obterEmailsGrupo"
      :telefone-por-grupo-fn="obterTelefoneGrupo"
      :pode-whats-app-fn="grupoPodeEnviarWhatsApp"
      :tooltip-whats-app-fn="obterTooltipWhatsAppGrupo"
      :tem-whats-app-valido-fn="grupoPossuiWhatsAppValido"
      @toggle-todos="toggleSelecionarTodosFiltrados"
      @enviar-whatsapp="enviarWhatsAppGrupo"
      @abrir-individual="abrirModalIndividual"
    />

    <!-- Modal 1: Envio Individual / Separado para um Proprietário -->
    <BoletoIndividualModal
      v-model="modalIndividualAberto"
      :grupo="grupoIndividual"
      :form="formIndividual"
      :boletos="boletosModalIndividual"
      :arquivos-extras="arquivosExtrasIndividual"
      :enviando="enviandoIndividual"
      :erro="erroIndividual"
      :format-moeda="formatMoeda"
      @submit="dispararIndividual"
      @toggle-inadimplencia="onToggleInadimplenciaIndividual"
      @adicionar-extras="adicionarArquivosExtrasIndividual"
      @remover-extra="removerExtraIndividual"
    />

    <!-- Modal 2: Envio em Lote (Todos de uma Só Vez) -->
    <DisparoLoteModal
      v-model="modalLoteAberto"
      :prontos="prontosParaDisparoLote"
      :mes-referencia="mesReferencia"
      :data-vencimento-texto="dataVencimentoTexto"
      :anexar-inadimplencia-global="anexarInadimplenciaGlobal"
      :templates="templatesLote"
      :enviando="enviandoLote"
      :erro="erroLote"
      :progresso="progressoLote"
      :resultado="resultadoLote"
      @confirmar="confirmarDisparoLote"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue"
import { AlertTriangle, CheckCircle2, Mail, Paperclip, RefreshCw, Users } from "lucide-vue-next"
import { financeiroApi } from "@/api/financeiro"
import { useToast } from "@/composables/useToast"
import {
  normalizarTelefoneWhatsApp,
  formatarTelefoneExibicao,
  primeiroNome,
  montarUrlWaMe,
} from "@/utils/whatsapp"
import PageHeader from "@/components/ui/PageHeader.vue"
import BaseButton from "@/components/ui/BaseButton.vue"
import KpiCard from "@/components/ui/KpiCard.vue"
import BoletosStepper from "@/components/boletos/BoletosStepper.vue"
import TabelaDestinatarios from "@/components/boletos/TabelaDestinatarios.vue"
import BoletoIndividualModal from "@/components/boletos/BoletoIndividualModal.vue"
import DisparoLoteModal from "@/components/boletos/DisparoLoteModal.vue"

const toast = useToast()

const carregando = ref(false)
const condominioInfo = ref({ id: null, nome: "" })
const periodos = ref([])
const periodoSelecionadoId = ref(null)

const etapaAtiva = ref(1)

const mesReferencia = ref("")
const dataVencimentoTexto = ref("")
const anexarInadimplenciaGlobal = ref(true)

const destinatarios = ref([])
const totalUnidades = ref(0)

// Pasta de boletos (mapa: numeroUnidade -> Array<File>)
const nomePastaSelecionada = ref("")
const boletosPorNumeroMap = ref({})
const arquivosNaoReconhecidos = ref([])

// Filtros & Seleção
const filtroTexto = ref("")
const filtroStatus = ref("TODOS")
const gruposSelecionadosIds = ref([])
const statusEnvioPorGrupo = ref({})

// Links Públicos Seguros p/ WhatsApp (token único temporário por 15 dias)
const linksBoletosPorUnidadeId = ref({})
const linksAvisosPorUnidadeId = ref({})
const sincronizandoLinksWhatsApp = ref(false)
const erroLinksWhatsApp = ref("")
const gerandoLinkGrupoId = ref(null)
const whatsappAbertoPorGrupo = ref({})

// Templates Padrão vindos do backend
const templatesLote = ref({
  assunto: "BOLETO ({unidades}) - {condominio} - {mes_referencia}",
  mensagem_adimplente: "",
  mensagem_inadimplente: "",
})

// Modal Individual
const modalIndividualAberto = ref(false)
const grupoIndividual = ref(null)
const enviandoIndividual = ref(false)
const erroIndividual = ref("")
const arquivosExtrasIndividual = ref([])
const formIndividual = ref({
  email: "",
  assunto: "",
  mensagem: "",
  anexar_inadimplencia: true,
})

// Modal Lote
const modalLoteAberto = ref(false)
const enviandoLote = ref(false)
const erroLote = ref("")
const resultadoLote = ref(null)
const progressoLote = ref({ processados: 0, total: 0 })

const formatMoeda = (val) => {
  const n = Number(val || 0)
  return n.toLocaleString("pt-BR", { style: "currency", currency: "BRL" })
}

const formatarDataIso = (iso) => {
  if (!iso) return ""
  if (typeof iso === "string" && iso.includes("-")) {
    const [y, m, d] = iso.slice(0, 10).split("-")
    return `${d}/${m}/${y}`
  }
  return iso
}

/**
 * Extrai o número inteiro inicial do nome do PDF ignorando zeros à esquerda:
 * "42_LUIRTON_JADSON_ALMEIDA_GURGEL.pdf" -> 42 (CASA 42)
 * "01_NOME.pdf" ou "1_NOME.pdf" -> 1 (CASA 01)
 */
const extrairNumeroArquivoBoleto = (nomeArquivo) => {
  if (!nomeArquivo) return null
  const base = nomeArquivo.split("/").pop().split("\\").pop().trim()
  if (!base.toLowerCase().endsWith(".pdf")) return null
  const m = base.match(/^\s*0*(\d+)(?:[\s_\-.]|$)/)
  if (m) return parseInt(m[1], 10)
  const mZero = base.match(/^\s*(0+)(?:[\s_\-.]|$)/)
  return mZero ? 0 : null
}

const numerosUnidadesExistentes = computed(() => {
  const s = new Set()
  destinatarios.value.forEach((g) => {
    g.unidades.forEach((u) => {
      if (u.numero_unidade !== null && u.numero_unidade !== undefined) {
        s.add(u.numero_unidade)
      }
    })
  })
  return s
})

const limparPastaBoletos = () => {
  boletosPorNumeroMap.value = {}
  arquivosNaoReconhecidos.value = []
  nomePastaSelecionada.value = ""
  linksBoletosPorUnidadeId.value = {}
  erroLinksWhatsApp.value = ""
}

const sincronizarLinksWhatsAppDaPasta = async () => {
  const paresUnidadeArquivo = []
  destinatarios.value.forEach((g) => {
    ;(g.unidades || []).forEach((u) => {
      const arqs = boletosPorNumeroMap.value[u.numero_unidade] || []
      arqs.forEach((file) => {
        paresUnidadeArquivo.push({ unidadeId: u.id, file })
      })
    })
  })

  if (paresUnidadeArquivo.length === 0) return

  sincronizandoLinksWhatsApp.value = true
  erroLinksWhatsApp.value = ""

  try {
    const TAMANHO_CHUNK = 12
    const novosBoletosLinks = { ...linksBoletosPorUnidadeId.value }
    const novosAvisosLinks = { ...linksAvisosPorUnidadeId.value }

    for (let i = 0; i < paresUnidadeArquivo.length; i += TAMANHO_CHUNK) {
      const fatia = paresUnidadeArquivo.slice(i, i + TAMANHO_CHUNK)
      const fd = new FormData()
      fd.append(
        "payload",
        JSON.stringify({
          periodo_id: periodoSelecionadoId.value,
          mes_referencia: mesReferencia.value,
          data_vencimento: dataVencimentoTexto.value,
          dias_validade: 15,
          unidades_inadimplentes_ids: fatia.map((x) => x.unidadeId),
        })
      )
      fatia.forEach(({ unidadeId, file }) => {
        fd.append(`boleto_unidade_${unidadeId}`, file, file.name)
      })

      const res = await financeiroApi.prepararLinksWhatsAppBoletos(fd)
      Object.entries(res.data?.boletos_por_unidade || {}).forEach(([uid, arr]) => {
        novosBoletosLinks[uid] = arr
      })
      Object.entries(res.data?.avisos_por_unidade || {}).forEach(([uid, obj]) => {
        novosAvisosLinks[uid] = obj
      })
    }

    linksBoletosPorUnidadeId.value = novosBoletosLinks
    linksAvisosPorUnidadeId.value = novosAvisosLinks
  } catch (err) {
    console.error("Erro ao preparar links públicos p/ WhatsApp:", err)
    erroLinksWhatsApp.value =
      err.response?.data?.detail ||
      "Não foi possível pré-gerar os links temporários de PDF. O link será gerado sob demanda ao clicar em Enviar WhatsApp."
  } finally {
    sincronizandoLinksWhatsApp.value = false
  }
}

const totalLinksWhatsAppGerados = computed(() => {
  return Object.values(linksBoletosPorUnidadeId.value).reduce((acc, arr) => acc + (arr?.length || 0), 0)
})

const processarArquivosSelecionadosList = async (filesSelecionados) => {
  const files = (filesSelecionados || []).filter((f) =>
    f.name.toLowerCase().endsWith(".pdf")
  )
  if (files.length === 0) return

  const relPath = files[0].webkitRelativePath || ""
  nomePastaSelecionada.value = relPath ? relPath.split("/")[0] : `${files.length} arquivo(s) PDF`

  const novoMapa = {}
  const naoReconhecidos = []

  files.forEach((file) => {
    const num = extrairNumeroArquivoBoleto(file.name)
    if (num !== null && numerosUnidadesExistentes.value.has(num)) {
      if (!novoMapa[num]) novoMapa[num] = []
      novoMapa[num].push(file)
    } else {
      naoReconhecidos.push(file.name)
    }
  })

  boletosPorNumeroMap.value = novoMapa
  arquivosNaoReconhecidos.value = naoReconhecidos
  linksBoletosPorUnidadeId.value = {}
  await sincronizarLinksWhatsAppDaPasta()
}

const obterBoletosDoGrupo = (grupo) => {
  const lista = []
  ;(grupo.unidades || []).forEach((u) => {
    const arqs = boletosPorNumeroMap.value[u.numero_unidade] || []
    arqs.forEach((file) => {
      lista.push({ unidadeId: u.id, unidadeIdent: u.identificador, file })
    })
  })
  return lista
}

const obterEmailsGrupo = (grupo) => {
  const todos = (grupo.responsavel?.emails_todos || []).filter((e) => e && e.trim())
  if (todos.length > 0) return todos.join(", ")
  return (grupo.responsavel?.email || "").trim()
}

const obterTelefoneGrupo = (grupo) => {
  const tel = (grupo.responsavel?.telefone || "").trim()
  if (tel) return tel
  const todos = (grupo.responsavel?.telefones_todos || []).filter((t) => t && t.trim())
  return todos[0] || ""
}

const grupoPossuiWhatsAppValido = (grupo) => {
  return !!normalizarTelefoneWhatsApp(obterTelefoneGrupo(grupo))
}

const grupoPodeEnviarWhatsApp = (grupo) => {
  if (!grupoPossuiWhatsAppValido(grupo)) return false
  const temBoleto = obterBoletosDoGrupo(grupo).length > 0
  const temAviso = anexarInadimplenciaGlobal.value && grupo.possui_inadimplencia
  return temBoleto || temAviso
}

const obterTooltipWhatsAppGrupo = (grupo) => {
  if (!grupoPossuiWhatsAppValido(grupo)) {
    return "Morador não possui telefone celular/WhatsApp válido cadastrado em Pessoa"
  }
  if (!grupoPodeEnviarWhatsApp(grupo)) {
    return "Selecione a pasta de boletos acima para gerar o link do PDF deste morador"
  }
  return `Abrir WhatsApp Web/App para ${grupo.responsavel.nome} (${formatarTelefoneExibicao(obterTelefoneGrupo(grupo))})`
}

const enviarWhatsAppGrupo = async (grupo) => {
  if (!grupoPodeEnviarWhatsApp(grupo)) return

  const foneRaw = obterTelefoneGrupo(grupo)
  const boletosGrupo = obterBoletosDoGrupo(grupo)

  // Verifica se algum boleto vinculado a este grupo ainda não tem URL pública temporária
  const precisaUploadSobDemanda = boletosGrupo.some(
    ({ unidadeId }) => !(linksBoletosPorUnidadeId.value[String(unidadeId)]?.length > 0)
  )

  let winRef = null
  if (precisaUploadSobDemanda) {
    // Abre janela síncrona no clique do usuário para evitar bloqueador de pop-ups após await
    winRef = window.open("about:blank", "_blank")
    gerandoLinkGrupoId.value = grupo.grupo_id
    try {
      const fd = new FormData()
      fd.append(
        "payload",
        JSON.stringify({
          periodo_id: periodoSelecionadoId.value,
          mes_referencia: mesReferencia.value,
          data_vencimento: dataVencimentoTexto.value,
          dias_validade: 15,
          unidades_inadimplentes_ids: (grupo.unidades || []).map((u) => u.id),
        })
      )
      boletosGrupo.forEach(({ unidadeId, file }) => {
        fd.append(`boleto_unidade_${unidadeId}`, file, file.name)
      })
      const res = await financeiroApi.prepararLinksWhatsAppBoletos(fd)
      linksBoletosPorUnidadeId.value = {
        ...linksBoletosPorUnidadeId.value,
        ...(res.data?.boletos_por_unidade || {}),
      }
      linksAvisosPorUnidadeId.value = {
        ...linksAvisosPorUnidadeId.value,
        ...(res.data?.avisos_por_unidade || {}),
      }
    } catch (err) {
      if (winRef) winRef.close()
      toast.error(err.response?.data?.detail || "Falha ao gerar o link seguro do boleto para WhatsApp.")
      gerandoLinkGrupoId.value = null
      return
    } finally {
      gerandoLinkGrupoId.value = null
    }
  }

  // Coleta links de boletos das unidades do grupo
  const linhasBoletos = []
  ;(grupo.unidades || []).forEach((u) => {
    const arr = linksBoletosPorUnidadeId.value[String(u.id)] || []
    arr.forEach((item) => {
      if ((grupo.unidades || []).length > 1) {
        linhasBoletos.push(`📄 Baixar Boleto (${u.identificador}): ${item.url}`)
      } else {
        linhasBoletos.push(`📄 Baixar Boleto: ${item.url}`)
      }
    })
  })

  // Coleta links de Aviso de Débito (quando houver atraso e opção ativa)
  const linhasAvisos = []
  if (anexarInadimplenciaGlobal.value && grupo.possui_inadimplencia) {
    ;(grupo.unidades || [])
      .filter((u) => u.inadimplente)
      .forEach((u) => {
        const urlAviso =
          linksAvisosPorUnidadeId.value[String(u.id)]?.url || u.aviso_debito_public_url || ""
        if (urlAviso) {
          if (grupo.qtd_unidades_inadimplentes > 1 || (grupo.unidades || []).length > 1) {
            linhasAvisos.push(`⚠️ Demonstrativo de débitos em aberto (${u.identificador}): ${urlAviso}`)
          } else {
            linhasAvisos.push(`⚠️ Demonstrativo de débitos em aberto: ${urlAviso}`)
          }
        }
      })
  }

  const nomeCurto = primeiroNome(grupo.responsavel?.nome)
  const refMes = (mesReferencia.value || "").toUpperCase()
  const venc = dataVencimentoTexto.value || ""

  const partesMensagem = []
  if (linhasBoletos.length > 0) {
    partesMensagem.push(
      `Olá, ${nomeCurto}! Segue o boleto da cota condominial referente a ${refMes} (${grupo.unidades_rotulo}), com vencimento em ${venc}:`
    )
    partesMensagem.push(linhasBoletos.join("\n"))
  } else {
    partesMensagem.push(
      `Olá, ${nomeCurto}! Segue o demonstrativo atualizado referente a ${grupo.unidades_rotulo}:`
    )
  }

  if (linhasAvisos.length > 0) {
    partesMensagem.push(linhasAvisos.join("\n"))
  }

  const mensagemFinal = partesMensagem.join("\n\n")
  const waUrl = montarUrlWaMe(foneRaw, mensagemFinal)
  if (!waUrl) return

  whatsappAbertoPorGrupo.value[grupo.grupo_id] = true

  if (winRef) {
    winRef.location.href = waUrl
  } else {
    window.open(waUrl, "_blank", "noopener,noreferrer")
  }
}

const grupoEstaPronto = (grupo) => {
  return !!obterEmailsGrupo(grupo) && obterBoletosDoGrupo(grupo).length > 0
}

const totalBoletosVinculados = computed(() => {
  return Object.values(boletosPorNumeroMap.value).reduce((acc, arr) => acc + arr.length, 0)
})

const gruposComBoletoCount = computed(() => {
  return destinatarios.value.filter((g) => obterBoletosDoGrupo(g).length > 0).length
})

const gruposProntosCount = computed(() => {
  return destinatarios.value.filter(grupoEstaPronto).length
})

const gruposInadimplentesCount = computed(() => {
  return destinatarios.value.filter((g) => g.possui_inadimplencia).length
})

const disparadosCount = computed(() => {
  return destinatarios.value.filter(
    (g) => statusEnvioPorGrupo.value[g.grupo_id]?.status === "ENVIADO" || whatsappAbertoPorGrupo.value[g.grupo_id]
  ).length
})

const destinatariosFiltrados = computed(() => {
  const busca = filtroTexto.value.toLowerCase().trim()
  return destinatarios.value.filter((g) => {
    const emails = obterEmailsGrupo(g).toLowerCase()
    const fone = obterTelefoneGrupo(g).toLowerCase()
    const matchTexto =
      !busca ||
      g.unidades_rotulo.toLowerCase().includes(busca) ||
      (g.responsavel?.nome || "").toLowerCase().includes(busca) ||
      emails.includes(busca) ||
      fone.includes(busca)

    if (!matchTexto) return false

    if (filtroStatus.value === "PRONTOS") return grupoEstaPronto(g)
    if (filtroStatus.value === "PRONTOS_WHATSAPP") return grupoPodeEnviarWhatsApp(g) && obterBoletosDoGrupo(g).length > 0
    if (filtroStatus.value === "COM_INADIMPLENCIA") return g.possui_inadimplencia
    if (filtroStatus.value === "SEM_BOLETO") return obterBoletosDoGrupo(g).length === 0 && !g.todos_isentos
    if (filtroStatus.value === "SEM_EMAIL") return !obterEmailsGrupo(g)
    if (filtroStatus.value === "SEM_TELEFONE") return !grupoPossuiWhatsAppValido(g)
    return true
  })
})

const todosFiltradosSelecionados = computed(() => {
  return (
    destinatariosFiltrados.value.length > 0 &&
    destinatariosFiltrados.value.every((g) => gruposSelecionadosIds.value.includes(g.grupo_id))
  )
})

const toggleSelecionarTodosFiltrados = () => {
  if (todosFiltradosSelecionados.value) {
    const ids = new Set(destinatariosFiltrados.value.map((g) => g.grupo_id))
    gruposSelecionadosIds.value = gruposSelecionadosIds.value.filter((id) => !ids.has(id))
  } else {
    const s = new Set(gruposSelecionadosIds.value)
    destinatariosFiltrados.value.forEach((g) => s.add(g.grupo_id))
    gruposSelecionadosIds.value = Array.from(s)
  }
}

const prontosParaDisparoLote = computed(() => {
  const base =
    gruposSelecionadosIds.value.length > 0
      ? destinatarios.value.filter((g) => gruposSelecionadosIds.value.includes(g.grupo_id))
      : destinatariosFiltrados.value
  return base.filter(grupoEstaPronto)
})

const aplicarVariaveisPreview = (template, grupo, usarInadimplencia) => {
  return (template || "")
    .replaceAll("{nome}", grupo.responsavel?.nome || "Condômino(a)")
    .replaceAll("{unidades}", grupo.unidades_rotulo || "")
    .replaceAll("{unidades_inadimplentes}", grupo.unidades_inadimplentes_rotulo || "")
    .replaceAll("{condominio}", condominioInfo.value.nome || "Condomínio")
    .replaceAll("{mes_referencia}", usarInadimplencia === "ASSUNTO" ? (mesReferencia.value || "").toUpperCase() : (mesReferencia.value || "").toLowerCase())
    .replaceAll("{data_vencimento}", dataVencimentoTexto.value || "")
    .replaceAll("{valor_inadimplencia}", formatMoeda(grupo.total_inadimplencia))
}

// Carregamento inicial
const carregarPeriodos = async () => {
  try {
    const res = await financeiroApi.getPeriodos()
    periodos.value = res.data.results || res.data || []
    if (periodos.value.length > 0 && !periodoSelecionadoId.value) {
      periodoSelecionadoId.value = periodos.value[0].id
    }
  } catch (err) {
    console.error("Erro ao carregar períodos:", err)
  }
}

const onPeriodoChange = () => {
  const p = periodos.value.find((x) => x.id === periodoSelecionadoId.value)
  if (p) {
    mesReferencia.value = p.mes_referencia_rotulo || ""
    dataVencimentoTexto.value = formatarDataIso(p.data_vencimento)
  }
  carregarDestinatarios()
}

const carregarDestinatarios = async () => {
  carregando.value = true
  try {
    const params = periodoSelecionadoId.value ? { periodo_id: periodoSelecionadoId.value } : {}
    const res = await financeiroApi.getDestinatariosBoletos(params)
    condominioInfo.value = res.data.condominio || { id: null, nome: "" }
    destinatarios.value = res.data.destinatarios || []
    totalUnidades.value = res.data.total_unidades || 0

    if (!mesReferencia.value && res.data.periodo?.mes_referencia_rotulo) {
      mesReferencia.value = res.data.periodo.mes_referencia_rotulo
    }
    if (!dataVencimentoTexto.value && res.data.periodo?.data_vencimento_formatada) {
      dataVencimentoTexto.value = res.data.periodo.data_vencimento_formatada
    }
    if (res.data.templates_padrao) {
      templatesLote.value = {
        assunto: res.data.templates_padrao.assunto,
        mensagem_adimplente: res.data.templates_padrao.mensagem_adimplente,
        mensagem_inadimplente: res.data.templates_padrao.mensagem_inadimplente,
      }
    }
  } catch (err) {
    console.error("Erro ao buscar destinatários de boletos:", err)
  } finally {
    carregando.value = false
  }
}

// Envio Individual
const boletosModalIndividual = computed(() => {
  if (!grupoIndividual.value) return []
  const daPasta = obterBoletosDoGrupo(grupoIndividual.value).map((x) => ({
    name: x.file.name,
    file: x.file,
    _extra: false,
  }))
  const extras = arquivosExtrasIndividual.value.map((file, i) => ({
    name: file.name,
    file,
    _extra: true,
    _extraIndex: i,
  }))
  return [...daPasta, ...extras]
})

const atualizarTextoIndividualPorInadimplencia = () => {
  if (!grupoIndividual.value) return
  const tpl =
    formIndividual.value.anexar_inadimplencia && grupoIndividual.value.possui_inadimplencia
      ? templatesLote.value.mensagem_inadimplente
      : templatesLote.value.mensagem_adimplente
  formIndividual.value.mensagem = aplicarVariaveisPreview(tpl, grupoIndividual.value, "CORPO")
}

const abrirModalIndividual = (grupo) => {
  grupoIndividual.value = grupo
  erroIndividual.value = ""
  arquivosExtrasIndividual.value = []

  const anexarInad = anexarInadimplenciaGlobal.value && grupo.possui_inadimplencia
  const assuntoPreenchido = `BOLETO (${grupo.unidades_rotulo.toUpperCase()}) - ${(condominioInfo.value.nome || "").toUpperCase()} - ${(mesReferencia.value || "").toUpperCase()}`
  const tplCorpo = anexarInad ? templatesLote.value.mensagem_inadimplente : templatesLote.value.mensagem_adimplente

  formIndividual.value = {
    email: obterEmailsGrupo(grupo),
    assunto: assuntoPreenchido,
    mensagem: aplicarVariaveisPreview(tplCorpo, grupo, "CORPO"),
    anexar_inadimplencia: anexarInad,
  }
  modalIndividualAberto.value = true
}

const onToggleInadimplenciaIndividual = (checked) => {
  formIndividual.value.anexar_inadimplencia = checked
  atualizarTextoIndividualPorInadimplencia()
}

const adicionarArquivosExtrasIndividual = (files) => {
  arquivosExtrasIndividual.value.push(...(files || []))
}

const removerExtraIndividual = (idx) => {
  arquivosExtrasIndividual.value.splice(idx, 1)
}

const dispararIndividual = async () => {
  if (!grupoIndividual.value) return
  enviandoIndividual.value = true
  erroIndividual.value = ""

  try {
    const g = grupoIndividual.value
    const fd = new FormData()
    const payload = {
      mes_referencia: mesReferencia.value,
      data_vencimento: dataVencimentoTexto.value,
      anexar_inadimplencia: formIndividual.value.anexar_inadimplencia,
      itens: [
        {
          grupo_id: g.grupo_id,
          nome: g.responsavel.nome,
          email: formIndividual.value.email,
          unidades_ids: g.unidades.map((u) => u.id),
          anexar_inadimplencia: formIndividual.value.anexar_inadimplencia,
          assunto_custom: formIndividual.value.assunto,
          mensagem_custom: formIndividual.value.mensagem,
        },
      ],
    }
    fd.append("payload", JSON.stringify(payload))

    obterBoletosDoGrupo(g).forEach(({ unidadeId, file }) => {
      fd.append(`boleto_unidade_${unidadeId}`, file, file.name)
    })
    arquivosExtrasIndividual.value.forEach((file) => {
      fd.append(`boleto_grupo_${g.grupo_id}`, file, file.name)
    })

    const res = await financeiroApi.enviarBoletosLote(fd)
    const det = res.data.detalhes?.[0]
    statusEnvioPorGrupo.value[g.grupo_id] = det || { status: "ENVIADO" }
    modalIndividualAberto.value = false
  } catch (err) {
    erroIndividual.value =
      err.response?.data?.erro ||
      err.response?.data?.detalhes?.[0]?.erro ||
      err.response?.data?.detail ||
      "Falha ao enviar o e-mail deste proprietário."
    if (grupoIndividual.value) {
      statusEnvioPorGrupo.value[grupoIndividual.value.grupo_id] = {
        status: "FALHA",
        erro: erroIndividual.value,
      }
    }
  } finally {
    enviandoIndividual.value = false
  }
}

// Envio em Lote (em blocos de 6 proprietários para barra de progresso ao vivo e sem timeout)
const abrirModalLote = () => {
  erroLote.value = ""
  resultadoLote.value = null
  progressoLote.value = { processados: 0, total: prontosParaDisparoLote.value.length }
  modalLoteAberto.value = true
}

const confirmarDisparoLote = async () => {
  const lista = [...prontosParaDisparoLote.value]
  if (lista.length === 0) return

  enviandoLote.value = true
  erroLote.value = ""
  progressoLote.value = { processados: 0, total: lista.length }

  let totalEnviados = 0
  let totalFalhas = 0
  const todosDetalhes = []
  const TAMANHO_BLOCO = 6

  try {
    for (let i = 0; i < lista.length; i += TAMANHO_BLOCO) {
      const fatia = lista.slice(i, i + TAMANHO_BLOCO)
      const fd = new FormData()
      const payload = {
        mes_referencia: mesReferencia.value,
        data_vencimento: dataVencimentoTexto.value,
        assunto_template: templatesLote.value.assunto,
        mensagem_adimplente_template: templatesLote.value.mensagem_adimplente,
        mensagem_inadimplente_template: templatesLote.value.mensagem_inadimplente,
        anexar_inadimplencia: anexarInadimplenciaGlobal.value,
        itens: fatia.map((g) => ({
          grupo_id: g.grupo_id,
          nome: g.responsavel.nome,
          email: obterEmailsGrupo(g),
          unidades_ids: g.unidades.map((u) => u.id),
          anexar_inadimplencia: anexarInadimplenciaGlobal.value && g.possui_inadimplencia,
        })),
      }
      fd.append("payload", JSON.stringify(payload))

      fatia.forEach((g) => {
        obterBoletosDoGrupo(g).forEach(({ unidadeId, file }) => {
          fd.append(`boleto_unidade_${unidadeId}`, file, file.name)
        })
      })

      try {
        const res = await financeiroApi.enviarBoletosLote(fd)
        totalEnviados += res.data.enviados || 0
        totalFalhas += res.data.falhas || 0
        ;(res.data.detalhes || []).forEach((d) => {
          todosDetalhes.push(d)
          statusEnvioPorGrupo.value[d.grupo_id] = d
        })
      } catch (chunkErr) {
        const msgErro =
          chunkErr.response?.data?.erro ||
          chunkErr.response?.data?.detail ||
          "Falha de conexão SMTP neste bloco."
        erroLote.value = msgErro
        fatia.forEach((g) => {
          totalFalhas += 1
          const falhaDet = {
            grupo_id: g.grupo_id,
            responsavel: g.responsavel.nome,
            unidades: g.unidades_rotulo,
            qtd_boletos_anexados: obterBoletosDoGrupo(g).length,
            qtd_avisos_inadimplencia_anexados: 0,
            status: "FALHA",
            erro: msgErro,
          }
          todosDetalhes.push(falhaDet)
          statusEnvioPorGrupo.value[g.grupo_id] = falhaDet
        })
        // Se for erro global de autenticação SMTP, interrompe imediatamente para não repetir falhas
        if (msgErro.includes("535") || msgErro.includes("conectar ao servidor SMTP")) {
          break
        }
      }

      progressoLote.value.processados = Math.min(i + fatia.length, lista.length)
    }

    resultadoLote.value = {
      enviados: totalEnviados,
      falhas: totalFalhas,
      detalhes: todosDetalhes,
    }
  } finally {
    enviandoLote.value = false
  }
}

onMounted(async () => {
  await carregarPeriodos()
  await carregarDestinatarios()
})
</script>
