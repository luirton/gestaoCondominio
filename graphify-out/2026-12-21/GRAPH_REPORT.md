# Graph Report - Projeto condominio  (2026-12-21)

## Corpus Check
- 100 files · ~122,027 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 10 file(s) not represented in the graph (top: .bat 6, (none) 2, .example 2)

## Summary
- 1677 nodes · 2994 edges · 88 communities (64 shown, 24 thin omitted)
- Extraction: 97% EXTRACTED · 3% INFERRED · 0% AMBIGUOUS · INFERRED: 91 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `0d2cb992`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- PeriodoPrestacaoViewSet
- CondominiosView.vue
- PessoasView.vue
- Payment Entry View
- Delinquency Management UI
- Period Configuration UI
- EnvioBoletosView.vue
- Expenses Management UI
- package.json
- obter_extrato_inadimplencia_unidade
- RedefinirSenhaView.vue
- get_request_condominios
- ReceitaCota
- Unit Links UI
- Users Management UI
- System Overview & Admin
- Financial Report UI
- pdf_services.py
- Roles Management UI
- Staff Management UI
- Units Management UI
- Resident Portal UI
- Django Admin & Routing
- Person Model & Tests
- exportar_relatorio_pdf
- ReservasDeckView.vue
- Login & Registration UI
- PeriodoPrestacaoSerializer
- ParametroCobrancaViewSet
- financeiro/tests.py
- financeiro/views.py
- financeiro.js
- whatsapp_services.py
- RichTextEditor.vue
- API Client & Dashboard
- App Layout Shell
- My Delinquency UI
- ConfiguracaoSmtpView.vue
- Person Serializer Helpers
- carregarCalendarioMes
- cobranca_services.py
- core/views.py
- cobranca_views.py
- db_admin_views.py
- resolve_alias_for_target
- Billing Architecture Spec
- Django App Configs
- EspacoComumViewSet
- index.js
- CondominioSerializer
- Flexible API Pagination
- core/serializers.py
- ReservaEspacoSerializer
- cobranca_views.py
- AreaMoradorPrestacaoView
- .post
- db_switcher.py
- vercel.json
- calcular_encargos_cota
- ReservaEspacoViewSet
- toIsoDate
- obterBoletosDoGrupo
- core/urls.py
- CargoCondominialSerializer
- calcular_totais_periodo
- authentication.py
- manage.py
- whatsapp.js
- masks.js
- ReceitaCotaViewSet
- BloqueioEspacoSerializer
- loadData
- ConfiguracaoSMTPViewSet
- obter_extrato_consolidado_unidades
- restaurarTextoPadraoEmail
- get_user_profiles
- ReceitaCota
- Command

## God Nodes (most connected - your core abstractions)
1. `get_request_condominios()` - 37 edges
2. `Unidade` - 36 edges
3. `vue` - 27 edges
4. `PeriodoPrestacao` - 26 edges
5. `get_user_profiles()` - 26 edges
6. `Condominio` - 23 edges
7. `VinculoPessoaUnidade` - 22 edges
8. `obter_extrato_inadimplencia_unidade()` - 22 edges
9. `calcular_totais_periodo()` - 20 edges
10. `apiClient` - 19 edges

## Surprising Connections (you probably didn't know these)
- `getAxiosConfig` --conceptually_related_to--> `RBAC e Isolamento Multi-Tenant (X-Condominio-Id)`  [INFERRED]
  admin-painel/index.html → README.md
- `Ponto de Entrada SPA do Frontend (index.html -> /src/main.js)` --conceptually_related_to--> `CondoGestão - Sistema Integrado de Gestão Condominial`  [INFERRED]
  frontend/index.html → README.md
- `handleLogin` --conceptually_related_to--> `Autenticação JWT (SimpleJWT)`  [INFERRED]
  admin-painel/index.html → README.md
- `Super Painel Global (admin-painel)` --references--> `Super Painel Global Vue 3 App`  [INFERRED]
  README.md → admin-painel/index.html
