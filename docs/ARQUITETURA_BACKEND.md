# Arquitetura do Backend

Este guia descreve o mapa real dos pacotes `backend/core` e `backend/financeiro`, a regra de hooks que evita ciclo de importação e onde encaixar novos endpoints, views e serviços.

Stack verificada no repositório:

- Django 5.2.18, Django REST Framework 3.18.3, SimpleJWT 5.5.1, drf-spectacular 0.30.0 (`backend/requirements.txt`).
- Banco padrão definido em `backend/config/settings.py`: SQLite em memória durante testes, Turso (`django_libsql`) em produção/Vercel quando `TURSO_DATABASE_URL` ou `TURSO_DB_URL` está definido, PostgreSQL opcional via `DB_ENGINE=postgresql`, ou SQLite local em desenvolvimento.
- As rotas raiz ficam em `backend/config/urls.py`: delegação para `backend/core/urls.py` em `/api/` e `backend/financeiro/urls.py` em `/api/financeiro/`, além de `/api/health/`, `/api/token/`, `/api/token/refresh/`, `/api/schema/`, `/api/docs/` (se `ENABLE_API_DOCS`) e os downloads públicos assinados `/api/publico/boleto/<token>/` e `/api/publico/aviso-debito/<token>/`.

## Visão geral das dependências

```text
config/urls.py
  |-- core/urls.py ---------> core/views/* ----\
  |                                             +--> core/integrations.py <--(registro em ready())-- financeiro/apps.py
  |-- financeiro/urls.py ---> financeiro/cobranca/* e financeiro/views.py                             |
  |                              |                                                                     v
  |                              +--> financeiro/cobranca_services.py (cálculos/baixa)          financeiro/hooks.py
  |                              +--> financeiro/services/* (prestação)                              |
  |                                                                                                  v
  +--> /api/publico/* ---------> financeiro/cobranca/boletos_views.py                       financeiro/services/*
```

Regra de ouro: a dependência em tempo de execução vai em uma única direção, `financeiro -> core`. O app `core` não importa módulos do `financeiro` no topo dos seus módulos de runtime.

## Mapa de `backend/core/views/`

O antigo `backend/core/views.py` foi substituído pelo pacote `backend/core/views/`. O `backend/core/urls.py` continua importando de `.views`, então tudo o que o router precisa deve estar reexportado pelo pacote.

| Arquivo | Conteúdo principal |
| :--- | :--- |
| `backend/core/views/__init__.py` | Reexporta todas as views, helpers e snapshots usados por `core/urls.py` e pelos testes, com `__all__` explícito. Também reexporta `enviar_email_teste_smtp` e `obter_conexao_email_condominio` de `backend/core/email_utils.py`. |
| `backend/core/views/auth.py` | `ThrottledTokenObtainPairView`, `ThrottledTokenRefreshView`, `LogoutView`, `RegisterCondominoView`, `PasswordResetRequestView`, `PasswordResetConfirmView`, `CurrentUserView`, `GENERIC_RESET_RESPONSE` e helpers `_mascarar_email` e `_obter_base_url_recuperacao`. |
| `backend/core/views/cadastros.py` | `CondominioViewSet`, `UnidadeViewSet`, `PessoaSearchFilter`, `PessoaViewSet`, `VinculoPessoaUnidadeViewSet`, `FuncionarioViewSet`. |
| `backend/core/views/dashboard.py` | `DashboardStatsView`. O resumo da última prestação vem de `core.integrations.obter_resumo_ultima_prestacao`, sem importar o app `financeiro`. |
| `backend/core/views/gestao_acesso.py` | `CargoCondominialViewSet`, `PerfilViewSet`, `UsuarioViewSet`, `UsuarioCondominioViewSet`, além de `Usuario` e snapshots de auditoria (`_snapshot_usuario`, `_snapshot_usuario_condominio`, `_snapshot_cargo_condominial`, `_condominio_do_request_para_auditoria`). |
| `backend/core/views/smtp.py` | `ConfiguracaoSMTPViewSet` com as ações `atual` (`/api/configuracoes-smtp/atual/`) e `testar` (`/api/configuracoes-smtp/testar/`), além de `_snapshot_configuracao_smtp`. |
| `backend/core/views/reservas.py` | `EspacoComumPermission`, `BloqueioEspacoPermission`, `EspacoComumViewSet`, `BloqueioEspacoViewSet`, `ReservaEspacoViewSet` com ações `reagendar`, `cancelar`, `aprovar` e `recusar`, e helpers como `_turnos_conflitantes`, `_usuario_eh_gestor`, `_unidades_ativas_usuario`, `_unidade_possui_inadimplencia` e `_enviar_notificacao_reserva`. |

