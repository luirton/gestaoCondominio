# Runbook de Deploy (Vercel + Turso)

Este runbook cobre o deploy de produção do CondoGestão no arranjo descrito por `vercel.json` e `backend/config/settings.py`: frontend e backend como services da Vercel, com banco Turso (libSQL HTTP). Os caminhos de deploy alternativo em VPS, PostgreSQL, Nginx e Docker continuam documentados no `README.md`.

Nunca cole valores reais de chaves, tokens ou senhas em issues, chats, commits ou neste documento.

## 1. Pré-requisitos

### 1.1 Projeto na Vercel

O `vercel.json` da raiz define dois services:

- `frontend`: raiz `frontend`, com rewrite SPA de `/(.*)` para `/index.html`.
- `backend`: raiz `backend`, entrypoint `config/wsgi.py`.

Os rewrites da raiz enviam `/api/(.*)` e `/admin/(.*)` para o service `backend`; todo o restante vai para `frontend`. Observações importantes:

- O `vercel.json` não executa migrações. `migrate` precisa ser rodado manualmente contra o Turso antes de considerar o deploy concluído.
- O `admin-painel/` não é servido por esses rewrites. Ele é um SPA estático separado (veja `docs/RUNBOOK_INCIDENTES.md`, seção do Super Painel).
- O `.vercelignore` exclui `backend/venv/`, `backend/db.sqlite3`, `backend/.env`, `backend/.turso_local.json`, `backend/media/`, `frontend/node_modules/`, `frontend/dist/`, `graphify-out/`, `.git/` e caches, entre outros.

### 1.2 Banco Turso

Em produção a Vercel define automaticamente a variável `VERCEL`. Com isso, `backend/config/settings.py` considera `IS_PRODUCTION = True` e:

- remove o alias de banco `local`;
- ignora `backend/.turso_local.json`;
- usa `django_libsql` como engine padrão quando `TURSO_DATABASE_URL` ou `TURSO_DB_URL` está definido;
- usa `TURSO_AUTH_TOKEN` como token e `TURSO_TIMEOUT` (padrão 30 segundos) como timeout.

Sem `TURSO_DATABASE_URL`/`TURSO_DB_URL` e sem `DB_ENGINE=turso|libsql`, o backend cairia no SQLite local, que não serve como banco persistente na Vercel. Portanto, para produção, cadastre na Vercel:

- `TURSO_DATABASE_URL` (a URL `libsql://` do banco de produção)
- `TURSO_AUTH_TOKEN`
- `TURSO_TIMEOUT` (opcional, padrão 30)

### 1.3 Chave de criptografia SMTP

`backend/core/crypto.py` lê `SMTP_ENCRYPTION_KEY` das settings ou do ambiente e exige uma chave Fernet ASCII. Em produção, a ausência da chave levanta `ImproperlyConfigured("SMTP_ENCRYPTION_KEY não configurada em produção.")` quando a criptografia é acionada.

Gere uma chave por ambiente com o comando abaixo (o valor gerado deve ir direto para o cofre/painel de segredos, nunca para o terminal compartilhado, arquivo versionado ou documentação):

