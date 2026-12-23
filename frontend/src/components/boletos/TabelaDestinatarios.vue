<template>
  <div class="space-y-4">
    <!-- Barra de Busca e Filtros -->
    <section
      aria-label="Filtros de destinatários"
      class="flex flex-col items-stretch justify-between gap-4 rounded-2xl border border-surface-border bg-surface-card p-4 shadow-card md:flex-row md:items-center"
    >
      <div class="flex w-full flex-1 flex-wrap items-center gap-3 md:w-auto">
        <div class="relative w-full flex-1 sm:max-w-sm">
          <input
            :value="filtroTexto"
            type="search"
            aria-label="Buscar proprietário, unidade ou e-mail"
            placeholder="Buscar por unidade, proprietário ou e-mail..."
            class="w-full rounded-xl border border-surface-border bg-white py-2 pl-9 pr-4 text-sm text-ink-primary placeholder:text-ink-subtle focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
            @input="emit('update:filtroTexto', $event.target.value)"
          />
          <Search class="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-muted" aria-hidden="true" />
        </div>

        <select
          :value="filtroStatus"
          aria-label="Filtrar por status de envio"
          class="w-full rounded-xl border border-surface-border bg-white px-3 py-2 text-sm text-ink-primary focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600 sm:w-auto"
          @change="emit('update:filtroStatus', $event.target.value)"
        >
          <option value="TODOS">Todos os Proprietários</option>
          <option value="PRONTOS">Prontos para Envio (Com Boleto + E-mail)</option>
          <option value="PRONTOS_WHATSAPP">Prontos para WhatsApp (Com Boleto + Telefone)</option>
          <option value="COM_INADIMPLENCIA">Com Inadimplência em Aberto</option>
          <option value="SEM_BOLETO">Sem Boleto na Pasta</option>
          <option value="SEM_EMAIL">Sem E-mail Cadastrado</option>
          <option value="SEM_TELEFONE">Sem Telefone / WhatsApp</option>
        </select>
      </div>

      <div class="flex items-center gap-3 text-xs text-ink-muted">
        <span
          v-if="gruposSelecionadosIds.length > 0"
          class="inline-flex items-center gap-1 rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-1 font-semibold text-emerald-700"
        >
          <span class="tabular-nums-money">{{ gruposSelecionadosIds.length }}</span> selecionado(s)
          <button
            type="button"
            aria-label="Limpar seleção"
            class="rounded p-0.5 font-bold hover:bg-emerald-100 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-600"
            @click="emit('update:gruposSelecionadosIds', [])"
          >
            <X class="h-3.5 w-3.5" aria-hidden="true" />
          </button>
        </span>
        <span>
          Exibindo <b class="tabular-nums-money">{{ destinatariosFiltrados.length }}</b>
          de <b class="tabular-nums-money">{{ totalDestinatarios }}</b>
        </span>
      </div>
    </section>

    <!-- Tabela Principal Agrupada por Proprietário -->
    <section
      class="overflow-hidden rounded-2xl border border-surface-border bg-surface-card shadow-card"
      aria-label="Destinatários de boletos por proprietário"
    >
      <EmptyErrorState
        v-if="carregando"
        type="loading"
        title="Carregando unidades e proprietários do condomínio..."
      />

      <EmptyErrorState
        v-else-if="destinatariosFiltrados.length === 0"
        type="empty"
        title="Nenhum proprietário localizado"
        description="Nenhum proprietário ou unidade corresponde ao filtro selecionado. Ajuste a busca ou o status."
      />

      <div v-else class="overflow-x-auto">
        <table class="w-full border-collapse text-left text-xs">
          <caption class="sr-only">Destinatários de boletos por proprietário</caption>
          <thead class="border-b border-surface-border bg-surface-subtle font-semibold uppercase tracking-wider text-ink-body">
            <tr>
              <th scope="col" class="w-10 p-3.5 text-center">
                <input
                  type="checkbox"
                  :checked="todosFiltradosSelecionados"
                  aria-label="Selecionar todos os proprietários exibidos"
                  class="cursor-pointer rounded border-slate-300 text-emerald-600 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-600"
                  @change="emit('toggle-todos')"
                />
              </th>
              <th scope="col" class="p-3.5">Unidade(s)</th>
              <th scope="col" class="p-3.5">Proprietário / Contato</th>
              <th scope="col" class="p-3.5">Boleto(s) Vinculado(s)</th>
              <th scope="col" class="p-3.5">Inadimplência Anexa</th>
              <th scope="col" class="p-3.5 text-center">Status</th>
              <th scope="col" class="p-3.5 text-center">Ação</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100">
            <tr
              v-for="grupo in destinatariosFiltrados"
              :key="grupo.grupo_id"
              class="transition-colors hover:bg-surface-subtle/70"
              :class="{ 'bg-emerald-50/30': gruposSelecionadosIds.includes(grupo.grupo_id) }"
            >
              <td class="p-3.5 text-center">
                <input
                  type="checkbox"
                  :checked="gruposSelecionadosIds.includes(grupo.grupo_id)"
                  :aria-label="`Selecionar proprietário ${grupo.responsavel?.nome || ''} (${grupo.unidades_rotulo || ''})`"
                  class="cursor-pointer rounded border-slate-300 text-emerald-600 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-emerald-600"
                  @change="toggleGrupo(grupo)"
                />
              </td>

              <!-- Unidades do Proprietário -->
              <td class="p-3.5">
                <div class="text-xs font-bold text-ink-primary">{{ grupo.unidades_rotulo }}</div>
                <div class="mt-1 flex flex-wrap gap-1">
                  <span
                    v-for="u in grupo.unidades"
                    :key="u.id"
                    class="rounded border px-1.5 py-0.5 text-[10px] font-semibold"
                    :class="u.isento ? 'border-amber-200 bg-amber-50 text-amber-700' : 'border-slate-200 bg-slate-100 text-slate-600'"
                  >
                    {{ u.identificador }}{{ u.isento ? ' (Isento)' : '' }}
                  </span>
                </div>
              </td>

              <!-- Proprietário & E-mail / Telefone -->
              <td class="p-3.5">
                <div class="font-semibold text-ink-primary" :class="{ 'italic text-ink-muted': grupo.sem_vinculo }">
                  {{ grupo.responsavel.nome }}
                </div>
                <div v-if="emailsPorGrupoFn(grupo)" class="mt-0.5 flex items-start gap-1 text-[11px] text-ink-muted">
                  <Mail class="mt-0.5 h-3 w-3 shrink-0" aria-hidden="true" />
                  <span class="break-all">{{ emailsPorGrupoFn(grupo) }}</span>
                </div>
                <div v-else class="mt-0.5 text-[11px] font-semibold text-amber-600">
                  Sem e-mail cadastrado
                </div>
                <div v-if="telefonePorGrupoFn(grupo)" class="mt-0.5 flex items-center gap-1 text-[11px] font-medium text-emerald-700">
                  <Phone class="h-3 w-3 shrink-0" aria-hidden="true" />
                  {{ telefonePorGrupoFn(grupo) }}
                </div>
                <div v-else class="mt-0.5 text-[10px] text-ink-muted">
                  Sem telefone para WhatsApp
                </div>
              </td>

              <!-- Boletos encontrados na pasta para as unidades deste grupo -->
              <td class="p-3.5">
                <div v-if="boletosPorGrupoFn(grupo).length > 0" class="space-y-1">
                  <div
                    v-for="(itemArq, idx) in boletosPorGrupoFn(grupo)"
                    :key="idx"
                    class="mr-1.5 inline-flex max-w-[250px] items-center gap-1 truncate rounded-md border border-blue-200 bg-blue-50 px-2 py-0.5 text-[11px] font-medium text-blue-800"
                    :title="`${itemArq.unidadeIdent}: ${itemArq.file.name}`"
                  >
                    <Paperclip class="h-3 w-3 shrink-0" aria-hidden="true" />
                    <span class="truncate">{{ itemArq.file.name }}</span>
                  </div>
                </div>
                <span v-else-if="grupo.todos_isentos" class="text-[11px] font-medium text-amber-700">
                  Unidade isenta de cota
                </span>
                <span v-else class="text-[11px] italic text-ink-muted">
                  {{ totalBoletosVinculados > 0 ? 'Não encontrado na pasta' : 'Selecione a pasta acima' }}
                </span>
              </td>

              <!-- Inadimplência -->
              <td class="p-3.5">
                <div v-if="grupo.possui_inadimplencia" class="space-y-1">
                  <span class="inline-flex items-center gap-1 rounded-full border border-rose-200 bg-rose-100 px-2 py-0.5 text-[10px] font-bold text-rose-800">
                    <AlertTriangle class="h-3 w-3" aria-hidden="true" />
                    {{ grupo.qtd_unidades_inadimplentes }} unid. em atraso ({{ formatMoeda(grupo.total_inadimplencia) }})
                  </span>
                  <div v-if="anexarInadimplenciaGlobal" class="text-[10px] font-medium text-rose-700">
                    + {{ grupo.qtd_unidades_inadimplentes }} PDF(s) Aviso: {{ grupo.unidades_inadimplentes_rotulo }}
                  </div>
                </div>
                <span v-else class="inline-flex items-center gap-1 rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-700">
                  <Check class="h-3 w-3" aria-hidden="true" />
                  Em dia
                </span>
              </td>

              <!-- Status do Disparo na Sessão -->
              <td class="p-3.5 text-center">
                <div class="flex flex-col items-center gap-1">
                  <StatusBadge
                    v-if="statusEnvioPorGrupo[grupo.grupo_id]?.status === 'ENVIADO'"
                    label="E-mail Enviado"
                    variant="success"
                    :show-dot="false"
                  />
                  <StatusBadge
                    v-else-if="statusEnvioPorGrupo[grupo.grupo_id]?.status === 'FALHA'"
                    label="Falha E-mail"
                    variant="danger"
                    :show-dot="false"
                    :title="statusEnvioPorGrupo[grupo.grupo_id]?.erro"
                  />
                  <StatusBadge
                    v-if="whatsappAbertoPorGrupo[grupo.grupo_id]"
                    label="WhatsApp Aberto"
                    variant="info"
                    :show-dot="false"
                  />
                  <StatusBadge
                    v-if="!statusEnvioPorGrupo[grupo.grupo_id]?.status && !whatsappAbertoPorGrupo[grupo.grupo_id]"
                    label="Pendente"
                    variant="neutral"
                    :show-dot="false"
                  />
                </div>
              </td>

              <!-- Botões de Disparo (WhatsApp 1-Clique + E-mail Individual) -->
              <td class="p-3.5 text-center">
                <div class="flex flex-wrap items-center justify-center gap-1.5">
                  <BaseButton
                    variant="primary"
                    size="xs"
                    :disabled="!podeWhatsAppFn(grupo) || gerandoLinkGrupoId === grupo.grupo_id"
                    :loading="gerandoLinkGrupoId === grupo.grupo_id"
                    :title="tooltipWhatsAppFn(grupo)"
                    @click="emit('enviar-whatsapp', grupo)"
                  >
                    <template #icon-left><Phone class="h-3.5 w-3.5" aria-hidden="true" /></template>
                    Enviar WhatsApp
                  </BaseButton>

                  <BaseButton
                    variant="secondary"
                    size="xs"
                    title="Revisar, editar mensagem ou anexar boleto e enviar por E-mail para este proprietário"
                    @click="emit('abrir-individual', grupo)"
                  >
                    <template #icon-left><Mail class="h-3.5 w-3.5" aria-hidden="true" /></template>
                    E-mail
                  </BaseButton>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed } from "vue"