Fora do pacote `views/`:

- `backend/core/urls.py`: registra os ViewSets no `DefaultRouter` e as rotas fixas de autenticação e dashboard. Os endpoints `api/system/database/*` só são adicionados quando `ENABLE_LOCAL_DB_SWITCHER` está ativo.
- `backend/core/db_admin_views.py`: endpoints do Super Painel local para status, teste, migração e sincronização entre SQLite e Turso. Só ficam expostos em desenvolvimento local com `ENABLE_LOCAL_DB_SWITCHER=True` (a flag exige `not IS_PRODUCTION`, `DEBUG` e `not IS_TESTING`), e ainda validam que a requisição vem de loopback.
- `backend/core/health_views.py`: `HealthCheckView` em `GET /api/health/`, sem autenticação e sem throttle, que executa `SELECT 1` e retorna 200 ou 503.
- `backend/core/email_utils.py`: monta a conexão SMTP do condomínio (ou fallback global) e valida o destino contra SSRF.
- `backend/core/crypto.py`: criptografia Fernet das senhas SMTP com prefixo `enc:v1:`.
- `backend/core/integrations.py`: ponte de hooks com o app `financeiro`.
- `backend/core/middleware.py`: `SlidingSessionMiddleware`, responsável pela sessão deslizante de 30 minutos (`SESSION_IDLE_MINUTES=30`, com `JWT_ACCESS_MINUTES` e `JWT_REFRESH_MINUTES` herdando esse valor e `JWT_REFRESH_DAYS` descontinuado). A cada requisição autenticada válida, emite `X-Session-Access-Token` (exposto em `CORS_EXPOSE_HEADERS`) e define `Cache-Control: private, no-store` para evitar cache intermediário de tokens.
- `backend/core/audit.py`: helper de auditoria desacoplado; usa `apps.get_model("financeiro", "AuditLog")` para não criar import circular.

### Compatibilidade de monkeypatch em `core.views`

Os módulos `auth.py`, `smtp.py` e `reservas.py` resolvem `obter_conexao_email_condominio` e/ou `enviar_email_teste_smtp` por `sys.modules.get("core.views")` antes de cair no import direto de `core.email_utils`. Isso preserva os patches de teste feitos em `core.views.obter_conexao_email_condominio` e `core.views.enviar_email_teste_smtp`. Ao mover ou criar helpers usados dessa forma, mantenha o reexport em `backend/core/views/__init__.py`.

## Mapa de `backend/financeiro/views.py` e `backend/financeiro/services/`

`backend/financeiro/views.py` ainda concentra as views de prestação de contas:

- `ContaBancariaViewSet`
- `PeriodoPrestacaoViewSet`
- `ReceitaCotaViewSet`
- `ReceitaExtraViewSet`
- `DespesaViewSet`
- `DashboardFinanceiroView`
- `AreaMoradorPrestacaoView`

As regras extraídas para `backend/financeiro/services/` são reexportadas pelo `__init__.py` do pacote e consumidas por `financeiro/views.py`, `financeiro/serializers.py`, `financeiro/hooks.py`, pelo comando `backend/financeiro/management/commands/migrar_prestacao_hortencias.py` e pelos testes.