- `Dependências Python do Backend (Django, DRF, SimpleJWT, OpenPyXL, ReportLab)` --conceptually_related_to--> `PdfCobrancaService`  [INFERRED]
  backend/requirements.txt → PROJETO.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Ciclo CRUD Global do Super Painel Administrativo** — admin_painel_index_super_painel_app, admin_painel_index_getaxiosconfig, admin_painel_index_loaddata, admin_painel_index_saveform, admin_painel_index_deleteitem [EXTRACTED 1.00]
- **Fluxo de Baixa de Cotas em Atraso (Regime de Caixa)** — projeto_abordagem_a_regime_caixa, projeto_receitacotacondominial, projeto_receitaextra, frontend_src_views_prestacao_inadimplenciaview [EXTRACTED 1.00]
- **Fluxo de Cálculo, Geração de PDF e Envio de Cobrança** — projeto_calculadoradebitoservice, projeto_pdfcobrancaservice, projeto_emailcobrancaservice, projeto_historiconotificacaocobranca [EXTRACTED 1.00]

## Communities (88 total, 24 thin omitted)

### Community 0 - "PeriodoPrestacaoViewSet"
Cohesion: 0.12
Nodes (3): Command, fechar_periodo_prestacao(), PeriodoPrestacaoViewSet

### Community 1 - "CondominiosView.vue"
Cohesion: 0.15
Nodes (16): alertClass, alertMessage, authStore, condominios, deleteCondominio(), fetchCondominios(), form, isEditing (+8 more)

### Community 2 - "PessoasView.vue"
Cohesion: 0.13
Nodes (20): maskPhone(), alertClass, alertMessage, authStore, deletePessoa(), fetchPessoas(), fetchUnidadesDisponiveis(), form (+12 more)

### Community 3 - "Payment Entry View"
Cohesion: 0.05
Nodes (34): activeTab, allFilteredSelected, batchDataPagamento, changePeriodo(), cotas, cotasIsentasCount, cotasPagasCount, cotasPendentesCount (+26 more)

### Community 4 - "Delinquency Management UI"
Cohesion: 0.03
Nodes (50): alvosLote, alvosLoteComEmail, alvosLoteSemEmail, baixandoPdfId, baixandoPdfLote, boletosIndividuaisAnexos, boletosLotePorUnidadeId, carregando (+42 more)

### Community 5 - "Period Configuration UI"
Cohesion: 0.07
Nodes (33): aplicarPreenchimentoAutomaticoDatas(), authStore, carregarContasBancarias(), carregarSaldosPeriodoAnterior(), carregarSindicoAtivo(), condominioNomeAtual, condominiosList, contasBancarias (+25 more)

### Community 6 - "EnvioBoletosView.vue"
Cohesion: 0.04
Nodes (50): anexarInadimplenciaGlobal, aplicarVariaveisPreview(), arquivosExtrasIndividual, arquivosNaoReconhecidos, atualizarTextoIndividualPorInadimplencia(), boletosPorNumeroMap, carregando, carregarDestinatarios() (+42 more)

### Community 7 - "Expenses Management UI"
Cohesion: 0.07
Nodes (26): changePeriodo(), currentPeriodo, deleteDespesa(), despesas, despesasFixasCount, despesasVariaveisCount, editingId, filteredDespesas (+18 more)

### Community 8 - "package.json"
Cohesion: 0.07
Nodes (33): dependencies, axios@^1.7.9, lucide-vue-next@^0.477.0, pinia@^2.3.1, devDependencies, autoprefixer@^10.4.20, postcss@^8.5.3, tailwindcss@^3.4.17 (+25 more)

### Community 9 - "obter_extrato_inadimplencia_unidade"
Cohesion: 0.09
Nodes (19): enviar_email_teste_smtp(), _normalizar_senha_smtp(), obter_conexao_email_condominio(), enviar_boletos_lote(), extrair_numero_arquivo_boleto(), extrair_numero_unidade(), _formatar_erro_conexao(), formatar_lista_unidades_pt() (+11 more)

### Community 10 - "RedefinirSenhaView.vue"
Cohesion: 0.11
Nodes (15): vue-router@^4.5.0, confirmPassword, dadosUsuario, errorMessage, loginRetornado, password, route, router (+7 more)

