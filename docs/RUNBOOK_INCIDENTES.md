# Runbook de Incidentes

Guia de diagnóstico para os incidentes mais recorrentes do CondoGestão em produção (Vercel + Turso) e no desenvolvimento local. Antes de qualquer ação, nunca copie senhas, tokens, chaves ou URLs com credenciais para chamados, logs ou mensagens.

## 1. SMTP não envia ou chave de criptografia ausente

### Como o sistema funciona

- Cada condomínio pode ter uma `ConfiguracaoSMTP` ativa (`backend/core/models.py`). Se ela existe, está ativa e tem `host`, `obter_conexao_email_condominio` (`backend/core/email_utils.py`) usa essas credenciais; caso contrário, cai nas variáveis globais `EMAIL_*` de `backend/config/settings.py`.
- A senha SMTP é gravada criptografada com prefixo `enc:v1:` (`backend/core/crypto.py`). `core/crypto.py` procura `SMTP_ENCRYPTION_KEY` nas settings ou no ambiente.
- Em produção (`IS_PRODUCTION=True`), a ausência da chave levanta `ImproperlyConfigured("SMTP_ENCRYPTION_KEY não configurada em produção.")`.
- Em desenvolvimento (`DEBUG` ou `IS_TESTING`, desde que não seja produção) sem a chave, o sistema deriva uma chave de desenvolvimento de `SECRET_KEY` via PBKDF2 e registra o aviso `SMTP_ENCRYPTION_KEY ausente; chave de desenvolvimento derivada de SECRET_KEY.`
- Senha `enc:v1:` aberta com chave diferente da que criptografou gera `ValueError("Não foi possível descriptografar a senha SMTP configurada.")`.
- Registro legado sem prefixo é aceito como texto puro com log informativo. A migração `backend/core/migrations/0008_encrypt_smtp_passwords.py` criptografa os registros existentes; ela depende da chave configurada em produção.
- O endpoint de teste é `POST /api/configuracoes-smtp/testar/` (`backend/core/views/smtp.py`), restrito a síndico/subsíndico. `GET /api/configuracoes-smtp/atual/` mostra o status da configuração do condomínio ativo, incluindo `possui_senha` (sem devolver a senha).

### Sintomas e causa provável

| Sintoma | Causa provável |
| :--- | :--- |
| `ImproperlyConfigured: SMTP_ENCRYPTION_KEY não configurada em produção.` | Variável ausente ou fora do escopo de produção na Vercel. |
| `ValueError: Não foi possível descriptografar a senha SMTP configurada.` | Chave em uso diferente da que criptografou o registro `enc:v1:`. |
| Teste SMTP retorna HTTP 400 com `detail` genérico `Falha ao conectar ou autenticar no servidor SMTP...` | Erro de rede, porta bloqueada, TLS/SSL incorreto, credencial recusada ou destino rejeitado pela política anti-SSRF. O log do servidor tem o detalhe real. |
| Gmail recusa autenticação (`535 BadCredentials`) | Senha comum em vez de Senha de App, ou conta sem verificação em duas etapas. |
| `Não é permitido ativar TLS (STARTTLS) e SSL simultaneamente.` | `usar_tls` e `usar_ssl` marcados ao mesmo tempo. |
| `Porta SMTP não permitida...`, host bloqueado ou IP bloqueado | Validação anti-SSRF (`validate_smtp_target`). |
| Condômino comum recebe 403 em `/api/configuracoes-smtp/atual/` | Comportamento esperado: apenas síndico/subsíndico acessam. |

### Diagnóstico e correção

1. Confirme se a variável existe no ambiente, sem imprimir o valor:

```bash
# bash
[ -n "$SMTP_ENCRYPTION_KEY" ] && echo "SMTP_ENCRYPTION_KEY definida" || echo "SMTP_ENCRYPTION_KEY ausente"
```

```powershell
# PowerShell
if ($env:SMTP_ENCRYPTION_KEY) { 'SMTP_ENCRYPTION_KEY definida' } else { 'SMTP_ENCRYPTION_KEY ausente' }
```

2. Valide o formato Fernet da chave sem exibi-la, usando o Python do projeto:

```bash
cd backend
python -c "import os; from cryptography.fernet import Fernet; Fernet(os.environ['SMTP_ENCRYPTION_KEY'].encode()); print('chave Fernet valida')"
```

3. Na Vercel, confira a variável em Settings > Environment Variables no escopo **Production** (e nos demais escopos que compartilham o mesmo banco). Lembre que mudança de variável só entra em vigor com novo deploy.
4. Se o erro for de descriptografia, restaure a `SMTP_ENCRYPTION_KEY` original. Se ela foi perdida, não há como recuperar as senhas antigas: com a chave nova, recadastre a senha SMTP do condomínio pelo painel (`POST/PATCH /api/configuracoes-smtp/atual/` com `senha_smtp`) e valide com o teste.
5. Em desenvolvimento, se a chave não estiver definida, a chave derivada muda se `SECRET_KEY` mudar. Nesse caso, recadastre a senha SMTP local ou defina `SMTP_ENCRYPTION_KEY` no `backend/.env`.
6. Rode o teste real com token de gestão:

```bash
curl -sS -X POST https://SEU_DOMINIO/api/configuracoes-smtp/testar/ \
  -H "Authorization: Bearer $CONDOGESTAO_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -H "X-Condominio-Id: $CONDOGESTAO_CONDOMINIO_ID" \
  -d "{\"destinatario_teste\":\"$EMAIL_TESTE\"}"
```

7. Para falhas de conexão/autenticação:
   - confirme `host`, `porta` (somente 25, 465, 587 ou 2525), `usar_tls` ou `usar_ssl` (nunca os dois), `usuario_smtp`, remetente e `timeout` (o sistema limita entre 3 e 30 segundos);
   - no Gmail/Google Workspace, gere e use uma Senha de App de 16 caracteres com verificação em duas etapas ativa (o sistema remove os espaços da senha de 16 caracteres para hosts Gmail);
   - confirme que o host público resolve para IP público. A validação bloqueia `localhost`, `*.local`, `*.internal`, `metadata.google.internal`, faixas privadas, loopback, link-local, CGNAT e IPv6 ULA/link-local;
   - confirme que a migração `core.0008_encrypt_smtp_passwords` está aplicada no banco alvo (`showmigrations core`). Se ainda estiver pendente e houver senhas legadas em texto puro, elas continuam funcionando até a migração, mas devem ser migradas com a chave já configurada.
8. Em envios de cobrança, falhas de autenticação no Gmail também aparecem formatadas por `backend/financeiro/email_services.py` com orientação para cadastrar a Senha de App. O histórico fica em `HistoricoNotificacaoCobranca`, com `status_envio` e `erro_detalhe`.

## 2. Falha de conexão com o Turso

### Como detectar

O endpoint público `GET /api/health/` (`backend/core/health_views.py`) executa `SELECT 1` e responde sem autenticação e com `Cache-Control: no-store`:

- HTTP 200: `{"status":"ok","database":"ok","latency_ms":..., "timestamp":...}`.
- HTTP 503: `{"status":"degraded","database":"unavailable","timestamp":...}`.

Também podem aparecer erros de `django_libsql` nos logs da função da Vercel, timeouts de requisição ou dados ausentes logo após o deploy.

### Causas prováveis e correção

1. **Variáveis ausentes ou no escopo errado.** Em produção a Vercel define `VERCEL`, e `backend/config/settings.py` passa a exigir `TURSO_DATABASE_URL` (ou o alias `TURSO_DB_URL`) e `TURSO_AUTH_TOKEN` para usar Turso. Sem a URL, o backend cai no SQLite local, que não persiste na Vercel. Confira as variáveis no escopo Production e gere novo deploy após corrigir.
2. **Credenciais inválidas, expiradas ou banco errado.** Confirme no painel do Turso se o banco existe, está ativo, se o token não foi revogado e se a URL é a do banco de produção. Não imprima o token em logs.
3. **`.turso_local.json` não vale na Vercel.** Em produção ele é ignorado de propósito; a configuração vem apenas das variáveis de ambiente.
4. **Confirme qual banco o comando está usando.** Em um shell seguro com as variáveis de produção exportadas (sem `DJANGO_TESTING`):

```bash
cd backend
python -B manage.py shell -c "from django.conf import settings; print(settings.DATABASES['default']['ENGINE'], settings.IS_PRODUCTION, settings.IS_TESTING)"
# esperado em producao: django_libsql True False

python -B manage.py showmigrations core financeiro
```

Se `IS_TESTING` aparecer como `True`, remova `DJANGO_TESTING` do ambiente: nesse modo a settings força SQLite em memória e ignora o Turso.

5. **Timeout ou latência.** `TURSO_TIMEOUT` é opcional e tem padrão de 30 segundos. Só aumente com evidência de lentidão no Turso; verifique limites, região e disponibilidade no painel do Turso.
6. **Switcher local de banco (somente desenvolvimento).** `ENABLE_LOCAL_DB_SWITCHER` só é ativado fora de produção, com `DEBUG=True` e sem testes. As rotas `api/system/database/`, `api/system/database/test/`, `api/system/database/migrate-turso/` e `api/system/database/sync/` só existem nesse cenário e só aceitam requisições de loopback. Em desenvolvimento local, se o Turso não conectar, confira `backend/.turso_local.json` ou `TURSO_*` no ambiente. O comando `migrate --database=turso` só faz sentido nesse arranjo local; em produção o Turso é o alias `default`.
7. **Após corrigir a variável ou o token na Vercel**, publique um novo deploy e verifique `GET /api/health/` novamente. Se o 503 começou junto com um deploy e o Turso está saudável no painel, avalie rollback de código conforme `docs/RUNBOOK_DEPLOY.md`.

