<template>
  <div class="space-y-6">
    <!-- Cabeçalho Principal -->
    <div class="bg-gradient-to-r from-blue-900 via-indigo-900 to-slate-900 rounded-2xl p-5 sm:p-6 text-white shadow-xl shadow-blue-950/20">
      <div class="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <div class="flex flex-wrap items-center gap-2">
            <span class="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-white/15 text-blue-100 border border-white/20">
              Áreas de Lazer & Convivência
            </span>
            <span
              v-if="isGestor"
              class="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-500/20 text-amber-200 border border-amber-400/30"
            >
              Controle Geral (Síndico / Subsíndico)
            </span>
          </div>
          <h1 class="text-xl sm:text-2xl font-extrabold mt-2 tracking-tight">
            Calendário de Reserva • {{ espacoSelecionado?.nome || "Deck" }}
          </h1>
          <p class="text-blue-100/90 text-xs mt-1 max-w-2xl">
            {{
              espacoSelecionado?.descricao ||
              "Consulte a disponibilidade em tempo real, realize reservas, reagende ou cancele conforme as regras do condomínio."
            }}
          </p>
        </div>

        <div class="flex flex-wrap items-center gap-2.5">
          <!-- Seletor de espaço caso o condomínio tenha mais de um (Ex: Deck 1, Deck 2, Salão) -->
          <div v-if="espacos.length > 1" class="min-w-[180px]">
            <select
              v-model="espacoSelecionadoId"
              @change="recarregarTudo"
              class="w-full bg-slate-950/70 border border-white/25 text-white text-xs font-semibold rounded-xl px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-400"
            >
              <option v-for="e in espacos" :key="e.id" :value="e.id" class="bg-slate-900">
                {{ e.nome }}
              </option>
            </select>
          </div>

          <button
            v-if="podeReservar"
            type="button"
            @click="abrirModalNovaReserva()"
            class="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs shadow-lg shadow-emerald-500/20 transition cursor-pointer"
          >
            <span>+</span>
            <span>Nova Reserva</span>
          </button>

          <button
            v-if="isGestor"
            type="button"
            @click="abrirModalBloqueio()"
            class="inline-flex items-center gap-1.5 px-3.5 py-2.5 rounded-xl bg-white/10 hover:bg-white/20 border border-white/20 text-white font-semibold text-xs transition cursor-pointer"
          >
            <span>🔒</span>
            <span>Bloquear Data</span>
          </button>

          <button
            v-if="isGestor"
            type="button"
            @click="abrirModalRegras()"
            class="inline-flex items-center gap-1.5 px-3.5 py-2.5 rounded-xl bg-white/10 hover:bg-white/20 border border-white/20 text-white font-semibold text-xs transition cursor-pointer"
          >
            <span>⚙️</span>
            <span>Regras do Espaço</span>
          </button>
        </div>
      </div>

      <!-- Resumo rápido de regras do espaço ativo -->
      <div v-if="espacoSelecionado" class="mt-4 pt-4 border-t border-white/15 grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5 text-xs">
        <div class="bg-white/10 rounded-xl px-3 py-2">
          <span class="text-blue-200/80 block text-[10px] uppercase tracking-wider">Capacidade</span>
          <strong class="text-white">{{ espacoSelecionado.capacidade_pessoas }} pessoas</strong>
        </div>
        <div class="bg-white/10 rounded-xl px-3 py-2">
          <span class="text-blue-200/80 block text-[10px] uppercase tracking-wider">Taxa de Uso</span>
          <strong class="text-white">
            {{ Number(espacoSelecionado.taxa_reserva) > 0 ? formatarMoeda(espacoSelecionado.taxa_reserva) : "Gratuito" }}
          </strong>
        </div>
        <div class="bg-white/10 rounded-xl px-3 py-2">
          <span class="text-blue-200/80 block text-[10px] uppercase tracking-wider">Antecedência</span>
          <strong class="text-white">
            {{ espacoSelecionado.antecedencia_minima_dias }}d a {{ espacoSelecionado.antecedencia_maxima_dias }}d
          </strong>
        </div>
        <div class="bg-white/10 rounded-xl px-3 py-2">
          <span class="text-blue-200/80 block text-[10px] uppercase tracking-wider">Prazo Reagendar/Cancelar</span>
          <strong class="text-white">Até {{ espacoSelecionado.prazo_cancelamento_dias }} dia(s) antes</strong>
        </div>
        <div class="bg-white/10 rounded-xl px-3 py-2">
          <span class="text-blue-200/80 block text-[10px] uppercase tracking-wider">Limite Mensal</span>
          <strong class="text-white">
            {{
              espacoSelecionado.limite_reservas_mes_unidade > 0
                ? `${espacoSelecionado.limite_reservas_mes_unidade} por unidade`
                : "Sem limite"
            }}
          </strong>
        </div>
        <div class="bg-white/10 rounded-xl px-3 py-2">
          <span class="text-blue-200/80 block text-[10px] uppercase tracking-wider">Confirmação</span>
          <strong class="text-white">
            {{ espacoSelecionado.exigir_aprovacao ? "Aprovação do Síndico" : "Automática na Hora" }}
          </strong>
        </div>
      </div>
    </div>

    <!-- Alerta Global -->
    <div
      v-if="feedback.mensagem"
      :class="
        feedback.tipo === 'erro'
          ? 'bg-rose-50 border-rose-200 text-rose-800'
          : 'bg-emerald-50 border-emerald-200 text-emerald-800'
      "
      class="p-4 rounded-2xl border text-xs flex items-center justify-between shadow-sm"
    >
      <div class="flex items-center gap-2 font-medium">
        <span>{{ feedback.tipo === "erro" ? "⚠️" : "✅" }}</span>
        <span>{{ feedback.mensagem }}</span>
      </div>
      <button type="button" @click="feedback.mensagem = ''" class="font-bold text-sm px-2 cursor-pointer">&times;</button>
    </div>

    <!-- Aviso de Reservas Pendentes de Aprovação (Síndico / Subsíndico) -->
    <div
      v-if="isGestor && reservasPendentes.length > 0"
      class="bg-amber-50 border border-amber-200 rounded-2xl p-4 shadow-sm space-y-3"
    >
      <div class="flex items-center justify-between">
        <h3 class="text-xs font-bold text-amber-900 uppercase tracking-wider flex items-center gap-2">
          <span>⏳</span> Solicitações Pendentes de Aprovação ({{ reservasPendentes.length }})
        </h3>
      </div>
      <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
        <div
          v-for="p in reservasPendentes"
          :key="p.id"
          class="bg-white rounded-xl p-3.5 border border-amber-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs"
        >
          <div>
            <p class="font-bold text-slate-900">
              {{ formatarDataBR(p.data_reserva) }} • {{ p.unidade_identificador }}
              <span v-if="p.espaco_nome" class="text-slate-500 font-normal">({{ p.espaco_nome }})</span>
            </p>
            <p class="text-slate-600 mt-0.5">
              Responsável: <strong>{{ p.responsavel_nome || "Morador" }}</strong>
              <span v-if="p.titulo_evento"> • {{ p.titulo_evento }}</span>
            </p>
          </div>
          <div class="flex items-center gap-2 shrink-0">
            <button
              type="button"
              @click="aprovarReserva(p)"
              class="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-xs transition cursor-pointer"
            >
              Aprovar
            </button>
            <button
              type="button"
              @click="abrirModalCancelar(p, 'recusar')"
              class="px-3 py-1.5 rounded-lg bg-rose-100 hover:bg-rose-200 text-rose-800 font-bold text-xs transition cursor-pointer"
            >
              Recusar
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- Grid Principal: Calendário Compartilhado + Painel Lateral -->
    <div class="grid grid-cols-1 xl:grid-cols-3 gap-6">
      <!-- COLUNA ESQUERDA (2/3): CALENDÁRIO MENSAL PARA TODOS -->
      <div class="xl:col-span-2 bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <!-- Barra Superior do Calendário -->
        <div class="p-4 sm:p-5 border-b border-slate-200 flex flex-wrap items-center justify-between gap-3 bg-slate-50/70">
          <div class="flex items-center gap-2">
            <button
              type="button"
              @click="mudarMes(-1)"
              class="p-2 rounded-xl bg-white border border-slate-200 hover:bg-slate-100 text-slate-700 transition cursor-pointer"
              title="Mês anterior"
            >
              <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7" />
              </svg>
            </button>
            <div class="min-w-[170px] text-center">
              <h2 class="text-sm sm:text-base font-extrabold text-slate-900 capitalize">
                {{ tituloMesAtual }}
              </h2>
            </div>
            <button
              type="button"
              @click="mudarMes(1)"
              class="p-2 rounded-xl bg-white border border-slate-200 hover:bg-slate-100 text-slate-700 transition cursor-pointer"
              title="Próximo mês"
            >
              <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
              </svg>
            </button>
            <button
              type="button"
              @click="irParaHoje"
              class="px-3 py-1.5 rounded-xl bg-white border border-slate-200 hover:bg-slate-100 text-xs font-semibold text-slate-700 transition cursor-pointer"
            >
              Hoje
            </button>
          </div>

          <!-- Legenda -->
          <div class="flex flex-wrap items-center gap-3 text-[11px] font-medium text-slate-600">
            <span class="inline-flex items-center gap-1.5">
              <span class="w-2.5 h-2.5 rounded-full bg-emerald-500"></span> Livre
            </span>
            <span class="inline-flex items-center gap-1.5">
              <span class="w-2.5 h-2.5 rounded-full bg-blue-600"></span> Minha Reserva
            </span>
            <span class="inline-flex items-center gap-1.5">
              <span class="w-2.5 h-2.5 rounded-full bg-rose-500"></span> Reservado
            </span>
            <span class="inline-flex items-center gap-1.5">
              <span class="w-2.5 h-2.5 rounded-full bg-amber-500"></span> Pendente
            </span>
            <span class="inline-flex items-center gap-1.5">
              <span class="w-2.5 h-2.5 rounded-full bg-slate-500"></span> Bloqueado
            </span>
          </div>
        </div>

        <!-- Cabeçalho Dias da Semana -->
        <div class="grid grid-cols-7 bg-slate-100 border-b border-slate-200 text-center text-[11px] font-bold uppercase tracking-wider text-slate-500">
          <div v-for="diaSemana in ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb']" :key="diaSemana" class="py-2.5">
            {{ diaSemana }}
          </div>
        </div>

        <!-- Grade de Dias -->
        <div v-if="carregando" class="p-12 text-center text-xs text-slate-400">
          Carregando calendário de reservas...
        </div>

        <div v-else class="grid grid-cols-7 auto-rows-fr">
          <div
            v-for="celula in diasCalendario"
            :key="celula.chave"
            @click="clicarDiaCalendario(celula)"
            :class="[
              !celula.mesAtual ? 'bg-slate-50/70 text-slate-300' : 'bg-white',
              celula.interativo ? 'cursor-pointer hover:bg-blue-50/40' : '',
              diaSelecionadoIso === celula.iso ? 'ring-2 ring-inset ring-blue-500 bg-blue-50/30' : ''
            ]"
            class="min-h-[92px] sm:min-h-[112px] p-1.5 sm:p-2 border-b border-r border-slate-100 flex flex-col justify-between transition"
          >
            <!-- Número do Dia + Indicador Hoje -->
            <div class="flex items-center justify-between">
              <span
                :class="[
                  celula.ehHoje
                    ? 'bg-blue-600 text-white font-extrabold w-6 h-6 rounded-full flex items-center justify-center shadow-sm'
                    : celula.mesAtual
                      ? celula.passado
                        ? 'text-slate-400 font-medium'
                        : 'text-slate-800 font-bold'
                      : 'text-slate-300'
                ]"
                class="text-xs"
              >
                {{ celula.dia }}
              </span>

              <span
                v-if="celula.mesAtual && !celula.passado && celula.reservasAtivas.length === 0 && celula.bloqueios.length === 0"
                class="hidden sm:inline-block text-[10px] font-semibold text-emerald-600 bg-emerald-50 px-1.5 py-0.5 rounded-md border border-emerald-200/70"
              >
                Livre
              </span>
            </div>

            <!-- Eventos do Dia (Bloqueios e Reservas) -->
            <div v-if="celula.mesAtual" class="mt-1.5 space-y-1">
              <!-- Bloqueios -->
              <div
                v-for="b in celula.bloqueios"
                :key="'b-' + b.id"
                class="px-1.5 py-1 rounded-lg bg-slate-700 text-white text-[10px] font-semibold truncate"
                :title="`Bloqueado: ${b.motivo} (${b.turno_display})`"
              >
                🔒 {{ b.motivo }}
              </div>

              <!-- Reservas Ativas -->
              <div
                v-for="r in celula.reservasAtivas"
                :key="'r-' + r.id"
                :class="[
                  r.status === 'PENDENTE'
                    ? 'bg-amber-100 text-amber-900 border border-amber-300'
                    : r.minha_reserva
                      ? 'bg-blue-600 text-white shadow-xs'
                      : 'bg-rose-100 text-rose-900 border border-rose-200'
                ]"
                class="px-1.5 py-1 rounded-lg text-[10px] font-bold truncate leading-tight"
                :title="descricaoTooltipReserva(r)"
              >
                <span v-if="r.minha_reserva">★ </span>
                <span>{{ r.unidade_identificador }}</span>
                <span v-if="espacoSelecionado?.permite_turnos && r.turno !== 'DIA_INTEIRO'" class="font-normal">
                  • {{ r.turno === "DIURNO" ? "Diurno" : "Noturno" }}
                </span>
                <span v-if="isGestor && r.responsavel_nome" class="block font-normal opacity-90 truncate">
                  {{ r.responsavel_nome.split(" ")[0] }}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- COLUNA DIREITA (1/3): DETALHES DO DIA SELECIONADO & MINHAS RESERVAS -->
      <div class="space-y-6">
        <!-- Card 1: Detalhes do Dia Selecionado -->
        <div class="bg-white rounded-2xl p-5 border border-slate-200 shadow-sm space-y-4">
          <div class="flex items-center justify-between border-b border-slate-100 pb-3">
            <div>
              <span class="text-[10px] font-bold uppercase tracking-wider text-slate-400">Data Selecionada</span>
              <h3 class="text-sm font-extrabold text-slate-900">
                {{ diaSelecionadoIso ? formatarDataExtenso(diaSelecionadoIso) : "Selecione um dia no calendário" }}
              </h3>
            </div>
            <button
              v-if="diaSelecionadoIso && podeReservarNoDiaSelecionado"
              type="button"
              @click="abrirModalNovaReserva(diaSelecionadoIso)"
              class="px-3 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold shadow-xs transition cursor-pointer"
            >
              Reservar Data
            </button>
          </div>

          <!-- Bloqueios na data selecionada -->
          <div v-if="bloqueiosDiaSelecionado.length > 0" class="space-y-2">
            <div
              v-for="b in bloqueiosDiaSelecionado"
              :key="b.id"
              class="p-3 rounded-xl bg-slate-100 border border-slate-300 text-xs flex items-start justify-between gap-2"
            >
              <div>
                <span class="font-bold text-slate-800 block">🔒 Data Bloqueada ({{ b.turno_display }})</span>
                <p class="text-slate-600 mt-0.5">{{ b.motivo }}</p>
              </div>
              <button
                v-if="isGestor"
                type="button"
                @click="removerBloqueio(b)"
                class="text-rose-600 hover:text-rose-800 font-bold text-[11px] shrink-0 cursor-pointer"
              >
                Desbloquear
              </button>
            </div>
          </div>

          <!-- Reservas na data selecionada -->
          <div v-if="reservasDiaSelecionado.length > 0" class="space-y-3">
            <div
              v-for="r in reservasDiaSelecionado"
              :key="r.id"
              class="p-3.5 rounded-xl border text-xs space-y-2"
              :class="
                r.minha_reserva
                  ? 'bg-blue-50/60 border-blue-200'
                  : r.status === 'PENDENTE'
                    ? 'bg-amber-50/70 border-amber-200'
                    : 'bg-slate-50 border-slate-200'
              "
            >
              <div class="flex items-center justify-between gap-2">
                <span class="font-extrabold text-slate-900 text-sm">
                  {{ r.unidade_identificador }}
                  <span v-if="r.unidade_bloco" class="text-xs font-normal text-slate-500">({{ r.unidade_bloco }})</span>
                </span>
                <span :class="badgeStatusClass(r.status)" class="px-2 py-0.5 rounded-full text-[10px] font-bold">
                  {{ r.status_display }}
                </span>
              </div>

              <div class="text-slate-600 space-y-1">
                <p>
                  <strong>Turno:</strong> {{ r.turno_display }}
                </p>
                <p v-if="r.responsavel_nome">
                  <strong>Responsável:</strong> {{ r.responsavel_nome }}
                </p>
                <p v-if="isGestor && r.responsavel_telefone">
                  <strong>Contato:</strong> {{ r.responsavel_telefone }}
                </p>
                <p v-if="r.titulo_evento">
                  <strong>Evento:</strong> {{ r.titulo_evento }}
                </p>
                <p v-if="r.quantidade_convidados > 0">
                  <strong>Convidados estimados:</strong> {{ r.quantidade_convidados }}
                </p>
                <p v-if="r.data_anterior" class="text-[11px] text-indigo-700 font-medium">
                  ↻ Reagendada (anterior: {{ formatarDataBR(r.data_anterior) }})
                </p>
              </div>

              <!-- Botões de Ação (Dono da Reserva ou Síndico/Subsíndico) -->
              <div
                v-if="r.pode_gerenciar && ['CONFIRMADA', 'PENDENTE'].includes(r.status)"
                class="pt-2 border-t border-slate-200/80 flex flex-wrap items-center gap-2"
              >
                <button
                  v-if="isGestor && r.status === 'PENDENTE'"
                  type="button"
                  @click="aprovarReserva(r)"
                  class="px-2.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-[11px] transition cursor-pointer"
                >
                  Aprovar
                </button>
                <button
                  type="button"
                  @click="abrirModalReagendar(r)"
                  class="px-2.5 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-bold text-[11px] transition cursor-pointer"
                >
                  Reagendar
                </button>
                <button
                  type="button"
                  @click="abrirModalCancelar(r, 'cancelar')"
                  class="px-2.5 py-1.5 rounded-lg bg-rose-100 hover:bg-rose-200 text-rose-800 font-bold text-[11px] transition cursor-pointer"
                >
                  Cancelar Reserva
                </button>
              </div>
            </div>
          </div>

          <div
            v-else-if="bloqueiosDiaSelecionado.length === 0"
            class="py-6 text-center text-xs text-slate-500 bg-slate-50 rounded-xl border border-dashed border-slate-200"
          >
            <p class="font-semibold text-emerald-700">✓ Data Livre no Calendário</p>
            <p class="text-[11px] text-slate-400 mt-1">
              {{
                podeReservarNoDiaSelecionado
                  ? 'Clique em "Reservar Data" para agendar o espaço.'
                  : "Nenhuma ocupação registrada para este dia."
              }}
            </p>
          </div>
        </div>

        <!-- Card 2: Minhas Próximas Reservas (Visão rápida do Morador / Usuário) -->
        <div class="bg-white rounded-2xl p-5 border border-slate-200 shadow-sm space-y-3">
          <h3 class="text-xs font-bold text-slate-700 uppercase tracking-wider flex items-center justify-between">
            <span>📌 Minhas Reservas Ativas</span>
            <span class="px-2 py-0.5 rounded-full bg-blue-100 text-blue-800 text-[10px]">
              {{ minhasReservasAtivas.length }}
            </span>
          </h3>

          <div v-if="minhasReservasAtivas.length === 0" class="text-xs text-slate-400 py-4 text-center">
            Você não possui reservas futuras ativas no momento.
          </div>

          <div v-else class="space-y-2.5">
            <div
              v-for="mr in minhasReservasAtivas"
              :key="mr.id"
              class="p-3 rounded-xl bg-slate-50 border border-slate-200 text-xs space-y-2"
            >
              <div class="flex items-center justify-between">
                <strong class="text-slate-900">
                  {{ formatarDataBR(mr.data_reserva) }} • {{ mr.unidade_identificador }}
                </strong>
                <span :class="badgeStatusClass(mr.status)" class="px-2 py-0.5 rounded-full text-[10px] font-bold">
                  {{ mr.status_display }}
                </span>
              </div>
              <p class="text-[11px] text-slate-500">
                {{ mr.espaco_nome }} ({{ mr.turno_display }})
                <span v-if="mr.titulo_evento"> • {{ mr.titulo_evento }}</span>
              </p>
              <div class="flex items-center gap-2 pt-1">
                <button
                  type="button"
                  @click="abrirModalReagendar(mr)"
                  class="px-2.5 py-1 rounded-lg bg-indigo-50 hover:bg-indigo-100 text-indigo-700 border border-indigo-200 font-semibold text-[11px] transition cursor-pointer"
                >
                  Reagendar
                </button>
                <button
                  type="button"
                  @click="abrirModalCancelar(mr, 'cancelar')"
                  class="px-2.5 py-1 rounded-lg bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 font-semibold text-[11px] transition cursor-pointer"
                >
                  Cancelar
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- PAINEL DE CONTROLE GERAL & HISTÓRICO (Visão Completa para Síndico/Subsíndico e Consulta para Todos) -->
    <div class="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
      <div class="p-4 sm:p-5 border-b border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h3 class="text-sm font-extrabold text-slate-900">
            {{ isGestor ? "Controle Geral de Reservas do Condomínio" : "Lista de Reservas do Mês" }}
          </h3>
          <p class="text-xs text-slate-500">
            {{
              isGestor
                ? "Acompanhe todas as reservas, responsáveis, reagendamentos e cancelamentos com controle administrativo total."
                : "Relação consolidada das datas reservadas neste mês."
            }}
          </p>
        </div>

        <div class="flex flex-wrap items-center gap-2">
          <select
            v-model="filtroStatusTabela"
            class="px-3 py-1.5 rounded-xl border border-slate-300 bg-white text-xs font-medium text-slate-700 focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="ATIVAS">Confirmadas & Pendentes</option>
            <option value="TODAS">Todas (Incluir Canceladas/Recusadas)</option>
            <option value="MINHAS">Apenas Minhas Unidades</option>
          </select>
        </div>
      </div>

      <div class="overflow-x-auto">
        <table class="w-full text-left text-xs border-collapse">
          <thead>
            <tr class="bg-slate-50 border-b border-slate-200 text-slate-500 font-bold uppercase tracking-wider text-[11px]">
              <th class="p-3.5">Data / Turno</th>
              <th class="p-3.5">Unidade</th>
              <th v-if="isGestor || isEquipeLeitura" class="p-3.5">Morador Responsável</th>
              <th class="p-3.5">Status</th>
              <th class="p-3.5">Histórico / Observações</th>
              <th class="p-3.5 text-right">Ações</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100 text-slate-700">
            <tr v-if="reservasFiltradasTabela.length === 0">
              <td :colspan="isGestor || isEquipeLeitura ? 6 : 5" class="p-8 text-center text-slate-400">
                Nenhuma reserva encontrada para o filtro selecionado neste mês.
              </td>
            </tr>
            <tr v-for="r in reservasFiltradasTabela" :key="r.id" class="hover:bg-slate-50/80 transition">
              <td class="p-3.5 whitespace-nowrap">
                <div class="font-bold text-slate-900">{{ formatarDataBR(r.data_reserva) }}</div>
                <div class="text-[11px] text-slate-500">{{ r.turno_display }}</div>
              </td>
              <td class="p-3.5 whitespace-nowrap">
                <span class="font-bold text-slate-800">{{ r.unidade_identificador }}</span>
                <span v-if="r.unidade_bloco" class="text-slate-400 ml-1">({{ r.unidade_bloco }})</span>
                <span
                  v-if="r.minha_reserva"
                  class="ml-1.5 px-1.5 py-0.5 rounded bg-blue-100 text-blue-800 font-bold text-[10px]"
                >
                  Minha
                </span>
              </td>
              <td v-if="isGestor || isEquipeLeitura" class="p-3.5">
                <div class="font-semibold text-slate-800">{{ r.responsavel_nome || "—" }}</div>
                <div v-if="isGestor && r.responsavel_telefone" class="text-[11px] text-slate-500">
                  {{ r.responsavel_telefone }}
                </div>
              </td>
              <td class="p-3.5 whitespace-nowrap">
                <span :class="badgeStatusClass(r.status)" class="px-2.5 py-0.5 rounded-full text-[10px] font-bold">
                  {{ r.status_display }}
                </span>
              </td>
              <td class="p-3.5 max-w-xs">
                <div v-if="r.titulo_evento" class="font-medium text-slate-800 truncate">{{ r.titulo_evento }}</div>
                <div v-if="r.data_anterior" class="text-[11px] text-indigo-600">
                  Reagendado de {{ formatarDataBR(r.data_anterior) }} ({{ r.total_reagendamentos }}x)
                </div>
                <div v-if="r.motivo_cancelamento" class="text-[11px] text-rose-600 truncate" :title="r.motivo_cancelamento">
                  {{ r.motivo_cancelamento }}
                </div>
                <span v-if="!r.titulo_evento && !r.data_anterior && !r.motivo_cancelamento" class="text-slate-400">—</span>
              </td>
              <td class="p-3.5 text-right whitespace-nowrap space-x-1.5">
                <template v-if="r.pode_gerenciar && ['CONFIRMADA', 'PENDENTE'].includes(r.status)">
                  <button
                    v-if="isGestor && r.status === 'PENDENTE'"
                    type="button"
                    @click="aprovarReserva(r)"
                    class="px-2.5 py-1 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-semibold text-[11px] transition cursor-pointer"
                  >
                    Aprovar
                  </button>
                  <button
                    type="button"
                    @click="abrirModalReagendar(r)"
                    class="px-2.5 py-1 rounded-lg bg-indigo-50 hover:bg-indigo-100 text-indigo-700 border border-indigo-200 font-semibold text-[11px] transition cursor-pointer"
                  >
                    Reagendar
                  </button>
                  <button
                    type="button"
                    @click="abrirModalCancelar(r, 'cancelar')"
                    class="px-2.5 py-1 rounded-lg bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 font-semibold text-[11px] transition cursor-pointer"
                  >
                    Cancelar
                  </button>
                </template>
                <span v-else class="text-slate-400 text-[11px]">—</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- ===================================================================== -->
    <!-- MODAL 1: NOVA RESERVA                                                 -->
    <!-- ===================================================================== -->
    <div
      v-if="modalNova.aberto"
      @click.self="!salvando && (modalNova.aberto = false)"
      class="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/65 backdrop-blur-xs p-4"
    >
      <div class="bg-white rounded-2xl shadow-2xl border border-slate-200 w-full max-w-lg overflow-hidden flex flex-col max-h-[90vh]">
        <div class="px-5 py-4 bg-slate-900 text-white flex items-center justify-between">
          <div>
            <h3 class="font-bold text-sm">Nova Reserva • {{ espacoSelecionado?.nome }}</h3>
            <p class="text-[11px] text-slate-300">
              {{ isGestor ? "Agendamento pela Administração ou Morador" : "Agendamento para sua unidade" }}
            </p>
          </div>
          <button type="button" @click="modalNova.aberto = false" class="text-slate-400 hover:text-white text-lg font-bold cursor-pointer">
            &times;
          </button>
        </div>

        <form @submit.prevent="salvarNovaReserva" class="p-5 space-y-4 text-xs overflow-y-auto">
          <div v-if="modalNova.erro" class="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 font-medium">
            ⚠️ {{ modalNova.erro }}
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label class="block font-bold text-slate-700 mb-1">Unidade *</label>
              <select
                v-model="modalNova.form.unidade"
                required
                class="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="" disabled>Selecione a unidade...</option>
                <option v-for="u in unidadesDisponiveisSelect" :key="u.id" :value="u.id">
                  {{ u.identificador }}{{ u.bloco_torre ? ` (${u.bloco_torre})` : "" }}
                </option>
              </select>
            </div>

            <div>
              <label class="block font-bold text-slate-700 mb-1">Data da Reserva *</label>
              <input
                v-model="modalNova.form.data_reserva"
                type="date"
                required
                class="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
          </div>

          <div v-if="espacoSelecionado?.permite_turnos">
            <label class="block font-bold text-slate-700 mb-1">Turno *</label>
            <select
              v-model="modalNova.form.turno"
              class="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="DIA_INTEIRO">Dia Inteiro</option>
              <option value="DIURNO">Diurno (Manhã / Tarde)</option>
              <option value="NOTURNO">Noturno</option>
            </select>
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div class="sm:col-span-2">
              <label class="block font-bold text-slate-700 mb-1">Ocasião / Evento (Opcional)</label>
              <input
                v-model="modalNova.form.titulo_evento"
                type="text"
                placeholder="Ex: Aniversário, Confraternização em família"
                class="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div>
              <label class="block font-bold text-slate-700 mb-1">Convidados</label>
              <input
                v-model.number="modalNova.form.quantidade_convidados"
                type="number"
                min="0"
                :max="isGestor ? 999 : espacoSelecionado?.capacidade_pessoas || 200"
                class="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
          </div>

          <div>
            <label class="block font-bold text-slate-700 mb-1">Observações (Opcional)</label>
            <textarea
              v-model="modalNova.form.observacoes"
              rows="2"
              placeholder="Alguma observação para a portaria ou administração..."
              class="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500"
            ></textarea>
          </div>

          <!-- Termo de Uso -->
          <div v-if="espacoSelecionado?.termo_uso" class="p-3 rounded-xl bg-slate-50 border border-slate-200 space-y-2">
            <span class="block font-bold text-slate-700 text-[11px] uppercase tracking-wider">
              Termo de Responsabilidade & Uso
            </span>
            <p class="text-[11px] text-slate-600 whitespace-pre-line max-h-28 overflow-y-auto leading-relaxed">
              {{ espacoSelecionado.termo_uso }}
            </p>
            <label class="flex items-start gap-2 pt-1 cursor-pointer">
              <input
                v-model="modalNova.form.aceitou_termo"
                type="checkbox"
                required
                class="mt-0.5 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
              />
              <span class="text-slate-700 font-semibold">
                Declaro ciência e concordo com as normas de uso do {{ espacoSelecionado.nome }}.
              </span>
            </label>
          </div>

          <div class="pt-3 border-t border-slate-200 flex items-center justify-end gap-2">
            <button
              type="button"
              @click="modalNova.aberto = false"
              class="px-4 py-2 rounded-xl border border-slate-300 text-slate-700 font-semibold hover:bg-slate-50 transition cursor-pointer"
            >
              Cancelar
            </button>
            <button
              type="submit"
              :disabled="salvando"
              class="px-5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-bold shadow transition disabled:opacity-50 cursor-pointer"
            >
              {{ salvando ? "Confirmando..." : "Confirmar Reserva" }}
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- ===================================================================== -->
    <!-- MODAL 2: REAGENDAR RESERVA                                            -->
    <!-- ===================================================================== -->
    <div
      v-if="modalReagendar.aberto"
      @click.self="!salvando && (modalReagendar.aberto = false)"
      class="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/65 backdrop-blur-xs p-4"
    >
      <div class="bg-white rounded-2xl shadow-2xl border border-slate-200 w-full max-w-md overflow-hidden">
        <div class="px-5 py-4 bg-indigo-950 text-white flex items-center justify-between">
          <div>
            <h3 class="font-bold text-sm">Reagendar Reserva</h3>
            <p class="text-[11px] text-indigo-200">
              {{ modalReagendar.reserva?.unidade_identificador }} • Atual:
              {{ formatarDataBR(modalReagendar.reserva?.data_reserva) }}
            </p>
          </div>
          <button type="button" @click="modalReagendar.aberto = false" class="text-indigo-200 hover:text-white text-lg font-bold cursor-pointer">
            &times;
          </button>
        </div>

        <form @submit.prevent="confirmarReagendamento" class="p-5 space-y-4 text-xs">
          <div v-if="modalReagendar.erro" class="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 font-medium">
            ⚠️ {{ modalReagendar.erro }}
          </div>

          <div class="p-3 rounded-xl bg-indigo-50 border border-indigo-200 text-indigo-900 text-[11px] leading-relaxed">
            Ao confirmar o reagendamento, a data atual
            <strong>({{ formatarDataBR(modalReagendar.reserva?.data_reserva) }})</strong> será automaticamente liberada no calendário para outros moradores.
          </div>

          <div>
            <label class="block font-bold text-slate-700 mb-1">Nova Data Desejada *</label>
            <input
              v-model="modalReagendar.nova_data"
              type="date"
              required
              class="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white text-slate-800 focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>

          <div v-if="espacoSelecionado?.permite_turnos">
            <label class="block font-bold text-slate-700 mb-1">Turno *</label>
            <select
              v-model="modalReagendar.turno"
              class="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white text-slate-800 focus:outline-none focus:ring-2 focus:ring-indigo-500"
            >
              <option value="DIA_INTEIRO">Dia Inteiro</option>
              <option value="DIURNO">Diurno (Manhã / Tarde)</option>
              <option value="NOTURNO">Noturno</option>
            </select>
          </div>

          <div>
            <label class="block font-bold text-slate-700 mb-1">Motivo / Observação (Opcional)</label>
            <input
              v-model="modalReagendar.motivo"
              type="text"
              placeholder="Ex: Mudança na data da comemoração"
              class="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white text-slate-800 focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>

          <div class="pt-3 border-t border-slate-200 flex items-center justify-end gap-2">
            <button
              type="button"
              @click="modalReagendar.aberto = false"
              class="px-4 py-2 rounded-xl border border-slate-300 text-slate-700 font-semibold hover:bg-slate-50 transition cursor-pointer"
            >
              Voltar
            </button>
            <button
              type="submit"
              :disabled="salvando"
              class="px-5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-bold shadow transition disabled:opacity-50 cursor-pointer"
            >
              {{ salvando ? "Reagendando..." : "Confirmar Nova Data" }}
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- ===================================================================== -->
    <!-- MODAL 3: CANCELAR OU RECUSAR RESERVA                                  -->
    <!-- ===================================================================== -->
    <div
      v-if="modalCancelar.aberto"
      @click.self="!salvando && (modalCancelar.aberto = false)"
      class="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/65 backdrop-blur-xs p-4"
    >
      <div class="bg-white rounded-2xl shadow-2xl border border-slate-200 w-full max-w-md overflow-hidden">
        <div class="px-5 py-4 bg-rose-950 text-white flex items-center justify-between">
          <div>
            <h3 class="font-bold text-sm">
              {{ modalCancelar.modo === "recusar" ? "Recusar Solicitação de Reserva" : "Cancelar Reserva" }}
            </h3>
            <p class="text-[11px] text-rose-200">
              {{ modalCancelar.reserva?.unidade_identificador }} •
              {{ formatarDataBR(modalCancelar.reserva?.data_reserva) }}
            </p>
          </div>
          <button type="button" @click="modalCancelar.aberto = false" class="text-rose-200 hover:text-white text-lg font-bold cursor-pointer">
            &times;
          </button>
        </div>

        <form @submit.prevent="confirmarCancelamentoOuRecusa" class="p-5 space-y-4 text-xs">
          <div v-if="modalCancelar.erro" class="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 font-medium">
            ⚠️ {{ modalCancelar.erro }}
          </div>

          <p class="text-slate-600 leading-relaxed">
            Tem certeza que deseja
            <strong>{{ modalCancelar.modo === "recusar" ? "recusar" : "cancelar" }}</strong>
            a reserva da unidade <strong>{{ modalCancelar.reserva?.unidade_identificador }}</strong> para o dia
            <strong>{{ formatarDataBR(modalCancelar.reserva?.data_reserva) }}</strong>? A data ficará livre imediatamente no calendário.
          </p>

          <div>
            <label class="block font-bold text-slate-700 mb-1">
              Motivo {{ isGestor && !modalCancelar.reserva?.minha_reserva ? "*" : "(Opcional)" }}
            </label>
            <textarea
              v-model="modalCancelar.motivo"
              :required="isGestor && !modalCancelar.reserva?.minha_reserva"
              rows="2"
              placeholder="Informe o motivo (será registrado e enviado ao morador)..."
              class="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white text-slate-800 focus:outline-none focus:ring-2 focus:ring-rose-500"
            ></textarea>
          </div>

          <div class="pt-3 border-t border-slate-200 flex items-center justify-end gap-2">
            <button
              type="button"
              @click="modalCancelar.aberto = false"
              class="px-4 py-2 rounded-xl border border-slate-300 text-slate-700 font-semibold hover:bg-slate-50 transition cursor-pointer"
            >
              Manter Reserva
            </button>
            <button
              type="submit"
              :disabled="salvando"
              class="px-5 py-2 rounded-xl bg-rose-600 hover:bg-rose-500 text-white font-bold shadow transition disabled:opacity-50 cursor-pointer"
            >
              {{
                salvando
                  ? "Processando..."
                  : modalCancelar.modo === "recusar"
                    ? "Confirmar Recusa"
                    : "Confirmar Cancelamento"
              }}
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- ===================================================================== -->
    <!-- MODAL 4: BLOQUEAR DATA (SÍNDICO / SUBSÍNDICO)                         -->
    <!-- ===================================================================== -->
    <div
      v-if="modalBloqueio.aberto"
      @click.self="!salvando && (modalBloqueio.aberto = false)"
      class="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/65 backdrop-blur-xs p-4"
    >
      <div class="bg-white rounded-2xl shadow-2xl border border-slate-200 w-full max-w-md overflow-hidden">
        <div class="px-5 py-4 bg-slate-900 text-white flex items-center justify-between">
          <div>
            <h3 class="font-bold text-sm">Bloquear Data no Calendário</h3>
            <p class="text-[11px] text-slate-300">Interdição para manutenção, limpeza ou evento do condomínio</p>
          </div>
          <button type="button" @click="modalBloqueio.aberto = false" class="text-slate-400 hover:text-white text-lg font-bold cursor-pointer">
            &times;
          </button>
        </div>

        <form @submit.prevent="salvarBloqueio" class="p-5 space-y-4 text-xs">
          <div v-if="modalBloqueio.erro" class="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 font-medium">
            ⚠️ {{ modalBloqueio.erro }}
          </div>

          <div>
            <label class="block font-bold text-slate-700 mb-1">Data a Bloquear *</label>
            <input
              v-model="modalBloqueio.data_bloqueio"
              type="date"
              required
              class="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div v-if="espacoSelecionado?.permite_turnos">
            <label class="block font-bold text-slate-700 mb-1">Turno *</label>
            <select
              v-model="modalBloqueio.turno"
              class="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="DIA_INTEIRO">Dia Inteiro</option>
              <option value="DIURNO">Diurno</option>
              <option value="NOTURNO">Noturno</option>
            </select>
          </div>

          <div>
            <label class="block font-bold text-slate-700 mb-1">Motivo Exibido no Calendário *</label>
            <input
              v-model="modalBloqueio.motivo"
              type="text"
              required
              placeholder="Ex: Manutenção da Churrasqueira / Assembleia Geral"
              class="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div class="pt-3 border-t border-slate-200 flex items-center justify-end gap-2">
            <button
              type="button"
              @click="modalBloqueio.aberto = false"
              class="px-4 py-2 rounded-xl border border-slate-300 text-slate-700 font-semibold hover:bg-slate-50 transition cursor-pointer"
            >
              Cancelar
            </button>
            <button
              type="submit"
              :disabled="salvando"
              class="px-5 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white font-bold shadow transition disabled:opacity-50 cursor-pointer"
            >
              {{ salvando ? "Salvando..." : "Bloquear Data" }}
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- ===================================================================== -->
    <!-- MODAL 5: CONFIGURAR REGRAS DO ESPAÇO (SÍNDICO / SUBSÍNDICO)           -->
    <!-- ===================================================================== -->
    <div
      v-if="modalRegras.aberto"
      @click.self="!salvando && (modalRegras.aberto = false)"
      class="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/65 backdrop-blur-xs p-4"
    >
      <div class="bg-white rounded-2xl shadow-2xl border border-slate-200 w-full max-w-2xl overflow-hidden flex flex-col max-h-[90vh]">
        <div class="px-5 py-4 bg-slate-900 text-white flex items-center justify-between">
          <div>
            <h3 class="font-bold text-sm">Configurações & Regras do Espaço</h3>
            <p class="text-[11px] text-slate-300">Defina prazos, limites, inadimplência e termos do Deck</p>
          </div>
          <button type="button" @click="modalRegras.aberto = false" class="text-slate-400 hover:text-white text-lg font-bold cursor-pointer">
            &times;
          </button>
        </div>

        <form @submit.prevent="salvarRegrasEspaco" class="p-5 space-y-4 text-xs overflow-y-auto">
          <div v-if="modalRegras.erro" class="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 font-medium">
            ⚠️ {{ modalRegras.erro }}
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div class="sm:col-span-2">
              <label class="block font-bold text-slate-700 mb-1">Nome do Espaço *</label>
              <input
                v-model="modalRegras.form.nome"
                type="text"
                required
                class="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white text-slate-800"
              />
            </div>
            <div>
              <label class="block font-bold text-slate-700 mb-1">Capacidade (Pessoas)</label>
              <input
                v-model.number="modalRegras.form.capacidade_pessoas"
                type="number"
                min="1"
                class="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white text-slate-800"
              />
            </div>
          </div>

          <div>
            <label class="block font-bold text-slate-700 mb-1">Descrição Curta</label>
            <input
              v-model="modalRegras.form.descricao"
              type="text"
              class="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white text-slate-800"
            />
          </div>

          <div class="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div>
              <label class="block font-bold text-slate-700 mb-1">Taxa de Uso (R$)</label>
              <input
                v-model.number="modalRegras.form.taxa_reserva"
                type="number"
                step="0.01"
                min="0"
                class="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white text-slate-800"
              />
            </div>
            <div>
              <label class="block font-bold text-slate-700 mb-1">Antecedência Mín. (dias)</label>
              <input
                v-model.number="modalRegras.form.antecedencia_minima_dias"
                type="number"
                min="0"
                class="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white text-slate-800"
              />
            </div>
            <div>
              <label class="block font-bold text-slate-700 mb-1">Antecedência Máx. (dias)</label>
              <input
                v-model.number="modalRegras.form.antecedencia_maxima_dias"
                type="number"
                min="1"
                class="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white text-slate-800"
              />
            </div>
            <div>
              <label class="block font-bold text-slate-700 mb-1">Prazo Cancel./Reag. (dias)</label>
              <input
                v-model.number="modalRegras.form.prazo_cancelamento_dias"
                type="number"
                min="0"
                class="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white text-slate-800"
              />
            </div>
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label class="block font-bold text-slate-700 mb-1">Limite de Reservas / Mês por Unidade (0 = livre)</label>
              <input
                v-model.number="modalRegras.form.limite_reservas_mes_unidade"
                type="number"
                min="0"
                class="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white text-slate-800"
              />
            </div>
            <div class="flex flex-col justify-center space-y-2 pt-2">
              <label class="flex items-center gap-2 cursor-pointer">
                <input v-model="modalRegras.form.bloquear_inadimplentes" type="checkbox" class="rounded border-slate-300 text-blue-600" />
                <span class="font-semibold text-slate-700">Bloquear unidades inadimplentes</span>
              </label>
              <label class="flex items-center gap-2 cursor-pointer">
                <input v-model="modalRegras.form.exigir_aprovacao" type="checkbox" class="rounded border-slate-300 text-blue-600" />
                <span class="font-semibold text-slate-700">Exigir aprovação prévia do Síndico/Subsíndico</span>
              </label>
              <label class="flex items-center gap-2 cursor-pointer">
                <input v-model="modalRegras.form.permite_turnos" type="checkbox" class="rounded border-slate-300 text-blue-600" />
                <span class="font-semibold text-slate-700">Habilitar reserva por turnos (Diurno / Noturno)</span>
              </label>
            </div>
          </div>

          <div>
            <label class="block font-bold text-slate-700 mb-1">Termo de Uso / Regimento do Espaço</label>
            <textarea
              v-model="modalRegras.form.termo_uso"
              rows="4"
              class="w-full px-3 py-2 rounded-xl border border-slate-300 bg-white text-slate-800"
            ></textarea>
          </div>

          <div class="pt-3 border-t border-slate-200 flex items-center justify-between gap-2">
            <button
              type="button"
              @click="criarNovoEspacoAdicional"
              class="px-3 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold transition cursor-pointer"
            >
              + Adicionar Outro Espaço
            </button>
            <div class="flex items-center gap-2">
              <button
                type="button"
                @click="modalRegras.aberto = false"
                class="px-4 py-2 rounded-xl border border-slate-300 text-slate-700 font-semibold hover:bg-slate-50 transition cursor-pointer"
              >
                Cancelar
              </button>
              <button
                type="submit"
                :disabled="salvando"
                class="px-5 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-bold shadow transition disabled:opacity-50 cursor-pointer"
              >
                {{ salvando ? "Salvando..." : "Salvar Regras" }}
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from "vue"
import { useAuthStore } from "@/stores/auth"
import apiClient from "@/api/client"

