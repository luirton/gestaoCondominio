# Runbook de CI e Testes

Este runbook reproduz localmente o workflow `.github/workflows/ci.yml` e orienta o diagnóstico quando uma etapa falha. O CI roda em todo push para `main` e `feature/**` e em pull requests para `main`, com cancelamento da execução anterior do mesmo ref (`concurrency` com `cancel-in-progress: true`).

## 1. O que o CI executa

### Job `backend`

Runner `ubuntu-latest`, diretório de trabalho `backend`, Python 3.12 (arquivo `backend/.python-version` também indica `3.12`), com cache de pip baseado em `backend/requirements.txt`.

1. `python -m pip install --upgrade pip && pip install -r requirements.txt`
2. `python -B manage.py check --deploy --fail-level WARNING`
   - Ambiente: `DJANGO_ENV=production`, `DEBUG=False`, `SECRET_KEY=ci-only-dummy-secret-key-with-at-least-fifty-characters-1234567890`, `ALLOWED_HOSTS=ci.condogestao.local`.
3. `python -B manage.py makemigrations --check --dry-run`
   - Ambiente: `DJANGO_TESTING=1`.
4. `python -B manage.py spectacular --file /tmp/openapi-schema.yml --validate --fail-on-warn`
   - Ambiente: `DJANGO_TESTING=1`.
5. `python -B manage.py test --verbosity=2`
   - Ambiente: `DJANGO_TESTING=1`, `TURSO_DATABASE_URL=libsql://blocked-in-tests.invalid`, `TURSO_AUTH_TOKEN=invalid-token-must-never-be-used`.

### Job `frontend`

Runner `ubuntu-latest`, diretório de trabalho `frontend`, Node 22, com cache de npm baseado em `frontend/package-lock.json`.

1. `npm ci`
2. `npm test` (script `vitest run`)
3. `npm run build` (script `vite build`)
4. Conferência somente leitura do CSS do Super Painel:

```bash
./node_modules/.bin/tailwindcss -c ../admin-painel/tailwind.config.cjs -i ../admin-painel/input.css -o /tmp/admin.css --minify
diff -u ../admin-painel/admin.css /tmp/admin.css
```

As ações usadas no workflow são `actions/checkout@v7.0.1`, `actions/setup-python@v7.1.0` e `actions/setup-node@v7.2.0`.

### Contagens verificadas localmente nesta rodada

- Backend: `Ran 101 tests in 73.065s` com `OK`, executando `python -B manage.py test core financeiro --verbosity=1` em `backend/` com `DJANGO_TESTING=1` e as variáveis Turso inválidas do CI. Os arquivos são `backend/core/tests.py` (49 métodos `test_`) e `backend/financeiro/tests.py` (52 métodos `test_`).
- Frontend: Vitest v5.0.5, `Test Files 18 passed (18)`, `Tests 210 passed (210)`, em `frontend/` com `npm test`.
- `check --deploy --fail-level WARNING`: `System check identified no issues (0 silenced).`
- `makemigrations --check --dry-run`: `No changes detected`.
- `spectacular --validate --fail-on-warn`: saiu com código 0 e gerou o schema YAML (10.966 linhas na verificação local).
- `admin-painel/admin.css`: a geração em arquivo temporário produziu bytes idênticos ao arquivo versionado (mesmo tamanho, 24.960 bytes, e mesmo SHA-256).

As contagens podem mudar quando novos testes forem adicionados; o que vale para o merge é a saída atual do CI.

## 2. Como reproduzir o CI localmente

### Backend em Linux/macOS (igual ao runner)

```bash
cd backend
python -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt

DJANGO_ENV=production DEBUG=False \
SECRET_KEY="ci-only-dummy-secret-key-with-at-least-fifty-characters-1234567890" \
ALLOWED_HOSTS="ci.condogestao.local" \
python -B manage.py check --deploy --fail-level WARNING

DJANGO_TESTING=1 python -B manage.py makemigrations --check --dry-run

DJANGO_TESTING=1 python -B manage.py spectacular \
  --file /tmp/openapi-schema.yml --validate --fail-on-warn

DJANGO_TESTING=1 \
TURSO_DATABASE_URL="libsql://blocked-in-tests.invalid" \
TURSO_AUTH_TOKEN="invalid-token-must-never-be-used" \
python -B manage.py test --verbosity=2
```