## 3. Download de PDFs e boletos em produção

### Rotas e códigos de retorno

| Rota | Comportamento |
| :--- | :--- |
| `GET /api/publico/boleto/<token>/` | Busca `BoletoTemporarioPublico` pelo token único. Retorna 200 `application/pdf`; 404 HTML `Link inválido ou expirado` quando o token não existe; 410 HTML `Link expirado` quando passou de `expira_em` (o registro é removido e o arquivo em disco, se houver, é apagado); 404 texto `Arquivo do boleto não encontrado no servidor.` quando o registro existe, mas não há bytes em `conteudo_pdf` nem em `arquivo_pdf`. |
| `GET /api/publico/aviso-debito/<token>/` | Valida token assinado (`signing`, salt `condominio.publico.aviso_debito.v1`). Retorna 200 `application/pdf` gerado sob demanda; 410 HTML `Link expirado`; 400 HTML `Link inválido` para assinatura inválida/corrompida; 404 texto `Unidade não encontrada.`. |
| `GET /api/financeiro/inadimplencia/unidade/<id>/pdf/` e demais downloads do painel | Exigem autenticação JWT e permissão sobre a unidade/condomínio. Use-os para separar falha de geração de PDF de falha do link público. |

A validade padrão dos links é de 15 dias, controlada por `PUBLIC_PDF_LINK_EXPIRY_DAYS` (`VALIDADE_PADRAO_DIAS` em `backend/financeiro/whatsapp_services.py`).

### Onde o PDF do boleto é armazenado

`_usar_banco_serverless_para_pdf()` retorna verdadeiro quando:

- o alvo ativo do switcher local é `turso`; ou
- a variável `VERCEL` está definida; ou
- fora de execução de testes, existe `TURSO_DATABASE_URL` ou `TURSO_DB_URL`; ou
- `PUBLIC_PDF_STORAGE_MODE` está em `db`, `database` ou `turso`.

Nesses casos os bytes do PDF são gravados em `BoletoTemporarioPublico.conteudo_pdf` (BinaryField no banco). Caso contrário, são gravados em `arquivo_pdf` no disco local. Na Vercel o disco da função é efêmero: arquivos em disco não sobrevivem a novas invocações nem a redeploys. Em testes o Turso é ignorado de propósito e o armazenamento em disco é usado, conforme a regressão `test_storage_pdf_ignora_turso_em_testes_e_respeita_vercel`, em `backend/financeiro/tests.py`.

### Diagnóstico e correção

1. Reproduza o download com `curl` e observe status e content-type:

```bash
curl -sS -o /dev/null -w "status=%{http_code} tipo=%{content_type}\n" "https://SEU_DOMINIO/api/publico/boleto/$TOKEN_BOLETO/"
curl -sS -o /dev/null -w "status=%{http_code} tipo=%{content_type}\n" "https://SEU_DOMINIO/api/publico/aviso-debito/$TOKEN_AVISO/"
```

2. **HTTP 410 (expirado):** comportamento normal após a validade. Gere um novo link pelo fluxo de boletos/WhatsApp ou reenvie o boleto. Para limpar registros vencidos, existe o comando real `python manage.py limpar_boletos_expirados` (aceita `--dry-run` para apenas contar).
3. **HTTP 400 no aviso de débito (link inválido):** o token foi truncado, corrompido ou a `SECRET_KEY` foi rotacionada (a assinatura do aviso usa a `SECRET_KEY`). Gere um novo link. Tokens de boleto são aleatórios e ficam no banco, portanto não dependem da `SECRET_KEY`, mas também expiram.
4. **HTTP 404 `Arquivo do boleto não encontrado no servidor.`:** o registro existe, mas os bytes não estão disponíveis. Em produção, as causas típicas são:
   - PDF gerado antes de a migração `financeiro.0010_boletotemporariopublico_conteudo_pdf_and_more` estar aplicada (o registro antigo só tem `arquivo_pdf` em disco efêmero);
   - `PUBLIC_PDF_STORAGE_MODE` ou o ambiente não está fazendo o sistema usar o banco como esperado;
   - link apontando para outra instância/ambiente cujo banco não tem o mesmo registro.

   Confirme com `showmigrations financeiro` que `0009_boletotemporariopublico` e `0010_boletotemporariopublico_conteudo_pdf_and_more` estão aplicadas. Verifique nos logs da Vercel se o ambiente tem `VERCEL` e `TURSO_DATABASE_URL`/`TURSO_DB_URL` configurados. Gere novos links/PDFs (`POST /api/financeiro/boletos/preparar-links-whatsapp/` ou reenvio pelo painel) para que os novos registros nasçam com `conteudo_pdf`.