| Arquivo em `backend/financeiro/services/` | Conteúdo principal |
| :--- | :--- |
| `__init__.py` | Reexporta e lista em `__all__` os serviços públicos do pacote. |
| `calculos.py` | `calcular_totais_periodo`, `calcular_totais_periodos_em_lote`, `formatar_endereco_condominio`, `formatar_cidade_uf_condominio`. |
| `periodo_lifecycle.py` | `fechar_periodo_prestacao`, `gerar_cotas_iniciais`. |
| `exportacao_excel.py` | `exportar_relatorio_excel`. |
| `exportacao_pdf.py` | `exportar_relatorio_pdf`, `_desenhar_moldura_prestacao`. |
| `email_prestacao.py` | `enviar_prestacao_email_condominos`, `obter_destinatarios_condominos_prestacao`, `extrair_mes_ano_prestacao`, `MESES_PT_NOMES` e helpers de HTML/texto. |

`backend/financeiro/models.py` e `backend/financeiro/serializers.py` continuam monolíticos, assim como `backend/financeiro/cobranca_services.py`, que reúne cálculos de encargos, consolidação de inadimplência e execução de baixas.

### Regras recentes de Prestação de Contas (`PeriodoSaldoConta` e Antecipações)

- **Exclusão e reinclusão de conta por período (`PeriodoSaldoConta`):** a vinculação de contas bancárias em um período gerencia apenas os registros de `PeriodoSaldoConta`, preservando intacta a `ContaBancaria` global do condomínio. O fluxo suporta exclusão por período com desfazer inline, reinclusão de contas já cadastradas, registro em `AuditLog` com `dados_anteriores`/`dados_novos` e modo somente leitura para períodos `FECHADO`/`PUBLICADO` ou usuários sem permissão de edição.
- **Receitas antecipadas e Saldo Bancário Conciliado:** `ReceitaExtra.tipo` inclui `ALUGUEL_VAGA_ANTECIPADA` e `COTA_ANTECIPADA` (migration `financeiro/0017_alter_receitaextra_tipo.py`, apenas `AlterField` de `choices` sem DDL destrutivo, mantendo `SaldoPeriodo` intacto). Esses lançamentos exigem unidade vinculada e valor maior que zero, ficam fora de `total_receitas` e `saldo_mes`, e são somados na conciliação como `total_saldo_conciliado = saldo_mes + total_antecipacoes` (espelho 1:1 entre Tela, PDF e Excel) com `diferenca_saldo = total_saldo_conciliado - total_saldo_bancario`.

## Mapa de `backend/financeiro/cobranca/` e da fachada `cobranca_views.py`

As views de cobrança, inadimplência, boletos e nada consta foram divididas no pacote `backend/financeiro/cobranca/`. `backend/financeiro/cobranca_views.py` é uma fachada fina de compatibilidade: reexporta as classes do pacote e de `cobranca/_shared.py` para manter funcionando os imports históricos usados por `backend/financeiro/urls.py`, `backend/config/urls.py` e testes.