const authStore = useAuthStore()

const hojeDate = new Date()
const pad2 = (n) => String(n).padStart(2, "0")
const toIsoDate = (d) => `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`
const hojeIso = toIsoDate(hojeDate)

const anoAtual = ref(hojeDate.getFullYear())
const mesAtual = ref(hojeDate.getMonth()) // 0-11
const diaSelecionadoIso = ref(hojeIso)

const carregando = ref(false)
const salvando = ref(false)
const feedback = reactive({ tipo: "sucesso", mensagem: "" })

const espacos = ref([])
const espacoSelecionadoId = ref(null)
const reservasMes = ref([])
const minhasReservasFuturas = ref([])
const bloqueiosMes = ref([])
const todasUnidadesCondominio = ref([])
const minhasUnidades = ref([])

const filtroStatusTabela = ref("ATIVAS")

const isGestor = computed(() => {
  if (authStore.user?.is_superuser) return true
  return ["SINDICO", "SUBSINDICO"].includes(authStore.currentRole)
})

const isEquipeLeitura = computed(() => {
  return ["CONSELHEIRO", "FUNCIONARIO"].includes(authStore.currentRole)
})

const podeReservar = computed(() => {
  if (isGestor.value) return true
  return ["CONDOMINO", "INQUILINO"].includes(authStore.currentRole) && minhasUnidades.value.length > 0
})

