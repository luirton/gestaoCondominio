# Graph Report - Projeto condominio  (2026-12-13)

## Corpus Check
- 84 files · ~89,915 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 9 file(s) not represented in the graph (top: .bat 6, .example 2, (none) 1)

## Summary
- 1266 nodes · 2226 edges · 74 communities (56 shown, 18 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 130 edges (avg confidence: 0.94)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `a793c31c`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- PeriodoPrestacaoViewSet
- CondominiosView.vue
- Condominio
- Payment Entry View
- Delinquency Management UI
- Period Configuration UI
- EnvioBoletosView.vue
- Expenses Management UI
- Frontend Build & Calc
- core/models.py
- Billing Models & Migrations
- pdf_services.py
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
- Frontend Router & Dependencies
- Login & Registration UI
- PessoasView.vue
- ParametroCobrancaViewSet
- Resident Statements UI
- PeriodoPrestacao
- ReceitaCota
- Funcionario
- PeriodoPrestacaoSerializer
- API Client & Dashboard
- App Layout Shell
- My Delinquency UI
- ConfiguracaoSmtpView.vue
- Person Serializer Helpers
- cobranca_views.py
- ConfiguracaoSMTPViewSet
- Financial Dashboard UI
- financeiro/views.py
- BaixaCotasAtrasadasTestCase
- Billing Architecture Spec
- Django App Configs
- Expense Model & Validation
- unidadePossuiEmail
- Flexible API Pagination
- core/serializers.py
- core/urls.py
- financeiro/urls.py
- CustomTokenObtainPairSerializer
- core/views.py
- Delinquency Modal Actions
- calcular_encargos_cota
- get_request_condominios
- obterBoletosDoGrupo
- TimeStampedModel
- obter_extrato_consolidado_unidades
- AcordoDescontoCota
- ParametroCobranca
- aplicarVariaveisPreview
- onPeriodoChange
- onSelecionarPastaBoletosLote
- extrairNumeroArquivoBoleto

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

## Communities (74 total, 18 thin omitted)

### Community 0 - "PeriodoPrestacaoViewSet"
Cohesion: 0.08
Nodes (4): ContaBancariaPermission, get_user_profiles(), PeriodoPrestacaoViewSet, ReceitaCotaViewSet

### Community 1 - "CondominiosView.vue"
Cohesion: 0.13
Nodes (19): maskCEP(), maskCNPJ(), alertClass, alertMessage, authStore, condominios, deleteCondominio(), fetchCondominios() (+11 more)

### Community 2 - "Condominio"
Cohesion: 0.22
Nodes (5): Condominio, Meta, CondominioSerializer, Meta, CondominioViewSet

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

### Community 9 - "core/models.py"
Cohesion: 0.09
Nodes (17): Command, CargoCondominial, Meta, TipoCargo, Pessoa, Meta, TimeStampedModel, Meta (+9 more)

### Community 10 - "Billing Models & Migrations"
Cohesion: 0.07
Nodes (14): Migration, Migration, Migration, Migration, Migration, Migration, Migration, Migration (+6 more)

### Community 11 - "pdf_services.py"
Cohesion: 0.13
Nodes (10): _desenhar_moldura_aviso_debito(), _desenhar_moldura_certidao(), format_data(), gerar_pdf_avisos_debito_lote(), gerar_pdf_nada_consta(), gerar_pdf_nada_consta_lista(), _montar_elementos_aviso_debito(), _montar_pagina_nada_consta() (+2 more)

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
Cohesion: 0.15
Nodes (11): CargoCondominialAdmin, CondominioAdmin, ConfiguracaoSMTPAdmin, CustomUserAdmin, FuncionarioAdmin, PerfilAdmin, PessoaAdmin, UnidadeAdmin (+3 more)

### Community 25 - "Frontend Router & Dependencies"
Cohesion: 0.18
Nodes (9): dependencies, axios@^1.7.9, pinia@^2.3.1, vue@^3.5.13, app, pinia, router, pinia (+1 more)

### Community 26 - "Login & Registration UI"
Cohesion: 0.11
Nodes (13): maskCPF(), activeTab, authStore, errorMessage, loading, onCpfInput(), password, regErrorMessage (+5 more)

### Community 27 - "PessoasView.vue"
Cohesion: 0.13
Nodes (20): maskPhone(), alertClass, alertMessage, authStore, deletePessoa(), fetchPessoas(), fetchUnidadesDisponiveis(), form (+12 more)

### Community 29 - "Resident Statements UI"
Cohesion: 0.12
Nodes (11): cotasFiltradas, currentPrestacao, filtroUnidade, loading, minhasCotas, minhasCotasIsentasCount, minhasCotasPagasCount, minhasCotasPendentesCount (+3 more)

### Community 30 - "PeriodoPrestacao"
Cohesion: 0.07
Nodes (15): Command, PeriodoPrestacao, Meta, StatusPeriodo, calcular_totais_periodo(), _desenhar_moldura_prestacao(), exportar_relatorio_excel(), exportar_relatorio_pdf() (+7 more)

### Community 31 - "ReceitaCota"
Cohesion: 0.18
Nodes (5): executar_baixa_cota_atrasada(), obter_periodo_para_data(), ReceitaCota, Meta, StatusCota

### Community 32 - "Funcionario"
Cohesion: 0.33
Nodes (5): Funcionario, CargoFuncionario, Meta, FuncionarioSerializer, Meta

### Community 33 - "PeriodoPrestacaoSerializer"
Cohesion: 0.13
Nodes (5): parse_decimal_safe(), PeriodoPrestacaoSerializer, Meta, PeriodoSaldoContaSerializer, Meta

### Community 34 - "API Client & Dashboard"
Cohesion: 0.20
Nodes (8): API_BASE_URL, apiClient, authStore, error, loading, roleTitle, stats, axios

### Community 35 - "App Layout Shell"
Cohesion: 0.12
Nodes (12): vue-router@^4.5.0, authStore, canViewManagement, canViewUsers, listaCondominiosGeral, meusCondominios, roleBadgeClass, roleDisplayName (+4 more)

### Community 36 - "My Delinquency UI"
Cohesion: 0.17
Nodes (8): baixandoPdf, carregando, carregarExtrato(), carregarUnidades(), emitindoNadaConsta, extrato, unidades, unidadeSelecionadaId

### Community 37 - "ConfiguracaoSmtpView.vue"
Cohesion: 0.09
Nodes (18): alertMessage, alertType, authStore, carregarConfiguracao(), condominioNome, configurado, destinatarioTeste, form (+10 more)

### Community 39 - "cobranca_views.py"
Cohesion: 0.08
Nodes (7): obter_responsaveis_unidade(), obter_sindico_ativo(), obter_ultima_cota_paga(), AcordoDescontoCotaViewSet, EmitirNadaConstaConsolidadoMoradorView, EmitirNadaConstaView, HistoricoNotificacaoCobrancaViewSet

### Community 41 - "Financial Dashboard UI"
Cohesion: 0.22
Nodes (5): financeiroApi, historico, loading, maxValor, periodoAtual

### Community 43 - "financeiro/views.py"
Cohesion: 0.11
Nodes (18): AuditLog, AcaoAudit, Meta, ContaBancaria, Meta, TipoConta, SaldoPeriodo, Meta (+10 more)

### Community 44 - "BaixaCotasAtrasadasTestCase"
Cohesion: 0.12
Nodes (5): extrair_numero_arquivo_boleto(), extrair_numero_unidade(), formatar_lista_unidades_pt(), obter_destinatarios_boletos(), BaixaCotasAtrasadasTestCase

### Community 45 - "Billing Architecture Spec"
Cohesion: 0.25
Nodes (5): CalculadoraDebitoService, ConfiguracaoCobranca, ParametroCobranca (Parâmetros de Cobrança Versionados), ReceitaCotaCondominial (Cotas e Débitos Retroativos), ReceitaExtra (COTA_ATRASADA e JUROS_MULTA)

### Community 48 - "Expense Model & Validation"
Cohesion: 0.22
Nodes (7): Despesa, CategoriaDespesa, Meta, TipoDespesa, DespesaSerializer, Meta, DespesaViewSet

### Community 49 - "unidadePossuiEmail"
Cohesion: 0.67
Nodes (3): alvosLoteComEmail, alvosLoteSemEmail, unidadePossuiEmail()

### Community 51 - "core/serializers.py"
Cohesion: 0.09
Nodes (12): ConfiguracaoSMTP, Meta, CargoCondominialSerializer, Meta, ConfiguracaoSMTPSerializer, Meta, UnidadeSerializer, Meta (+4 more)

### Community 52 - "core/urls.py"
Cohesion: 0.14
Nodes (10): Perfil, CodigoPerfil, Meta, PerfilSerializer, Meta, CurrentUserView, DashboardStatsView, PerfilViewSet (+2 more)

### Community 53 - "financeiro/urls.py"
Cohesion: 0.08
Nodes (13): BaixaCotaAtrasadaView, DestinatariosBoletosView, DownloadAvisoDebitoPdfView, DownloadAvisosDebitoLotePdfView, DownloadCertidaoNadaConstaConsolidadoPdfView, DownloadCertidaoNadaConstaPdfView, EnviarBoletosLoteView, EnviarEmailCobrancaView (+5 more)

### Community 55 - "core/views.py"
Cohesion: 0.11
Nodes (8): CondominioGlobalPermission, IsSindico, IsSindicoOrSubSindico, IsSuperUser, UserManagementPermission, UsuarioSerializer, Meta, UsuarioViewSet

### Community 56 - "Delinquency Modal Actions"
Cohesion: 0.67
Nodes (3): carregarDados(), confirmarBaixa(), salvarParametros()

### Community 66 - "calcular_encargos_cota"
Cohesion: 0.29
Nodes (3): calcular_encargos_cota(), obter_parametro_para_vencimento(), BaixaCotasAtrasadasLoteView

### Community 67 - "get_request_condominios"
Cohesion: 0.14
Nodes (7): CondominioModulePermission, CargoCondominialViewSet, FuncionarioViewSet, get_request_condominios(), PessoaViewSet, UnidadeViewSet, VinculoPessoaUnidadeViewSet

### Community 69 - "obterBoletosDoGrupo"
Cohesion: 0.27
Nodes (10): boletosModalIndividual, confirmarDisparoLote(), destinatariosFiltrados, dispararIndividual(), grupoEstaPronto(), gruposComBoletoCount, gruposProntosCount, obterBoletosDoGrupo() (+2 more)

### Community 70 - "TimeStampedModel"
Cohesion: 0.13
Nodes (12): CertidaoNadaConsta, Meta, HistoricoNotificacaoCobranca, Meta, PeriodoSaldoConta, Meta, TimeStampedModel, Meta (+4 more)

### Community 71 - "obter_extrato_consolidado_unidades"
Cohesion: 0.25
Nodes (3): obter_extrato_consolidado_unidades(), DownloadAvisoDebitoConsolidadoPdfView, InadimplenciaConsolidadaMoradorView

### Community 73 - "AcordoDescontoCota"
Cohesion: 0.33
Nodes (5): AcordoDescontoCota, Meta, StatusAcordo, AcordoDescontoCotaSerializer, Meta

### Community 75 - "ParametroCobranca"
Cohesion: 0.33
Nodes (5): ParametroCobranca, Meta, TipoMulta, ParametroCobrancaSerializer, Meta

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
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 732 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **18 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `vue` connect `Frontend Router & Dependencies` to `CondominiosView.vue`, `Payment Entry View`, `Delinquency Management UI`, `Period Configuration UI`, `EnvioBoletosView.vue`, `Expenses Management UI`, `Frontend Build & Calc`, `Unit Links UI`, `Users Management UI`, `Financial Report UI`, `Roles Management UI`, `Staff Management UI`, `Units Management UI`, `Resident Portal UI`, `Login & Registration UI`, `PessoasView.vue`, `Resident Statements UI`, `API Client & Dashboard`, `App Layout Shell`, `My Delinquency UI`, `ConfiguracaoSmtpView.vue`, `Financial Dashboard UI`?**
  _High betweenness centrality (0.067) - this node is a cross-community bridge._
- **Are the 8 inferred relationships involving `PeriodoPrestacao` (e.g. with `DashboardStatsView` and `Command`) actually correct?**
  _`PeriodoPrestacao` has 8 INFERRED edges - model-reasoned connections that need verification._
- **What connects `openModal`, `Super Painel Global Vue 3 App`, `Ponto de Entrada SPA do Frontend (index.html -> /src/main.js)` to the rest of the system?**
  _11 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `PeriodoPrestacaoViewSet` be split into smaller, more focused modules?**
  _Cohesion score 0.07807807807807808 - nodes in this community are weakly interconnected._
- **Why does `PeriodoPrestacao` connect `PeriodoPrestacao` to `PeriodoPrestacaoViewSet`, `PeriodoPrestacaoSerializer`, `TimeStampedModel`, `cobranca_views.py`, `Billing Models & Migrations`, `financeiro/views.py`, `Expense Model & Validation`, `boleto_services.py`, `core/urls.py`, `core/views.py`?**
  _High betweenness centrality (0.020) - this node is a cross-community bridge._
- **Are the 6 inferred relationships involving `Unidade` (e.g. with `Command` and `UnidadeSerializer`) actually correct?**
  _`Unidade` has 6 INFERRED edges - model-reasoned connections that need verification._
- **Should `CondominiosView.vue` be split into smaller, more focused modules?**
  _Cohesion score 0.12987012987012986 - nodes in this community are weakly interconnected._