| Arquivo em `backend/financeiro/cobranca/` | Conteúdo principal |
| :--- | :--- |
| `__init__.py` | Reexporta todas as views do pacote e mantém `__all__` com a lista pública. |
| `inadimplencia_views.py` | `InadimplenciaGeralView`, `InadimplenciaUnidadeView`, `InadimplenciaConsolidadaMoradorView`, `DownloadAvisoDebitoConsolidadoPdfView`, `DownloadAvisoDebitoPdfView`, `DownloadAvisosDebitoLotePdfView`, `EnviarEmailCobrancaView`, `EnviarEmailsCobrancaLoteView`. |
| `boletos_views.py` | `DestinatariosBoletosView`, `EnviarBoletosLoteView`, `PrepararLinksWhatsAppBoletosView`, `PublicoDownloadBoletoPdfView`, `PublicoDownloadAvisoDebitoPdfView`. |
| `nada_consta_views.py` | `EmitirNadaConstaView`, `EmitirNadaConstaConsolidadoMoradorView`, `DownloadCertidaoNadaConstaConsolidadoPdfView`, `DownloadCertidaoNadaConstaPdfView`. |
| `baixa_views.py` | `BaixaCotaAtrasadaView`, `BaixaCotasAtrasadasLoteView`. |
| `config_views.py` | `ParametroCobrancaViewSet` (ações `atual` e `historico`), `AcordoDescontoCotaViewSet`, `HistoricoNotificacaoCobrancaViewSet`. |
| `_shared.py` | Helpers comuns: `_CONDOMINIO_PARAMETROS`, `_DATA_CORTE_PARAMETRO`, `_snapshot_parametro_cobranca`, `_snapshot_acordo`. |

Serviços de apoio que seguem fora do pacote de views:

- `backend/financeiro/cobranca_services.py`: cálculo de encargos, extrato de inadimplência, baixa individual/lote e consolidação.
- `backend/financeiro/boleto_services.py`: destinatários e envio de boletos em lote.
- `backend/financeiro/whatsapp_services.py`: tokens públicos assinados, armazenamento temporário de PDFs e limpeza de boletos expirados.
- `backend/financeiro/pdf_services.py`: geração dos PDFs de aviso de débito e nada consta.
- `backend/financeiro/email_services.py`: envio de e-mails de cobrança com PDF anexado.
- `backend/financeiro/exceptions.py`: `ConflitoEstadoFinanceiroError`.

## Regra de hooks e integrations (não recriar o ciclo)

`backend/core/integrations.py` expõe duas pontes:

- `register_financeiro_hooks(resumo_ultima_prestacao_fn, unidade_inadimplente_fn)`
- `obter_resumo_ultima_prestacao(condos=..., pode_ver_nao_publicada=...)`
- `unidade_possui_inadimplencia(unidade)`

O registro acontece em `FinanceiroConfig.ready()` (`backend/financeiro/apps.py`), que importa os adaptadores de `backend/financeiro/hooks.py`:

- `obter_resumo_ultima_prestacao_adapter`: consulta `PeriodoPrestacao`, filtra por condomínios e por status `PUBLICADO` quando o usuário não pode ver períodos não publicados, e calcula totais com `calcular_totais_periodo`. Em qualquer exceção, registra log e retorna `None`.
- `unidade_possui_inadimplencia_adapter`: verifica cotas vencidas, não pagas, não isentas e fora de acordo. Em exceção, registra aviso e retorna `False`.

Quem consome no `core`:

- `backend/core/views/dashboard.py` chama `obter_resumo_ultima_prestacao(...)`.
- `backend/core/views/reservas.py` chama `unidade_possui_inadimplencia(unidade)` via `core.integrations`.

Regras para manter o desenho:

1. Se o `core` precisar de um dado novo do `financeiro`, crie uma nova função de hook em `backend/core/integrations.py` (com valor padrão seguro quando não registrada), um adaptador em `backend/financeiro/hooks.py` e registre o adaptador em `FinanceiroConfig.ready()`.
2. Não importe `financeiro.models`, `financeiro.services`, `financeiro.cobranca` nem `financeiro.views` em módulos de runtime do `core`. A exceção existente é `backend/core/audit.py`, que usa `apps.get_model("financeiro", "AuditLog")` para registrar auditoria sem import circular.
3. O sentido inverso (`financeiro` importando `core`) é permitido e já ocorre em permissões, modelos e serviços.
4. Testes do `core` podem importar modelos do `financeiro` dentro dos métodos de teste quando precisarem montar cenário; evite transformar isso em import de topo em código de produção.
5. Os adaptadores devem continuar tolerantes a falha: o dashboard não deve quebrar se o cálculo da prestação falhar, e a reserva não deve bloquear por erro na checagem de inadimplência (comportamento atual: `None` e `False`).

