# Graph Report - Projeto condominio  (2026-12-21)

## Corpus Check
- 98 files · ~120,267 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 10 file(s) not represented in the graph (top: .bat 6, (none) 2, .example 2)

## Summary
- 1654 nodes · 3051 edges · 97 communities (71 shown, 26 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 198 edges (avg confidence: 0.94)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `47da4bf4`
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
- core/views.py
- financeiro/serializers.py
- db_admin_views.py
- resolve_alias_for_target
- Billing Architecture Spec
- Django App Configs
- index.js
- ReceitaExtra
- Flexible API Pagination
- UsuarioSerializer
- ReservaEspacoSerializer
- financeiro/urls.py
- financeiro/views.py
- ConfiguracaoSMTP
- db_switcher.py
- vercel.json
- ParametroCobranca
- ReservaEspacoViewSet
- toIsoDate
- obterBoletosDoGrupo
- core/serializers.py
- CargoCondominial
- PeriodoPrestacao
- authentication.py
- os
- whatsapp.js
- masks.js
- config/urls.py
- Pessoa
- loadData
- Unidade
- ConfiguracaoSMTPViewSet
- obter_extrato_consolidado_unidades
- restaurarTextoPadraoEmail
- CustomTokenObtainPairSerializer
- get_user_profiles
- EmitirNadaConstaConsolidadoMoradorView
- AreaMoradorPrestacaoView.vue
- get_active_target_name
- ReceitaCota
- Despesa
- AreaMoradorPrestacaoView
- ._validar_disponibilidade_e_regras
- HistoricoNotificacaoCobranca
- prestacaoCalculos.spec.js
- BloqueioEspacoPermission
- HistoricoNotificacaoCobrancaViewSet

## God Nodes (most connected - your core abstractions)
1. `Unidade` - 42 edges
2. `get_request_condominios()` - 36 edges
3. `Condominio` - 33 edges
4. `VinculoPessoaUnidade` - 29 edges
5. `PeriodoPrestacao` - 27 edges
6. `vue` - 27 edges
7. `CargoCondominial` - 26 edges
8. `get_user_profiles()` - 25 edges
9. `CondominioAPITestCase` - 24 edges
10. `obter_extrato_inadimplencia_unidade()` - 24 edges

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

## Communities (97 total, 26 thin omitted)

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
Nodes (33): dependencies, axios@^1.7.9, lucide-vue-next@^0.477.0, pinia@^2.3.1, vue@^3.5.13, vue-router@^4.5.0, devDependencies, autoprefixer@^10.4.20 (+25 more)

### Community 9 - "obter_extrato_inadimplencia_unidade"
Cohesion: 0.09
Nodes (19): enviar_email_teste_smtp(), _normalizar_senha_smtp(), obter_conexao_email_condominio(), enviar_boletos_lote(), extrair_numero_arquivo_boleto(), extrair_numero_unidade(), _formatar_erro_conexao(), formatar_lista_unidades_pt() (+11 more)

### Community 10 - "RedefinirSenhaView.vue"
Cohesion: 0.12
Nodes (13): confirmPassword, dadosUsuario, errorMessage, loginRetornado, password, route, router, submitting (+5 more)

### Community 12 - "ReceitaCota"
Cohesion: 0.12
Nodes (3): executar_baixa_cota_atrasada(), obter_periodo_para_data(), BaixaCotasAtrasadasTestCase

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
Nodes (29): authStore, baixandoPdfMorador, carregandoCotas, carregandoFinanceiro, carregarSituacaoFinanceira(), cotasFiltradas, cotasPorUnidade, emitindoCertidao (+21 more)

### Community 22 - "Django Admin & Routing"
Cohesion: 0.19
Nodes (14): BloqueioEspacoAdmin, CargoCondominialAdmin, CondominioAdmin, ConfiguracaoSMTPAdmin, CustomUserAdmin, EspacoComumAdmin, FuncionarioAdmin, PerfilAdmin (+6 more)

### Community 24 - "os"
Cohesion: 0.29
Nodes (5): get_effective_turso_credentials(), get_global_default_target(), is_turso_configured(), sync_turso_connection_settings(), DatabaseConnectionStatusView

### Community 25 - "ReservasDeckView.vue"
Cohesion: 0.04
Nodes (34): anoAtual, authStore, bloqueiosDiaSelecionado, bloqueiosMes, carregando, diaSelecionadoIso, espacos, espacoSelecionado (+26 more)

### Community 26 - "Login & Registration UI"
Cohesion: 0.08
Nodes (22): maskCPF(), activeTab, authStore, errorMessage, forgotCpf, forgotErrorMessage, forgotLoading, forgotSuccessMessage (+14 more)

### Community 29 - "core/models.py"
Cohesion: 0.09
Nodes (15): Migration, BloqueioEspaco, Meta, ConfiguracaoSMTP, Meta, EspacoComum, Meta, ReservaEspaco (+7 more)

### Community 30 - "financeiro/views.py"
Cohesion: 0.13
Nodes (6): _converter_html_para_texto_plano(), enviar_prestacao_email_condominos(), extrair_mes_ano_prestacao(), _montar_html_email_prestacao(), obter_destinatarios_condominos_prestacao(), _sanitizar_html_mensagem_email()

### Community 31 - "financeiro.js"
Cohesion: 0.22
Nodes (5): financeiroApi, historico, loading, maxValor, periodoAtual

### Community 32 - "whatsapp_services.py"
Cohesion: 0.09
Nodes (11): obter_relatorio_geral_inadimplencia(), AcordoDescontoCotaViewSet, PrepararLinksWhatsAppBoletosView, BoletoTemporarioPublico, Meta, criar_ou_atualizar_boleto_temporario(), gerar_token_aviso_debito(), limpar_boletos_publicos_expirados() (+3 more)

### Community 33 - "RichTextEditor.vue"
Cohesion: 0.20
Nodes (14): activeFormats, clearFormat(), editorEl, emit, emitPlainText(), exec(), highlighted, insertLink() (+6 more)

### Community 34 - "API Client & Dashboard"
Cohesion: 0.20
Nodes (8): API_BASE_URL, apiClient, authStore, error, loading, roleTitle, stats, axios

### Community 35 - "App Layout Shell"
Cohesion: 0.10
Nodes (14): authStore, canViewManagement, canViewUsers, condominioAtivoNome, listaCondominiosGeral, meusCondominios, roleBadgeClass, roleDisplayName (+6 more)

### Community 36 - "My Delinquency UI"
Cohesion: 0.17
Nodes (8): baixandoPdf, carregando, carregarExtrato(), carregarUnidades(), emitindoNadaConsta, extrato, unidades, unidadeSelecionadaId

### Community 37 - "ConfiguracaoSmtpView.vue"
Cohesion: 0.09
Nodes (18): alertMessage, alertType, authStore, carregarConfiguracao(), condominioNome, configurado, destinatarioTeste, form (+10 more)

### Community 38 - "Person Serializer Helpers"
Cohesion: 0.12
Nodes (5): VinculoPessoaUnidade, Meta, TipoVinculo, PessoaSerializer, Meta

### Community 39 - "carregarCalendarioMes"
Cohesion: 0.35
Nodes (13): aprovarReserva(), carregarCalendarioMes(), confirmarCancelamentoOuRecusa(), confirmarReagendamento(), extrairMensagemErro(), formatarDataBR(), irParaHoje(), mostrarFeedback() (+5 more)

### Community 40 - "cobranca_services.py"
Cohesion: 0.08
Nodes (14): Migration, Migration, Migration, Migration, Migration, Migration, Migration, Migration (+6 more)

### Community 41 - "core/views.py"
Cohesion: 0.09
Nodes (29): Perfil, CodigoPerfil, Meta, CondominioModulePermission, EspacoComumSerializer, Meta, FuncionarioSerializer, Meta (+21 more)

### Community 42 - "financeiro/serializers.py"
Cohesion: 0.06
Nodes (27): AcordoDescontoCota, Meta, StatusAcordo, AuditLog, AcaoAudit, Meta, CertidaoNadaConsta, Meta (+19 more)

### Community 43 - "db_admin_views.py"
Cohesion: 0.14
Nodes (10): normalize_turso_url(), reset_active_db_alias(), set_active_db_alias(), _authenticate_against_any_db(), DatabaseMigrateTursoView, DatabaseSyncDataView, DatabaseTestConnectionView, _ensure_local_superuser_or_status_read() (+2 more)

### Community 44 - "resolve_alias_for_target"
Cohesion: 0.25
Nodes (3): DynamicDatabaseRouter, get_active_db_alias(), resolve_alias_for_target()

### Community 45 - "Billing Architecture Spec"
Cohesion: 0.25
Nodes (5): CalculadoraDebitoService, ConfiguracaoCobranca, ParametroCobranca (Parâmetros de Cobrança Versionados), ReceitaCotaCondominial (Cotas e Débitos Retroativos), ReceitaExtra (COTA_ATRASADA e JUROS_MULTA)

### Community 48 - "index.js"
Cohesion: 0.22
Nodes (6): PASSWORD_RESET_PATH, app, pinia, router, routes, useAuthStore

### Community 49 - "ReceitaExtra"
Cohesion: 0.14
Nodes (8): ReceitaExtra, Meta, TipoReceitaExtra, _desenhar_moldura_prestacao(), exportar_relatorio_excel(), exportar_relatorio_pdf(), criar_bloco(), f_curr()

### Community 51 - "UsuarioSerializer"
Cohesion: 0.28
Nodes (4): Usuario, Meta, UsuarioSerializer, Meta

### Community 53 - "financeiro/urls.py"
Cohesion: 0.08
Nodes (14): BaixaCotaAtrasadaView, BaixaCotasAtrasadasLoteView, DestinatariosBoletosView, DownloadAvisoDebitoPdfView, DownloadAvisosDebitoLotePdfView, DownloadCertidaoNadaConstaConsolidadoPdfView, DownloadCertidaoNadaConstaPdfView, EmitirNadaConstaView (+6 more)

### Community 54 - "financeiro/views.py"
Cohesion: 0.11
Nodes (8): ContaBancaria, Meta, TipoConta, ContaBancariaSerializer, Meta, ContaBancariaViewSet, DespesaViewSet, ReceitaExtraViewSet

### Community 56 - "db_switcher.py"
Cohesion: 0.23
Nodes (4): _config_file_path(), load_local_db_config(), mask_turso_url(), save_local_db_config()

### Community 65 - "vercel.json"
Cohesion: 0.20
Nodes (9): entrypoint, root, rewrites, root, rewrites, $schema, services, backend (+1 more)

### Community 66 - "ParametroCobranca"
Cohesion: 0.22
Nodes (7): calcular_encargos_cota(), obter_parametro_para_vencimento(), ParametroCobranca, Meta, TipoMulta, ParametroCobrancaSerializer, Meta

### Community 67 - "ReservaEspacoViewSet"
Cohesion: 0.25
Nodes (4): _enviar_notificacao_reserva(), ReservaEspacoViewSet, _unidades_ativas_usuario(), _usuario_eh_gestor()

### Community 68 - "toIsoDate"
Cohesion: 0.33
Nodes (6): abrirModalNovaReserva(), diasCalendario, mesQueryParam, mudarMes(), pad2(), toIsoDate()

### Community 69 - "obterBoletosDoGrupo"
Cohesion: 0.21
Nodes (16): abrirModalIndividual(), boletosModalIndividual, confirmarDisparoLote(), destinatariosFiltrados, dispararIndividual(), enviarWhatsAppGrupo(), grupoEstaPronto(), grupoPodeEnviarWhatsApp() (+8 more)

### Community 70 - "core/serializers.py"
Cohesion: 0.13
Nodes (8): Condominio, Meta, BloqueioEspacoSerializer, Meta, CondominioSerializer, Meta, VinculoPessoaUnidadeSerializer, Meta

### Community 71 - "CargoCondominial"
Cohesion: 0.16
Nodes (6): CargoCondominial, Meta, TipoCargo, CargoCondominialSerializer, Meta, CargoCondominialViewSet

### Community 72 - "PeriodoPrestacao"
Cohesion: 0.12
Nodes (7): PeriodoPrestacao, Meta, StatusPeriodo, calcular_totais_periodo(), fechar_periodo_prestacao(), gerar_cotas_iniciais(), FinanceiroCalculosTestCase

### Community 75 - "whatsapp.js"
Cohesion: 0.33
Nodes (8): formatarTelefoneExibicao(), montarUrlWaMe(), normalizarTelefoneWhatsApp(), primeiroNome(), devedorPossuiWhatsAppValido(), enviarWhatsAppInadimplencia(), formatMoeda(), obterTelefoneDevedor()

### Community 76 - "masks.js"
Cohesion: 0.50
Nodes (3): maskCEP(), maskCNPJ(), openModal()

### Community 77 - "config/urls.py"
Cohesion: 0.15
Nodes (3): PublicoDownloadAvisoDebitoPdfView, PublicoDownloadBoletoPdfView, validar_token_aviso_debito()

### Community 78 - "Pessoa"
Cohesion: 0.18
Nodes (6): Command, Funcionario, CargoFuncionario, Meta, Pessoa, Meta

### Community 79 - "loadData"
Cohesion: 0.47
Nodes (6): changePeriodo(), fecharPeriodo(), loadData(), loadPeriodos(), publicarPeriodo(), reabrirPeriodo()

### Community 80 - "Unidade"
Cohesion: 0.20
Nodes (5): Unidade, Meta, UnidadeSerializer, Meta, Command

### Community 82 - "obter_extrato_consolidado_unidades"
Cohesion: 0.20
Nodes (4): obter_extrato_consolidado_unidades(), obter_responsaveis_unidade(), DownloadAvisoDebitoConsolidadoPdfView, InadimplenciaConsolidadaMoradorView

### Community 83 - "restaurarTextoPadraoEmail"
Cohesion: 0.40
Nodes (5): abrirModalEnvioEmail(), montarAssuntoPadrao(), montarMensagemHtmlPadrao(), montarMensagemPadrao(), restaurarTextoPadraoEmail()

### Community 85 - "get_user_profiles"
Cohesion: 0.08
Nodes (11): CondominioGlobalPermission, ContaBancariaPermission, get_user_profiles(), has_sindico_full_access(), IsSindico, IsSindicoOrSubSindico, IsSuperUser, _resolve_request_condominio_id() (+3 more)

### Community 86 - "EmitirNadaConstaConsolidadoMoradorView"
Cohesion: 0.22
Nodes (5): obter_sindico_ativo(), obter_ultima_cota_paga(), EmitirNadaConstaConsolidadoMoradorView, CertidaoNadaConstaSerializer, Meta

### Community 87 - "AreaMoradorPrestacaoView.vue"
Cohesion: 0.22
Nodes (4): currentPrestacao, loading, prestacoesPublicadas, selectedPrestacaoId

### Community 88 - "get_active_target_name"
Cohesion: 0.29
Nodes (3): DatabaseSwitchMiddleware, get_active_target_name(), _usar_banco_serverless_para_pdf()

### Community 89 - "ReceitaCota"
Cohesion: 0.25
Nodes (5): ReceitaCota, Meta, StatusCota, ReceitaCotaSerializer, Meta

### Community 90 - "Despesa"
Cohesion: 0.33
Nodes (4): Despesa, CategoriaDespesa, Meta, TipoDespesa

### Community 93 - "HistoricoNotificacaoCobranca"
Cohesion: 0.40
Nodes (4): HistoricoNotificacaoCobranca, Meta, HistoricoNotificacaoCobrancaSerializer, Meta

### Community 94 - "prestacaoCalculos.spec.js"
Cohesion: 0.80
Nodes (3): calcularJurosMulta(), calcularTotaisPrestacao(), formatarObservacaoDiferenca()

## Knowledge Gaps
- **11 isolated node(s):** `openModal`, `Super Painel Global Vue 3 App`, `Ponto de Entrada SPA do Frontend (index.html -> /src/main.js)`, `HistoricoNotificacaoCobranca`, `PdfNadaConstaService` (+6 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 921 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **26 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `vue` connect `package.json` to `CondominiosView.vue`, `PessoasView.vue`, `Payment Entry View`, `Delinquency Management UI`, `Period Configuration UI`, `EnvioBoletosView.vue`, `Expenses Management UI`, `RedefinirSenhaView.vue`, `Unit Links UI`, `Users Management UI`, `Financial Report UI`, `Roles Management UI`, `Staff Management UI`, `Units Management UI`, `Resident Portal UI`, `ReservasDeckView.vue`, `Login & Registration UI`, `financeiro.js`, `RichTextEditor.vue`, `API Client & Dashboard`, `App Layout Shell`, `My Delinquency UI`, `ConfiguracaoSmtpView.vue`, `index.js`, `AreaMoradorPrestacaoView.vue`?**
  _High betweenness centrality (0.078) - this node is a cross-community bridge._
- **Are the 21 inferred relationships involving `Unidade` (e.g. with `Command` and `UnidadeSerializer`) actually correct?**
  _`Unidade` has 21 INFERRED edges - model-reasoned connections that need verification._
- **What connects `openModal`, `Super Painel Global Vue 3 App`, `Ponto de Entrada SPA do Frontend (index.html -> /src/main.js)` to the rest of the system?**
  _11 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `PeriodoPrestacaoViewSet` be split into smaller, more focused modules?**
  _Cohesion score 0.12380952380952381 - nodes in this community are weakly interconnected._
- **Why does `Condominio` connect `core/serializers.py` to `whatsapp_services.py`, `cobranca_services.py`, `core/views.py`, `PeriodoPrestacao`, `db_admin_views.py`, `ReceitaCota`, `Pessoa`, `Unidade`, `ConfiguracaoSMTPViewSet`, `financeiro/urls.py`, `Django Admin & Routing`, `Person Model & Tests`, `ParametroCobrancaViewSet`, `core/models.py`?**
  _High betweenness centrality (0.020) - this node is a cross-community bridge._
- **Are the 18 inferred relationships involving `Condominio` (e.g. with `Command` and `CondominioSerializer`) actually correct?**
  _`Condominio` has 18 INFERRED edges - model-reasoned connections that need verification._
- **Should `PessoasView.vue` be split into smaller, more focused modules?**
  _Cohesion score 0.12857142857142856 - nodes in this community are weakly interconnected._