### Backend no Windows (PowerShell)

```powershell
cd backend
# Se ainda não existir o venv:
# python -m venv venv
.\venv\Scripts\python.exe -m pip install --upgrade pip
.\venv\Scripts\python.exe -m pip install -r requirements.txt

$env:DJANGO_ENV = 'production'
$env:DEBUG = 'False'
$env:SECRET_KEY = 'ci-only-dummy-secret-key-with-at-least-fifty-characters-1234567890'
$env:ALLOWED_HOSTS = 'ci.condogestao.local'
.\venv\Scripts\python.exe -B manage.py check --deploy --fail-level WARNING
Remove-Item Env:DJANGO_ENV, Env:DEBUG, Env:SECRET_KEY, Env:ALLOWED_HOSTS

$env:DJANGO_TESTING = '1'
.\venv\Scripts\python.exe -B manage.py makemigrations --check --dry-run
.\venv\Scripts\python.exe -B manage.py spectacular --file "$env:TEMP\openapi-schema.yml" --validate --fail-on-warn

$env:TURSO_DATABASE_URL = 'libsql://blocked-in-tests.invalid'
$env:TURSO_AUTH_TOKEN = 'invalid-token-must-never-be-used'
.\venv\Scripts\python.exe -B manage.py test --verbosity=2
```

Cuidados:

- `ci-only-dummy-...`, `libsql://blocked-in-tests.invalid` e `invalid-token-must-never-be-used` são valores falsos de propósito. Nunca use chaves ou credenciais reais nesses lugares.
- Abra um terminal novo ou remova as variáveis `DJANGO_TESTING`, `TURSO_DATABASE_URL` e `TURSO_AUTH_TOKEN` antes de rodar qualquer comando real contra banco de desenvolvimento ou Turso. `DJANGO_TESTING=1` força SQLite em memória em `backend/config/settings.py` e bloqueia acesso ao Turso em `backend/config/db_switcher.py`.
- Para rodar um teste isolado, use o caminho do unittest do Django. Exemplo com classes reais do repositório:

```powershell
$env:DJANGO_TESTING = '1'
.\venv\Scripts\python.exe -B manage.py test core.tests.Onda0SecurityHardeningTests --verbosity=2
.\venv\Scripts\python.exe -B manage.py test financeiro.tests.FinanceiroCalculosTestCase --verbosity=2
```

### Frontend

```bash
cd frontend
npm ci
npm test
npm run build
```

### Drift do `admin.css`: comando exato e equivalente local

O `admin-painel/admin.css` é gerado pelo Tailwind a partir de `admin-painel/input.css`, usando `admin-painel/tailwind.config.cjs` (o `content` aponta para `./index.html`). O CI gera em `/tmp/admin.css` e compara com `diff -u`; qualquer diferença de bytes reprova o job.

Para reproduzir no Linux/macOS, a partir de `frontend/`:

```bash
./node_modules/.bin/tailwindcss -c ../admin-painel/tailwind.config.cjs -i ../admin-painel/input.css -o /tmp/admin.css --minify
diff -u ../admin-painel/admin.css /tmp/admin.css
```

No Windows (PowerShell), a partir de `frontend/`:

```powershell
npx tailwindcss -c ../admin-painel/tailwind.config.cjs -i ../admin-painel/input.css -o "$env:TEMP\admin.css" --minify
(Get-FileHash ..\admin-painel\admin.css).Hash -eq (Get-FileHash "$env:TEMP\admin.css").Hash
```

Se o resultado for `True` (ou se `diff` não imprimir nada), o CSS está sincronizado. Para regenerar após mudança intencional em `admin-painel/index.html` ou `admin-painel/input.css`, rode o script real do projeto que grava o arquivo versionado:

```bash
cd frontend
npm run build:admin-css
```

Equivalente ao comando: `npx tailwindcss -c ../admin-painel/tailwind.config.cjs -i ../admin-painel/input.css -o ../admin-painel/admin.css --minify`. Revise o `git diff` de `admin-painel/admin.css` e commite o arquivo regerado junto com a mudança de origem.

