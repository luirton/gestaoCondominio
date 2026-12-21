# Graph Report - Projeto condominio  (2026-12-18)

## Corpus Check
- 94 files · ~112,955 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 10 file(s) not represented in the graph (top: .bat 6, (none) 2, .example 2)

## Summary
- 1566 nodes · 2815 edges · 87 communities (65 shown, 22 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 173 edges (avg confidence: 0.94)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `5caf531b`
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
- PeriodoPrestacao
- Roles Management UI
- Staff Management UI
- Units Management UI
- Resident Portal UI
- Django Admin & Routing
- Person Model & Tests
- Django Project Settings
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
- Pessoa
- financeiro/views.py
- TimeStampedModel
- financeiro/tests.py
- Billing Architecture Spec
- Django App Configs
- BloqueioEspacoPermission
- VinculoPessoaUnidade
- core/views.py
- Flexible API Pagination
- ReceitaExtra
- ReservaEspacoSerializer
- financeiro/urls.py
- core/serializers.py
- ConfiguracaoSMTPViewSet
- cobranca_views.py
- vercel.json
- ParametroCobranca
- ReservaEspacoViewSet
- toIsoDate
- obterBoletosDoGrupo
- AcordoDescontoCota
- ReceitaCotaViewSet
- calcular_totais_periodo
- Funcionario
- vue-router
- whatsapp.js
- CondominioSerializer
- config/urls.py
- BloqueioEspacoViewSet
- loadData
- ReceitaCotaSerializer
- scripts
- prestacaoCalculos.spec.js
- restaurarTextoPadraoEmail
- CustomTokenObtainPairSerializer
- ContaBancariaPermission
- EspacoComumPermission

## God Nodes (most connected - your core abstractions)
1. `get_request_condominios()` - 36 edges
2. `PeriodoPrestacao` - 32 edges
3. `Unidade` - 27 edges
4. `vue` - 27 edges
5. `get_user_profiles()` - 26 edges
6. `ReceitaCota` - 25 edges
7. `obter_extrato_inadimplencia_unidade()` - 24 edges
8. `Condominio` - 22 edges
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

## Communities (87 total, 22 thin omitted)

### Community 0 - "get_user_profiles"
Cohesion: 0.14
Nodes (3): get_user_profiles(), DespesaViewSet, PeriodoPrestacaoViewSet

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
Cohesion: 0.13
Nodes (18): devDependencies, autoprefixer@^10.4.20, postcss@^8.5.3, tailwindcss@^3.4.17, vite@^6.2.0, @vitejs/plugin-vue@^5.2.1, vitest@^5.0.5, name (+10 more)

### Community 9 - "obter_extrato_inadimplencia_unidade"
Cohesion: 0.06
Nodes (26): enviar_email_teste_smtp(), _normalizar_senha_smtp(), obter_conexao_email_condominio(), enviar_boletos_lote(), _formatar_erro_conexao(), _montar_html_email_boleto(), _substituir_variaveis_boleto(), obter_extrato_consolidado_unidades() (+18 more)

### Community 10 - "RedefinirSenhaView.vue"
Cohesion: 0.12
Nodes (13): confirmPassword, dadosUsuario, errorMessage, loginRetornado, password, route, router, submitting (+5 more)

### Community 11 - "get_request_condominios"
Cohesion: 0.14
Nodes (5): CargoCondominialViewSet, EspacoComumViewSet, get_request_condominios(), PessoaViewSet, UnidadeViewSet

### Community 12 - "ReceitaCota"
Cohesion: 0.11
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

### Community 17 - "PeriodoPrestacao"
Cohesion: 0.15
Nodes (7): Unidade, Meta, Command, PeriodoPrestacao, Meta, StatusPeriodo, fechar_periodo_prestacao()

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

### Community 25 - "ReservasDeckView.vue"
Cohesion: 0.04
Nodes (34): anoAtual, authStore, bloqueiosDiaSelecionado, bloqueiosMes, carregando, diaSelecionadoIso, espacos, espacoSelecionado (+26 more)

### Community 26 - "Login & Registration UI"
Cohesion: 0.08
Nodes (22): maskCPF(), activeTab, authStore, errorMessage, forgotCpf, forgotErrorMessage, forgotLoading, forgotSuccessMessage (+14 more)

### Community 29 - "core/models.py"
Cohesion: 0.11
Nodes (14): BloqueioEspaco, Meta, ConfiguracaoSMTP, Meta, EspacoComum, Meta, ReservaEspaco, Meta (+6 more)

### Community 30 - "financeiro/views.py"
Cohesion: 0.13
Nodes (10): _converter_html_para_texto_plano(), _desenhar_moldura_prestacao(), enviar_prestacao_email_condominos(), exportar_relatorio_pdf(), criar_bloco(), f_curr(), extrair_mes_ano_prestacao(), _montar_html_email_prestacao() (+2 more)

### Community 31 - "financeiro.js"
Cohesion: 0.08
Nodes (15): financeiroApi, PASSWORD_RESET_PATH, app, pinia, router, routes, currentPrestacao, loading (+7 more)

### Community 32 - "whatsapp_services.py"
Cohesion: 0.10
Nodes (11): obter_relatorio_geral_inadimplencia(), DestinatariosBoletosView, InadimplenciaGeralView, criar_ou_atualizar_boleto_temporario(), gerar_token_aviso_debito(), limpar_boletos_publicos_expirados(), montar_url_publica_aviso_debito(), montar_url_publica_boleto() (+3 more)

### Community 33 - "RichTextEditor.vue"
Cohesion: 0.20
Nodes (14): activeFormats, clearFormat(), editorEl, emit, emitPlainText(), exec(), highlighted, insertLink() (+6 more)

### Community 34 - "API Client & Dashboard"
Cohesion: 0.19
Nodes (9): API_BASE_URL, apiClient, useAuthStore, authStore, error, loading, roleTitle, stats (+1 more)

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

### Community 41 - "Pessoa"
Cohesion: 0.10
Nodes (13): Command, Perfil, CodigoPerfil, Meta, Pessoa, Meta, UsuarioCondominio, Meta (+5 more)

### Community 42 - "financeiro/views.py"
Cohesion: 0.08
Nodes (22): ContaBancaria, Meta, TipoConta, PeriodoSaldoConta, Meta, SaldoPeriodo, Meta, AuditLogSerializer (+14 more)

### Community 43 - "TimeStampedModel"
Cohesion: 0.15
Nodes (9): AuditLog, AcaoAudit, Meta, BoletoTemporarioPublico, Meta, CertidaoNadaConsta, Meta, TimeStampedModel (+1 more)

### Community 44 - "financeiro/tests.py"
Cohesion: 0.13
Nodes (10): CargoCondominial, Meta, TipoCargo, extrair_numero_arquivo_boleto(), extrair_numero_unidade(), formatar_lista_unidades_pt(), obter_destinatarios_boletos(), HistoricoNotificacaoCobranca (+2 more)

### Community 45 - "Billing Architecture Spec"
Cohesion: 0.25
Nodes (5): CalculadoraDebitoService, ConfiguracaoCobranca, ParametroCobranca (Parâmetros de Cobrança Versionados), ReceitaCotaCondominial (Cotas e Débitos Retroativos), ReceitaExtra (COTA_ATRASADA e JUROS_MULTA)

### Community 48 - "VinculoPessoaUnidade"
Cohesion: 0.20
Nodes (6): VinculoPessoaUnidade, Meta, TipoVinculo, VinculoPessoaUnidadeSerializer, Meta, VinculoPessoaUnidadeViewSet

### Community 49 - "core/views.py"
Cohesion: 0.13
Nodes (11): PerfilSerializer, Meta, CurrentUserView, DashboardStatsView, _mascarar_email(), _obter_base_url_recuperacao(), PasswordResetConfirmView, PasswordResetRequestView (+3 more)

### Community 51 - "ReceitaExtra"
Cohesion: 0.40
Nodes (3): ReceitaExtra, Meta, TipoReceitaExtra

### Community 53 - "financeiro/urls.py"
Cohesion: 0.07
Nodes (15): DownloadAvisoDebitoConsolidadoPdfView, DownloadAvisoDebitoPdfView, DownloadAvisosDebitoLotePdfView, DownloadCertidaoNadaConstaConsolidadoPdfView, DownloadCertidaoNadaConstaPdfView, EnviarBoletosLoteView, EnviarEmailCobrancaView, EnviarEmailsCobrancaLoteView (+7 more)

### Community 54 - "core/serializers.py"
Cohesion: 0.08
Nodes (12): CondominioGlobalPermission, CondominioModulePermission, IsSindico, IsSindicoOrSubSindico, IsSuperUser, UserManagementPermission, CargoCondominialSerializer, Meta (+4 more)

### Community 55 - "ConfiguracaoSMTPViewSet"
Cohesion: 0.14
Nodes (3): ConfiguracaoSMTPSerializer, Meta, ConfiguracaoSMTPViewSet

### Community 56 - "cobranca_views.py"
Cohesion: 0.11
Nodes (6): obter_sindico_ativo(), obter_ultima_cota_paga(), EmitirNadaConstaConsolidadoMoradorView, EmitirNadaConstaView, CertidaoNadaConstaSerializer, Meta

### Community 65 - "vercel.json"
Cohesion: 0.20
Nodes (9): entrypoint, root, rewrites, root, rewrites, $schema, services, backend (+1 more)

### Community 66 - "ParametroCobranca"
Cohesion: 0.17
Nodes (8): calcular_encargos_cota(), obter_parametro_para_vencimento(), BaixaCotasAtrasadasLoteView, ParametroCobranca, Meta, TipoMulta, ParametroCobrancaSerializer, Meta

### Community 67 - "ReservaEspacoViewSet"
Cohesion: 0.22
Nodes (5): _enviar_notificacao_reserva(), ReservaEspacoViewSet, _unidade_possui_inadimplencia(), _unidades_ativas_usuario(), _usuario_eh_gestor()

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
Cohesion: 0.08
Nodes (10): Despesa, CategoriaDespesa, Meta, TipoDespesa, calcular_totais_periodo(), exportar_relatorio_excel(), gerar_cotas_iniciais(), FinanceiroCalculosTestCase (+2 more)

### Community 73 - "Funcionario"
Cohesion: 0.25
Nodes (6): Funcionario, CargoFuncionario, Meta, FuncionarioSerializer, Meta, FuncionarioViewSet

### Community 74 - "vue-router"
Cohesion: 0.22
Nodes (9): dependencies, axios@^1.7.9, lucide-vue-next@^0.477.0, pinia@^2.3.1, vue@^3.5.13, vue-router@^4.5.0, lucide-vue-next, pinia (+1 more)

### Community 75 - "whatsapp.js"
Cohesion: 0.33
Nodes (8): formatarTelefoneExibicao(), montarUrlWaMe(), normalizarTelefoneWhatsApp(), primeiroNome(), devedorPossuiWhatsAppValido(), enviarWhatsAppInadimplencia(), formatMoeda(), obterTelefoneDevedor()

### Community 76 - "CondominioSerializer"
Cohesion: 0.22
Nodes (5): Condominio, Meta, CondominioSerializer, Meta, CondominioViewSet

### Community 78 - "BloqueioEspacoViewSet"
Cohesion: 0.25
Nodes (4): BloqueioEspacoSerializer, Meta, BloqueioEspacoViewSet, _turnos_conflitantes()

### Community 79 - "loadData"
Cohesion: 0.47
Nodes (6): changePeriodo(), fecharPeriodo(), loadData(), loadPeriodos(), publicarPeriodo(), reabrirPeriodo()

### Community 80 - "ReceitaCotaSerializer"
Cohesion: 0.33
Nodes (3): BaixaCotaAtrasadaView, ReceitaCotaSerializer, Meta

### Community 81 - "scripts"
Cohesion: 0.40
Nodes (5): scripts, build, dev, preview, test

### Community 82 - "prestacaoCalculos.spec.js"
Cohesion: 0.80
Nodes (3): calcularJurosMulta(), calcularTotaisPrestacao(), formatarObservacaoDiferenca()

### Community 83 - "restaurarTextoPadraoEmail"
Cohesion: 0.40
Nodes (5): abrirModalEnvioEmail(), montarAssuntoPadrao(), montarMensagemHtmlPadrao(), montarMensagemPadrao(), restaurarTextoPadraoEmail()

## Knowledge Gaps
- **11 isolated node(s):** `openModal`, `Super Painel Global Vue 3 App`, `Ponto de Entrada SPA do Frontend (index.html -> /src/main.js)`, `HistoricoNotificacaoCobranca`, `PdfNadaConstaService` (+6 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 887 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **22 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `vue` connect `financeiro.js` to `CondominiosView.vue`, `PessoasView.vue`, `Payment Entry View`, `Delinquency Management UI`, `Period Configuration UI`, `EnvioBoletosView.vue`, `Expenses Management UI`, `package.json`, `RedefinirSenhaView.vue`, `Unit Links UI`, `Users Management UI`, `Financial Report UI`, `Roles Management UI`, `Staff Management UI`, `Units Management UI`, `Resident Portal UI`, `ReservasDeckView.vue`, `Login & Registration UI`, `RichTextEditor.vue`, `API Client & Dashboard`, `App Layout Shell`, `My Delinquency UI`, `ConfiguracaoSmtpView.vue`, `vue-router`?**
  _High betweenness centrality (0.096) - this node is a cross-community bridge._
- **Are the 15 inferred relationships involving `PeriodoPrestacao` (e.g. with `obter_destinatarios_boletos()` and `obter_periodo_para_data()`) actually correct?**
  _`PeriodoPrestacao` has 15 INFERRED edges - model-reasoned connections that need verification._
- **What connects `openModal`, `Super Painel Global Vue 3 App`, `Ponto de Entrada SPA do Frontend (index.html -> /src/main.js)` to the rest of the system?**
  _11 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `get_user_profiles` be split into smaller, more focused modules?**
  _Cohesion score 0.1422924901185771 - nodes in this community are weakly interconnected._
- **Why does `PeriodoPrestacao` connect `PeriodoPrestacao` to `whatsapp_services.py`, `calcular_totais_periodo`, `financeiro/views.py`, `TimeStampedModel`, `financeiro/tests.py`, `ReceitaCota`, `core/views.py`, `financeiro/urls.py`, `cobranca_views.py`, `PeriodoSaldoConta`, `financeiro/views.py`?**
  _High betweenness centrality (0.017) - this node is a cross-community bridge._
- **Are the 7 inferred relationships involving `Unidade` (e.g. with `Command` and `UnidadeSerializer`) actually correct?**
  _`Unidade` has 7 INFERRED edges - model-reasoned connections that need verification._
- **Should `CondominiosView.vue` be split into smaller, more focused modules?**
  _Cohesion score 0.12987012987012986 - nodes in this community are weakly interconnected._