const espacoSelecionado = computed(() => {
  return espacos.value.find((e) => e.id === espacoSelecionadoId.value) || espacos.value[0] || null
})

const mesQueryParam = computed(() => `${anoAtual.value}-${pad2(mesAtual.value + 1)}`)

const tituloMesAtual = computed(() => {
  const dataRef = new Date(anoAtual.value, mesAtual.value, 1)
  return dataRef.toLocaleDateString("pt-BR", { month: "long", year: "numeric" })
})

const unidadesDisponiveisSelect = computed(() => {
  if (isGestor.value) {
    return todasUnidadesCondominio.value
  }
  return minhasUnidades.value
})

// Montagem das 42 células do calendário mensal
const diasCalendario = computed(() => {
  const primeiroDiaMes = new Date(anoAtual.value, mesAtual.value, 1)
  const ultimoDiaMes = new Date(anoAtual.value, mesAtual.value + 1, 0)
  const diaSemanaInicio = primeiroDiaMes.getDay() // 0 = Domingo
  const totalDiasMes = ultimoDiaMes.getDate()

  const mapaReservas = {}
  for (const r of reservasMes.value) {
    if (!["CONFIRMADA", "PENDENTE"].includes(r.status)) continue
    if (!mapaReservas[r.data_reserva]) mapaReservas[r.data_reserva] = []
    mapaReservas[r.data_reserva].push(r)
  }

  const mapaBloqueios = {}
  for (const b of bloqueiosMes.value) {
    if (!mapaBloqueios[b.data_bloqueio]) mapaBloqueios[b.data_bloqueio] = []
    mapaBloqueios[b.data_bloqueio].push(b)
  }

  const celulas = []

  // Dias do mês anterior para completar a primeira semana
  const ultimoDiaMesAnterior = new Date(anoAtual.value, mesAtual.value, 0).getDate()
  for (let i = diaSemanaInicio - 1; i >= 0; i--) {
    const d = new Date(anoAtual.value, mesAtual.value - 1, ultimoDiaMesAnterior - i)
    const iso = toIsoDate(d)
    celulas.push({
      chave: `prev-${iso}`,
      iso,
      dia: d.getDate(),
      mesAtual: false,
      ehHoje: iso === hojeIso,
      passado: iso < hojeIso,
      interativo: false,
      reservasAtivas: [],
      bloqueios: [],
    })
  }

  // Dias do mês atual
  for (let dia = 1; dia <= totalDiasMes; dia++) {
    const d = new Date(anoAtual.value, mesAtual.value, dia)
    const iso = toIsoDate(d)
    celulas.push({
      chave: `cur-${iso}`,
      iso,
      dia,
      mesAtual: true,
      ehHoje: iso === hojeIso,
      passado: iso < hojeIso,
      interativo: true,
      reservasAtivas: mapaReservas[iso] || [],
      bloqueios: mapaBloqueios[iso] || [],
    })
  }

  // Dias do próximo mês até fechar múltiplo de 7
  const restante = (7 - (celulas.length % 7)) % 7
  for (let dia = 1; dia <= restante; dia++) {
    const d = new Date(anoAtual.value, mesAtual.value + 1, dia)
    const iso = toIsoDate(d)
    celulas.push({
      chave: `next-${iso}`,
      iso,
      dia,
      mesAtual: false,
      ehHoje: iso === hojeIso,
      passado: iso < hojeIso,
      interativo: false,
      reservasAtivas: [],
      bloqueios: [],
    })
  }

  return celulas
})