## 3. O que fazer quando algo falha

### Falha em `check --deploy --fail-level WARNING`

O comando roda com configuração de produção simulada e transforma qualquer warning de segurança em falha. Causas comuns:

- `SECRET_KEY` ausente ou começando com `django-insecure-`: a settings levanta `ImproperlyConfigured("SECRET_KEY obrigatória em produção.")`.
- `ALLOWED_HOSTS` vazio ou com `*`: levanta `ImproperlyConfigured("ALLOWED_HOSTS deve conter hosts explícitos em produção.")`.
- Warning de configuração de segurança introduzido por mudança em `backend/config/settings.py`.

Corrija a causa na configuração/código; não reduza o `--fail-level` nem desligue o check no workflow. Reproduza localmente com os mesmos valores dummy do CI.

### Falha em `makemigrations --check --dry-run`

Saída esperada: `No changes detected`. Se aparecer mudança pendente, existe alteração de modelo em `backend/core/models.py` ou `backend/financeiro/models.py` sem migração correspondente. Gere e revise a migração localmente:

```powershell
$env:DJANGO_TESTING = '1'
.\venv\Scripts\python.exe -B manage.py makemigrations
```

Confira o arquivo criado em `backend/core/migrations/` ou `backend/financeiro/migrations/`, commite-o junto com a alteração de modelo e rode de novo `makemigrations --check --dry-run` e a suíte de testes. Não edite migrações geradas à mão sem revisão; migrações de dados (`RunPython`) devem ser intencionais e testadas.

### Falha em `spectacular --validate --fail-on-warn`

O `drf-spectacular` valida o schema OpenAPI e trata avisos como erro. As causas usuais são views ou serializers sem anotação completa: falta de `extend_schema`, resposta sem `responses=`, parâmetro não declarado ou componente ambíguo. Rode localmente com `DJANGO_TESTING=1` e abra o YAML gerado para localizar o endpoint. Corrija as anotações na view (`backend/core/views/*`, `backend/financeiro/cobranca/*`, `backend/financeiro/views.py`), usando `inline_serializer`, `OpenApiResponse` e `OpenApiParameter` como já fazem as views vizinhas. Não desative `--fail-on-warn`.

### Falha de testes por causa do Turso em testes

O comportamento esperado em teste é:

- `IS_TESTING` verdadeiro quando `"test"` está em `sys.argv`, quando `PYTEST_CURRENT_TEST` existe ou quando `DJANGO_TESTING=1`. Nesse modo, `DATABASES` usa apenas SQLite `:memory:` e ignora Turso, `.turso_local.json` e `TURSO_*`.
- `backend/config/db_switcher.py` bloqueia explicitamente qualquer acesso remoto ao Turso durante testes (`Acesso ao banco remoto Turso bloqueado durante execução de testes.`).
- `backend/financeiro/whatsapp_services.py` decide se guarda PDF temporário no banco (`conteudo_pdf`) ou em disco (`arquivo_pdf`). Em testes, `_usar_banco_serverless_para_pdf()` deve ignorar Turso e usar disco; a regressão é coberta por `test_storage_pdf_ignora_turso_em_testes_e_respeita_vercel` em `backend/financeiro/tests.py`.

Se um teste tentar acessar `blocked-in-tests.invalid`, falhar com erro de conexão libsql ou com o bloqueio do switcher:

- confirme `DJANGO_TESTING=1` (ou `"test"` no `sys.argv`) e que o teste não está rodando por outro runner que não acione `IS_TESTING`;
- procure código novo que use `os.getenv("TURSO_DATABASE_URL")` ou o alias `turso` sem passar por `IS_TESTING`, `_em_modo_de_teste()` ou pelas checagens já existentes;
- nunca aponte os testes para o Turso real nem preencha credenciais verdadeiras para "resolver".

Se o teste de armazenamento de PDF falhar ao gravar em `conteudo_pdf` durante os testes, verifique se a guarda de modo de teste foi quebrada antes de mudar o teste.

### Drift do `admin.css`