### Community 11 - "get_request_condominios"
Cohesion: 0.09
Nodes (10): CargoCondominialViewSet, FuncionarioViewSet, get_request_condominios(), PessoaViewSet, UnidadeViewSet, UsuarioViewSet, VinculoPessoaUnidadeViewSet, ContaBancariaViewSet (+2 more)

### Community 13 - "Unit Links UI"
Cohesion: 0.09
Nodes (23): alertClass, alertMessage, authStore, deleteVinculo(), fetchVinculos(), filterApenasAtivos, filtroBuscaPessoa, filtroBuscaUnidade (+15 more)

### Community 14 - "Users Management UI"
Cohesion: 0.09
Nodes (23): alertClass, alertMessage, authStore, condominios, deleteUsuario(), fetchUsuarios(), filtroBuscaPessoa, form (+15 more)

### Community 15 - "System Overview & Admin"
Cohesion: 0.10
Nodes (24): deleteItem, getAxiosConfig, handleLogin, loadAllAux, loadData, openModal, saveForm, Super Painel Global Vue 3 App (+16 more)

### Community 16 - "Financial Report UI"
Cohesion: 0.07
Nodes (22): authStore, currentPeriodo, despesas, despesasFixas, despesasVariaveis, emailForm, emailMeta, emailPreview (+14 more)

### Community 17 - "pdf_services.py"
Cohesion: 0.16
Nodes (10): _desenhar_moldura_aviso_debito(), _desenhar_moldura_certidao(), format_data(), gerar_pdf_avisos_debito_lote(), gerar_pdf_nada_consta(), gerar_pdf_nada_consta_lista(), _montar_elementos_aviso_debito(), _montar_pagina_nada_consta() (+2 more)

### Community 18 - "Roles Management UI"
Cohesion: 0.11
Nodes (18): alertClass, alertMessage, authStore, cargos, condominios, deleteCargo(), fetchCargos(), form (+10 more)

### Community 19 - "Staff Management UI"
Cohesion: 0.11
Nodes (18): alertClass, alertMessage, authStore, condominios, deleteFuncionario(), fetchFuncionarios(), form, funcionarios (+10 more)

### Community 20 - "Units Management UI"
Cohesion: 0.12
Nodes (18): alertClass, alertMessage, authStore, condominios, deleteUnidade(), fetchUnidades(), form, isEditing (+10 more)

### Community 21 - "Resident Portal UI"
Cohesion: 0.07
Nodes (31): authStore, baixandoPdfMorador, carregandoCotas, carregandoFinanceiro, carregarSituacaoFinanceira(), cotasFiltradas, cotasPorUnidade, emitindoCertidao (+23 more)

### Community 22 - "Django Admin & Routing"
Cohesion: 0.08
Nodes (21): BloqueioEspacoAdmin, CargoCondominialAdmin, CondominioAdmin, ConfiguracaoSMTPAdmin, CustomUserAdmin, EspacoComumAdmin, FuncionarioAdmin, PerfilAdmin (+13 more)

### Community 24 - "exportar_relatorio_pdf"
Cohesion: 0.20
Nodes (5): _desenhar_moldura_prestacao(), exportar_relatorio_excel(), exportar_relatorio_pdf(), criar_bloco(), f_curr()

### Community 25 - "ReservasDeckView.vue"
Cohesion: 0.04
Nodes (34): anoAtual, authStore, bloqueiosDiaSelecionado, bloqueiosMes, carregando, diaSelecionadoIso, espacos, espacoSelecionado (+26 more)

### Community 26 - "Login & Registration UI"
Cohesion: 0.08
Nodes (22): maskCPF(), activeTab, authStore, errorMessage, forgotCpf, forgotErrorMessage, forgotLoading, forgotSuccessMessage (+14 more)

### Community 27 - "PeriodoPrestacaoSerializer"
Cohesion: 0.08
Nodes (11): Despesa, CategoriaDespesa, Meta, TipoDespesa, DespesaSerializer, Meta, parse_decimal_safe(), PeriodoPrestacaoSerializer (+3 more)