const reservasDiaSelecionado = computed(() => {
  if (!diaSelecionadoIso.value) return []
  return reservasMes.value.filter(
    (r) => r.data_reserva === diaSelecionadoIso.value && ["CONFIRMADA", "PENDENTE"].includes(r.status)
  )
})

const bloqueiosDiaSelecionado = computed(() => {
  if (!diaSelecionadoIso.value) return []
  return bloqueiosMes.value.filter((b) => b.data_bloqueio === diaSelecionadoIso.value)
})

const podeReservarNoDiaSelecionado = computed(() => {
  if (!podeReservar.value || !diaSelecionadoIso.value) return false
  if (diaSelecionadoIso.value < hojeIso && !isGestor.value) return false
  // Verifica se há bloqueio de dia inteiro
  if (bloqueiosDiaSelecionado.value.some((b) => b.turno === "DIA_INTEIRO" || !espacoSelecionado.value?.permite_turnos)) {
    return false
  }
  if (!espacoSelecionado.value?.permite_turnos) {
    return reservasDiaSelecionado.value.length === 0
  }
  if (reservasDiaSelecionado.value.some((r) => r.turno === "DIA_INTEIRO")) return false
  return reservasDiaSelecionado.value.length < 2
})

const reservasPendentes = computed(() => {
  return reservasMes.value.filter((r) => r.status === "PENDENTE")
})