Sintoma: o passo `Conferir admin.css sincronizado` mostra um `diff -u` entre `../admin-painel/admin.css` e `/tmp/admin.css`. Significa que o CSS versionado está diferente do que o Tailwind gera a partir de `admin-painel/index.html`, `admin-painel/input.css` e `admin-painel/tailwind.config.cjs`.

Correção:

1. A partir de `frontend/`, rode `npm run build:admin-css`.
2. Revise o diff de `admin-painel/admin.css`.
3. Commite o CSS atualizado junto com a mudança que o originou.
4. Rode `npm test` e, se possível, reproduza a conferência com o comando do CI.

Não edite `admin-painel/admin.css` manualmente e não adicione `|| true` nem remova o `diff` do workflow. Se a geração local divergir do CI, verifique se o `npm ci` foi executado (versão do Tailwind fixada em `frontend/package-lock.json`) e se o comando foi rodado a partir de `frontend/`.

### Falha em teste WCAG ou de integridade do Super Painel

O arquivo `frontend/src/admin-painel.spec.js` lê `admin-painel/index.html` e valida:

- compilação do template do elemento `#app` com `@vue/compiler-dom` sem erros;
- sintaxe válida do script inline (via `new Function`);
- ausência de `confirm()` e `alert()` nativos;
- ausência da classe `backdrop-blur-xs`;
- pelo menos três elementos com `role="dialog"`;
- todo elemento `<label>` associado a um campo por atributo `for` (estático ou vinculado);
- ausência de IDs estáticos duplicados no HTML.

Se um desses testes falhar, corrija `admin-painel/index.html`:

- erro de template: feche tags e diretivas Vue corretamente;
- erro de script: corrija a sintaxe JavaScript inline;
- `confirm`/`alert` ou `backdrop-blur-xs`: troque por modal próprio e classe suportada pelo Tailwind 3.4;
- `role="dialog"` ou `label for`: ajuste a marcação acessível sem remover o requisito;
- ID duplicado: torne o ID dinâmico ou único.

Não relaxes nem apague o teste para "passar". Depois da correção, rode `npm test`; se a mudança tocou classes CSS usadas pelo painel, rode também `npm run build:admin-css` e commite o `admin.css` resultante, porque o CI confere o drift.

### Falha em `npm test` ou `npm run build` no frontend

- `npm test` roda todos os `*.spec.js` e `*.test.js` do frontend com Vitest. Isole o arquivo com `npx vitest run src/caminho/arquivo.spec.js` a partir de `frontend/` e leia a mensagem da asserção.
- `npm run build` roda `vite build`; erros comuns são import quebrado, componente Vue com erro de compilação ou variável não definida em template. Corrija e rode `npm run build` de novo. O diretório `frontend/dist/` é artefato de build e está fora do que a Vercel ignora no pacote (`frontend/dist/` no `.vercelignore`); não commite build gerado.
- Se o erro for de dependência, rode `npm ci` (não `npm install`) para respeitar o `package-lock.json`.
- Binding de prop em Vue usa kebab-case no template: a prop `podeWhatsApp` de `frontend/src/components/inadimplencia/UnidadeDetalheModal.vue` recebe `:pode-whats-app`. Um `:pode-whatsapp` não casa com a prop, o botão Enviar WhatsApp fica escondido mesmo com valor verdadeiro e o teste acusa a divergência. Corrija o nome no consumidor (por exemplo `frontend/src/views/prestacao/InadimplenciaView.vue`) em vez de renomear a prop.

## 4. Checklist antes de abrir PR

- [ ] `check --deploy --fail-level WARNING` passou com o ambiente de produção simulado do CI.
- [ ] `makemigrations --check --dry-run` retornou `No changes detected`.
- [ ] `spectacular --validate --fail-on-warn` passou sem avisos.
- [ ] `python -B manage.py test --verbosity=2` passou com `DJANGO_TESTING=1` e variáveis Turso inválidas.
- [ ] `npm ci`, `npm test` e `npm run build` passaram em `frontend/`.
- [ ] `admin-painel/admin.css` está sincronizado com o comando do CI (ou foi regerado com `npm run build:admin-css` e commitado).
- [ ] Nenhum valor real de segredo foi colado em código, teste, log ou documentação.
