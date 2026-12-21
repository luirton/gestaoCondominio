# Graph Report - Projeto condominio  (2026-12-21)

## Corpus Check
- 101 files · ~123,568 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 10 file(s) not represented in the graph (top: .bat 6, (none) 2, .example 2)

## Summary
- 1693 nodes · 3053 edges · 91 communities (69 shown, 22 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 129 edges (avg confidence: 0.93)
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
- email_services.py
- RedefinirSenhaView.vue
- get_request_condominios
- financeiro/views.py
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
- boleto_services.py
- ReservasDeckView.vue
- Login & Registration UI
- PeriodoPrestacaoSerializer
- ParametroCobranca
- financeiro/tests.py
- services.py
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
- PasswordResetConfirmView
- financeiro/tests.py
- db_admin_views.py
- resolve_alias_for_target
- Billing Architecture Spec
- Django App Configs
- db_switcher.py
- index.js
- config/urls.py
- Flexible API Pagination
- core/views.py
- ReservaEspacoSerializer
- cobranca_views.py
- AreaMoradorPrestacaoView
- .post
- load_local_db_config
- vercel.json
- UsuarioSerializer
- ReservaEspacoViewSet
- toIsoDate
- obterBoletosDoGrupo
- AcordoDescontoCota
- CargoCondominialSerializer
- Despesa
- authentication.py
- manage.py
- destinatariosFiltrados
- carregarDados
- 0006_seed_default_perfis.py
- 0007_add_perfil_inquilino.py
- loadData
- os
- ConfiguracaoSMTPSerializer
- obter_extrato_inadimplencia_unidade
- restaurarTextoPadraoEmail
- enviarWhatsAppInadimplencia
- get_user_profiles
- onPeriodoChange
- processarArquivosSelecionados
- unidadePossuiEmail
- ReceitaCota
- onSelecionarPastaBoletosLote

## God Nodes (most connected - your core abstractions)
1. `PeriodoPrestacao` - 38 edges
2. `get_request_condominios()` - 38 edges
3. `ReceitaCota` - 31 edges
4. `get_user_profiles()` - 28 edges
5. `vue` - 27 edges
6. `Unidade` - 25 edges
7. `obter_extrato_inadimplencia_unidade()` - 24 edges
8. `PeriodoPrestacaoViewSet` - 21 edges
9. `calcular_totais_periodo()` - 21 edges
10. `Despesa` - 20 edges

## Surprising Connections (you probably didn't know these)
- `getAxiosConfig` --conceptually_related_to--> `RBAC e Isolamento Multi-Tenant (X-Condominio-Id)`  [INFERRED]
  admin-painel/index.html → README.md
- `Ponto de Entrada SPA do Frontend (index.html -> /src/main.js)` --conceptually_related_to--> `CondoGestão - Sistema Integrado de Gestão Condominial`  [INFERRED]
  frontend/index.html → README.md
- `UsuarioCondominioInline` --uses--> `UsuarioCondominio`  [INFERRED]
  backend/core/admin.py → backend/core/models.py
- `handleLogin` --conceptually_related_to--> `Autenticação JWT (SimpleJWT)`  [INFERRED]
  admin-painel/index.html → README.md
- `Super Painel Global (admin-painel)` --references--> `Super Painel Global Vue 3 App`  [INFERRED]
  README.md → admin-painel/index.html

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Ciclo CRUD Global do Super Painel Administrativo** — admin_painel_index_super_painel_app, admin_painel_index_getaxiosconfig, admin_painel_index_loaddata, admin_painel_index_saveform, admin_painel_index_deleteitem [EXTRACTED 1.00]
- **Fluxo de Baixa de Cotas em Atraso (Regime de Caixa)** — projeto_abordagem_a_regime_caixa, projeto_receitacotacondominial, projeto_receitaextra, frontend_src_views_prestacao_inadimplenciaview [EXTRACTED 1.00]
- **Fluxo de Cálculo, Geração de PDF e Envio de Cobrança** — projeto_calculadoradebitoservice, projeto_pdfcobrancaservice, projeto_emailcobrancaservice, projeto_historiconotificacaocobranca [EXTRACTED 1.00]

## Communities (91 total, 22 thin omitted)

### Community 1 - "CondominiosView.vue"
Cohesion: 0.13
Nodes (19): maskCEP(), maskCNPJ(), alertClass, alertMessage, authStore, condominios, deleteCondominio(), fetchCondominios() (+11 more)

### Community 2 - "PessoasView.vue"
Cohesion: 0.13
Nodes (20): maskPhone(), alertClass, alertMessage, authStore, deletePessoa(), fetchPessoas(), fetchUnidadesDisponiveis(), form (+12 more)

### Community 3 - "Payment Entry View"
Cohesion: 0.05
Nodes (34): activeTab, allFilteredSelected, batchDataPagamento, changePeriodo(), cotas, cotasIsentasCount, cotasPagasCount, cotasPendentesCount (+26 more)

### Community 4 - "Delinquency Management UI"
Cohesion: 0.03
Nodes (47): alvosLote, authStore, baixandoPdfId, baixandoPdfLote, boletosIndividuaisAnexos, boletosLotePorUnidadeId, carregando, cotasParaBaixa (+39 more)

### Community 5 - "Period Configuration UI"
Cohesion: 0.07
Nodes (33): aplicarPreenchimentoAutomaticoDatas(), authStore, carregarContasBancarias(), carregarSaldosPeriodoAnterior(), carregarSindicoAtivo(), condominioNomeAtual, condominiosList, contasBancarias (+25 more)

### Community 6 - "EnvioBoletosView.vue"
Cohesion: 0.04
Nodes (41): anexarInadimplenciaGlobal, arquivosExtrasIndividual, arquivosNaoReconhecidos, boletosPorNumeroMap, carregando, condominioInfo, dataVencimentoTexto, destinatarios (+33 more)

### Community 7 - "Expenses Management UI"
Cohesion: 0.07
Nodes (26): changePeriodo(), currentPeriodo, deleteDespesa(), despesas, despesasFixasCount, despesasVariaveisCount, editingId, filteredDespesas (+18 more)

### Community 8 - "package.json"
Cohesion: 0.08
Nodes (28): lucide-vue-next@^0.477.0, devDependencies, autoprefixer@^10.4.20, postcss@^8.5.3, tailwindcss@^3.4.17, vite@^6.2.0, @vitejs/plugin-vue@^5.2.1, vitest@^5.0.5 (+20 more)

### Community 9 - "email_services.py"
Cohesion: 0.16
Nodes (8): enviar_email_teste_smtp(), _normalizar_senha_smtp(), obter_conexao_email_condominio(), _aplicar_variaveis_template(), enviar_email_cobranca(), enviar_emails_cobranca_lote(), _formatar_erro_smtp_amigavel(), _montar_html_email_cobranca()

### Community 10 - "RedefinirSenhaView.vue"
Cohesion: 0.12
Nodes (13): confirmPassword, dadosUsuario, errorMessage, loginRetornado, password, route, router, submitting (+5 more)

### Community 11 - "get_request_condominios"
Cohesion: 0.07
Nodes (10): BloqueioEspacoViewSet, CondominioViewSet, ConfiguracaoSMTPViewSet, EspacoComumViewSet, FuncionarioViewSet, get_request_condominios(), PessoaViewSet, UnidadeViewSet (+2 more)

### Community 12 - "financeiro/views.py"
Cohesion: 0.08
Nodes (25): AuditLog, AcaoAudit, Meta, ContaBancaria, Meta, TipoConta, ReceitaExtra, Meta (+17 more)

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
Cohesion: 0.15
Nodes (8): _desenhar_moldura_aviso_debito(), _desenhar_moldura_certidao(), gerar_pdf_aviso_debito(), gerar_pdf_avisos_debito_lote(), gerar_pdf_nada_consta(), gerar_pdf_nada_consta_lista(), _montar_pagina_nada_consta(), _obter_estilos_nada_consta()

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
Cohesion: 0.10
Nodes (20): BloqueioEspacoAdmin, CargoCondominialAdmin, CondominioAdmin, ConfiguracaoSMTPAdmin, CustomUserAdmin, EspacoComumAdmin, FuncionarioAdmin, PerfilAdmin (+12 more)

### Community 24 - "boleto_services.py"
Cohesion: 0.15
Nodes (12): enviar_boletos_lote(), extrair_numero_arquivo_boleto(), extrair_numero_unidade(), _formatar_erro_conexao(), formatar_lista_unidades_pt(), _montar_html_email_boleto(), obter_destinatarios_boletos(), _substituir_variaveis_boleto() (+4 more)

### Community 25 - "ReservasDeckView.vue"
Cohesion: 0.04
Nodes (34): anoAtual, authStore, bloqueiosDiaSelecionado, bloqueiosMes, carregando, diaSelecionadoIso, espacos, espacoSelecionado (+26 more)

### Community 26 - "Login & Registration UI"
Cohesion: 0.08
Nodes (22): maskCPF(), activeTab, authStore, errorMessage, forgotCpf, forgotErrorMessage, forgotLoading, forgotSuccessMessage (+14 more)

### Community 28 - "ParametroCobranca"
Cohesion: 0.14
Nodes (8): calcular_encargos_cota(), obter_parametro_para_vencimento(), ParametroCobrancaViewSet, ParametroCobranca, Meta, TipoMulta, ParametroCobrancaSerializer, Meta

### Community 29 - "financeiro/tests.py"
Cohesion: 0.06
Nodes (21): Command, Migration, CargoCondominial, Meta, TipoCargo, Condominio, Meta, Funcionario (+13 more)

### Community 30 - "services.py"
Cohesion: 0.07
Nodes (19): Command, PeriodoPrestacao, Meta, StatusPeriodo, calcular_totais_periodo(), _converter_html_para_texto_plano(), _desenhar_moldura_prestacao(), enviar_prestacao_email_condominos() (+11 more)

### Community 31 - "financeiro.js"
Cohesion: 0.12
Nodes (9): financeiroApi, currentPrestacao, loading, prestacoesPublicadas, selectedPrestacaoId, historico, loading, maxValor (+1 more)

### Community 32 - "whatsapp_services.py"
Cohesion: 0.08
Nodes (11): obter_relatorio_geral_inadimplencia(), DestinatariosBoletosView, PrepararLinksWhatsAppBoletosView, BoletoTemporarioPublico, Meta, criar_ou_atualizar_boleto_temporario(), gerar_token_aviso_debito(), limpar_boletos_publicos_expirados() (+3 more)

### Community 33 - "RichTextEditor.vue"
Cohesion: 0.20
Nodes (14): activeFormats, clearFormat(), editorEl, emit, emitPlainText(), exec(), highlighted, insertLink() (+6 more)

### Community 34 - "API Client & Dashboard"
Cohesion: 0.19
Nodes (9): API_BASE_URL, apiClient, useAuthStore, authStore, error, loading, roleTitle, stats (+1 more)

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
Cohesion: 0.08
Nodes (15): Migration, Migration, Migration, Migration, Migration, Migration, Migration, Migration (+7 more)

### Community 41 - "PasswordResetConfirmView"
Cohesion: 0.14
Nodes (7): CurrentUserView, DashboardStatsView, _mascarar_email(), _obter_base_url_recuperacao(), PasswordResetConfirmView, PasswordResetRequestView, RegisterCondominoView

### Community 42 - "financeiro/tests.py"
Cohesion: 0.11
Nodes (14): CertidaoNadaConsta, Meta, HistoricoNotificacaoCobranca, Meta, PeriodoSaldoConta, Meta, SaldoPeriodo, Meta (+6 more)

### Community 43 - "db_admin_views.py"
Cohesion: 0.16
Nodes (8): normalize_turso_url(), _authenticate_against_any_db(), DatabaseConnectionStatusView, DatabaseMigrateTursoView, DatabaseSyncDataView, DatabaseTestConnectionView, _ensure_local_superuser_or_status_read(), _is_local_request()

### Community 44 - "resolve_alias_for_target"
Cohesion: 0.29
Nodes (3): DynamicDatabaseRouter, get_active_db_alias(), get_active_target_name()

### Community 45 - "Billing Architecture Spec"
Cohesion: 0.25
Nodes (5): CalculadoraDebitoService, ConfiguracaoCobranca, ParametroCobranca (Parâmetros de Cobrança Versionados), ReceitaCotaCondominial (Cotas e Débitos Retroativos), ReceitaExtra (COTA_ATRASADA e JUROS_MULTA)

### Community 47 - "db_switcher.py"
Cohesion: 0.22
Nodes (6): get_effective_turso_credentials(), get_global_default_target(), is_turso_configured(), mask_turso_url(), resolve_alias_for_target(), sync_turso_connection_settings()

### Community 48 - "index.js"
Cohesion: 0.14
Nodes (13): dependencies, axios@^1.7.9, pinia@^2.3.1, vue@^3.5.13, vue-router@^4.5.0, PASSWORD_RESET_PATH, app, pinia (+5 more)

### Community 49 - "config/urls.py"
Cohesion: 0.18
Nodes (3): PublicoDownloadAvisoDebitoPdfView, PublicoDownloadBoletoPdfView, validar_token_aviso_debito()

### Community 51 - "core/views.py"
Cohesion: 0.05
Nodes (31): BloqueioEspaco, Meta, ConfiguracaoSMTP, Meta, Perfil, CodigoPerfil, Meta, CondominioGlobalPermission (+23 more)

### Community 53 - "cobranca_views.py"
Cohesion: 0.07
Nodes (17): BaixaCotaAtrasadaView, BaixaCotasAtrasadasLoteView, DownloadAvisoDebitoPdfView, DownloadAvisosDebitoLotePdfView, DownloadCertidaoNadaConstaConsolidadoPdfView, DownloadCertidaoNadaConstaPdfView, EmitirNadaConstaConsolidadoMoradorView, EmitirNadaConstaView (+9 more)

### Community 54 - "AreaMoradorPrestacaoView"
Cohesion: 0.20
Nodes (4): AreaMoradorPrestacaoView, _bloqueia_inquilino_prestacao(), DashboardFinanceiroView, SemAcessoInquilinoPrestacaoPermission

### Community 55 - ".post"
Cohesion: 0.23
Nodes (4): DatabaseSwitchMiddleware, reset_active_db_alias(), set_active_db_alias(), _probe_database()

### Community 56 - "load_local_db_config"
Cohesion: 0.33
Nodes (3): _config_file_path(), load_local_db_config(), save_local_db_config()

### Community 65 - "vercel.json"
Cohesion: 0.20
Nodes (9): entrypoint, root, rewrites, root, rewrites, $schema, services, backend (+1 more)

### Community 66 - "UsuarioSerializer"
Cohesion: 0.27
Nodes (4): get_or_create_perfil_by_codigo(), UsuarioSerializer, Meta, UsuarioCondominioViewSet

### Community 67 - "ReservaEspacoViewSet"
Cohesion: 0.14
Nodes (8): EspacoComum, Meta, BloqueioEspacoPermission, _enviar_notificacao_reserva(), ReservaEspacoViewSet, _turnos_conflitantes(), _unidades_ativas_usuario(), _usuario_eh_gestor()

### Community 68 - "toIsoDate"
Cohesion: 0.33
Nodes (6): abrirModalNovaReserva(), diasCalendario, mesQueryParam, mudarMes(), pad2(), toIsoDate()

### Community 69 - "obterBoletosDoGrupo"
Cohesion: 0.17
Nodes (13): abrirModalIndividual(), aplicarVariaveisPreview(), atualizarTextoIndividualPorInadimplencia(), boletosModalIndividual, confirmarDisparoLote(), dispararIndividual(), formatMoeda(), grupoEstaPronto() (+5 more)

### Community 70 - "AcordoDescontoCota"
Cohesion: 0.25
Nodes (6): AcordoDescontoCotaViewSet, AcordoDescontoCota, Meta, StatusAcordo, AcordoDescontoCotaSerializer, Meta

### Community 72 - "Despesa"
Cohesion: 0.33
Nodes (4): Despesa, CategoriaDespesa, Meta, TipoDespesa

### Community 75 - "destinatariosFiltrados"
Cohesion: 0.35
Nodes (10): formatarTelefoneExibicao(), montarUrlWaMe(), normalizarTelefoneWhatsApp(), primeiroNome(), destinatariosFiltrados, enviarWhatsAppGrupo(), grupoPodeEnviarWhatsApp(), grupoPossuiWhatsAppValido() (+2 more)

### Community 76 - "carregarDados"
Cohesion: 0.33
Nodes (6): carregarDados(), confirmarBaixa(), excluirDebitoAvulso(), formatData(), salvarNovoDebito(), salvarParametros()

### Community 79 - "loadData"
Cohesion: 0.47
Nodes (6): changePeriodo(), fecharPeriodo(), loadData(), loadPeriodos(), publicarPeriodo(), reabrirPeriodo()

### Community 82 - "obter_extrato_inadimplencia_unidade"
Cohesion: 0.14
Nodes (7): obter_extrato_consolidado_unidades(), obter_extrato_inadimplencia_unidade(), obter_responsaveis_unidade(), obter_sindico_ativo(), obter_ultima_cota_paga(), DownloadAvisoDebitoConsolidadoPdfView, InadimplenciaConsolidadaMoradorView

### Community 83 - "restaurarTextoPadraoEmail"
Cohesion: 0.40
Nodes (5): abrirModalEnvioEmail(), montarAssuntoPadrao(), montarMensagemHtmlPadrao(), montarMensagemPadrao(), restaurarTextoPadraoEmail()

### Community 84 - "enviarWhatsAppInadimplencia"
Cohesion: 0.67
Nodes (4): devedorPossuiWhatsAppValido(), enviarWhatsAppInadimplencia(), formatMoeda(), obterTelefoneDevedor()

### Community 85 - "get_user_profiles"
Cohesion: 0.08
Nodes (9): CondominioModulePermission, ContaBancariaPermission, get_user_profiles(), has_sindico_full_access(), IsSindicoOrSubSindico, _resolve_request_condominio_id(), UserManagementPermission, CargoCondominialViewSet (+1 more)

### Community 86 - "onPeriodoChange"
Cohesion: 0.67
Nodes (3): carregarDestinatarios(), formatarDataIso(), onPeriodoChange()

### Community 87 - "processarArquivosSelecionados"
Cohesion: 0.67
Nodes (3): extrairNumeroArquivoBoleto(), processarArquivosSelecionados(), sincronizarLinksWhatsAppDaPasta()

### Community 88 - "unidadePossuiEmail"
Cohesion: 0.67
Nodes (3): alvosLoteComEmail, alvosLoteSemEmail, unidadePossuiEmail()

### Community 89 - "ReceitaCota"
Cohesion: 0.10
Nodes (7): executar_baixa_cota_atrasada(), obter_periodo_para_data(), ReceitaCota, Meta, StatusCota, TipoLancamento, BaixaCotasAtrasadasTestCase

### Community 90 - "onSelecionarPastaBoletosLote"
Cohesion: 0.67
Nodes (3): extrairNumeroIdentificadorUnidade(), extrairNumeroInicialPdf(), onSelecionarPastaBoletosLote()

## Knowledge Gaps
- **11 isolated node(s):** `openModal`, `Super Painel Global Vue 3 App`, `Ponto de Entrada SPA do Frontend (index.html -> /src/main.js)`, `HistoricoNotificacaoCobranca`, `PdfNadaConstaService` (+6 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 942 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **22 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `vue` connect `index.js` to `CondominiosView.vue`, `PessoasView.vue`, `Payment Entry View`, `Delinquency Management UI`, `Period Configuration UI`, `EnvioBoletosView.vue`, `Expenses Management UI`, `package.json`, `RedefinirSenhaView.vue`, `Unit Links UI`, `Users Management UI`, `Financial Report UI`, `Roles Management UI`, `Staff Management UI`, `Units Management UI`, `Resident Portal UI`, `ReservasDeckView.vue`, `Login & Registration UI`, `financeiro.js`, `RichTextEditor.vue`, `API Client & Dashboard`, `App Layout Shell`, `My Delinquency UI`, `ConfiguracaoSmtpView.vue`?**
  _High betweenness centrality (0.072) - this node is a cross-community bridge._
- **Are the 20 inferred relationships involving `PeriodoPrestacao` (e.g. with `CondominioAPITestCase` and `DashboardStatsView`) actually correct?**
  _`PeriodoPrestacao` has 20 INFERRED edges - model-reasoned connections that need verification._
- **What connects `openModal`, `Super Painel Global Vue 3 App`, `Ponto de Entrada SPA do Frontend (index.html -> /src/main.js)` to the rest of the system?**
  _11 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `PeriodoPrestacaoViewSet` be split into smaller, more focused modules?**
  _Cohesion score 0.10317460317460317 - nodes in this community are weakly interconnected._
- **Why does `get_request_condominios()` connect `get_request_condominios` to `PeriodoPrestacaoViewSet`, `UsuarioSerializer`, `ReservaEspacoViewSet`, `financeiro/views.py`, `core/views.py`, `get_user_profiles`, `AreaMoradorPrestacaoView`?**
  _High betweenness centrality (0.020) - this node is a cross-community bridge._
- **Are the 13 inferred relationships involving `ReceitaCota` (e.g. with `CondominioAPITestCase` and `_unidade_possui_inadimplencia()`) actually correct?**
  _`ReceitaCota` has 13 INFERRED edges - model-reasoned connections that need verification._
- **Should `CondominiosView.vue` be split into smaller, more focused modules?**
  _Cohesion score 0.12987012987012986 - nodes in this community are weakly interconnected._