const minhasReservasAtivas = computed(() => {
  return minhasReservasFuturas.value.filter(
    (r) => ["CONFIRMADA", "PENDENTE"].includes(r.status) && r.data_reserva >= hojeIso
  )
})

const reservasFiltradasTabela = computed(() => {
  if (filtroStatusTabela.value === "MINHAS") {
    return reservasMes.value.filter((r) => r.minha_reserva)
  }
  if (filtroStatusTabela.value === "ATIVAS") {
    return reservasMes.value.filter((r) => ["CONFIRMADA", "PENDENTE"].includes(r.status))
  }
  return reservasMes.value
})

// Modais State
const modalNova = reactive({
  aberto: false,
  erro: "",
  form: {
    unidade: "",
    data_reserva: "",
    turno: "DIA_INTEIRO",
    titulo_evento: "",
    quantidade_convidados: 0,
    observacoes: "",
    aceitou_termo: true,
  },
})

const modalReagendar = reactive({
  aberto: false,
  erro: "",
  reserva: null,
  nova_data: "",
  turno: "DIA_INTEIRO",
  motivo: "",
})

const modalCancelar = reactive({
  aberto: false,
  erro: "",
  modo: "cancelar",
  reserva: null,
  motivo: "",
})

const modalBloqueio = reactive({
  aberto: false,
  erro: "",
  data_bloqueio: "",
  turno: "DIA_INTEIRO",
  motivo: "Manutenção / Limpeza",
})

