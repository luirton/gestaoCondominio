# Graph Report - Projeto condominio  (2026-12-21)

## Corpus Check
- 97 files · ~118,164 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 10 file(s) not represented in the graph (top: .bat 6, (none) 2, .example 2)

## Summary
- 1636 nodes · 2984 edges · 82 communities (62 shown, 20 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 172 edges (avg confidence: 0.94)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `47da4bf4`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- get_user_profiles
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
- services.py
- Roles Management UI
- Staff Management UI
- Units Management UI
- Resident Portal UI
- Django Admin & Routing
- Person Model & Tests
- os
- ReservasDeckView.vue
- Login & Registration UI
- PeriodoSaldoConta
- ParametroCobrancaViewSet
- core/models.py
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
- core/serializers.py
- financeiro/tests.py
- db_admin_views.py
- resolve_alias_for_target
- Billing Architecture Spec
- Django App Configs
- EspacoComum
- index.js
- RegisterCondominoView
- Flexible API Pagination
- UsuarioSerializer
- ReservaEspacoSerializer
- financeiro/urls.py
- core/views.py
- ConfiguracaoSMTP
- db_switcher.py
- vercel.json
- cobranca_services.py
- ReservaEspacoViewSet
- toIsoDate
- obterBoletosDoGrupo
- AcordoDescontoCota
- ReceitaCotaViewSet
- calcular_totais_periodo
- authentication.py
- manage.py
- whatsapp.js
- masks.js
- loadData
- restaurarTextoPadraoEmail
- CustomTokenObtainPairSerializer
- get_user_profiles
- EspacoComumPermission

## God Nodes (most connected - your core abstractions)
1. `get_request_condominios()` - 36 edges
2. `PeriodoPrestacao` - 32 edges
3. `Unidade` - 28 edges
4. `vue` - 27 edges
5. `get_user_profiles()` - 26 edges
6. `ReceitaCota` - 25 edges
7. `obter_extrato_inadimplencia_unidade()` - 24 edges
8. `Condominio` - 23 edges
9. `calcular_totais_periodo()` - 21 edges
10. `CargoCondominial` - 20 edges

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

## Communities (82 total, 20 thin omitted)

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
Nodes (32): aplicarPreenchimentoAutomaticoDatas(), authStore, carregarContasBancarias(), carregarSaldosPeriodoAnterior(), carregarSindicoAtivo(), condominioNomeAtual, condominiosList, contasBancarias (+24 more)

### Community 6 - "EnvioBoletosView.vue"
Cohesion: 0.04
Nodes (50): anexarInadimplenciaGlobal, aplicarVariaveisPreview(), arquivosExtrasIndividual, arquivosNaoReconhecidos, atualizarTextoIndividualPorInadimplencia(), boletosPorNumeroMap, carregando, carregarDestinatarios() (+42 more)

### Community 7 - "Expenses Management UI"
Cohesion: 0.07
Nodes (26): changePeriodo(), currentPeriodo, deleteDespesa(), despesas, despesasFixasCount, despesasVariaveisCount, editingId, filteredDespesas (+18 more)

### Community 8 - "package.json"
Cohesion: 0.07
Nodes (35): dependencies, axios@^1.7.9, lucide-vue-next@^0.477.0, pinia@^2.3.1, vue-router@^4.5.0, devDependencies, autoprefixer@^10.4.20, postcss@^8.5.3 (+27 more)

### Community 9 - "obter_extrato_inadimplencia_unidade"
Cohesion: 0.08
Nodes (22): enviar_email_teste_smtp(), _normalizar_senha_smtp(), obter_conexao_email_condominio(), enviar_boletos_lote(), extrair_numero_arquivo_boleto(), extrair_numero_unidade(), _formatar_erro_conexao(), formatar_lista_unidades_pt() (+14 more)

### Community 10 - "RedefinirSenhaView.vue"
Cohesion: 0.12
Nodes (13): confirmPassword, dadosUsuario, errorMessage, loginRetornado, password, route, router, submitting (+5 more)

### Community 11 - "get_request_condominios"
Cohesion: 0.08
Nodes (12): BloqueioEspacoViewSet, CargoCondominialViewSet, CondominioViewSet, ConfiguracaoSMTPViewSet, FuncionarioViewSet, get_request_condominios(), PerfilViewSet, PessoaViewSet (+4 more)

### Community 12 - "ReceitaCota"
Cohesion: 0.10
Nodes (6): executar_baixa_cota_atrasada(), obter_periodo_para_data(), ReceitaCota, Meta, StatusCota, BaixaCotasAtrasadasTestCase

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

### Community 17 - "services.py"
Cohesion: 0.14
Nodes (7): _desenhar_moldura_aviso_debito(), _desenhar_moldura_certidao(), gerar_pdf_avisos_debito_lote(), gerar_pdf_nada_consta(), gerar_pdf_nada_consta_lista(), _montar_pagina_nada_consta(), _obter_estilos_nada_consta()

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
Nodes (29): authStore, baixandoPdfMorador, carregandoCotas, carregandoFinanceiro, carregarSituacaoFinanceira(), cotasFiltradas, cotasPorUnidade, emitindoCertidao (+21 more)

### Community 22 - "Django Admin & Routing"
Cohesion: 0.16
Nodes (14): BloqueioEspacoAdmin, CargoCondominialAdmin, CondominioAdmin, ConfiguracaoSMTPAdmin, CustomUserAdmin, EspacoComumAdmin, FuncionarioAdmin, PerfilAdmin (+6 more)

### Community 24 - "os"
Cohesion: 0.15
Nodes (6): get_effective_turso_credentials(), get_global_default_target(), is_turso_configured(), sync_turso_connection_settings(), DatabaseConnectionStatusView, _is_local_request()

### Community 25 - "ReservasDeckView.vue"
Cohesion: 0.04
Nodes (34): anoAtual, authStore, bloqueiosDiaSelecionado, bloqueiosMes, carregando, diaSelecionadoIso, espacos, espacoSelecionado (+26 more)

### Community 26 - "Login & Registration UI"
Cohesion: 0.08
Nodes (22): maskCPF(), activeTab, authStore, errorMessage, forgotCpf, forgotErrorMessage, forgotLoading, forgotSuccessMessage (+14 more)

### Community 27 - "PeriodoSaldoConta"
Cohesion: 0.10
Nodes (7): DespesaSerializer, Meta, parse_decimal_safe(), PeriodoPrestacaoSerializer, Meta, PeriodoSaldoContaSerializer, Meta

### Community 29 - "core/models.py"
Cohesion: 0.07
Nodes (24): Command, BloqueioEspaco, Meta, CargoCondominial, Meta, TipoCargo, Condominio, Meta (+16 more)

### Community 30 - "financeiro/views.py"
Cohesion: 0.19
Nodes (6): _converter_html_para_texto_plano(), enviar_prestacao_email_condominos(), extrair_mes_ano_prestacao(), _montar_html_email_prestacao(), obter_destinatarios_condominos_prestacao(), _sanitizar_html_mensagem_email()

### Community 31 - "financeiro.js"
Cohesion: 0.11
Nodes (11): vue@^3.5.13, financeiroApi, currentPrestacao, loading, prestacoesPublicadas, selectedPrestacaoId, historico, loading (+3 more)

### Community 32 - "whatsapp_services.py"
Cohesion: 0.12
Nodes (9): BoletoTemporarioPublico, Meta, criar_ou_atualizar_boleto_temporario(), gerar_token_aviso_debito(), limpar_boletos_publicos_expirados(), montar_url_publica_aviso_debito(), montar_url_publica_boleto(), obter_base_url_publica() (+1 more)

### Community 33 - "RichTextEditor.vue"
Cohesion: 0.20
Nodes (14): activeFormats, clearFormat(), editorEl, emit, emitPlainText(), exec(), highlighted, insertLink() (+6 more)

### Community 34 - "API Client & Dashboard"
Cohesion: 0.20
Nodes (8): API_BASE_URL, apiClient, useAuthStore, authStore, error, loading, roleTitle, stats

### Community 35 - "App Layout Shell"
Cohesion: 0.10
Nodes (14): authStore, canViewManagement, canViewUsers, condominioAtivoNome, listaCondominiosGeral, meusCondominios, roleBadgeClass, roleDisplayName (+6 more)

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
Cohesion: 0.07
Nodes (14): Migration, Migration, Migration, Migration, Migration, Migration, Migration, Migration (+6 more)

### Community 41 - "core/serializers.py"
Cohesion: 0.06
Nodes (21): Perfil, CodigoPerfil, Meta, IsSuperUser, BloqueioEspacoSerializer, Meta, CargoCondominialSerializer, Meta (+13 more)

### Community 42 - "financeiro/tests.py"
Cohesion: 0.06
Nodes (34): Command, AuditLog, AcaoAudit, Meta, CertidaoNadaConsta, Meta, ContaBancaria, Meta (+26 more)

### Community 43 - "db_admin_views.py"
Cohesion: 0.15
Nodes (9): normalize_turso_url(), reset_active_db_alias(), set_active_db_alias(), _authenticate_against_any_db(), DatabaseMigrateTursoView, DatabaseSyncDataView, DatabaseTestConnectionView, _ensure_local_superuser_or_status_read() (+1 more)

### Community 44 - "resolve_alias_for_target"
Cohesion: 0.14
Nodes (6): DatabaseSwitchMiddleware, DynamicDatabaseRouter, get_active_db_alias(), get_active_target_name(), resolve_alias_for_target(), _usar_banco_serverless_para_pdf()

### Community 45 - "Billing Architecture Spec"
Cohesion: 0.25
Nodes (5): CalculadoraDebitoService, ConfiguracaoCobranca, ParametroCobranca (Parâmetros de Cobrança Versionados), ReceitaCotaCondominial (Cotas e Débitos Retroativos), ReceitaExtra (COTA_ATRASADA e JUROS_MULTA)

### Community 47 - "EspacoComum"
Cohesion: 0.24
Nodes (5): EspacoComum, Meta, EspacoComumSerializer, Meta, EspacoComumViewSet

### Community 48 - "index.js"
Cohesion: 0.24
Nodes (5): PASSWORD_RESET_PATH, app, pinia, router, routes

### Community 49 - "RegisterCondominoView"
Cohesion: 0.18
Nodes (4): CurrentUserView, DashboardStatsView, PasswordResetConfirmView, RegisterCondominoView

### Community 51 - "UsuarioSerializer"
Cohesion: 0.25
Nodes (4): Usuario, Meta, UsuarioSerializer, Meta

### Community 53 - "financeiro/urls.py"
Cohesion: 0.05
Nodes (23): BaixaCotaAtrasadaView, BaixaCotasAtrasadasLoteView, DestinatariosBoletosView, DownloadAvisoDebitoConsolidadoPdfView, DownloadAvisoDebitoPdfView, DownloadAvisosDebitoLotePdfView, DownloadCertidaoNadaConstaConsolidadoPdfView, DownloadCertidaoNadaConstaPdfView (+15 more)

### Community 54 - "core/views.py"
Cohesion: 0.08
Nodes (11): CondominioGlobalPermission, IsSindico, IsSindicoOrSubSindico, _mascarar_email(), _obter_base_url_recuperacao(), PasswordResetRequestView, AreaMoradorPrestacaoView, ContaBancariaViewSet (+3 more)

### Community 55 - "ConfiguracaoSMTP"
Cohesion: 0.18
Nodes (4): ConfiguracaoSMTP, Meta, ConfiguracaoSMTPSerializer, Meta

### Community 56 - "db_switcher.py"
Cohesion: 0.16
Nodes (4): _config_file_path(), load_local_db_config(), mask_turso_url(), save_local_db_config()

### Community 65 - "vercel.json"
Cohesion: 0.20
Nodes (9): entrypoint, root, rewrites, root, rewrites, $schema, services, backend (+1 more)

### Community 66 - "cobranca_services.py"
Cohesion: 0.09
Nodes (14): calcular_encargos_cota(), obter_extrato_consolidado_unidades(), obter_parametro_para_vencimento(), obter_relatorio_geral_inadimplencia(), obter_responsaveis_unidade(), obter_sindico_ativo(), obter_ultima_cota_paga(), ParametroCobranca (+6 more)

### Community 67 - "ReservaEspacoViewSet"
Cohesion: 0.14
Nodes (8): Unidade, Meta, BloqueioEspacoPermission, _enviar_notificacao_reserva(), ReservaEspacoViewSet, _unidade_possui_inadimplencia(), _unidades_ativas_usuario(), _usuario_eh_gestor()

### Community 68 - "toIsoDate"
Cohesion: 0.33
Nodes (6): abrirModalNovaReserva(), diasCalendario, mesQueryParam, mudarMes(), pad2(), toIsoDate()

### Community 69 - "obterBoletosDoGrupo"
Cohesion: 0.21
Nodes (16): abrirModalIndividual(), boletosModalIndividual, confirmarDisparoLote(), destinatariosFiltrados, dispararIndividual(), enviarWhatsAppGrupo(), grupoEstaPronto(), grupoPodeEnviarWhatsApp() (+8 more)

### Community 70 - "AcordoDescontoCota"
Cohesion: 0.22
Nodes (6): AcordoDescontoCotaViewSet, AcordoDescontoCota, Meta, StatusAcordo, AcordoDescontoCotaSerializer, Meta

### Community 72 - "calcular_totais_periodo"
Cohesion: 0.10
Nodes (12): Despesa, CategoriaDespesa, Meta, TipoDespesa, calcular_totais_periodo(), _desenhar_moldura_prestacao(), exportar_relatorio_excel(), exportar_relatorio_pdf() (+4 more)

### Community 75 - "whatsapp.js"
Cohesion: 0.33
Nodes (8): formatarTelefoneExibicao(), montarUrlWaMe(), normalizarTelefoneWhatsApp(), primeiroNome(), devedorPossuiWhatsAppValido(), enviarWhatsAppInadimplencia(), formatMoeda(), obterTelefoneDevedor()

### Community 76 - "masks.js"
Cohesion: 0.50
Nodes (3): maskCEP(), maskCNPJ(), openModal()

### Community 79 - "loadData"
Cohesion: 0.47
Nodes (6): changePeriodo(), fecharPeriodo(), loadData(), loadPeriodos(), publicarPeriodo(), reabrirPeriodo()

### Community 83 - "restaurarTextoPadraoEmail"
Cohesion: 0.40
Nodes (5): abrirModalEnvioEmail(), montarAssuntoPadrao(), montarMensagemHtmlPadrao(), montarMensagemPadrao(), restaurarTextoPadraoEmail()

### Community 85 - "get_user_profiles"
Cohesion: 0.12
Nodes (4): CondominioModulePermission, ContaBancariaPermission, get_user_profiles(), UserManagementPermission

## Knowledge Gaps
- **11 isolated node(s):** `openModal`, `Super Painel Global Vue 3 App`, `Ponto de Entrada SPA do Frontend (index.html -> /src/main.js)`, `HistoricoNotificacaoCobranca`, `PdfNadaConstaService` (+6 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 915 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **20 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `vue` connect `financeiro.js` to `CondominiosView.vue`, `PessoasView.vue`, `Payment Entry View`, `Delinquency Management UI`, `Period Configuration UI`, `EnvioBoletosView.vue`, `Expenses Management UI`, `package.json`, `RedefinirSenhaView.vue`, `Unit Links UI`, `Users Management UI`, `Financial Report UI`, `Roles Management UI`, `Staff Management UI`, `Units Management UI`, `Resident Portal UI`, `ReservasDeckView.vue`, `Login & Registration UI`, `RichTextEditor.vue`, `API Client & Dashboard`, `App Layout Shell`, `My Delinquency UI`, `ConfiguracaoSmtpView.vue`, `index.js`?**
  _High betweenness centrality (0.085) - this node is a cross-community bridge._
- **Are the 15 inferred relationships involving `PeriodoPrestacao` (e.g. with `obter_destinatarios_boletos()` and `obter_periodo_para_data()`) actually correct?**
  _`PeriodoPrestacao` has 15 INFERRED edges - model-reasoned connections that need verification._
- **What connects `openModal`, `Super Painel Global Vue 3 App`, `Ponto de Entrada SPA do Frontend (index.html -> /src/main.js)` to the rest of the system?**
  _11 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `PessoasView.vue` be split into smaller, more focused modules?**
  _Cohesion score 0.12857142857142856 - nodes in this community are weakly interconnected._
- **Why does `financeiroApi` connect `financeiro.js` to `Payment Entry View`, `My Delinquency UI`, `Period Configuration UI`, `EnvioBoletosView.vue`, `Expenses Management UI`, `Delinquency Management UI`, `Financial Report UI`, `Resident Portal UI`?**
  _High betweenness centrality (0.014) - this node is a cross-community bridge._
- **Are the 7 inferred relationships involving `Unidade` (e.g. with `Command` and `UnidadeSerializer`) actually correct?**
  _`Unidade` has 7 INFERRED edges - model-reasoned connections that need verification._
- **Should `Payment Entry View` be split into smaller, more focused modules?**
  _Cohesion score 0.053156146179401995 - nodes in this community are weakly interconnected._