```bash
cd backend
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Regras da chave:

- A mesma `SMTP_ENCRYPTION_KEY` precisa estar disponível em toda instância que lê ou grava a senha SMTP no mesmo banco (por exemplo, produção e qualquer rotina administrativa que rode contra o Turso de produção).
- Trocar a chave invalida o que já foi gravado com prefixo `enc:v1:`. Se a chave for perdida ou trocada, as senhas SMTP antigas não podem ser descriptografadas e precisam ser recadastradas pelo painel do condomínio.
- Antes de rodar a migração `core.0008_encrypt_smtp_passwords`, a chave já deve estar configurada. Essa migração criptografa senhas SMTP existentes.

### 1.4 Variáveis de ambiente

Além das variáveis de banco e da chave SMTP, confira na Vercel (Settings > Environment Variables, por ambiente):

| Variável | Observação |
| :--- | :--- |
| `DJANGO_ENV` | `production` (a Vercel já força produção por `VERCEL`; explicitar evita dúvida). |
| `DEBUG` | `False`. |
| `SECRET_KEY` | Obrigatória em produção, longa e aleatória; não pode começar com `django-insecure-`. Também assina tokens de links públicos; trocá-la invalida links públicos já emitidos. |
| `ALLOWED_HOSTS` | Domínios explícitos separados por vírgula, sem `*` (a settings levanta erro em produção se estiver vazio ou com `*`). |
| `CORS_ALLOWED_ORIGINS` | Origens HTTPS do frontend separadas por vírgula. |
| `FRONTEND_BASE_URL` | URL pública do frontend, usada em links de recuperação de senha e como fallback de links públicos. |
| `PUBLIC_BASE_URL` | Opcional; quando definida, tem prioridade na formação dos links públicos de boletos e avisos. |
| `SMTP_ENCRYPTION_KEY` | Obrigatória em produção para o fluxo SMTP criptografado. |
| `EMAIL_*`, `DEFAULT_FROM_EMAIL`, `EMAIL_TIMEOUT` | Fallback global de e-mail; o SMTP por condomínio cadastrado no painel tem prioridade. |
| `SESSION_IDLE_MINUTES` | Opcional; padrão `30` minutos para sessão deslizante (`JWT_ACCESS_MINUTES` e `JWT_REFRESH_MINUTES` herdam esse valor). Remova `JWT_REFRESH_DAYS` da Vercel, pois foi descontinuada. |
| `PUBLIC_PDF_LINK_EXPIRY_DAYS` | Opcional; validade padrão dos links públicos é 15 dias. |
| `LOG_LEVEL` | Opcional; padrão `INFO`. |
| `SENTRY_DSN`, `SENTRY_TRACES_SAMPLE_RATE` | Opcionais para observabilidade. |
| `ENABLE_API_DOCS`, `ENABLE_DJANGO_ADMIN` | Desligados por padrão em produção; só habilite com decisão explícita. |

`ENABLE_LOCAL_DB_SWITCHER` não tem efeito em produção: a settings só o ativa quando `not IS_PRODUCTION`, `DEBUG=True` e `not IS_TESTING`. As rotas `api/system/database/*` só existem com esse switcher ligado.

**Sessão deslizante (30 minutos):** `core.middleware.SlidingSessionMiddleware` renova a sessão a cada requisição autenticada válida emitindo o header `X-Session-Access-Token` (exposto via `CORS_EXPOSE_HEADERS`) e aplicando `Cache-Control: private, no-store` nas respostas com renovação de token. Certifique-se de remover `JWT_REFRESH_DAYS` do painel da Vercel e usar `SESSION_IDLE_MINUTES=30` (ou o padrão implícito).

### 1.5 Onde ficam os segredos

- **Produção/Preview/Development na Vercel:** painel do projeto, em Settings > Environment Variables, com o escopo correto por ambiente. Alterações de variável só valem para novos deploys.
- **Desenvolvimento local:** `backend/.env` (ou variáveis exportadas na sessão do shell), ambos fora do controle de versão.
- **Configuração local do Turso:** `backend/.turso_local.json`, usado apenas fora da Vercel e ignorado pelo git.
- **Template versionado:** apenas `backend/.env.example`, com placeholders. Nunca copie valores reais para ele.
- O `.gitignore` também cobre `admin-painel/config.js`, `frontend/.env.local`, `frontend/.env.*.local` e arquivos `.env*`.

## 2. Ordem segura de deploy com migrações

Faça em janela de baixo uso. O ponto crítico é que a Vercel não migra o banco sozinha e que as migrações deste ciclo incluem criptografia de senha SMTP e backfill de saldos.

### Passo 0: valide o commit no CI

Antes de publicar, confirme que o workflow `.github/workflows/ci.yml` passou no commit que será promovido (backend com check de deploy, drift de migrações, OpenAPI e 101 testes; frontend com testes, build e conferência do `admin.css`). O passo a passo local está em `docs/RUNBOOK_CI_TESTES.md`.

### Passo 1: backup do Turso

Exporte um backup lógico do banco de produção pelo painel ou CLI oficial do Turso antes de qualquer migração. Guarde o backup em local seguro e fora do repositório. Não prossiga sem uma forma de restauração.

### Passo 2: configure as variáveis de ambiente na Vercel

Cadastre ou confira todas as variáveis da seção 1.4 no escopo de produção, principalmente `TURSO_DATABASE_URL`, `TURSO_AUTH_TOKEN`, `SMTP_ENCRYPTION_KEY`, `SECRET_KEY`, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS` e `FRONTEND_BASE_URL`. Confirme também `SESSION_IDLE_MINUTES=30` (opcional, padrão 30) e remova a variável legada `JWT_REFRESH_DAYS` caso ainda esteja cadastrada. Se já existirem senhas SMTP criptografadas no banco, reutilize a chave que as criptografou; não gere uma nova.

### Passo 3: confirme as migrações pendentes contra o Turso de produção

Rode os comandos a partir de `backend/` em um shell seguro que tenha as variáveis do ambiente de produção exportadas (sem `DJANGO_TESTING`). As variáveis exportadas prevalecem sobre o `backend/.env` local. Nunca use `DJANGO_TESTING=1` aqui, pois ele força SQLite em memória.

```bash
cd backend
python -B manage.py shell -c "from django.conf import settings; print(settings.DATABASES['default']['ENGINE'], settings.IS_PRODUCTION, settings.IS_TESTING)"
# esperado: django_libsql True False

python -B manage.py showmigrations core financeiro
```

Confira que a saída corresponde ao banco Turso de produção e anote as migrações marcadas com `[ ]`. O levantamento do time indicou 8 migrações pendentes no Turso de produção, mas este runbook não acessa o banco real: a lista exata deve ser confirmada na saída do `showmigrations` antes de migrar. Dê atenção especial a:

- `core.0008_encrypt_smtp_passwords`: exige `SMTP_ENCRYPTION_KEY` configurada e criptografa senhas SMTP em texto puro existentes.
- `core.0009_cargocondominial_idx_cargo_cond_at_cargo_and_more`: adiciona seis índices.
- `financeiro.0013_alter_periodoprestacao_mes_referencia_rotulo_and_more`: alterações de campos e dependência de `core.0009`.
- `financeiro.0014_saldoperiodo_saldos_contas_snapshot`: criação/adição de estruturas de saldo por período e snapshot de contas.
- `financeiro.0015_backfill_periodo_saldo_conta`: backfill de `PeriodoSaldoConta` a partir de saldos anteriores, com reverso noop.
- `financeiro.0016_alter_periodosaldoconta_options_and_more`: ajustes finais de opções e campos de `PeriodoSaldoConta`.
- `financeiro.0017_alter_receitaextra_tipo` (`financeiro/0017_alter_receitaextra_tipo.py`): apenas `AlterField` de `choices` em `ReceitaExtra.tipo` para incluir `ALUGUEL_VAGA_ANTECIPADA` e `COTA_ANTECIPADA`, sem DDL destrutivo e mantendo `SaldoPeriodo` intacto.

### Passo 4: aplique as migrações

Ainda no mesmo shell apontando para o Turso de produção:

```bash
python -B manage.py migrate --noinput
python -B manage.py showmigrations core financeiro
```

Todos os itens devem aparecer como `[X]`. Observações:

- Use `migrate` sem `--database=turso`. Em produção o Turso é o alias `default`; o alias `turso` só existe no switcher local de desenvolvimento.
- Se a migração falhar, pare. Leia o log, verifique o estado com `showmigrations` e decida entre corrigir a causa e reaplicar ou restaurar o backup. Não repita `migrate` às cegas nem reverta migrações de dados já aplicadas.
- As migrações `core.0008` e `financeiro.0015` usam `RunPython` com reverso noop. Reverter a versão do schema não descriptografa senhas nem desfaz o backfill.

Efeito de compatibilidade: as migrações são majoritariamente aditivas ou de ampliação de campo, então rodá-las antes do código novo tende a preservar o código antigo. A exceção a conhecer é que, depois de `core.0008`, as senhas SMTP ficam com prefixo `enc:v1:` e um código anterior à criptografia não consegue mais usá-las. Por isso, faça a migração e o deploy do código na mesma janela.

### Passo 5: publique o código

Publique pelo fluxo padrão do repositório (push/merge na `main`, que dispara o CI e o deploy da Vercel, ou promoção da implantação no painel da Vercel). O deploy leva os dois services do `vercel.json` e não roda migrações. Se você alterou variáveis de ambiente na Vercel, o novo deploy é necessário para que passem a valer.

### Passo 6: verificação pós-deploy

Substitua `SEU_DOMINIO` pelo domínio real. Não imprima tokens nem senhas em logs compartilhados.

1. Health check público:

```bash
curl -sS -i https://SEU_DOMINIO/api/health/
```

Resposta esperada: HTTP 200 com JSON contendo `"status":"ok"`, `"database":"ok"`, `"latency_ms"` e `"timestamp"`, com `Cache-Control: no-store`. HTTP 503 com `"status":"degraded"` e `"database":"unavailable"` indica falha de banco; siga para `docs/RUNBOOK_INCIDENTES.md`.

2. Frontend e login:

```bash
curl -sS -o /dev/null -w "frontend=%{http_code}\n" https://SEU_DOMINIO/
curl -sS -o /dev/null -w "login=%{http_code}\n" -X POST https://SEU_DOMINIO/api/token/ \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"$CONDOGESTAO_TEST_USER\",\"password\":\"$CONDOGESTAO_TEST_PASSWORD\"}"
```

Esperado: `frontend=200` e `login=200`. Nunca grave as credenciais de teste em arquivo versionado.

3. API autenticada (use um token obtido no login, sem exibi-lo):

```bash
curl -sS -o /dev/null -w "me=%{http_code}\n" -H "Authorization: Bearer $CONDOGESTAO_ACCESS_TOKEN" https://SEU_DOMINIO/api/auth/me/
curl -sS -o /dev/null -w "dashboard=%{http_code}\n" -H "Authorization: Bearer $CONDOGESTAO_ACCESS_TOKEN" -H "X-Condominio-Id: $CONDOGESTAO_CONDOMINIO_ID" https://SEU_DOMINIO/api/dashboard/stats/
curl -sS -o /dev/null -w "inadimplencia=%{http_code}\n" -H "Authorization: Bearer $CONDOGESTAO_ACCESS_TOKEN" -H "X-Condominio-Id: $CONDOGESTAO_CONDOMINIO_ID" https://SEU_DOMINIO/api/financeiro/inadimplencia/
```

Esperado: `me=200`, `dashboard=200` e `inadimplencia=200` para um usuário com permissão de gestão no condomínio informado.

4. Download público de PDF: gere um link novo pelo fluxo de boletos/WhatsApp e teste o token recebido.

```bash
curl -sS -o /dev/null -w "boleto=%{http_code} %{content_type}\n" "https://SEU_DOMINIO/api/publico/boleto/$TOKEN_BOLETO/"
curl -sS -o /dev/null -w "aviso=%{http_code} %{content_type}\n" "https://SEU_DOMINIO/api/publico/aviso-debito/$TOKEN_AVISO/"
```

Esperado: `200 application/pdf`. Códigos 404, 410 e 400 têm significado específico; consulte `docs/RUNBOOK_INCIDENTES.md`.

5. SMTP: com token de síndico/subsíndico e o condomínio correto, dispare o teste pelo endpoint real:

```bash
curl -sS -X POST https://SEU_DOMINIO/api/configuracoes-smtp/testar/ \
  -H "Authorization: Bearer $CONDOGESTAO_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -H "X-Condominio-Id: $CONDOGESTAO_CONDOMINIO_ID" \
  -d "{\"destinatario_teste\":\"$EMAIL_TESTE\"}"
```

Esperado: HTTP 200 com `"sucesso": true`. HTTP 400 retorna `detail` com a causa (destinatário ausente, configuração incompleta, falha de conexão/autenticação ou validação anti-SSRF).

6. Logs e schema: confira nos logs da função da Vercel que não há `ImproperlyConfigured`, erro de `django_libsql` nem traceback no período do deploy. `GET /api/schema/` exige superusuário (`SERVE_PERMISSIONS` = `IsSuperUser`) e `/api/docs/` só existe se `ENABLE_API_DOCS` estiver habilitado.

## 3. Rollback e orientação em falha

| Situação | Ação inicial | Rollback / correção |
| :--- | :--- | :--- |
| Deploy falhou antes de subir (build/erro de configuração) | Leia o log de build/deploy da Vercel. | Corrija a configuração e publique de novo. A produção anterior continua no ar. |
| Backend sobe mas responde 503 em `/api/health/` | Confirme variáveis Turso no escopo Production e o estado do banco no painel do Turso. | Corrija as variáveis e gere novo deploy. Se o problema começou com o deploy, promova a implantação anterior. |
| Erro `SECRET_KEY obrigatória em produção` ou `ALLOWED_HOSTS deve conter hosts explícitos em produção` | Verifique as variáveis na Vercel. | Cadastre valores válidos e faça novo deploy. |
| Erro `SMTP_ENCRYPTION_KEY não configurada em produção` | Cadastre a chave correta (a mesma que criptografou as senhas existentes). | Novo deploy após ajustar a variável. Não gere chave nova se já houver senhas criptografadas. |
| Erro `Não foi possível descriptografar a senha SMTP configurada` | A chave em uso não é a mesma que criptografou o registro `enc:v1:`. | Restaure a chave original. Se for impossível, recadastre a senha SMTP pelo painel com a chave atual. |
| Migração falhou ou ficou parcial | Pare. Registre a saída, verifique `showmigrations` e avalie o backup. | Se o banco estiver consistente, corrija a causa e rode `migrate` de novo. Se houver corrupção ou estado parcial inseguro, restaure o backup do Turso antes de qualquer outro passo. |
| Deploy novo com erro funcional | Use o histórico de implantação da Vercel para promover a implantação de produção anterior. | O rollback da Vercel reverte código, não banco. Migrações aditivas não precisam ser revertidas. Se voltar a um código anterior a `core.0008`, as senhas SMTP já criptografadas não serão lidas por ele; nesse caso, mantenha o código com suporte a criptografia ou restaure também o backup. |
| Lentidão ou timeout no Turso | Verifique `TURSO_TIMEOUT`, latência e limites no painel do Turso e os logs da função. | Aumente o timeout apenas com diagnóstico; se veio de mudança de código, considere rollback. |

Orientações adicionais de rollback:

- Não rode `python manage.py migrate core 0007` nem `migrate financeiro 0014` em produção como forma de desfazer dados. Os reversos de `core.0008` e `financeiro.0015` são noop; reverter o schema não recupera o estado anterior.
- Guarde o backup do Turso até a janela de observação terminar e o novo deploy estar estável.
- Ao rotacionar `SECRET_KEY`, espere invalidar links públicos assinados já emitidos (boletos temporários usam token próprio no banco; avisos de débito usam assinatura com a `SECRET_KEY`). Avise a administração e gere novos links.
- Rollback de variáveis de ambiente também exige novo deploy na Vercel para valer.

## 4. Checklist final

- [ ] CI verde no commit publicado.
- [ ] Backup do Turso exportado e guardado.
- [ ] Variáveis de produção cadastradas na Vercel, incluindo Turso e `SMTP_ENCRYPTION_KEY`.
- [ ] `showmigrations` conferido contra o Turso e todas as migrações aplicadas (`[X]`).
- [ ] `/api/health/` retorna 200 com `"database":"ok"`.
- [ ] Login, `/api/auth/me/`, dashboard e inadimplência retornam 200.
- [ ] Link público de boleto ou aviso retorna PDF e o teste SMTP retorna `"sucesso": true`.
- [ ] Logs sem `ImproperlyConfigured` nem erros de Turso/SMTP.