const modalRegras = reactive({
  aberto: false,
  erro: "",
  criandoNovo: false,
  form: {
    nome: "",
    descricao: "",
    capacidade_pessoas: 40,
    taxa_reserva: 0,
    antecedencia_minima_dias: 1,
    antecedencia_maxima_dias: 90,
    prazo_cancelamento_dias: 2,
    limite_reservas_mes_unidade: 2,
    exigir_aprovacao: false,
    bloquear_inadimplentes: true,
    permite_turnos: false,
    termo_uso: "",
  },
})

// Utilitários de Formatação e Erro
const formatarDataBR = (iso) => {
  if (!iso) return ""
  const [y, m, d] = String(iso).split("-")
  return `${d}/${m}/${y}`
}

const formatarDataExtenso = (iso) => {
  if (!iso) return ""
  const [y, m, d] = String(iso).split("-").map(Number)
  const dt = new Date(y, m - 1, d)
  return dt.toLocaleDateString("pt-BR", { weekday: "long", day: "2-digit", month: "long", year: "numeric" })
}

const formatarMoeda = (val) => {
  return Number(val || 0).toLocaleString("pt-BR", { style: "currency", currency: "BRL" })
}

const badgeStatusClass = (st) => {
  const map = {
    CONFIRMADA: "bg-emerald-100 text-emerald-800 border border-emerald-300",
    PENDENTE: "bg-amber-100 text-amber-800 border border-amber-300",
    CANCELADA: "bg-slate-200 text-slate-600",
    RECUSADA: "bg-rose-100 text-rose-800",
  }
  return map[st] || "bg-slate-100 text-slate-700"
}