### Community 29 - "financeiro/tests.py"
Cohesion: 0.09
Nodes (20): CargoCondominial, Meta, TipoCargo, Condominio, Meta, ConfiguracaoSMTP, Meta, Funcionario (+12 more)

### Community 30 - "financeiro/views.py"
Cohesion: 0.13
Nodes (6): _converter_html_para_texto_plano(), enviar_prestacao_email_condominos(), extrair_mes_ano_prestacao(), _montar_html_email_prestacao(), obter_destinatarios_condominos_prestacao(), _sanitizar_html_mensagem_email()

### Community 31 - "financeiro.js"
Cohesion: 0.11
Nodes (11): vue@^3.5.13, financeiroApi, currentPrestacao, loading, prestacoesPublicadas, selectedPrestacaoId, historico, loading (+3 more)

### Community 32 - "whatsapp_services.py"
Cohesion: 0.10
Nodes (11): obter_relatorio_geral_inadimplencia(), DestinatariosBoletosView, BoletoTemporarioPublico, Meta, criar_ou_atualizar_boleto_temporario(), gerar_token_aviso_debito(), limpar_boletos_publicos_expirados(), montar_url_publica_aviso_debito() (+3 more)

### Community 33 - "RichTextEditor.vue"
Cohesion: 0.20
Nodes (14): activeFormats, clearFormat(), editorEl, emit, emitPlainText(), exec(), highlighted, insertLink() (+6 more)

### Community 34 - "API Client & Dashboard"
Cohesion: 0.20
Nodes (8): API_BASE_URL, apiClient, useAuthStore, authStore, error, loading, roleTitle, stats

### Community 35 - "App Layout Shell"
Cohesion: 0.09
Nodes (15): authStore, canViewManagement, canViewUsers, condominioAtivoNome, isInquilinoView, listaCondominiosGeral, meusCondominios, roleBadgeClass (+7 more)

### Community 36 - "My Delinquency UI"
Cohesion: 0.17
Nodes (8): baixandoPdf, carregando, carregarExtrato(), carregarUnidades(), emitindoNadaConsta, extrato, unidades, unidadeSelecionadaId

### Community 37 - "ConfiguracaoSmtpView.vue"
Cohesion: 0.09
Nodes (18): alertMessage, alertType, authStore, carregarConfiguracao(), condominioNome, configurado, destinatarioTeste, form (+10 more)

### Community 39 - "carregarCalendarioMes"
Cohesion: 0.35
Nodes (13): aprovarReserva(), carregarCalendarioMes(), confirmarCancelamentoOuRecusa(), confirmarReagendamento(), extrairMensagemErro(), formatarDataBR(), irParaHoje(), mostrarFeedback() (+5 more)

### Community 40 - "cobranca_services.py"
Cohesion: 0.05
Nodes (17): Migration, Migration, Migration, Migration, Migration, Migration, Migration, Migration (+9 more)

### Community 41 - "core/views.py"
Cohesion: 0.09
Nodes (10): CurrentUserView, DashboardStatsView, EspacoComumPermission, _mascarar_email(), _obter_base_url_recuperacao(), PasswordResetConfirmView, PasswordResetRequestView, RegisterCondominoView (+2 more)

### Community 42 - "cobranca_views.py"
Cohesion: 0.06
Nodes (34): AcordoDescontoCota, Meta, StatusAcordo, AuditLog, AcaoAudit, Meta, CertidaoNadaConsta, Meta (+26 more)

### Community 43 - "db_admin_views.py"
Cohesion: 0.14
Nodes (13): get_effective_turso_credentials(), get_global_default_target(), is_turso_configured(), load_local_db_config(), mask_turso_url(), normalize_turso_url(), resolve_alias_for_target(), sync_turso_connection_settings() (+5 more)

### Community 44 - "resolve_alias_for_target"
Cohesion: 0.22
Nodes (4): DynamicDatabaseRouter, get_active_db_alias(), get_active_target_name(), _usar_banco_serverless_para_pdf()