import { AlertTriangle, Check, Mail, Paperclip, Phone, Search, X } from "lucide-vue-next"
import BaseButton from "@/components/ui/BaseButton.vue"
import StatusBadge from "@/components/ui/StatusBadge.vue"
import EmptyErrorState from "@/components/ui/EmptyErrorState.vue"

const props = defineProps({
  destinatarios: { type: Array, default: () => [] },
  totalDestinatarios: { type: Number, default: 0 },
  carregando: { type: Boolean, default: false },
  filtroTexto: { type: String, default: "" },
  filtroStatus: { type: String, default: "TODOS" },
  gruposSelecionadosIds: { type: Array, default: () => [] },
  todosFiltradosSelecionados: { type: Boolean, default: false },
  anexarInadimplenciaGlobal: { type: Boolean, default: true },
  totalBoletosVinculados: { type: Number, default: 0 },
  statusEnvioPorGrupo: { type: Object, default: () => ({}) },
  whatsappAbertoPorGrupo: { type: Object, default: () => ({}) },
  gerandoLinkGrupoId: { type: [String, Number], default: null },
  boletosPorGrupoFn: { type: Function, required: true },
  emailsPorGrupoFn: { type: Function, required: true },
  telefonePorGrupoFn: { type: Function, required: true },
  podeWhatsAppFn: { type: Function, required: true },
  tooltipWhatsAppFn: { type: Function, required: true },
  temWhatsAppValidoFn: { type: Function, default: null },
})
const emit = defineEmits([
  "update:filtroTexto",
  "update:filtroStatus",
  "update:gruposSelecionadosIds",
  "toggle-todos",
  "enviar-whatsapp",
  "abrir-individual",
])