const descricaoTooltipReserva = (r) => {
  const base = `${r.unidade_identificador} - ${r.status_display} (${r.turno_display})`
  if (r.responsavel_nome) return `${base} • ${r.responsavel_nome}`
  return base
}

const extrairMensagemErro = (err) => {
  const data = err.response?.data
  if (!data) return "Não foi possível concluir a operação. Tente novamente."
  if (typeof data === "string") return data
  if (data.detail) return data.detail
  return Object.entries(data)
    .map(([, val]) => (Array.isArray(val) ? val.join(" ") : String(val)))
    .join(" | ")
}

const mostrarFeedback = (mensagem, tipo = "sucesso") => {
  feedback.tipo = tipo
  feedback.mensagem = mensagem
}

// Carregamento de Dados
const carregarEspacosEUnidades = async () => {
  try {
    const [resEspacos, resMe] = await Promise.all([
      apiClient.get("/espacos-comuns/"),
      apiClient.get("/auth/me/"),
    ])
    espacos.value = resEspacos.data.results || resEspacos.data || []
    if (espacos.value.length > 0 && !espacoSelecionadoId.value) {
      espacoSelecionadoId.value = espacos.value[0].id
    }

    const vinculos = resMe.data?.unidades_vinculadas || []
    const condAtivo = String(authStore.activeCondominioId || "")
    minhasUnidades.value = vinculos
      .filter((v) => !condAtivo || String(v.condominio_id) === condAtivo)
      .map((v) => ({
        id: v.unidade_id,
        identificador: v.identificador,
        bloco_torre: v.bloco || "",
      }))

    if (isGestor.value) {
      const resUnidades = await apiClient.get("/unidades/")
      const lista = resUnidades.data.results || resUnidades.data || []
      todasUnidadesCondominio.value = lista
    }
  } catch (err) {
    console.error("Erro ao carregar espaços/unidades:", err)
  }
}

const carregarCalendarioMes = async () => {
  if (!espacoSelecionadoId.value) return
  carregando.value = true
  try {
    const params = {
      espaco: espacoSelecionadoId.value,
      mes: mesQueryParam.value,
    }
    const [resReservas, resBloqueios, resMinhas] = await Promise.all([
      apiClient.get("/reservas-espacos/", { params }),
      apiClient.get("/bloqueios-espacos/", { params }),
      apiClient.get("/reservas-espacos/", { params: { minhas: "1", ativas: "1" } }),
    ])
    reservasMes.value = resReservas.data.results || resReservas.data || []
    bloqueiosMes.value = resBloqueios.data.results || resBloqueios.data || []
    minhasReservasFuturas.value = resMinhas.data.results || resMinhas.data || []
  } catch (err) {
    console.error("Erro ao carregar calendário:", err)
  } finally {
    carregando.value = false
  }
}

const recarregarTudo = async () => {
  await carregarCalendarioMes()
}

// Navegação do Calendário
const mudarMes = (delta) => {
  const novaData = new Date(anoAtual.value, mesAtual.value + delta, 1)
  anoAtual.value = novaData.getFullYear()
  mesAtual.value = novaData.getMonth()
  diaSelecionadoIso.value = toIsoDate(novaData)
  carregarCalendarioMes()
}

const irParaHoje = () => {
  anoAtual.value = hojeDate.getFullYear()
  mesAtual.value = hojeDate.getMonth()
  diaSelecionadoIso.value = hojeIso
  carregarCalendarioMes()
}

const clicarDiaCalendario = (celula) => {
  if (!celula.mesAtual) return
  diaSelecionadoIso.value = celula.iso
}