### Community 45 - "Billing Architecture Spec"
Cohesion: 0.25
Nodes (5): CalculadoraDebitoService, ConfiguracaoCobranca, ParametroCobranca (Parâmetros de Cobrança Versionados), ReceitaCotaCondominial (Cotas e Débitos Retroativos), ReceitaExtra (COTA_ATRASADA e JUROS_MULTA)

### Community 47 - "EspacoComumViewSet"
Cohesion: 0.33
Nodes (3): EspacoComumSerializer, Meta, EspacoComumViewSet

### Community 48 - "index.js"
Cohesion: 0.24
Nodes (5): PASSWORD_RESET_PATH, app, pinia, router, routes

### Community 49 - "CondominioSerializer"
Cohesion: 0.33
Nodes (3): CondominioSerializer, Meta, CondominioViewSet

### Community 51 - "core/serializers.py"
Cohesion: 0.06
Nodes (22): BloqueioEspaco, Meta, Perfil, CodigoPerfil, Meta, Usuario, Meta, CustomTokenObtainPairSerializer (+14 more)

### Community 53 - "cobranca_views.py"
Cohesion: 0.06
Nodes (24): Unidade, Meta, VinculoPessoaUnidade, Meta, TipoVinculo, AcordoDescontoCotaViewSet, BaixaCotasAtrasadasLoteView, DownloadAvisoDebitoConsolidadoPdfView (+16 more)

### Community 54 - "AreaMoradorPrestacaoView"
Cohesion: 0.20
Nodes (4): AreaMoradorPrestacaoView, _bloqueia_inquilino_prestacao(), DashboardFinanceiroView, SemAcessoInquilinoPrestacaoPermission

### Community 55 - ".post"
Cohesion: 0.24
Nodes (4): DatabaseSwitchMiddleware, reset_active_db_alias(), set_active_db_alias(), ensure_default_perfis()

### Community 65 - "vercel.json"
Cohesion: 0.20
Nodes (9): entrypoint, root, rewrites, root, rewrites, $schema, services, backend (+1 more)

### Community 67 - "ReservaEspacoViewSet"
Cohesion: 0.14
Nodes (8): EspacoComum, Meta, BloqueioEspacoPermission, _enviar_notificacao_reserva(), ReservaEspacoViewSet, _unidade_possui_inadimplencia(), _unidades_ativas_usuario(), _usuario_eh_gestor()

### Community 68 - "toIsoDate"
Cohesion: 0.33
Nodes (6): abrirModalNovaReserva(), diasCalendario, mesQueryParam, mudarMes(), pad2(), toIsoDate()

### Community 69 - "obterBoletosDoGrupo"
Cohesion: 0.21
Nodes (16): abrirModalIndividual(), boletosModalIndividual, confirmarDisparoLote(), destinatariosFiltrados, dispararIndividual(), enviarWhatsAppGrupo(), grupoEstaPronto(), grupoPodeEnviarWhatsApp() (+8 more)

### Community 70 - "core/urls.py"
Cohesion: 0.22
Nodes (4): DatabaseMigrateTursoView, DatabaseSyncDataView, DatabaseTestConnectionView, PerfilViewSet

### Community 72 - "calcular_totais_periodo"
Cohesion: 0.17
Nodes (3): calcular_totais_periodo(), gerar_cotas_iniciais(), FinanceiroCalculosTestCase

### Community 75 - "whatsapp.js"
Cohesion: 0.33
Nodes (8): formatarTelefoneExibicao(), montarUrlWaMe(), normalizarTelefoneWhatsApp(), primeiroNome(), devedorPossuiWhatsAppValido(), enviarWhatsAppInadimplencia(), formatMoeda(), obterTelefoneDevedor()

### Community 76 - "masks.js"
Cohesion: 0.50
Nodes (3): maskCEP(), maskCNPJ(), openModal()

### Community 78 - "BloqueioEspacoSerializer"
Cohesion: 0.25
Nodes (4): BloqueioEspacoSerializer, Meta, BloqueioEspacoViewSet, _turnos_conflitantes()

### Community 79 - "loadData"
Cohesion: 0.47
Nodes (6): changePeriodo(), fecharPeriodo(), loadData(), loadPeriodos(), publicarPeriodo(), reabrirPeriodo()

