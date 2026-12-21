<template>
  <div class="space-y-6">
    <!-- Cabeçalho -->
    <div class="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
      <div>
        <h1 class="text-2xl font-bold text-slate-800">Envio de Boletos & Cobrança Mensal</h1>
        <p class="text-slate-500 text-sm">
          Selecione a pasta de boletos do mês para vincular automaticamente pelo número da unidade, agrupar proprietários com múltiplas unidades e anexar avisos de inadimplência quando houver.
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-2.5">
        <button
          v-if="prontosParaDisparoLote.length > 0"
          @click="abrirModalLote"
          class="inline-flex items-center gap-2 px-4 py-2.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl text-sm font-semibold shadow-sm transition"
        >
          <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
          </svg>
          {{ gruposSelecionadosIds.length > 0 ? `Enviar Selecionados (${prontosParaDisparoLote.length})` : `Enviar Todos os Boletos (${prontosParaDisparoLote.length})` }}
        </button>

        <button
          @click="carregarDestinatarios"
          class="inline-flex items-center gap-2 px-3.5 py-2.5 bg-white border border-slate-300 hover:bg-slate-50 text-slate-700 rounded-xl text-sm font-medium shadow-sm transition"
        >
          <svg class="w-4 h-4" :class="{ 'animate-spin': carregando }" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
          </svg>
          Atualizar
        </button>
      </div>
    </div>

    <!-- Painel 1: Competência + Seleção da Pasta de Boletos -->
    <div class="grid grid-cols-1 lg:grid-cols-12 gap-4">
      <!-- Competência e Vencimento -->
      <div class="lg:col-span-5 bg-white p-5 rounded-2xl border border-slate-200 shadow-sm space-y-3.5">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h3 class="text-xs font-bold uppercase tracking-wider text-slate-500">1. Competência e Vencimento</h3>
          <select
            v-if="periodos.length > 0"
            v-model="periodoSelecionadoId"
            @change="onPeriodoChange"
            class="text-xs border border-slate-300 rounded-lg px-2.5 py-1 bg-slate-50 text-slate-700 font-medium focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option v-for="p in periodos" :key="p.id" :value="p.id">
              Período: {{ p.mes_referencia_rotulo }}
            </option>
          </select>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
          <div>
            <label class="block font-semibold text-slate-700 mb-1">Mês de Referência *</label>
            <input
              v-model="mesReferencia"
              type="text"
              placeholder="Ex: SETEMBRO/2026"
              class="w-full px-3 py-2 border border-slate-300 rounded-xl text-slate-800 font-semibold uppercase focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <div>
            <label class="block font-semibold text-slate-700 mb-1">Data de Vencimento *</label>
            <input
              v-model="dataVencimentoTexto"
              type="text"
              placeholder="Ex: 05/10/2026"
              class="w-full px-3 py-2 border border-slate-300 rounded-xl text-slate-800 font-semibold focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
        </div>

        <label class="flex items-start gap-2.5 pt-1 cursor-pointer select-none">
          <input
            v-model="anexarInadimplenciaGlobal"
            type="checkbox"
            class="mt-0.5 w-4 h-4 rounded border-slate-300 text-rose-600 focus:ring-rose-500"
          />
          <span class="text-xs text-slate-700 leading-snug">
            <strong class="text-slate-900">Anexar Aviso de Débito se houver inadimplência</strong>
            <span class="block text-[11px] text-slate-500">
              Gera e anexa 1 PDF separado para cada unidade do proprietário que estiver em atraso.
            </span>
          </span>
        </label>
      </div>

      <!-- Seleção da Pasta de Boletos do Mês -->
      <div class="lg:col-span-7 bg-white p-5 rounded-2xl border-2 border-dashed" :class="totalBoletosVinculados > 0 ? 'border-emerald-300 bg-emerald-50/20' : 'border-blue-300 bg-blue-50/20'">
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4 h-full">
          <div class="space-y-1.5">
            <div class="flex items-center gap-2">
              <span class="text-xs font-bold uppercase tracking-wider" :class="totalBoletosVinculados > 0 ? 'text-emerald-700' : 'text-blue-700'">
                2. Pasta com os Boletos em PDF
              </span>
              <span v-if="nomePastaSelecionada" class="px-2 py-0.5 rounded-full text-[11px] font-bold bg-emerald-100 text-emerald-800 border border-emerald-200">
                📁 {{ nomePastaSelecionada }}
              </span>
            </div>

            <p class="text-xs text-slate-600 leading-relaxed">
              Padrão reconhecido automaticamente pelo número inicial do arquivo:<br />
              <code class="px-1.5 py-0.5 rounded bg-white border border-slate-200 text-[11px] text-slate-800">42_LUIRTON_...pdf → CASA 42</code>
              &nbsp;e&nbsp;
              <code class="px-1.5 py-0.5 rounded bg-white border border-slate-200 text-[11px] text-slate-800">01_NOME.pdf / 1_NOME.pdf → CASA 01</code>
            </p>

            <div v-if="arquivosNaoReconhecidos.length > 0" class="text-[11px] text-amber-800 bg-amber-50 border border-amber-200 rounded-lg px-2.5 py-1.5 mt-2">
              ⚠️ <b>{{ arquivosNaoReconhecidos.length }}</b> PDF(s) na pasta sem unidade correspondente:
              <span class="font-mono">{{ arquivosNaoReconhecidos.slice(0, 4).join(", ") }}{{ arquivosNaoReconhecidos.length > 4 ? '...' : '' }}</span>
            </div>

            <div v-if="sincronizandoLinksWhatsApp" class="text-[11px] text-blue-800 bg-blue-50 border border-blue-200 rounded-lg px-2.5 py-1.5 mt-2 inline-flex items-center gap-1.5">
              <svg class="w-3.5 h-3.5 animate-spin text-blue-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
              </svg>
              <span>Gerando links seguros temporários (15 dias) para disparo via WhatsApp...</span>
            </div>
            <div v-else-if="totalLinksWhatsAppGerados > 0" class="text-[11px] text-emerald-800 bg-emerald-50 border border-emerald-200 rounded-lg px-2.5 py-1.5 mt-2">
              ✅ <b>{{ totalLinksWhatsAppGerados }}</b> link(s) seguro(s) de boleto pronto(s) p/ WhatsApp (válidos por 15 dias sem login).
            </div>
            <div v-else-if="erroLinksWhatsApp" class="text-[11px] text-rose-800 bg-rose-50 border border-rose-200 rounded-lg px-2.5 py-1.5 mt-2">
              ⚠️ {{ erroLinksWhatsApp }}
            </div>
          </div>

          <div class="flex flex-col gap-2 shrink-0">
            <!-- Input oculto de pasta (webkitdirectory) -->
            <input
              ref="inputPastaRef"
              type="file"
              webkitdirectory
              directory
              multiple
              accept=".pdf,application/pdf"
              class="hidden"
              @change="processarArquivosSelecionados"
            />
            <!-- Input oculto de múltiplos PDFs avulsos -->
            <input
              ref="inputArquivosRef"
              type="file"
              multiple
              accept=".pdf,application/pdf"
              class="hidden"
              @change="processarArquivosSelecionados"
            />

            <button
              type="button"
              @click="abrirSeletorPasta"
              class="px-4 py-2.5 bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold rounded-xl shadow-sm transition inline-flex items-center justify-center gap-2"
            >
              <span>📁</span>
              <span>{{ nomePastaSelecionada ? 'Trocar Pasta de Boletos' : 'Selecionar Pasta de Boletos' }}</span>
            </button>

            <div class="flex items-center gap-2">
              <button
                type="button"
                @click="abrirSeletorArquivos"
                class="flex-1 px-3 py-1.5 bg-white hover:bg-slate-50 text-slate-700 border border-slate-300 text-[11px] font-semibold rounded-xl transition"
              >
                Selecionar PDFs Avulsos
              </button>
              <button
                v-if="totalBoletosVinculados > 0"
                type="button"
                @click="limparPastaBoletos"
                class="px-2.5 py-1.5 bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 text-[11px] font-semibold rounded-xl transition"
                title="Limpar boletos carregados"
              >
                Limpar
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Cards de Resumo -->
    <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      <div class="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
        <span class="text-xs font-semibold text-slate-500 uppercase tracking-wider">Proprietários / Grupos</span>
        <div class="mt-1.5 flex items-baseline justify-between">
          <span class="text-2xl font-bold text-slate-900">{{ destinatarios.length }}</span>
          <span class="text-xs text-slate-500">{{ totalUnidades }} unidades</span>
        </div>
      </div>

      <div class="bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
        <span class="text-xs font-semibold text-slate-500 uppercase tracking-wider">Boletos Vinculados</span>
        <div class="mt-1.5 flex items-baseline justify-between">
          <span class="text-2xl font-bold text-blue-700">{{ totalBoletosVinculados }}</span>
          <span class="text-xs text-slate-500">em {{ gruposComBoletoCount }} grupo(s)</span>
        </div>
      </div>

      <div class="bg-white p-4 rounded-xl border border-emerald-200 bg-emerald-50/30 shadow-sm">
        <span class="text-xs font-semibold text-emerald-700 uppercase tracking-wider">Prontos p/ E-mail</span>
        <div class="mt-1.5 flex items-baseline justify-between">
          <span class="text-2xl font-bold text-emerald-700">{{ gruposProntosCount }}</span>
          <span class="text-xs text-emerald-700">boleto + e-mail ok</span>
        </div>
      </div>

      <div class="bg-white p-4 rounded-xl border border-rose-200 bg-rose-50/30 shadow-sm">
        <span class="text-xs font-semibold text-rose-700 uppercase tracking-wider">Com Inadimplência</span>
        <div class="mt-1.5 flex items-baseline justify-between">
          <span class="text-2xl font-bold text-rose-700">{{ gruposInadimplentesCount }}</span>
          <span class="text-xs text-rose-600">
            {{ anexarInadimplenciaGlobal ? '+ PDF(s) de aviso anexo' : 'aviso desativado' }}
          </span>
        </div>
      </div>
    </div>

    <!-- Barra de Busca e Filtros -->
    <div class="bg-white p-4 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row gap-4 items-center justify-between">
      <div class="flex flex-1 flex-wrap items-center gap-3 w-full md:w-auto">
        <div class="relative flex-1 min-w-[200px] w-full sm:max-w-sm">
          <input
            v-model="filtroTexto"
            type="text"
            placeholder="Buscar por unidade, proprietário ou e-mail..."
            class="w-full pl-9 pr-4 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <svg class="w-4 h-4 text-slate-400 absolute left-3 top-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
        </div>

        <select
          v-model="filtroStatus"
          class="w-full sm:w-auto border border-slate-300 rounded-lg text-sm px-3 py-2 bg-white text-slate-700 focus:outline-none focus:ring-2 focus:ring-blue-500"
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

      <div class="flex items-center gap-3 text-xs text-slate-500">
        <span v-if="gruposSelecionadosIds.length > 0" class="px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 font-semibold">
          {{ gruposSelecionadosIds.length }} selecionado(s)
          <button @click="gruposSelecionadosIds = []" class="ml-1 font-bold hover:underline">&times;</button>
        </span>
        <span>Exibindo <b>{{ destinatariosFiltrados.length }}</b> de <b>{{ destinatarios.length }}</b></span>
      </div>
    </div>

    <!-- Tabela Principal Agrupada por Proprietário -->
    <div class="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
      <div v-if="carregando" class="p-12 text-center text-slate-500 text-sm">
        Carregando unidades e proprietários do condomínio...
      </div>

      <div v-else-if="destinatariosFiltrados.length === 0" class="p-12 text-center text-slate-500 text-sm">
        Nenhum proprietário/unidade encontrado para o filtro selecionado.
      </div>

      <div v-else class="overflow-x-auto">
        <table class="w-full text-left border-collapse text-xs">
          <thead>
            <tr class="bg-slate-50 border-b border-slate-200 text-slate-600 font-semibold uppercase tracking-wider">
              <th class="p-3.5 w-10 text-center">
                <input
                  type="checkbox"
                  :checked="todosFiltradosSelecionados"
                  @change="toggleSelecionarTodosFiltrados"
                  class="rounded border-slate-300 text-emerald-600 focus:ring-emerald-500 cursor-pointer"
                />
              </th>
              <th class="p-3.5">Unidade(s)</th>
              <th class="p-3.5">Proprietário / Contato</th>
              <th class="p-3.5">Boleto(s) Vinculado(s)</th>
              <th class="p-3.5">Inadimplência Anexa</th>
              <th class="p-3.5 text-center">Status</th>
              <th class="p-3.5 text-center">Ação</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100">
            <tr
              v-for="grupo in destinatariosFiltrados"
              :key="grupo.grupo_id"
              class="hover:bg-slate-50/80 transition-colors"
              :class="{ 'bg-emerald-50/30': gruposSelecionadosIds.includes(grupo.grupo_id) }"
            >
              <td class="p-3.5 text-center">
                <input
                  type="checkbox"
                  v-model="gruposSelecionadosIds"
                  :value="grupo.grupo_id"
                  class="rounded border-slate-300 text-emerald-600 focus:ring-emerald-500 cursor-pointer"
                />
              </td>

              <!-- Unidades do Proprietário -->
              <td class="p-3.5">
                <div class="font-bold text-slate-900 text-xs">{{ grupo.unidades_rotulo }}</div>
                <div class="flex flex-wrap gap-1 mt-1">
                  <span
                    v-for="u in grupo.unidades"
                    :key="u.id"
                    class="px-1.5 py-0.5 rounded text-[10px] font-semibold border"
                    :class="u.isento ? 'bg-amber-50 text-amber-700 border-amber-200' : 'bg-slate-100 text-slate-600 border-slate-200'"
                  >
                    {{ u.identificador }}{{ u.isento ? ' (Isento)' : '' }}
                  </span>
                </div>
              </td>

              <!-- Proprietário & E-mail / Telefone -->
              <td class="p-3.5">
                <div class="font-semibold text-slate-800" :class="{ 'italic text-slate-400': grupo.sem_vinculo }">
                  {{ grupo.responsavel.nome }}
                </div>
                <div v-if="obterEmailsGrupo(grupo)" class="text-[11px] text-slate-500 mt-0.5">
                  ✉️ {{ obterEmailsGrupo(grupo) }}
                </div>
                <div v-else class="text-[11px] text-amber-600 font-semibold mt-0.5">
                  Sem e-mail cadastrado
                </div>
                <div v-if="obterTelefoneGrupo(grupo)" class="text-[11px] text-emerald-700 font-medium mt-0.5">
                  📱 {{ formatarTelefoneExibicao(obterTelefoneGrupo(grupo)) }}
                </div>
                <div v-else class="text-[10px] text-slate-400 mt-0.5">
                  Sem telefone p/ WhatsApp
                </div>
              </td>

              <!-- Boletos encontrados na pasta para as unidades deste grupo -->
              <td class="p-3.5">
                <div v-if="obterBoletosDoGrupo(grupo).length > 0" class="space-y-1">
                  <div
                    v-for="(itemArq, idx) in obterBoletosDoGrupo(grupo)"
                    :key="idx"
                    class="inline-flex items-center gap-1 mr-1.5 px-2 py-0.5 rounded-md bg-blue-50 text-blue-800 border border-blue-200 text-[11px] font-medium max-w-[250px] truncate"
                    :title="`${itemArq.unidadeIdent}: ${itemArq.file.name}`"
                  >
                    <span>📎</span>
                    <span class="truncate">{{ itemArq.file.name }}</span>
                  </div>
                </div>
                <span v-else-if="grupo.todos_isentos" class="text-[11px] text-amber-700 font-medium">
                  Unidade isenta de cota
                </span>
                <span v-else class="text-[11px] text-slate-400 italic">
                  {{ totalBoletosVinculados > 0 ? 'Não encontrado na pasta' : 'Selecione a pasta acima' }}
                </span>
              </td>

              <!-- Inadimplência -->
              <td class="p-3.5">
                <div v-if="grupo.possui_inadimplencia" class="space-y-1">
                  <span class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-rose-100 text-rose-800 border border-rose-200 text-[10px] font-bold">
                    ⚠️ {{ grupo.qtd_unidades_inadimplentes }} unid. em atraso ({{ formatMoeda(grupo.total_inadimplencia) }})
                  </span>
                  <div v-if="anexarInadimplenciaGlobal" class="text-[10px] text-rose-700 font-medium">
                    + {{ grupo.qtd_unidades_inadimplentes }} PDF(s) Aviso: {{ grupo.unidades_inadimplentes_rotulo }}
                  </div>
                </div>
                <span v-else class="inline-flex items-center px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 text-[10px] font-semibold">
                  ✓ Em dia
                </span>
              </td>

              <!-- Status do Disparo na Sessão -->
              <td class="p-3.5 text-center">
                <div class="flex flex-col items-center gap-1">
                  <span
                    v-if="statusEnvioPorGrupo[grupo.grupo_id]?.status === 'ENVIADO'"
                    class="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 font-bold text-[10px]"
                  >
                    ✓ E-mail Enviado
                  </span>
                  <span
                    v-else-if="statusEnvioPorGrupo[grupo.grupo_id]?.status === 'FALHA'"
                    :title="statusEnvioPorGrupo[grupo.grupo_id]?.erro"
                    class="px-2 py-0.5 rounded-full bg-rose-100 text-rose-800 font-bold text-[10px] cursor-help"
                  >
                    Falha E-mail
                  </span>
                  <span
                    v-if="whatsappAbertoPorGrupo[grupo.grupo_id]"
                    class="px-2 py-0.5 rounded-full bg-green-100 text-green-800 border border-green-200 font-bold text-[10px]"
                  >
                    ✓ WhatsApp Aberto
                  </span>
                  <span
                    v-if="!statusEnvioPorGrupo[grupo.grupo_id]?.status && !whatsappAbertoPorGrupo[grupo.grupo_id]"
                    class="text-[11px] text-slate-400"
                  >
                    Pendente
                  </span>
                </div>
              </td>

              <!-- Botões de Disparo (WhatsApp Direto 1-Clique + E-mail Individual) -->
              <td class="p-3.5 text-center">
                <div class="flex flex-wrap items-center justify-center gap-1.5">
                  <button
                    type="button"
                    @click="enviarWhatsAppGrupo(grupo)"
                    :disabled="!grupoPodeEnviarWhatsApp(grupo) || gerandoLinkGrupoId === grupo.grupo_id"
                    class="px-2.5 py-1.5 rounded-lg bg-green-600 hover:bg-green-700 disabled:bg-slate-200 disabled:text-slate-400 text-white font-semibold text-[11px] transition inline-flex items-center gap-1.5 shadow-sm"
                    :title="obterTooltipWhatsAppGrupo(grupo)"
                  >
                    <svg v-if="gerandoLinkGrupoId === grupo.grupo_id" class="w-3.5 h-3.5 animate-spin" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                    </svg>
                    <svg v-else class="w-3.5 h-3.5 fill-current" viewBox="0 0 24 24">
                      <path d="M12.031 6.172c-3.181 0-5.767 2.586-5.768 5.766-.001 1.298.38 2.27 1.019 3.287l-.582 2.128 2.182-.573c.978.58 1.911.928 3.145.929 3.178 0 5.767-2.587 5.768-5.766.001-3.187-2.575-5.77-5.764-5.771zm3.392 8.244c-.144.405-.837.774-1.17.824-.299.045-.677.063-1.092-.069-.252-.08-.575-.187-.988-.365-1.739-.751-2.874-2.502-2.961-2.617-.087-.116-.708-.94-.708-1.793s.448-1.273.607-1.446c.159-.173.346-.217.462-.217l.332.006c.106.005.249-.04.39.298.144.347.491 1.2.534 1.287.043.087.072.188.014.304-.058.116-.087.188-.173.289l-.26.304c-.087.086-.177.18-.076.354.101.174.449.741.964 1.201.662.591 1.221.774 1.394.86s.274.072.376-.043c.101-.116.433-.506.549-.68.116-.173.231-.145.39-.087s1.011.477 1.184.564.289.13.332.202c.045.072.045.419-.1.824zm-3.423-14.416c-6.627 0-12 5.373-12 12 0 2.125.554 4.189 1.604 6.007l-1.704 6.223 6.371-1.671c1.76.961 3.743 1.469 5.729 1.469 6.627 0 12-5.373 12-12s-5.373-11.999-12-11.999z"/>
                    </svg>
                    Enviar WhatsApp
                  </button>

                  <button
                    type="button"
                    @click="abrirModalIndividual(grupo)"
                    class="px-2.5 py-1.5 rounded-lg bg-slate-100 hover:bg-blue-600 text-slate-700 hover:text-white font-semibold text-[11px] transition inline-flex items-center gap-1.5"
                    title="Revisar, editar mensagem ou anexar boleto e enviar por E-mail para este proprietário"
                  >
                    <svg class="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                    </svg>
                    E-mail
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- MODAL 1: ENVIO INDIVIDUAL / SEPARADO PARA UM PROPRIETÁRIO -->
    <div
      v-if="modalIndividualAberto && grupoIndividual"
      class="fixed inset-0 z-50 overflow-y-auto bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4"
    >
      <div class="bg-white rounded-2xl shadow-2xl max-w-2xl w-full max-h-[92vh] flex flex-col overflow-hidden">
        <div class="p-4 sm:p-5 bg-slate-900 text-white flex items-center justify-between">
          <div>
            <h2 class="text-base font-bold">Enviar Boleto — {{ grupoIndividual.unidades_rotulo }}</h2>
            <p class="text-xs text-slate-400">{{ grupoIndividual.responsavel.nome }}</p>
          </div>
          <button @click="modalIndividualAberto = false" class="text-slate-400 hover:text-white text-xl font-bold">&times;</button>
        </div>

        <form @submit.prevent="dispararIndividual" class="p-4 sm:p-6 overflow-y-auto space-y-4 text-xs">
          <div>
            <label class="block font-semibold text-slate-700 uppercase tracking-wider mb-1">Destinatário(s) *</label>
            <input
              v-model="formIndividual.email"
              required
              type="text"
              placeholder="morador@email.com (separe múltiplos por vírgula)"
              class="w-full px-3 py-2 border border-slate-300 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div>
            <label class="block font-semibold text-slate-700 uppercase tracking-wider mb-1">Assunto do E-mail *</label>
            <input
              v-model="formIndividual.assunto"
              required
              type="text"
              class="w-full px-3 py-2 border border-slate-300 rounded-xl text-sm font-medium focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div>
            <label class="block font-semibold text-slate-700 uppercase tracking-wider mb-1">Mensagem do E-mail *</label>
            <textarea
              v-model="formIndividual.mensagem"
              rows="7"
              required
              class="w-full p-3 border border-slate-300 rounded-xl text-sm leading-relaxed focus:outline-none focus:ring-2 focus:ring-blue-500"
            ></textarea>
          </div>

          <!-- Resumo dos Boletos e Upload Avulso Extra -->
          <div class="p-3.5 bg-slate-50 border border-slate-200 rounded-xl space-y-2.5">
            <div class="flex items-center justify-between">
              <span class="font-bold text-slate-800">Anexos de Boleto ({{ boletosModalIndividual.length }})</span>
              <label class="cursor-pointer text-blue-600 hover:underline font-semibold">
                + Adicionar PDF avulso
                <input type="file" multiple accept=".pdf,application/pdf" class="hidden" @change="adicionarArquivoExtraIndividual" />
              </label>
            </div>

            <div v-if="boletosModalIndividual.length > 0" class="flex flex-wrap gap-1.5">
              <span
                v-for="(arq, idx) in boletosModalIndividual"
                :key="idx"
                class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-blue-50 text-blue-800 border border-blue-200 font-medium"
              >
                <span>📎 {{ arq.name }}</span>
                <button v-if="arq._extra" type="button" @click="removerExtraIndividual(arq._extraIndex)" class="text-rose-600 font-bold">&times;</button>
              </span>
            </div>
            <p v-else class="text-amber-700">
              Nenhum boleto vinculado da pasta para {{ grupoIndividual.unidades_rotulo }}. Clique em "+ Adicionar PDF avulso" acima para anexar o boleto.
            </p>
          </div>

          <!-- Opção de anexar Aviso(s) de Débito separado(s) por unidade em atraso -->
          <div v-if="grupoIndividual.possui_inadimplencia" class="p-3.5 bg-rose-50/70 border border-rose-200 rounded-xl">
            <label class="flex items-start gap-2.5 cursor-pointer">
              <input
                v-model="formIndividual.anexar_inadimplencia"
                @change="atualizarTextoIndividualPorInadimplencia"
                type="checkbox"
                class="mt-0.5 w-4 h-4 rounded border-rose-300 text-rose-600 focus:ring-rose-500"
              />
              <div>
                <span class="font-bold text-rose-900">
                  Anexar PDF(s) de Aviso de Débito ({{ grupoIndividual.unidades_inadimplentes_rotulo }})
                </span>
                <span class="block text-[11px] text-rose-700 mt-0.5">
                  Será anexado 1 PDF separado de Aviso de Débito para cada unidade inadimplente deste proprietário (Total: {{ formatMoeda(grupoIndividual.total_inadimplencia) }}).
                </span>
              </div>
            </label>
          </div>

          <div v-if="erroIndividual" class="p-3 bg-rose-50 border border-rose-200 text-rose-700 rounded-xl">
            {{ erroIndividual }}
          </div>

          <div class="flex justify-end gap-3 pt-2">
            <button
              type="button"
              @click="modalIndividualAberto = false"
              class="px-4 py-2 border border-slate-300 rounded-xl text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancelar
            </button>
            <button
              type="submit"
              :disabled="enviandoIndividual || (boletosModalIndividual.length === 0 && !formIndividual.anexar_inadimplencia)"
              class="px-5 py-2 bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white rounded-xl text-sm font-semibold shadow-sm transition"
            >
              {{ enviandoIndividual ? 'Enviando E-mail...' : 'Confirmar e Enviar' }}
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- MODAL 2: ENVIO EM LOTE (TODOS DE UMA SÓ VEZ) -->
    <div
      v-if="modalLoteAberto"
      class="fixed inset-0 z-50 overflow-y-auto bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4"
    >
      <div class="bg-white rounded-2xl shadow-2xl max-w-3xl w-full max-h-[92vh] flex flex-col overflow-hidden">
        <div class="p-4 sm:p-5 bg-slate-900 text-white flex items-center justify-between">
          <div>
            <h2 class="text-lg font-bold">Disparar Boletos em Lote ({{ prontosParaDisparoLote.length }} proprietários)</h2>
            <p class="text-xs text-slate-400">
              Competência {{ mesReferencia }} • Vencimento {{ dataVencimentoTexto }}
            </p>
          </div>
          <button @click="modalLoteAberto = false" :disabled="enviandoLote" class="text-slate-400 hover:text-white text-xl font-bold">&times;</button>
        </div>

        <div class="p-4 sm:p-6 overflow-y-auto space-y-4 text-xs">
          <!-- Barra de Progresso ao enviar -->
          <div v-if="enviandoLote || resultadoLote" class="space-y-3">
            <div class="p-4 rounded-xl border" :class="enviandoLote ? 'bg-blue-50 border-blue-200 text-blue-900' : 'bg-emerald-50 border-emerald-200 text-emerald-900'">
              <div class="flex items-center justify-between font-bold text-sm mb-1.5">
                <span>{{ enviandoLote ? 'Disparando e-mails e anexando PDFs...' : 'Disparo em lote finalizado!' }}</span>
                <span>{{ progressoLote.processados }} / {{ progressoLote.total }}</span>
              </div>
              <div class="w-full bg-white/80 rounded-full h-2.5 overflow-hidden border border-slate-200">
                <div
                  class="h-full bg-emerald-600 transition-all duration-300"
                  :style="{ width: `${progressoLote.total ? Math.round((progressoLote.processados / progressoLote.total) * 100) : 0}%` }"
                ></div>
              </div>
              <div v-if="resultadoLote" class="mt-2 text-xs">
                Enviados com sucesso: <b>{{ resultadoLote.enviados }}</b> &nbsp;|&nbsp;
                Falhas: <b>{{ resultadoLote.falhas }}</b>
              </div>
            </div>

            <div v-if="erroLote" class="p-3 bg-rose-50 border border-rose-200 text-rose-700 rounded-xl">
              {{ erroLote }}
            </div>

            <div v-if="resultadoLote?.detalhes?.length" class="border border-slate-200 rounded-xl overflow-hidden max-h-64 overflow-y-auto">
              <div class="overflow-x-auto">
                <table class="w-full text-left text-xs border-collapse">
                <thead class="bg-slate-50 border-b text-slate-600 font-semibold sticky top-0">
                  <tr>
                    <th class="p-2.5">Unidade(s)</th>
                    <th class="p-2.5">Proprietário</th>
                    <th class="p-2.5">Anexos</th>
                    <th class="p-2.5 text-center">Status</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-slate-100">
                  <tr v-for="d in resultadoLote.detalhes" :key="d.grupo_id">
                    <td class="p-2.5 font-bold text-slate-800">{{ d.unidades }}</td>
                    <td class="p-2.5 text-slate-700">{{ d.responsavel }}</td>
                    <td class="p-2.5 text-slate-500">
                      {{ d.qtd_boletos_anexados }} boleto(s)
                      <span v-if="d.qtd_avisos_inadimplencia_anexados > 0" class="text-rose-700 font-semibold">
                        + {{ d.qtd_avisos_inadimplencia_anexados }} aviso(s) débito
                      </span>
                    </td>
                    <td class="p-2.5 text-center">
                      <span v-if="d.status === 'ENVIADO'" class="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 font-bold text-[10px]">
                        Enviado
                      </span>
                      <span v-else :title="d.erro" class="px-2 py-0.5 rounded-full bg-rose-100 text-rose-800 font-bold text-[10px]">
                        Falha
                      </span>
                    </td>
                  </tr>
                </tbody>
                </table>
              </div>
            </div>
          </div>

          <!-- Configuração dos Templates do Lote antes de iniciar -->
          <div v-else class="space-y-4">
            <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div class="p-3 rounded-xl bg-emerald-50 border border-emerald-200">
                <span class="text-[10px] font-bold uppercase text-emerald-700">Receberão Agora</span>
                <div class="text-lg font-bold text-emerald-800">{{ prontosParaDisparoLote.length }} e-mail(s)</div>
              </div>
              <div class="p-3 rounded-xl bg-blue-50 border border-blue-200">
                <span class="text-[10px] font-bold uppercase text-blue-700">Em Dia (Só Boleto)</span>
                <div class="text-lg font-bold text-blue-800">
                  {{ prontosParaDisparoLote.filter(g => !g.possui_inadimplencia || !anexarInadimplenciaGlobal).length }}
                </div>
              </div>
              <div class="p-3 rounded-xl bg-rose-50 border border-rose-200">
                <span class="text-[10px] font-bold uppercase text-rose-700">Boleto + Aviso Débito</span>
                <div class="text-lg font-bold text-rose-800">
                  {{ anexarInadimplenciaGlobal ? prontosParaDisparoLote.filter(g => g.possui_inadimplencia).length : 0 }}
                </div>
              </div>
            </div>

            <div>
              <label class="block font-semibold text-slate-700 uppercase tracking-wider mb-1">
                Formato do Assunto (ex: BOLETO (CASA 04 E CASA 07) - CONDOMÍNIO - SETEMBRO/2026)
              </label>
              <input
                v-model="templatesLote.assunto"
                type="text"
                class="w-full px-3 py-2 border border-slate-300 rounded-xl text-sm font-medium focus:outline-none focus:ring-2 focus:ring-emerald-500"
              />
            </div>

            <div>
              <label class="block font-semibold text-slate-700 uppercase tracking-wider mb-1">
                Mensagem — Proprietários em Dia (Somente Boleto)
              </label>
              <textarea
                v-model="templatesLote.mensagem_adimplente"
                rows="5"
                class="w-full p-3 border border-slate-300 rounded-xl text-xs leading-relaxed focus:outline-none focus:ring-2 focus:ring-emerald-500"
              ></textarea>
            </div>

            <div v-if="anexarInadimplenciaGlobal">
              <label class="block font-semibold text-rose-800 uppercase tracking-wider mb-1">
                Mensagem — Proprietários com Inadimplência (Boleto + PDF(s) de Aviso de Débito)
              </label>
              <textarea
                v-model="templatesLote.mensagem_inadimplente"
                rows="6"
                class="w-full p-3 border border-rose-300 bg-rose-50/20 rounded-xl text-xs leading-relaxed focus:outline-none focus:ring-2 focus:ring-rose-500"
              ></textarea>
            </div>

            <p class="text-[11px] text-slate-400">
              Variáveis automáticas:
              <code>{nome}</code>, <code>{unidades}</code>, <code>{unidades_inadimplentes}</code>,
              <code>{condominio}</code>, <code>{mes_referencia}</code>, <code>{data_vencimento}</code>, <code>{valor_inadimplencia}</code>.
            </p>
          </div>
        </div>

        <div class="p-4 bg-slate-50 border-t border-slate-200 flex justify-end gap-3">
          <button
            type="button"
            @click="modalLoteAberto = false"
            :disabled="enviandoLote"
            class="px-4 py-2 border border-slate-300 rounded-xl text-sm font-medium text-slate-700 bg-white hover:bg-slate-100 disabled:opacity-50"
          >
            {{ resultadoLote ? 'Fechar' : 'Cancelar' }}
          </button>
          <button
            v-if="!resultadoLote"
            type="button"
            @click="confirmarDisparoLote"
            :disabled="enviandoLote || prontosParaDisparoLote.length === 0"
            class="px-5 py-2 bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white rounded-xl text-sm font-semibold shadow-sm transition"
          >
            {{ enviandoLote ? 'Enviando...' : `Confirmar e Disparar (${prontosParaDisparoLote.length})` }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from "vue"
import { financeiroApi } from "@/api/financeiro"
import {
  normalizarTelefoneWhatsApp,
  formatarTelefoneExibicao,
  primeiroNome,
  montarUrlWaMe,
} from "@/utils/whatsapp"

const carregando = ref(false)
const condominioInfo = ref({ id: null, nome: "" })
const periodos = ref([])
const periodoSelecionadoId = ref(null)

const mesReferencia = ref("")
const dataVencimentoTexto = ref("")
const anexarInadimplenciaGlobal = ref(true)

const destinatarios = ref([])
const totalUnidades = ref(0)

// Pasta de boletos (mapa: numeroUnidade -> Array<File>)
const inputPastaRef = ref(null)
const inputArquivosRef = ref(null)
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

const abrirSeletorPasta = () => {
  if (inputPastaRef.value) {
    inputPastaRef.value.value = ""
    inputPastaRef.value.click()
  }
}

const abrirSeletorArquivos = () => {
  if (inputArquivosRef.value) {
    inputArquivosRef.value.value = ""
    inputArquivosRef.value.click()
  }
}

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

const processarArquivosSelecionados = async (event) => {
  const files = Array.from(event.target.files || []).filter((f) =>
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
      alert(err.response?.data?.detail || "Falha ao gerar o link seguro do boleto para WhatsApp.")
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

const adicionarArquivoExtraIndividual = (e) => {
  const novos = Array.from(e.target.files || [])
  arquivosExtrasIndividual.value.push(...novos)
  e.target.value = ""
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