## Onde adicionar cada coisa

### Novo endpoint ou view no `core`

1. Crie ou estenda um módulo em `backend/core/views/` conforme o domínio (`cadastros.py`, `gestao_acesso.py`, `reservas.py`, etc.).
2. Reexporte a view em `backend/core/views/__init__.py` e inclua o nome em `__all__`.
3. Registre a rota em `backend/core/urls.py` via `router.register(...)` (ViewSet) ou `path(...)` (rota fixa).
4. Use as permissões existentes de `backend/core/permissions.py` e resolva o condomínio pelo helper padrão (`resolve_request_condominio` / `get_request_condominios`).
5. Anote a view com `extend_schema` e respostas declaradas. O CI roda `spectacular --validate --fail-on-warn` e falha em avisos de schema.
6. Adicione os testes em `backend/core/tests.py`.

### Novo endpoint de cobrança ou inadimplência

1. Crie ou estenda o módulo adequado em `backend/financeiro/cobranca/` (`inadimplencia_views.py`, `boletos_views.py`, `nada_consta_views.py`, `baixa_views.py`, `config_views.py`).
2. Reexporte a classe em `backend/financeiro/cobranca/__init__.py` e adicione-a a `__all__`.
3. Se a view precisar ser importada pela fachada histórica, replique o reexport em `backend/financeiro/cobranca_views.py` e no `__all__` dele. Prefira importar direto de `financeiro.cobranca` em código novo.
4. Registre a rota em `backend/financeiro/urls.py` (ou em `backend/config/urls.py` apenas se for rota pública na raiz, como os downloads públicos assinados).
5. Reutilize os helpers de `backend/financeiro/cobranca/_shared.py` para parâmetros de condomínio e snapshots de auditoria.
6. Adicione os testes em `backend/financeiro/tests.py`.

### Novo serviço de prestação de contas

1. Crie o módulo em `backend/financeiro/services/` com funções pequenas e coesas.
2. Reexporte as funções em `backend/financeiro/services/__init__.py` e atualize `__all__`.
3. Consuma via `from financeiro.services import ...` ou `from .services import ...` em `financeiro/views.py` e `financeiro/serializers.py`.
4. Mantenha a mesma separação atual: cálculo puro em `calculos.py`, transições de período em `periodo_lifecycle.py`, exportação em `exportacao_*.py` e e-mail em `email_prestacao.py`.

## Regras para `__init__.py` e reexports

- `backend/core/views/__init__.py`, `backend/financeiro/services/__init__.py`, `backend/financeiro/cobranca/__init__.py` e `backend/financeiro/cobranca_views.py` usam imports explícitos e `__all__`.
- Sempre que adicionar uma view ou serviço, atualize o `__init__.py` do pacote e o `__all__`. Se o símbolo fizer parte da fachada histórica, atualize também `cobranca_views.py`.
- Não coloque lógica nem efeitos colaterais dentro de `__init__.py`; os arquivos de pacote devem apenas reexportar.
- Ao renomear ou remover um símbolo reexportado, procure os imports em `backend/config/urls.py`, `backend/core/urls.py`, `backend/financeiro/urls.py`, nos testes e nos comandos de gerenciamento antes de mexer.

## Verificação rápida de que o desenho continua íntegro

```bash
cd backend
python -B manage.py check
python -B manage.py makemigrations --check --dry-run
python -B manage.py spectacular --file /tmp/openapi-schema.yml --validate --fail-on-warn
```

Em testes, rode com `DJANGO_TESTING=1` para forçar SQLite em memória e bloquear qualquer acesso ao Turso. O fluxo completo do CI está em `docs/RUNBOOK_CI_TESTES.md`.