// Ações de Reserva
const abrirModalNovaReserva = (dataIso = null) => {
  modalNova.erro = ""
  const padraoUnidade = unidadesDisponiveisSelect.value[0]?.id || ""
  const amanha = new Date()
  amanha.setDate(amanha.getDate() + (espacoSelecionado.value?.antecedencia_minima_dias || 1))
  const dataSugerida = dataIso && dataIso >= hojeIso ? dataIso : toIsoDate(amanha)

  modalNova.form = {
    unidade: padraoUnidade,
    data_reserva: dataSugerida,
    turno: "DIA_INTEIRO",
    titulo_evento: "",
    quantidade_convidados: 0,
    observacoes: "",
    aceitou_termo: true,
  }
  modalNova.aberto = true
}

const salvarNovaReserva = async () => {
  modalNova.erro = ""
  salvando.value = true
  try {
    const res = await apiClient.post("/reservas-espacos/", {
      espaco: espacoSelecionadoId.value,
      ...modalNova.form,
    })
    modalNova.aberto = false
    diaSelecionadoIso.value = res.data.data_reserva
    const [y, m] = res.data.data_reserva.split("-").map(Number)
    anoAtual.value = y
    mesAtual.value = m - 1
    await carregarCalendarioMes()
    mostrarFeedback(
      res.data.status === "PENDENTE"
        ? "Solicitação de reserva registrada! Aguardando aprovação da administração."
        : `Reserva confirmada com sucesso para ${formatarDataBR(res.data.data_reserva)}!`
    )
  } catch (err) {
    modalNova.erro = extrairMensagemErro(err)
  } finally {
    salvando.value = false
  }
}

const abrirModalReagendar = (reserva) => {
  modalReagendar.erro = ""
  modalReagendar.reserva = reserva
  modalReagendar.nova_data = reserva.data_reserva
  modalReagendar.turno = reserva.turno || "DIA_INTEIRO"
  modalReagendar.motivo = ""
  modalReagendar.aberto = true
}

const confirmarReagendamento = async () => {
  modalReagendar.erro = ""
  salvando.value = true
  try {
    const res = await apiClient.post(`/reservas-espacos/${modalReagendar.reserva.id}/reagendar/`, {
      nova_data: modalReagendar.nova_data,
      turno: modalReagendar.turno,
      motivo: modalReagendar.motivo,
    })
    modalReagendar.aberto = false
    diaSelecionadoIso.value = res.data.data_reserva
    const [y, m] = res.data.data_reserva.split("-").map(Number)
    anoAtual.value = y
    mesAtual.value = m - 1
    await carregarCalendarioMes()
    mostrarFeedback(`Reserva reagendada com sucesso para ${formatarDataBR(res.data.data_reserva)}!`)
  } catch (err) {
    modalReagendar.erro = extrairMensagemErro(err)
  } finally {
    salvando.value = false
  }
}

const abrirModalCancelar = (reserva, modo = "cancelar") => {
  modalCancelar.erro = ""
  modalCancelar.reserva = reserva
  modalCancelar.modo = modo
  modalCancelar.motivo = ""
  modalCancelar.aberto = true
}

const confirmarCancelamentoOuRecusa = async () => {
  modalCancelar.erro = ""
  salvando.value = true
  const endpoint = modalCancelar.modo === "recusar" ? "recusar" : "cancelar"
  try {
    await apiClient.post(`/reservas-espacos/${modalCancelar.reserva.id}/${endpoint}/`, {
      motivo: modalCancelar.motivo,
    })
    modalCancelar.aberto = false
    await carregarCalendarioMes()
    mostrarFeedback(
      modalCancelar.modo === "recusar"
        ? "Solicitação recusada e data liberada no calendário."
        : "Reserva cancelada com sucesso. A data já está disponível no calendário."
    )
  } catch (err) {
    modalCancelar.erro = extrairMensagemErro(err)
  } finally {
    salvando.value = false
  }
}

const aprovarReserva = async (reserva) => {
  salvando.value = true
  try {
    await apiClient.post(`/reservas-espacos/${reserva.id}/aprovar/`)
    await carregarCalendarioMes()
    mostrarFeedback(`Reserva da unidade ${reserva.unidade_identificador} aprovada com sucesso!`)
  } catch (err) {
    mostrarFeedback(extrairMensagemErro(err), "erro")
  } finally {
    salvando.value = false
  }
}

// Bloqueio de Datas
const abrirModalBloqueio = () => {
  modalBloqueio.erro = ""
  modalBloqueio.data_bloqueio = diaSelecionadoIso.value || hojeIso
  modalBloqueio.turno = "DIA_INTEIRO"
  modalBloqueio.motivo = "Manutenção / Limpeza"
  modalBloqueio.aberto = true
}

const salvarBloqueio = async () => {
  modalBloqueio.erro = ""
  salvando.value = true
  try {
    await apiClient.post("/bloqueios-espacos/", {
      espaco: espacoSelecionadoId.value,
      data_bloqueio: modalBloqueio.data_bloqueio,
      turno: modalBloqueio.turno,
      motivo: modalBloqueio.motivo,
    })
    modalBloqueio.aberto = false
    await carregarCalendarioMes()
    mostrarFeedback(`Data ${formatarDataBR(modalBloqueio.data_bloqueio)} bloqueada no calendário.`)
  } catch (err) {
    modalBloqueio.erro = extrairMensagemErro(err)
  } finally {
    salvando.value = false
  }
}

const removerBloqueio = async (bloqueio) => {
  try {
    await apiClient.delete(`/bloqueios-espacos/${bloqueio.id}/`)
    await carregarCalendarioMes()
    mostrarFeedback(`Bloqueio de ${formatarDataBR(bloqueio.data_bloqueio)} removido.`)
  } catch (err) {
    mostrarFeedback(extrairMensagemErro(err), "erro")
  }
}

// Regras do Espaço
const abrirModalRegras = () => {
  if (!espacoSelecionado.value) return
  modalRegras.erro = ""
  modalRegras.criandoNovo = false
  const e = espacoSelecionado.value
  modalRegras.form = {
    nome: e.nome,
    descricao: e.descricao || "",
    capacidade_pessoas: e.capacidade_pessoas,
    taxa_reserva: Number(e.taxa_reserva || 0),
    antecedencia_minima_dias: e.antecedencia_minima_dias,
    antecedencia_maxima_dias: e.antecedencia_maxima_dias,
    prazo_cancelamento_dias: e.prazo_cancelamento_dias,
    limite_reservas_mes_unidade: e.limite_reservas_mes_unidade,
    exigir_aprovacao: e.exigir_aprovacao,
    bloquear_inadimplentes: e.bloquear_inadimplentes,
    permite_turnos: e.permite_turnos,
    termo_uso: e.termo_uso || "",
  }
  modalRegras.aberto = true
}

const criarNovoEspacoAdicional = () => {
  modalRegras.erro = ""
  modalRegras.criandoNovo = true
  modalRegras.form = {
    nome: "Salão de Festas / Deck 2",
    descricao: "Espaço reservável para moradores.",
    capacidade_pessoas: 50,
    taxa_reserva: 0,
    antecedencia_minima_dias: 1,
    antecedencia_maxima_dias: 90,
    prazo_cancelamento_dias: 2,
    limite_reservas_mes_unidade: 2,
    exigir_aprovacao: false,
    bloquear_inadimplentes: true,
    permite_turnos: false,
    termo_uso: espacoSelecionado.value?.termo_uso || "",
  }
}

const salvarRegrasEspaco = async () => {
  modalRegras.erro = ""
  salvando.value = true
  try {
    if (modalRegras.criandoNovo) {
      const condId = espacoSelecionado.value?.condominio || Number(authStore.activeCondominioId)
      const res = await apiClient.post("/espacos-comuns/", {
        condominio: condId,
        ...modalRegras.form,
      })
      espacos.value.push(res.data)
      espacoSelecionadoId.value = res.data.id
      mostrarFeedback(`Novo espaço "${res.data.nome}" criado com sucesso!`)
    } else {
      const res = await apiClient.patch(`/espacos-comuns/${espacoSelecionado.value.id}/`, modalRegras.form)
      const idx = espacos.value.findIndex((item) => item.id === res.data.id)
      if (idx !== -1) espacos.value[idx] = res.data
      mostrarFeedback("Regras do espaço atualizadas com sucesso!")
    }
    modalRegras.aberto = false
    await carregarCalendarioMes()
  } catch (err) {
    modalRegras.erro = extrairMensagemErro(err)
  } finally {
    salvando.value = false
  }
}

onMounted(async () => {
  await carregarEspacosEUnidades()
  await carregarCalendarioMes()
})
</script>
