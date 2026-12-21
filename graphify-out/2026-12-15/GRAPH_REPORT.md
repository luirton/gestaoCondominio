# Graph Report - Projeto condominio  (2026-12-15)

## Corpus Check
- 85 files · ~96,087 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 9 file(s) not represented in the graph (top: .bat 6, .example 2, (none) 1)

## Summary
- 1324 nodes · 2307 edges · 76 communities (53 shown, 23 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 111 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `5a1b1657`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- get_user_profiles
- PessoasView.vue
- Perfil
- Payment Entry View
- Delinquency Management UI
- Period Configuration UI
- EnvioBoletosView.vue
- Expenses Management UI
- Frontend Build & Calc
- boleto_services.py
- Billing Models & Migrations
- financeiro/urls.py
- ParametroCobranca
- Unit Links UI
- Users Management UI
- System Overview & Admin
- Financial Report UI
- boleto_services.py
- Roles Management UI
- Staff Management UI
- Units Management UI
- Resident Portal UI
- Django Admin & Routing
- Person Model & Tests
- Django Project Settings
- index.js
- Login & Registration UI
- PeriodoSaldoConta
- ParametroCobrancaViewSet
- Resident Statements UI
- PeriodoPrestacao
- services.py
- cobranca_views.py
- RichTextEditor.vue
- API Client & Dashboard
- App Layout Shell
- My Delinquency UI
- ConfiguracaoSmtpView.vue
- Person Serializer Helpers
- obter_responsaveis_unidade
- financeiro/tests.py
- obter_extrato_inadimplencia_unidade
- financeiro/views.py
- Despesa
- DownloadAvisoDebitoConsolidadoPdfView
- Billing Architecture Spec
- Django App Configs
- Funcionario
- financeiro/tests.py
- unidadePossuiEmail
- Flexible API Pagination
- DownloadAvisoDebitoPdfView
- DownloadCertidaoNadaConstaPdfView
- usuario_tem_permissao_gestao
- CustomTokenObtainPairSerializer
- core/views.py
- Delinquency Modal Actions
- get_request_condominios
- calcular_encargos_cota
- ConfiguracaoSMTP
- obterBoletosDoGrupo
- APIView
- AreaMoradorPrestacaoView
- CondominioSerializer
- aplicarVariaveisPreview
- onPeriodoChange
- onSelecionarPastaBoletosLote
- extrairNumeroArquivoBoleto

## God Nodes (most connected - your core abstractions)
1. `get_request_condominios()` - 30 edges
2. `PeriodoPrestacao` - 27 edges
3. `vue` - 25 edges
4. `Unidade` - 24 edges
5. `Condominio` - 21 edges
6. `calcular_totais_periodo()` - 20 edges
7. `obter_extrato_inadimplencia_unidade()` - 20 edges
8. `CargoCondominial` - 20 edges
9. `get_user_profiles()` - 20 edges
10. `PeriodoPrestacaoSerializer` - 18 edges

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

## Communities (76 total, 23 thin omitted)

### Community 0 - "get_user_profiles"
Cohesion: 0.07
Nodes (6): ContaBancariaPermission, get_user_profiles(), IsSindico, DespesaViewSet, PeriodoPrestacaoViewSet, ReceitaCotaViewSet

### Community 1 - "PessoasView.vue"
Cohesion: 0.06
Nodes (41): maskCEP(), maskCNPJ(), maskCPF(), maskPhone(), alertClass, alertMessage, authStore, condominios (+33 more)

### Community 2 - "Perfil"
Cohesion: 0.29
Nodes (5): Perfil, CodigoPerfil, Meta, UsuarioSerializer, Meta

### Community 3 - "Payment Entry View"
Cohesion: 0.05
Nodes (34): activeTab, allFilteredSelected, batchDataPagamento, changePeriodo(), cotas, cotasIsentasCount, cotasPagasCount, cotasPendentesCount (+26 more)

### Community 4 - "Delinquency Management UI"
Cohesion: 0.03
Nodes (40): alvosLote, baixandoPdfId, baixandoPdfLote, boletosIndividuaisAnexos, boletosLotePorUnidadeId, carregando, cotasParaBaixa, cotasSelecionadasIds (+32 more)

### Community 5 - "Period Configuration UI"
Cohesion: 0.07
Nodes (32): aplicarPreenchimentoAutomaticoDatas(), authStore, carregarContasBancarias(), carregarSaldosPeriodoAnterior(), carregarSindicoAtivo(), condominioNomeAtual, condominiosList, contasBancarias (+24 more)

### Community 6 - "EnvioBoletosView.vue"
Cohesion: 0.05
Nodes (34): anexarInadimplenciaGlobal, arquivosExtrasIndividual, arquivosNaoReconhecidos, boletosPorNumeroMap, carregando, condominioInfo, dataVencimentoTexto, destinatarios (+26 more)

### Community 7 - "Expenses Management UI"
Cohesion: 0.07
Nodes (26): changePeriodo(), currentPeriodo, deleteDespesa(), despesas, despesasFixasCount, despesasVariaveisCount, editingId, filteredDespesas (+18 more)

### Community 8 - "Frontend Build & Calc"
Cohesion: 0.08
Nodes (28): lucide-vue-next@^0.477.0, devDependencies, autoprefixer@^10.4.20, postcss@^8.5.3, tailwindcss@^3.4.17, vite@^6.2.0, @vitejs/plugin-vue@^5.2.1, vitest@^5.0.5 (+20 more)

### Community 9 - "boleto_services.py"
Cohesion: 0.12
Nodes (15): enviar_email_teste_smtp(), _normalizar_senha_smtp(), obter_conexao_email_condominio(), enviar_boletos_lote(), extrair_numero_unidade(), _formatar_erro_conexao(), formatar_lista_unidades_pt(), _montar_html_email_boleto() (+7 more)

### Community 10 - "Billing Models & Migrations"
Cohesion: 0.08
Nodes (11): Migration, Migration, Migration, Migration, Migration, Migration, Migration, Migration (+3 more)

### Community 11 - "financeiro/urls.py"
Cohesion: 0.13
Nodes (5): AcordoDescontoCotaViewSet, DownloadCertidaoNadaConstaConsolidadoPdfView, HistoricoNotificacaoCobrancaViewSet, ContaBancariaViewSet, ReceitaExtraViewSet

### Community 12 - "ParametroCobranca"
Cohesion: 0.33
Nodes (5): ParametroCobranca, Meta, TipoMulta, ParametroCobrancaSerializer, Meta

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
Cohesion: 0.06
Nodes (33): abrirModalEnvioEmail(), authStore, changePeriodo(), currentPeriodo, despesas, despesasFixas, despesasVariaveis, emailForm (+25 more)

### Community 17 - "boleto_services.py"
Cohesion: 0.06
Nodes (15): extrair_numero_arquivo_boleto(), executar_baixa_cota_atrasada(), obter_periodo_para_data(), _desenhar_moldura_aviso_debito(), _desenhar_moldura_certidao(), format_data(), gerar_pdf_aviso_debito(), gerar_pdf_avisos_debito_lote() (+7 more)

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
Cohesion: 0.12
Nodes (16): authStore, baixandoPdfMorador, carregandoFinanceiro, carregarSituacaoFinanceira(), emitindoCertidao, extratoMorador, fetchMinhasUnidades(), isConsolidado (+8 more)

### Community 22 - "Django Admin & Routing"
Cohesion: 0.11
Nodes (13): CargoCondominialAdmin, CondominioAdmin, ConfiguracaoSMTPAdmin, CustomUserAdmin, FuncionarioAdmin, PerfilAdmin, PessoaAdmin, UnidadeAdmin (+5 more)

### Community 25 - "index.js"
Cohesion: 0.14
Nodes (13): dependencies, axios@^1.7.9, pinia@^2.3.1, vue@^3.5.13, vue-router@^4.5.0, app, pinia, router (+5 more)

### Community 26 - "Login & Registration UI"
Cohesion: 0.12
Nodes (11): activeTab, authStore, errorMessage, loading, password, regErrorMessage, regForm, regLoading (+3 more)

### Community 27 - "PeriodoSaldoConta"
Cohesion: 0.09
Nodes (9): PeriodoSaldoConta, Meta, DespesaSerializer, Meta, parse_decimal_safe(), PeriodoPrestacaoSerializer, Meta, PeriodoSaldoContaSerializer (+1 more)

### Community 29 - "Resident Statements UI"
Cohesion: 0.13
Nodes (16): cotasFiltradas, cotasPorUnidade, currentPrestacao, filtroStatus, filtroUnidade, isCotaAberta(), isCotaIsenta(), isCotaPaga() (+8 more)

### Community 30 - "PeriodoPrestacao"
Cohesion: 0.11
Nodes (9): Command, PeriodoPrestacao, Meta, StatusPeriodo, calcular_totais_periodo(), exportar_relatorio_excel(), fechar_periodo_prestacao(), gerar_cotas_iniciais() (+1 more)

### Community 31 - "services.py"
Cohesion: 0.12
Nodes (10): _converter_html_para_texto_plano(), _desenhar_moldura_prestacao(), enviar_prestacao_email_condominos(), exportar_relatorio_pdf(), criar_bloco(), f_curr(), extrair_mes_ano_prestacao(), _montar_html_email_prestacao() (+2 more)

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
Cohesion: 0.10
Nodes (13): financeiroApi, baixandoPdf, carregando, carregarExtrato(), carregarUnidades(), emitindoNadaConsta, extrato, unidades (+5 more)

### Community 37 - "ConfiguracaoSmtpView.vue"
Cohesion: 0.09
Nodes (18): alertMessage, alertType, authStore, carregarConfiguracao(), condominioNome, configurado, destinatarioTeste, form (+10 more)

### Community 39 - "obter_responsaveis_unidade"
Cohesion: 0.18
Nodes (6): obter_sindico_ativo(), obter_ultima_cota_paga(), EmitirNadaConstaConsolidadoMoradorView, EmitirNadaConstaView, CertidaoNadaConstaSerializer, Meta

### Community 40 - "financeiro/tests.py"
Cohesion: 0.09
Nodes (17): Command, CargoCondominial, Meta, TipoCargo, Condominio, Meta, Pessoa, Meta (+9 more)

### Community 41 - "obter_extrato_inadimplencia_unidade"
Cohesion: 0.18
Nodes (5): obter_destinatarios_boletos(), obter_extrato_consolidado_unidades(), obter_extrato_inadimplencia_unidade(), obter_responsaveis_unidade(), DownloadAvisosDebitoLotePdfView

### Community 42 - "financeiro/views.py"
Cohesion: 0.09
Nodes (20): AuditLog, AcaoAudit, Meta, ReceitaExtra, Meta, TipoReceitaExtra, AcordoDescontoCotaSerializer, Meta (+12 more)

### Community 43 - "Despesa"
Cohesion: 0.33
Nodes (4): Despesa, CategoriaDespesa, Meta, TipoDespesa

### Community 45 - "Billing Architecture Spec"
Cohesion: 0.25
Nodes (5): CalculadoraDebitoService, ConfiguracaoCobranca, ParametroCobranca (Parâmetros de Cobrança Versionados), ReceitaCotaCondominial (Cotas e Débitos Retroativos), ReceitaExtra (COTA_ATRASADA e JUROS_MULTA)

### Community 47 - "Funcionario"
Cohesion: 0.25
Nodes (6): Funcionario, CargoFuncionario, Meta, FuncionarioSerializer, Meta, FuncionarioViewSet

### Community 48 - "financeiro/tests.py"
Cohesion: 0.10
Nodes (17): AcordoDescontoCota, Meta, StatusAcordo, CertidaoNadaConsta, Meta, ContaBancaria, Meta, TipoConta (+9 more)

### Community 49 - "unidadePossuiEmail"
Cohesion: 0.67
Nodes (3): alvosLoteComEmail, alvosLoteSemEmail, unidadePossuiEmail()

### Community 53 - "usuario_tem_permissao_gestao"
Cohesion: 0.15
Nodes (5): BaixaCotaAtrasadaView, EnviarBoletosLoteView, EnviarEmailsCobrancaLoteView, InadimplenciaUnidadeView, usuario_tem_permissao_gestao()

### Community 55 - "core/views.py"
Cohesion: 0.07
Nodes (19): CondominioGlobalPermission, CondominioModulePermission, IsSindicoOrSubSindico, IsSuperUser, UserManagementPermission, PerfilSerializer, Meta, UsuarioCondominioSerializer (+11 more)

### Community 56 - "Delinquency Modal Actions"
Cohesion: 0.67
Nodes (3): carregarDados(), confirmarBaixa(), salvarParametros()

### Community 65 - "get_request_condominios"
Cohesion: 0.10
Nodes (9): CargoCondominialSerializer, Meta, UnidadeSerializer, Meta, CargoCondominialViewSet, ConfiguracaoSMTPViewSet, get_request_condominios(), PessoaViewSet (+1 more)

### Community 67 - "ConfiguracaoSMTP"
Cohesion: 0.18
Nodes (4): ConfiguracaoSMTP, Meta, ConfiguracaoSMTPSerializer, Meta

### Community 69 - "obterBoletosDoGrupo"
Cohesion: 0.27
Nodes (10): boletosModalIndividual, confirmarDisparoLote(), destinatariosFiltrados, dispararIndividual(), grupoEstaPronto(), gruposComBoletoCount, gruposProntosCount, obterBoletosDoGrupo() (+2 more)

### Community 71 - "APIView"
Cohesion: 0.18
Nodes (4): BaixaCotasAtrasadasLoteView, DestinatariosBoletosView, EnviarEmailCobrancaView, InadimplenciaConsolidadaMoradorView

### Community 78 - "aplicarVariaveisPreview"
Cohesion: 0.50
Nodes (4): abrirModalIndividual(), aplicarVariaveisPreview(), atualizarTextoIndividualPorInadimplencia(), formatMoeda()

### Community 82 - "onPeriodoChange"
Cohesion: 0.67
Nodes (3): carregarDestinatarios(), formatarDataIso(), onPeriodoChange()

### Community 83 - "onSelecionarPastaBoletosLote"
Cohesion: 0.67
Nodes (3): extrairNumeroIdentificadorUnidade(), extrairNumeroInicialPdf(), onSelecionarPastaBoletosLote()

## Knowledge Gaps
- **11 isolated node(s):** `openModal`, `Super Painel Global Vue 3 App`, `Ponto de Entrada SPA do Frontend (index.html -> /src/main.js)`, `HistoricoNotificacaoCobranca`, `PdfNadaConstaService` (+6 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 761 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **23 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `vue` connect `index.js` to `PessoasView.vue`, `Payment Entry View`, `Delinquency Management UI`, `Period Configuration UI`, `EnvioBoletosView.vue`, `Expenses Management UI`, `Frontend Build & Calc`, `Unit Links UI`, `Users Management UI`, `Financial Report UI`, `Roles Management UI`, `Staff Management UI`, `Units Management UI`, `Resident Portal UI`, `Login & Registration UI`, `Resident Statements UI`, `RichTextEditor.vue`, `API Client & Dashboard`, `App Layout Shell`, `My Delinquency UI`, `ConfiguracaoSmtpView.vue`?**
  _High betweenness centrality (0.083) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `PeriodoPrestacao` (e.g. with `DashboardStatsView` and `Command`) actually correct?**
  _`PeriodoPrestacao` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `openModal`, `Super Painel Global Vue 3 App`, `Ponto de Entrada SPA do Frontend (index.html -> /src/main.js)` to the rest of the system?**
  _11 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `get_user_profiles` be split into smaller, more focused modules?**
  _Cohesion score 0.0728744939271255 - nodes in this community are weakly interconnected._
- **Why does `PessoaSerializer` connect `Person Serializer Helpers` to `financeiro/tests.py`, `get_request_condominios`, `core/views.py`?**
  _High betweenness centrality (0.017) - this node is a cross-community bridge._
- **Are the 5 inferred relationships involving `Unidade` (e.g. with `Command` and `UnidadeSerializer`) actually correct?**
  _`Unidade` has 5 INFERRED edges - model-reasoned connections that need verification._
- **Should `PessoasView.vue` be split into smaller, more focused modules?**
  _Cohesion score 0.06363636363636363 - nodes in this community are weakly interconnected._