### Community 81 - "ConfiguracaoSMTPViewSet"
Cohesion: 0.14
Nodes (3): ConfiguracaoSMTPSerializer, Meta, ConfiguracaoSMTPViewSet

### Community 82 - "obter_extrato_consolidado_unidades"
Cohesion: 0.18
Nodes (6): obter_extrato_consolidado_unidades(), obter_responsaveis_unidade(), obter_sindico_ativo(), obter_ultima_cota_paga(), CertidaoNadaConstaSerializer, Meta

### Community 83 - "restaurarTextoPadraoEmail"
Cohesion: 0.40
Nodes (5): abrirModalEnvioEmail(), montarAssuntoPadrao(), montarMensagemHtmlPadrao(), montarMensagemPadrao(), restaurarTextoPadraoEmail()

### Community 85 - "get_user_profiles"
Cohesion: 0.10
Nodes (11): CondominioGlobalPermission, CondominioModulePermission, ContaBancariaPermission, get_user_profiles(), has_sindico_full_access(), IsSindico, IsSindicoOrSubSindico, IsSuperUser (+3 more)

### Community 89 - "ReceitaCota"
Cohesion: 0.12
Nodes (8): executar_baixa_cota_atrasada(), obter_periodo_para_data(), BaixaCotaAtrasadaView, ReceitaCota, Meta, StatusCota, ReceitaCotaSerializer, Meta

## Knowledge Gaps
- **11 isolated node(s):** `openModal`, `Super Painel Global Vue 3 App`, `Ponto de Entrada SPA do Frontend (index.html -> /src/main.js)`, `HistoricoNotificacaoCobranca`, `PdfNadaConstaService` (+6 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 934 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **24 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `vue` connect `financeiro.js` to `CondominiosView.vue`, `PessoasView.vue`, `Payment Entry View`, `Delinquency Management UI`, `Period Configuration UI`, `EnvioBoletosView.vue`, `Expenses Management UI`, `package.json`, `RedefinirSenhaView.vue`, `Unit Links UI`, `Users Management UI`, `Financial Report UI`, `Roles Management UI`, `Staff Management UI`, `Units Management UI`, `Resident Portal UI`, `ReservasDeckView.vue`, `Login & Registration UI`, `RichTextEditor.vue`, `API Client & Dashboard`, `App Layout Shell`, `My Delinquency UI`, `ConfiguracaoSmtpView.vue`, `index.js`?**
  _High betweenness centrality (0.078) - this node is a cross-community bridge._
- **Are the 15 inferred relationships involving `Unidade` (e.g. with `_probe_database()` and `enviar_boletos_lote()`) actually correct?**
  _`Unidade` has 15 INFERRED edges - model-reasoned connections that need verification._
- **What connects `openModal`, `Super Painel Global Vue 3 App`, `Ponto de Entrada SPA do Frontend (index.html -> /src/main.js)` to the rest of the system?**
  _11 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `PeriodoPrestacaoViewSet` be split into smaller, more focused modules?**
  _Cohesion score 0.12380952380952381 - nodes in this community are weakly interconnected._
- **Why does `Condominio` connect `financeiro/tests.py` to `whatsapp_services.py`, `core/views.py`, `db_admin_views.py`, `core/serializers.py`, `cobranca_views.py`, `Django Admin & Routing`, `ParametroCobrancaViewSet`?**
  _High betweenness centrality (0.017) - this node is a cross-community bridge._
- **Should `PessoasView.vue` be split into smaller, more focused modules?**
  _Cohesion score 0.12857142857142856 - nodes in this community are weakly interconnected._
- **Why does `Unidade` connect `cobranca_views.py` to `ReservaEspacoViewSet`, `core/views.py`, `obter_extrato_inadimplencia_unidade`, `db_admin_views.py`, `core/serializers.py`, `Django Admin & Routing`, `AreaMoradorPrestacaoView`, `financeiro/tests.py`, `financeiro/views.py`?**
  _High betweenness centrality (0.016) - this node is a cross-community bridge._