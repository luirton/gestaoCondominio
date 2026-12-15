# Graph Report - Projeto condominio  (2026-12-14)

## Corpus Check
- 84 files · ~90,664 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 9 file(s) not represented in the graph (top: .bat 6, .example 2, (none) 1)

## Summary
- 1270 nodes · 2230 edges · 87 communities (63 shown, 24 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 131 edges (avg confidence: 0.94)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `5a1b1657`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- PeriodoPrestacaoViewSet
- PessoasView.vue
- core/urls.py
- Payment Entry View
- Delinquency Management UI
- Period Configuration UI
- EnvioBoletosView.vue
- Expenses Management UI
- Frontend Build & Calc
- core/models.py
- Billing Models & Migrations
- financeiro/tests.py
- obter_relatorio_geral_inadimplencia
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
- get_user_profiles
- ParametroCobrancaViewSet
- Resident Statements UI
- PeriodoPrestacao
- ReceitaCotaViewSet
- Funcionario
- PeriodoPrestacaoSerializer
- API Client & Dashboard
- App Layout Shell
- My Delinquency UI
- ConfiguracaoSmtpView.vue
- Person Serializer Helpers
- cobranca_views.py
- Unidade
- Financial Dashboard UI
- obter_destinatarios_boletos
- ContaBancaria
- executar_baixa_cota_atrasada
- Billing Architecture Spec
- Django App Configs
- Expense Model & Validation
- unidadePossuiEmail
- Flexible API Pagination
- ConfiguracaoSMTP
- core/serializers.py
- financeiro/urls.py
- CustomTokenObtainPairSerializer
- core/views.py
- Delinquency Modal Actions
- ReceitaExtra
- cobranca_services.py
- get_request_condominios
- gerar_pdf_avisos_debito_lote
- obterBoletosDoGrupo
- TimeStampedModel
- obter_extrato_consolidado_unidades
- exportar_relatorio_pdf
- financeiro/serializers.py
- prestacaoCalculos.spec.js
- ParametroCobranca
- SaldoPeriodo
- AreaMoradorPrestacaoView
- aplicarVariaveisPreview
- HistoricoNotificacaoCobranca
- scripts
- onPeriodoChange
- onSelecionarPastaBoletosLote
- extrairNumeroArquivoBoleto
- HistoricoNotificacaoCobrancaViewSet
- 0002_alter_auditlog_dados_anteriores_and_more.py

## God Nodes (most connected - your core abstractions)
1. `PeriodoPrestacao` - 30 edges
2. `get_request_condominios()` - 30 edges
3. `Unidade` - 24 edges
4. `vue` - 24 edges
5. `PeriodoPrestacaoViewSet` - 21 edges
6. `Condominio` - 21 edges
7. `CargoCondominial` - 21 edges
8. `obter_extrato_inadimplencia_unidade()` - 20 edges
9. `calcular_totais_periodo()` - 20 edges
10. `ReceitaCota` - 19 edges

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

## Communities (87 total, 24 thin omitted)

### Community 1 - "PessoasView.vue"
Cohesion: 0.06
Nodes (41): maskCEP(), maskCNPJ(), maskCPF(), maskPhone(), alertClass, alertMessage, authStore, condominios (+33 more)

### Community 2 - "core/urls.py"
Cohesion: 0.15
Nodes (7): CondominioSerializer, Meta, CondominioViewSet, CurrentUserView, DashboardStatsView, PerfilViewSet, RegisterCondominoView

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
Cohesion: 0.09
Nodes (26): dependencies, axios@^1.7.9, lucide-vue-next@^0.477.0, pinia@^2.3.1, vue@^3.5.13, vue-router@^4.5.0, devDependencies, autoprefixer@^10.4.20 (+18 more)

### Community 9 - "core/models.py"
Cohesion: 0.10
Nodes (17): Command, CargoCondominial, Meta, TipoCargo, Condominio, Meta, Pessoa, Meta (+9 more)

### Community 10 - "Billing Models & Migrations"
Cohesion: 0.09
Nodes (10): Migration, Migration, Migration, Migration, Migration, Migration, Migration, Migration (+2 more)

### Community 11 - "financeiro/tests.py"
Cohesion: 0.17
Nodes (7): extrair_numero_arquivo_boleto(), formatar_lista_unidades_pt(), _desenhar_moldura_certidao(), gerar_pdf_nada_consta(), gerar_pdf_nada_consta_lista(), _montar_pagina_nada_consta(), _obter_estilos_nada_consta()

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
Cohesion: 0.10
Nodes (20): authStore, changePeriodo(), currentPeriodo, despesas, despesasFixas, despesasVariaveis, exportingExcel, exportingPdf (+12 more)

### Community 17 - "boleto_services.py"
Cohesion: 0.12
Nodes (15): enviar_email_teste_smtp(), _normalizar_senha_smtp(), obter_conexao_email_condominio(), enviar_boletos_lote(), _formatar_erro_conexao(), _montar_html_email_boleto(), _substituir_variaveis_boleto(), obter_extrato_inadimplencia_unidade() (+7 more)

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
Cohesion: 0.22
Nodes (11): CargoCondominialAdmin, CondominioAdmin, ConfiguracaoSMTPAdmin, CustomUserAdmin, FuncionarioAdmin, PerfilAdmin, PessoaAdmin, UnidadeAdmin (+3 more)

### Community 25 - "index.js"
Cohesion: 0.29
Nodes (4): app, pinia, router, routes

### Community 26 - "Login & Registration UI"
Cohesion: 0.12
Nodes (11): activeTab, authStore, errorMessage, loading, password, regErrorMessage, regForm, regLoading (+3 more)

### Community 27 - "get_user_profiles"
Cohesion: 0.14
Nodes (3): ContaBancariaPermission, get_user_profiles(), DespesaViewSet

### Community 29 - "Resident Statements UI"
Cohesion: 0.12
Nodes (11): cotasFiltradas, currentPrestacao, filtroUnidade, loading, minhasCotas, minhasCotasIsentasCount, minhasCotasPagasCount, minhasCotasPendentesCount (+3 more)

### Community 30 - "PeriodoPrestacao"
Cohesion: 0.12
Nodes (8): PeriodoPrestacao, Meta, StatusPeriodo, calcular_totais_periodo(), exportar_relatorio_excel(), fechar_periodo_prestacao(), gerar_cotas_iniciais(), FinanceiroCalculosTestCase

### Community 31 - "ReceitaCotaViewSet"
Cohesion: 0.17
Nodes (3): ReceitaCotaSerializer, Meta, ReceitaCotaViewSet

### Community 32 - "Funcionario"
Cohesion: 0.25
Nodes (6): Funcionario, CargoFuncionario, Meta, FuncionarioSerializer, Meta, FuncionarioViewSet

### Community 34 - "API Client & Dashboard"
Cohesion: 0.19
Nodes (9): API_BASE_URL, apiClient, useAuthStore, authStore, error, loading, roleTitle, stats (+1 more)

### Community 35 - "App Layout Shell"
Cohesion: 0.12
Nodes (11): authStore, canViewManagement, canViewUsers, condominioAtivoNome, listaCondominiosGeral, meusCondominios, roleBadgeClass, roleDisplayName (+3 more)

### Community 36 - "My Delinquency UI"
Cohesion: 0.17
Nodes (8): baixandoPdf, carregando, carregarExtrato(), carregarUnidades(), emitindoNadaConsta, extrato, unidades, unidadeSelecionadaId

### Community 37 - "ConfiguracaoSmtpView.vue"
Cohesion: 0.09
Nodes (18): alertMessage, alertType, authStore, carregarConfiguracao(), condominioNome, configurado, destinatarioTeste, form (+10 more)

### Community 39 - "cobranca_views.py"
Cohesion: 0.10
Nodes (8): obter_responsaveis_unidade(), obter_sindico_ativo(), obter_ultima_cota_paga(), AcordoDescontoCotaViewSet, EmitirNadaConstaConsolidadoMoradorView, EmitirNadaConstaView, CertidaoNadaConstaSerializer, Meta

### Community 40 - "Unidade"
Cohesion: 0.20
Nodes (5): Unidade, Meta, UnidadeSerializer, Meta, UnidadeViewSet

### Community 41 - "Financial Dashboard UI"
Cohesion: 0.22
Nodes (5): financeiroApi, historico, loading, maxValor, periodoAtual

### Community 42 - "obter_destinatarios_boletos"
Cohesion: 0.22
Nodes (5): extrair_numero_unidade(), obter_destinatarios_boletos(), format_data(), _montar_elementos_aviso_debito(), _normalizar_linha_obs()

### Community 43 - "ContaBancaria"
Cohesion: 0.29
Nodes (6): ContaBancaria, Meta, TipoConta, ContaBancariaSerializer, Meta, ContaBancariaViewSet

### Community 44 - "executar_baixa_cota_atrasada"
Cohesion: 0.14
Nodes (3): executar_baixa_cota_atrasada(), obter_periodo_para_data(), BaixaCotasAtrasadasTestCase

### Community 45 - "Billing Architecture Spec"
Cohesion: 0.25
Nodes (5): CalculadoraDebitoService, ConfiguracaoCobranca, ParametroCobranca (Parâmetros de Cobrança Versionados), ReceitaCotaCondominial (Cotas e Débitos Retroativos), ReceitaExtra (COTA_ATRASADA e JUROS_MULTA)

### Community 48 - "Expense Model & Validation"
Cohesion: 0.33
Nodes (4): Despesa, CategoriaDespesa, Meta, TipoDespesa

### Community 49 - "unidadePossuiEmail"
Cohesion: 0.67
Nodes (3): alvosLoteComEmail, alvosLoteSemEmail, unidadePossuiEmail()

### Community 51 - "ConfiguracaoSMTP"
Cohesion: 0.18
Nodes (4): ConfiguracaoSMTP, Meta, ConfiguracaoSMTPSerializer, Meta

### Community 52 - "core/serializers.py"
Cohesion: 0.10
Nodes (14): Perfil, CodigoPerfil, Meta, CargoCondominialSerializer, Meta, PerfilSerializer, Meta, UsuarioCondominioSerializer (+6 more)

### Community 53 - "financeiro/urls.py"
Cohesion: 0.09
Nodes (12): calcular_encargos_cota(), BaixaCotaAtrasadaView, BaixaCotasAtrasadasLoteView, DestinatariosBoletosView, DownloadAvisoDebitoPdfView, DownloadCertidaoNadaConstaConsolidadoPdfView, DownloadCertidaoNadaConstaPdfView, EnviarBoletosLoteView (+4 more)

### Community 55 - "core/views.py"
Cohesion: 0.14
Nodes (7): CondominioGlobalPermission, CondominioModulePermission, IsSindico, IsSindicoOrSubSindico, IsSuperUser, UserManagementPermission, UsuarioViewSet

### Community 56 - "Delinquency Modal Actions"
Cohesion: 0.67
Nodes (3): carregarDados(), confirmarBaixa(), salvarParametros()

### Community 65 - "ReceitaExtra"
Cohesion: 0.25
Nodes (5): ReceitaExtra, Meta, TipoReceitaExtra, ReceitaExtraSerializer, Meta

### Community 66 - "cobranca_services.py"
Cohesion: 0.22
Nodes (4): obter_parametro_para_vencimento(), AuditLog, AcaoAudit, Meta

### Community 67 - "get_request_condominios"
Cohesion: 0.11
Nodes (6): CargoCondominialViewSet, ConfiguracaoSMTPViewSet, get_request_condominios(), PessoaViewSet, VinculoPessoaUnidadeViewSet, ReceitaExtraViewSet

### Community 68 - "gerar_pdf_avisos_debito_lote"
Cohesion: 0.29
Nodes (3): DownloadAvisosDebitoLotePdfView, _desenhar_moldura_aviso_debito(), gerar_pdf_avisos_debito_lote()

### Community 69 - "obterBoletosDoGrupo"
Cohesion: 0.27
Nodes (10): boletosModalIndividual, confirmarDisparoLote(), destinatariosFiltrados, dispararIndividual(), grupoEstaPronto(), gruposComBoletoCount, gruposProntosCount, obterBoletosDoGrupo() (+2 more)

### Community 70 - "TimeStampedModel"
Cohesion: 0.12
Nodes (10): Command, CertidaoNadaConsta, Meta, PeriodoSaldoConta, Meta, ReceitaCota, Meta, StatusCota (+2 more)

### Community 71 - "obter_extrato_consolidado_unidades"
Cohesion: 0.25
Nodes (3): obter_extrato_consolidado_unidades(), DownloadAvisoDebitoConsolidadoPdfView, InadimplenciaConsolidadaMoradorView

### Community 72 - "exportar_relatorio_pdf"
Cohesion: 0.33
Nodes (4): _desenhar_moldura_prestacao(), exportar_relatorio_pdf(), criar_bloco(), f_curr()

### Community 73 - "financeiro/serializers.py"
Cohesion: 0.12
Nodes (12): AcordoDescontoCota, Meta, StatusAcordo, AcordoDescontoCotaSerializer, Meta, AuditLogSerializer, Meta, DespesaSerializer (+4 more)

### Community 74 - "prestacaoCalculos.spec.js"
Cohesion: 0.48
Nodes (5): vitest@^5.0.5, calcularJurosMulta(), calcularTotaisPrestacao(), formatarObservacaoDiferenca(), vitest

### Community 75 - "ParametroCobranca"
Cohesion: 0.33
Nodes (5): ParametroCobranca, Meta, TipoMulta, ParametroCobrancaSerializer, Meta

### Community 76 - "SaldoPeriodo"
Cohesion: 0.33
Nodes (4): SaldoPeriodo, Meta, SaldoPeriodoSerializer, Meta

### Community 78 - "aplicarVariaveisPreview"
Cohesion: 0.50
Nodes (4): abrirModalIndividual(), aplicarVariaveisPreview(), atualizarTextoIndividualPorInadimplencia(), formatMoeda()

### Community 80 - "HistoricoNotificacaoCobranca"
Cohesion: 0.40
Nodes (4): HistoricoNotificacaoCobranca, Meta, HistoricoNotificacaoCobrancaSerializer, Meta

### Community 81 - "scripts"
Cohesion: 0.40
Nodes (5): scripts, build, dev, preview, test

### Community 82 - "onPeriodoChange"
Cohesion: 0.67
Nodes (3): carregarDestinatarios(), formatarDataIso(), onPeriodoChange()

### Community 83 - "onSelecionarPastaBoletosLote"
Cohesion: 0.67
Nodes (3): extrairNumeroIdentificadorUnidade(), extrairNumeroInicialPdf(), onSelecionarPastaBoletosLote()

## Knowledge Gaps
- **11 isolated node(s):** `openModal`, `Super Painel Global Vue 3 App`, `Ponto de Entrada SPA do Frontend (index.html -> /src/main.js)`, `HistoricoNotificacaoCobranca`, `PdfNadaConstaService` (+6 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 736 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **24 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `vue` connect `Frontend Build & Calc` to `PessoasView.vue`, `Payment Entry View`, `Delinquency Management UI`, `Period Configuration UI`, `EnvioBoletosView.vue`, `Expenses Management UI`, `Unit Links UI`, `Users Management UI`, `Financial Report UI`, `Roles Management UI`, `Staff Management UI`, `Units Management UI`, `Resident Portal UI`, `index.js`, `Login & Registration UI`, `Resident Statements UI`, `API Client & Dashboard`, `App Layout Shell`, `My Delinquency UI`, `ConfiguracaoSmtpView.vue`, `Financial Dashboard UI`?**
  _High betweenness centrality (0.090) - this node is a cross-community bridge._
- **Are the 8 inferred relationships involving `PeriodoPrestacao` (e.g. with `DashboardStatsView` and `Command`) actually correct?**
  _`PeriodoPrestacao` has 8 INFERRED edges - model-reasoned connections that need verification._
- **What connects `openModal`, `Super Painel Global Vue 3 App`, `Ponto de Entrada SPA do Frontend (index.html -> /src/main.js)` to the rest of the system?**
  _11 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `PessoasView.vue` be split into smaller, more focused modules?**
  _Cohesion score 0.06363636363636363 - nodes in this community are weakly interconnected._
- **Why does `ReceitaExtra` connect `ReceitaExtra` to `cobranca_services.py`, `get_request_condominios`, `TimeStampedModel`, `financeiro/serializers.py`, `financeiro/tests.py`, `services.py`, `core/views.py`?**
  _High betweenness centrality (0.021) - this node is a cross-community bridge._
- **Are the 6 inferred relationships involving `Unidade` (e.g. with `Command` and `UnidadeSerializer`) actually correct?**
  _`Unidade` has 6 INFERRED edges - model-reasoned connections that need verification._
- **Should `Payment Entry View` be split into smaller, more focused modules?**
  _Cohesion score 0.053156146179401995 - nodes in this community are weakly interconnected._