5. **Link aponta para o domínio errado ou inacessível:** `obter_base_url_publica` prioriza `PUBLIC_BASE_URL`, depois `Origin`/`Host` da requisição e, por fim, `FRONTEND_BASE_URL`. Defina `PUBLIC_BASE_URL` ou `FRONTEND_BASE_URL` com o domínio HTTPS público e garanta que ele está em `ALLOWED_HOSTS`/`CORS_ALLOWED_ORIGINS` quando aplicável.
6. **PDF autenticado funciona, público não:** isole entre token/validade/armazenamento. Se o autenticado falhar, verifique geração do PDF (`backend/financeiro/pdf_services.py`), permissões e logs da função. Se o público falhar com 404 de arquivo, foque em migração/armazenamento acima.
7. **Nada consta:** a emissão (`POST /api/financeiro/nada-consta/emitir/`) retorna 400 quando a unidade possui títulos pendentes em atraso; o download (`GET /api/financeiro/nada-consta/<id>/pdf/`) exige autenticação. Verifique se a baixa da cota foi concluída no período correto antes de tratar como falha de PDF.

## 4. Super Painel (`admin-painel`) fora de sincronia

### Como o painel é carregado

- `admin-painel/index.html` é um SPA estático que referencia `./config.js` (com `onerror="void 0"`), `./admin.css`, `./vendor/vue.global.prod.js` e `./vendor/axios.min.js`.
- `admin-painel/config.js` é ignorado pelo git; o template versionado é `admin-painel/config.example.js`, que define `window.__CONDOGESTAO_ADMIN_CONFIG__ = { API_URL: "/api" }`.
- `admin-painel/admin.css` é gerado pelo Tailwind a partir de `admin-painel/input.css` e `admin-painel/tailwind.config.cjs` (o `content` varre `./index.html`).
- `vercel.json` não publica o `admin-painel/`: os services são apenas `frontend` e `backend`, e `/admin/(.*)` vai para o backend (Django admin, quando habilitado). O Super Painel é servido separadamente (por exemplo, `admin-painel/run_admin.bat` em `http://localhost:5174/` ou hospedagem estática/própria, como o subcaminho `/super-admin/` sugerido no `README.md`).

### Sintomas e correção

| Sintoma | Causa provável | Correção |
| :--- | :--- | :--- |
| Estilos antigos ou faltando, botões sem estilo | `admin.css` não foi regerado após mudar `index.html`/`input.css` | A partir de `frontend/`, rode `npm run build:admin-css` e publique/commite o `admin.css` atualizado. O CI também reprova drift com `diff -u`. |
| Painel chama `http://127.0.0.1:8000/api` em produção | Ausência de `config.js` ou `API_URL` apontando para local; o fallback usa API local quando o host é `localhost`/`127.0.0.1` fora da porta 8000 ou `file:` | Crie `admin-painel/config.js` a partir de `config.example.js` com `API_URL` correto: `/api` quando o painel é servido no mesmo domínio com proxy para o backend, ou a URL completa da API. Não versione `config.js`. |
| Erros de CORS/401 no painel | `API_URL` aponta para domínio diferente sem origem permitida ou token salvo expirado | Ajuste `API_URL`, inclua a origem em `CORS_ALLOWED_ORIGINS` se necessário e limpe as chaves `admin_root_token` e `admin_root_user` do `localStorage` do navegador para refazer o login. |
| Mudança publicada no HTML não aparece | Cópia antiga em cache ou hospedagem estática não atualizada | Publique o conjunto completo (`index.html`, `admin.css`, `vendor/`, `config.js` gerado) e force recarga/limpeza de cache do host estático. |
| CI falha em `frontend/src/admin-painel.spec.js` | Template Vue inválido, script inline com erro de sintaxe, `confirm`/`alert`, `backdrop-blur-xs`, `label` sem `for`, ID duplicado ou menos de três `role="dialog"` | Corrija `admin-painel/index.html` conforme o `docs/RUNBOOK_CI_TESTES.md`. Rode `npm test` e, se mudar classes, regere `admin.css`. |

Fluxo rápido para atualizar o painel:

```powershell
# 1) CSS (a partir de frontend/)
cd frontend
npm run build:admin-css

# 2) Testes que também validam o HTML do admin-painel
npm test

# 3) config.js local (não versionado), se ainda não existir
# copie admin-painel/config.example.js para admin-painel/config.js e ajuste API_URL
```

Depois, publique a pasta `admin-painel` (ou o destino estático configurado) com `index.html`, `admin.css`, `vendor/` e o `config.js` gerado. Se o painel for aberto via servidor local, use `admin-painel/run_admin.bat` e acesse `http://localhost:5174/`.