const destinatariosFiltrados = computed(() => {
  const busca = (props.filtroTexto || "").toLowerCase().trim()
  return props.destinatarios.filter((g) => {
    const emails = String(props.emailsPorGrupoFn(g) || "").toLowerCase()
    const fone = String(props.telefonePorGrupoFn(g) || "").toLowerCase()
    const matchTexto =
      !busca ||
      String(g.unidades_rotulo || "").toLowerCase().includes(busca) ||
      String(g.responsavel?.nome || "").toLowerCase().includes(busca) ||
      emails.includes(busca) ||
      fone.includes(busca)

    if (!matchTexto) return false

    switch (props.filtroStatus) {
      case "PRONTOS":
        return Boolean(props.emailsPorGrupoFn(g)) && props.boletosPorGrupoFn(g).length > 0
      case "PRONTOS_WHATSAPP":
        return props.podeWhatsAppFn(g) && props.boletosPorGrupoFn(g).length > 0
      case "COM_INADIMPLENCIA":
        return Boolean(g.possui_inadimplencia)
      case "SEM_BOLETO":
        return props.boletosPorGrupoFn(g).length === 0 && !g.todos_isentos
      case "SEM_EMAIL":
        return !props.emailsPorGrupoFn(g)
      case "SEM_TELEFONE":
        return props.temWhatsAppValidoFn
          ? !props.temWhatsAppValidoFn(g)
          : !props.telefonePorGrupoFn(g)
      default:
        return true
    }
  })
})

function toggleGrupo(grupo) {
  const ids = new Set(props.gruposSelecionadosIds)
  if (ids.has(grupo.grupo_id)) {
    ids.delete(grupo.grupo_id)
  } else {
    ids.add(grupo.grupo_id)
  }
  emit("update:gruposSelecionadosIds", Array.from(ids))
}

function formatMoeda(val) {
  return Number(val || 0).toLocaleString("pt-BR", { style: "currency", currency: "BRL" })
}
</script>
