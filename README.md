# CondoGestão - Sistema Integrado de Gestão Condominial

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-blue.svg)](https://www.python.org/)
[![Django 5.2](https://img.shields.io/badge/Django-5.2-success.svg)](https://www.djangoproject.com/)
[![Django REST Framework](https://img.shields.io/badge/DRF-3.18-red.svg)](https://www.django-rest-framework.org/)
[![Vue.js 3](https://img.shields.io/badge/Vue.js-3.5-brightgreen.svg)](https://vuejs.org/)
[![Vite](https://img.shields.io/badge/Vite-6.2-purple.svg)](https://vitejs.dev/)
[![Tailwind CSS](https://img.shields.io/badge/TailwindCSS-3.4-38bdf8.svg)](https://tailwindcss.com/)
[![JWT Auth](https://img.shields.io/badge/JWT-SimpleJWT-orange.svg)](https://django-rest-framework-simplejwt.readthedocs.io/)

O **CondoGestão** é uma plataforma moderna e completa para administração de condomínios residenciais e comerciais. O sistema foi desenvolvido com arquitetura desacoplada, separando claramente as entidades de pessoas civis, usuários de acesso, unidades físicas, vínculos contratuais, mandatos de governança e funcionários operacionais.

Possui controle de acesso baseado em papéis (**RBAC**), isolamento seguro de dados por condomínio (multi-tenant lógico) e interface segregada entre administração predial, auto-serviço do morador e um **Super Painel Global** para gestão de alto nível.

---

## 💼 Módulo de Gestão de Prestação de Contas

O módulo substitui integralmente planilhas manuais de condomínio (baseado no caso real do **Condomínio Hortências III**, Fortaleza/CE), sanando as fragilidades de fórmulas e garantindo rastreabilidade histórica.

### 🏛️ As 6 Telas do Módulo:
1. **Dashboard Financeiro (`/prestacao`):**
   - Cards em tempo real: Total Receitas, Total Despesas, Saldo do Mês, Saldo Bancário Final.
   - Status do período atual (ABERTO, FECHADO, PUBLICADO).
   - Alertas preventivos: inadimplência/cotas pendentes e despesas sem comprovante.
   - Gráfico de evolução de receitas vs despesas.
2. **Configuração do Período (`/prestacao/periodos`):**
   - Espelho da aba `PROPRIEDADES` com validações de datas.
   - Parâmetros: valor da cota (R$ 380,00), vaga de estacionamento (R$ 100,00), saldos anteriores (CC, CDB, Porquinho Férias/13º).
   - Botão **"Gerar Cotas"** para criação em lote para as 52 unidades.
3. **Lançamento de Pagamentos (`/prestacao/pagamentos`):**
   - Espelho da aba `PAGAMENTOS` com tabela editável de 52 unidades.
   - Baixa em lote ("Marcar selecionadas como pagas").
   - Cálculo automático de juros e multa para pagamentos a maior ou fora do prazo.
   - Seção dedicada de **Receitas Extras** (aluguel de vagas, rendimento CDB, acordos).
4. **Gestão de Despesas (`/prestacao/despesas`):**
   - Categorização pré-definida de despesas Fixas e Variáveis.
   - Upload de comprovantes fiscais (PDF e imagem).
   - Filtros dinâmicos e cards totalizadores.
5. **Prestação de Contas Balancete (`/prestacao/relatorio`):**
   - Reprodução idêntica da aba `PRESTAÇÃO` da planilha.
   - Exportação para **PDF** oficial (ReportLab) e **Excel** (.xlsx multi-aba via OpenPyXL).
   - Observação automática da diferença de cotas:
     > *"A diferença entre o SALDO MÊS e o TOTAL DO SALDO BANCÁRIO é de X cota(s) referente ao mês de [MÊS] com vencimento em [DATA]"*
   - Assinatura digital do síndico (Nome, CPF e Data).
   - Ações de **Fechar Período** (gera snapshot congelado) e **Publicar**.
6. **Área do Morador (`/prestacao/morador`):**
   - Consulta de cotas pagas/pendentes da unidade do condômino.
   - Acesso e download das prestações de contas oficiais aprovadas e publicadas.

### ⚙️ Comando de Carga & Migração da Planilha:
Para carregar os dados reais da planilha do Condomínio Hortências III (52 casas + período 09/2026 100% conferido):
```bash
python manage.py migrar_prestacao_hortencias
```

### 🧪 Execução de Testes Automatizados:
- **Backend (Django Test, 101 testes na última verificação local):**
  ```bash
  cd backend
  python manage.py test core financeiro
  ```
- **Frontend (Vitest, 18 arquivos e 210 testes na última verificação local):**
  ```bash
  cd frontend
  npm test
  ```

Para reproduzir o CI completo, incluindo `DJANGO_TESTING=1`, checagem de deploy, OpenAPI, build e drift do `admin.css`, consulte [docs/RUNBOOK_CI_TESTES.md](docs/RUNBOOK_CI_TESTES.md).

---

## 📑 Sumário

- [Destaques e Funcionalidades](#-destaques-e-funcionalidades)
- [Estrutura do Repositório](#-estrutura-do-repositório)
- [Documentação Técnica](#-documentação-técnica)
- [Perfis de Acesso e Permissões](#-perfis-de-acesso-e-permissões)
- [Contas de Teste Pré-Configuradas](#-contas-de-teste-pré-configuradas)
- [Como Rodar Localmente (Desenvolvimento)](#-como-rodar-localmente-desenvolvimento)
  - [Método Rápido via Script (Windows)](#método-rápido-via-script-windows)
  - [Execução Manual Passo a Passo](#execução-manual-passo-a-passo)
- [Como Subir em Servidor de Produção (Linux / VPS)](#-como-subir-em-servidor-de-produção-linux--vps)
  - [1. Preparação do Servidor](#1-preparação-do-servidor-ubuntu--debian)
  - [2. Configuração do Banco de Dados PostgreSQL](#2-configuração-do-banco-de-dados-postgresql)
  - [3. Deploy do Backend (Django + Gunicorn)](#3-deploy-do-backend-django--gunicorn)
  - [4. Deploy do Frontend (Vue.js + Vite)](#4-deploy-do-frontend-vuejs--vite)
  - [5. Configuração do Nginx (Reverse Proxy + SPA)](#5-configuração-do-nginx-reverse-proxy--spa)
  - [6. Certificado SSL Gratuito com Let's Encrypt](#6-certificado-ssl-gratuito-com-lets-encrypt)
- [Deploy com Docker e Docker Compose](#-deploy-alternativo-com-docker-e-docker-compose)
- [Suíte de Testes Automatizados](#-suíte-de-testes-automatizados)
- [Licença](#-licença)

---

## 🚀 Destaques e Funcionalidades

- **Autenticação JWT Segura com Sessão Deslizante:** Tokens de acesso e refresh via `SimpleJWT` com sessão deslizante de 30 minutos (`SESSION_IDLE_MINUTES=30`), renovação automática por `X-Session-Access-Token` e sincronização entre abas no frontend.
- **Isolamento por Condomínio:** Headers customizados (`X-Condominio-Id`) e validação rigorosa no backend garantem que síndicos e funcionários acessem exclusivamente os dados do seu condomínio ativo.
- **Super Painel Global:** Interface autônoma e leve para o administrador geral cadastrar novos condomínios e gerenciar a base sem restrições.
- **Auto-Cadastro de Morador:** Fluxo de primeiro acesso na tela de login validando o CPF diretamente contra a base de moradores pré-cadastrada pela administração predial, com disparo automático de e-mail de confirmação.
- **Preparado para o Módulo Financeiro:** Unidades com validação de responsável legal/financeiro único e entidades prontas para cobranças, boletos e rateios.
- **Módulo de Prestação de Contas (100% Integrado):** Gestão orçamentária mensal com cálculo rigoroso de balancete, fechamento imutável com snapshots, conciliação com extrato bancário, observação automática da diferença de cotas, exportação em PDF corporativo e Excel multi-aba idêntico à planilha original, além de portal de transparência para o morador.
- **Máscaras, Padronização Monetária e Validações Dinâmicas:** Formatação amigável para CPF, CNPJ, Telefones e CEPs com validações preventivas contra duplicidade, além do componente padrão `CurrencyInput.vue` e helpers monetários em `frontend/src/utils/masks.js` aplicados a todos os campos `R$` (com `allowNegative` restrito aos saldos bancários do período).

---

## 📁 Estrutura do Repositório

```text
gestaoCondominio/
│
├── .github/
│   └── workflows/ci.yml                  # CI: check --deploy, migrações, OpenAPI, testes e drift do admin.css
│
├── backend/                              # API REST em Django 5.2 + DRF 3.18
│   ├── config/                           # Configurações globais
│   │   ├── settings.py                   # SQLite, Turso/libSQL, PostgreSQL, JWT, CORS, e-mail e segurança
│   │   ├── urls.py                       # Rotas raiz, health check, docs e downloads públicos
│   │   ├── db_switcher.py                # Alternância SQLite/Turso no painel local (nunca em produção)
│   │   ├── logging_utils.py              # Logging estruturado com redação de dados sensíveis
│   │   ├── wsgi.py
│   │   └── asgi.py
│   ├── core/                             # Domínio condominial, autenticação, cadastros, reservas e SMTP
│   │   ├── management/commands/          # seed_initial_data (carga de demonstração)
│   │   ├── migrations/                   # Migrações do core (inclui 0008_encrypt_smtp_passwords e 0009 de índices)
│   │   ├── views/                        # Pacote de views (substitui o antigo views.py)
│   │   │   ├── __init__.py               # Reexports e __all__ do pacote
│   │   │   ├── auth.py                   # Login, refresh, logout, auto-cadastro, recuperação de senha e /auth/me
│   │   │   ├── cadastros.py              # Condomínios, unidades, pessoas, vínculos e funcionários
│   │   │   ├── dashboard.py              # DashboardStatsView
│   │   │   ├── gestao_acesso.py          # Cargos, perfis, usuários e vínculos de usuário
│   │   │   ├── reservas.py               # Espaços comuns, bloqueios e reservas
│   │   │   └── smtp.py                   # ConfiguracaoSMTPViewSet (atual e testar)
│   │   ├── audit.py                      # Registro de auditoria desacoplado
│   │   ├── crypto.py                     # Criptografia Fernet das senhas SMTP (enc:v1:)
│   │   ├── db_admin_views.py             # Endpoints locais de troca SQLite/Turso (somente desenvolvimento)
│   │   ├── email_utils.py                # Conexão SMTP por condomínio, fallback global e anti-SSRF
│   │   ├── health_views.py               # GET /api/health/ com teste de banco
│   │   ├── integrations.py               # Hooks usados pelo core para acessar dados do financeiro
│   │   ├── models.py                     # Modelagem relacional do domínio condominial
│   │   ├── permissions.py                # Regras RBAC e resolução de condomínio
│   │   ├── serializers.py                # Serializadores DRF
│   │   ├── tests.py                      # 49 testes de API, segurança, auditoria e performance
│   │   └── urls.py                       # Endpoints REST do core
│   ├── financeiro/                       # Prestação de contas, inadimplência, cobrança, boletos e nada consta
│   │   ├── management/commands/          # limpar_boletos_expirados e migrar_prestacao_hortencias
│   │   ├── migrations/                   # Migrações do financeiro (0001 a 0017)
│   │   ├── services/                     # Serviços de prestação de contas
│   │   │   ├── __init__.py               # Reexports dos serviços
│   │   │   ├── calculos.py               # Totais de período e formatação de endereço
│   │   │   ├── periodo_lifecycle.py      # Fechamento de período e geração de cotas
│   │   │   ├── exportacao_excel.py       # Exportação Excel multi-aba
│   │   │   ├── exportacao_pdf.py         # Exportação PDF do balancete
│   │   │   └── email_prestacao.py        # Envio da prestação por e-mail aos condôminos
│   │   ├── cobranca/                     # Pacote de views de cobrança
│   │   │   ├── __init__.py               # Reexports do pacote
│   │   │   ├── inadimplencia_views.py    # Relatórios de inadimplência, PDFs e e-mails de cobrança
│   │   │   ├── boletos_views.py          # Destinatários, envio em lote, links WhatsApp e downloads públicos
│   │   │   ├── nada_consta_views.py      # Emissão e PDFs de Nada Consta
│   │   │   ├── baixa_views.py            # Baixa de cotas atrasadas (individual e em lote)
│   │   │   ├── config_views.py           # Parâmetros, acordos e histórico de cobranças
│   │   │   └── _shared.py                # Helpers comuns e snapshots de auditoria
│   │   ├── apps.py                       # FinanceiroConfig.ready() registra os hooks no core
│   │   ├── hooks.py                      # Adaptadores do financeiro para core.integrations
│   │   ├── boleto_services.py            # Regras de boletos e envio em lote
│   │   ├── cobranca_services.py          # Cálculo de encargos, extrato de inadimplência e baixas
│   │   ├── cobranca_views.py             # Fachada de compatibilidade de financeiro.cobranca
│   │   ├── email_services.py             # E-mails de cobrança com PDF
│   │   ├── exceptions.py                 # ConflitoEstadoFinanceiroError
│   │   ├── models.py                     # Modelos do financeiro
│   │   ├── pdf_services.py               # Geração dos PDFs de aviso de débito e nada consta
│   │   ├── serializers.py                # Serializadores do financeiro
│   │   ├── tests.py                      # 52 testes de cálculos, RBAC, cobrança e prestação
│   │   ├── urls.py                       # Rotas /api/financeiro/
│   │   ├── views.py                      # ViewSets de prestação de contas e dashboard financeiro
│   │   └── whatsapp_services.py          # Tokens públicos, armazenamento temporário de PDFs e limpeza
│   ├── .env.example                      # Exemplo de variáveis de ambiente do backend
│   ├── manage.py
│   ├── requirements.txt                  # Dependências Python fixadas
│   └── run_backend.bat                   # Atalho de execução local do backend no Windows
│
├── frontend/                             # Aplicação SPA em Vue.js 3.5 + Vite 6.2
│   ├── src/
│   │   ├── api/                          # Cliente Axios com interceptors JWT e módulos de API
│   │   ├── components/                   # Componentes reutilizáveis (boletos, reservas, UI incl. CurrencyInput.vue)
│   │   ├── composables/                  # Composables (ex.: useToast)
│   │   ├── config/                       # Configurações do frontend
│   │   ├── layouts/AppLayout.vue         # Layout principal responsivo com sidebar
│   │   ├── router/index.js               # Vue Router com Navigation Guards por perfil
│   │   ├── stores/auth.js                # Pinia Store com estado de autenticação e RBAC
│   │   ├── utils/                        # Máscaras/helpers monetários (masks.js), cálculos e sanitização
│   │   ├── views/                        # Telas da aplicação, incluindo prestação de contas
│   │   ├── admin-painel.spec.js          # Testes de integridade e WCAG do Super Painel
│   │   ├── App.vue
│   │   ├── main.js
│   │   └── style.css                     # Tailwind CSS v3
│   ├── .env.example                      # Configuração da URL da API
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   ├── vite.config.js
│   └── run_frontend.bat                  # Atalho de execução local do frontend no Windows
│
├── admin-painel/                         # Super Painel Global (SPA estático autônomo)
│   ├── index.html                        # Aplicação Vue 3 + Tailwind (acesso global de condomínios)
│   ├── input.css                         # Entrada do Tailwind com foco visível
│   ├── admin.css                         # CSS gerado por npm run build:admin-css (versionado)
│   ├── tailwind.config.cjs               # Configuração do Tailwind do painel
│   ├── config.example.js                 # Modelo de config.js (API_URL); config.js não é versionado
│   ├── vendor/                           # Cópias locais de Vue e Axios
│   └── run_admin.bat                     # Servidor local leve na porta 5174
│
├── docs/
│   ├── ARQUITETURA_BACKEND.md            # Mapa de core/views, financeiro/services, cobranca e hooks
│   ├── RUNBOOK_DEPLOY.md                 # Deploy Vercel + Turso, migrações, verificação e rollback
│   ├── RUNBOOK_CI_TESTES.md              # Reprodução do CI, comandos e diagnóstico de falhas
│   └── RUNBOOK_INCIDENTES.md             # Troubleshooting de SMTP, Turso, PDFs e admin-painel
│
├── .gitignore                            # Arquivos ignorados pelo controle de versão
├── .vercelignore                         # Arquivos fora do pacote de deploy da Vercel
├── vercel.json                           # Services e rewrites da Vercel
├── start.bat                             # Inicia Backend + Frontend + Super Painel juntos
├── start_dev.bat                         # Inicia Backend + Frontend + Super Painel juntos
├── PROJETO.md                            # Especificação do módulo de inadimplência e nada consta
├── README.md                             # Documentação do projeto
```

---

## 📚 Documentação Técnica

| Documento | Conteúdo |
| :--- | :--- |
| [`docs/ARQUITETURA_BACKEND.md`](docs/ARQUITETURA_BACKEND.md) | Mapa de `core/views`, `financeiro/services`, `financeiro/cobranca`, regra de hooks em `core/integrations.py` e onde adicionar novos endpoints, views e serviços. |
| [`docs/RUNBOOK_DEPLOY.md`](docs/RUNBOOK_DEPLOY.md) | Pré-requisitos e ordem segura de deploy na Vercel com Turso, migrações, verificação pós-deploy e rollback. |
| [`docs/RUNBOOK_CI_TESTES.md`](docs/RUNBOOK_CI_TESTES.md) | Reprodução local do CI, comandos de backend/frontend, drift do `admin.css` e diagnóstico de falhas. |
| [`docs/RUNBOOK_INCIDENTES.md`](docs/RUNBOOK_INCIDENTES.md) | Troubleshooting de SMTP/chave de criptografia, conexão Turso, downloads de PDF/boletos e Super Painel fora de sincronia. |

---

## 👥 Perfis de Acesso e Permissões

| Perfil | Acesso no CondoGestão | Responsabilidade |
| :--- | :--- | :--- |
| **Superadmin (Root)** | Acesso total e irrestrito | Cadastra novos condomínios via Super Painel Global e gerencia o sistema. |
| **Síndico** | Acesso completo ao seu condomínio | Gerencia unidades, moradores, funcionários, mandatos e usuários da sua unidade. |
| **Subsíndico** | Acesso total (exceto exclusões críticas) | Apoia na administração diária; bloqueado para exclusão permanente de usuários. |
| **Conselheiro** | Somente Leitura | Acompanha cadastros e relatórios para fiscalização, sem permissão de alteração. |
| **Condômino** | Área do Morador (`/meu-espaco`) | Visualiza apenas suas unidades vinculadas, dados cadastrais e comunicados. |
| **Funcionário** | Operacional Restrito | Consulta registros autorizados de portaria/zeladoria, sem acesso a dados sensíveis. |

---

## 🔑 Contas de Teste Pré-Configuradas

Ao executar a carga inicial (`python manage.py seed_initial_data`), as seguintes contas estarão disponíveis:

| Perfil | Usuário | Senha | Finalidade |
| :--- | :--- | :--- | :--- |
| **Síndico (Superadmin)** | `admin` | `admin123` | Acesso total ao CondoGestão e ao Super Painel |
| **Condômina** | `mariana` | `senha123` | Teste da Área do Morador |
| **Porteiro (Funcionário)** | `jose` | `senha123` | Teste da interface operacional restrita |

---

## 💻 Como Rodar Localmente (Desenvolvimento)

### Pré-requisitos
- **Python 3.12+** instalado ([python.org](https://www.python.org/)); o CI usa Python 3.12 e `backend/.python-version` indica `3.12`.
- **Node.js 20+** instalado ([nodejs.org](https://nodejs.org/)); o CI usa Node 22.
- **Git** instalado ([git-scm.com](https://git-scm.com/))

### Método Rápido via Script (Windows)

1. Clone o repositório:
   ```bash
   git clone https://github.com/luirton/gestaoCondominio.git
   cd gestaoCondominio
   ```
2. Dê um duplo clique no arquivo:
   ```bat
   start.bat
   ```
   *O script iniciará automaticamente o Backend na porta `8000`, o Frontend na porta `5173` e o Super Painel na porta `5174`.*

---

### Execução Manual Passo a Passo

#### 1. Backend (Django)
```bash
cd backend

# Crie o ambiente virtual
python -m venv venv

# Ative o ambiente virtual
# No Windows (PowerShell/CMD):
venv\Scripts\activate
# No Linux/Mac:
source venv/bin/activate

# Instale as dependências
pip install -r requirements.txt

# Crie o arquivo de configuração baseado no exemplo
copy .env.example .env    # Windows
# cp .env.example .env    # Linux/Mac
# Para desenvolvimento local, ajuste DJANGO_ENV=development e DEBUG=True no .env
# (o template usa o padrão seguro de produção). Defina SMTP_ENCRYPTION_KEY ou
# deixe a chave de desenvolvimento ser derivada de SECRET_KEY.

# Execute as migrações do banco de dados
python manage.py migrate

# Carregue os dados de teste (perfis, condomínio demo e usuários)
python manage.py seed_initial_data

# Inicie o servidor do backend
python manage.py runserver 127.0.0.1:8000
```
O backend estará acessível em: `http://127.0.0.1:8000/api/`

#### 2. Frontend (Vue.js)
Abra outro terminal:
```bash
cd frontend

# Instale as dependências do Node.js
npm install

# Inicie o servidor de desenvolvimento Vite
npm run dev
```
O frontend estará acessível em: `http://localhost:5173/`

#### 3. Super Painel Global
Abra um terceiro terminal:
```bash
cd admin-painel
python -m http.server 5174
```
O Super Painel estará acessível em: `http://localhost:5174/`

---

## ☁️ Deploy na Vercel com Turso

O arranjo de produção atual usa `vercel.json` (services `frontend` e `backend`) e o banco Turso (libSQL HTTP). O `vercel.json` não executa migrações: elas precisam ser aplicadas manualmente no Turso, e a `SMTP_ENCRYPTION_KEY` deve ser configurada antes de rodar `core.0008_encrypt_smtp_passwords`. O passo a passo completo, a ordem segura com migrações, os endpoints de verificação pós-deploy e o rollback estão em [`docs/RUNBOOK_DEPLOY.md`](docs/RUNBOOK_DEPLOY.md).

O guia abaixo continua válido para instalações alternativas em servidor Linux/VPS com PostgreSQL, Gunicorn, Nginx, Certbot e Docker.

---

## 🌐 Como Subir em Servidor de Produção (Linux / VPS)

Este guia cobre o deploy profissional em um servidor **Ubuntu 22.04 / 24.04 LTS** utilizando **PostgreSQL**, **Gunicorn**, **Nginx** e **Certbot (SSL)**.

### 1. Preparação do Servidor (Ubuntu / Debian)

Conecte-se ao seu servidor via SSH:
```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3-pip python3-venv python3-dev libpq-dev postgresql postgresql-contrib nginx curl git
```

Instale o **Node.js (versão 20 LTS)**:
```bash
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install -y nodejs
```

---

### 2. Configuração do Banco de Dados PostgreSQL

Acesse o prompt do PostgreSQL:
```bash
sudo -u postgres psql
```

Crie o banco de dados e o usuário da aplicação:
```sql
CREATE DATABASE condominio_db;
CREATE USER condominio_user WITH PASSWORD 'DefinaUmaSenhaForteAqui123!';
ALTER ROLE condominio_user SET client_encoding TO 'utf8';
ALTER ROLE condominio_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE condominio_user SET timezone TO 'America/Sao_Paulo';
GRANT ALL PRIVILEGES ON DATABASE condominio_db TO condominio_user;
\q
```

---

### 3. Deploy do Backend (Django + Gunicorn)

Clone o projeto no diretório `/var/www/`:
```bash
cd /var/www/
sudo git clone https://github.com/luirton/gestaoCondominio.git
sudo chown -R $USER:$USER /var/www/gestaoCondominio
cd /var/www/gestaoCondominio/backend
```

Configure o ambiente virtual e as dependências:
```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

Crie e configure o arquivo `.env` de produção:
```bash
nano .env
```
Preencha com suas configurações de produção:
```env
DEBUG=False
SECRET_KEY=gere-uma-chave-longa-e-aleatoria-aqui
ALLOWED_HOSTS=api.seudominio.com.br,seudominio.com.br,127.0.0.1

DB_ENGINE=postgresql
DB_NAME=condominio_db
DB_USER=condominio_user
DB_PASSWORD=DefinaUmaSenhaForteAqui123!
DB_HOST=127.0.0.1
DB_PORT=5432

# E-mail em produção (ex: Gmail ou SMTP corporativo)
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
DEFAULT_FROM_EMAIL=CondoGestão <notificacoes@seudominio.com.br>
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=seu-email@seudominio.com.br
EMAIL_HOST_PASSWORD=sua-senha-de-app

SESSION_IDLE_MINUTES=30
```

Execute as migrações e colete os arquivos estáticos:
```bash
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py seed_initial_data   # Ou python manage.py createsuperuser
```

#### Criar o Serviço Systemd para o Gunicorn
Crie o arquivo de serviço:
```bash
sudo nano /etc/systemd/system/condogestao.service
```

Cole o conteúdo abaixo (ajuste o usuário se necessário):
```ini
[Unit]
Description=Gunicorn daemon para CondoGestao Backend
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/var/www/gestaoCondominio/backend
ExecStart=/var/www/gestaoCondominio/backend/venv/bin/gunicorn \
          --access-logfile - \
          --workers 3 \
          --bind unix:/run/condogestao.sock \
          config.wsgi:application

[Install]
WantedBy=multi-user.target
```

Ajuste permissões, inicie e habilite o serviço:
```bash
sudo chown -R www-data:www-data /var/www/gestaoCondominio/backend
sudo systemctl start condogestao
sudo systemctl enable condogestao
sudo systemctl status condogestao
```

---

### 4. Deploy do Frontend (Vue.js + Vite)

Navegue até a pasta do frontend:
```bash
cd /var/www/gestaoCondominio/frontend
```

Crie o arquivo `.env.production`:
```bash
nano .env.production
```
Defina a URL de produção da sua API:
```env
VITE_API_URL=https://seudominio.com.br/api
```

Instale os pacotes e gere a compilação estática otimizada:
```bash
npm install
npm run build
```
Os arquivos otimizados serão gerados na pasta `/var/www/gestaoCondominio/frontend/dist/`.

---

### 5. Configuração do Nginx (Reverse Proxy + SPA)

Crie o arquivo de configuração do site no Nginx:
```bash
sudo nano /etc/nginx/sites-available/condogestao
```

Cole a configuração abaixo substituindo `seudominio.com.br` pelo seu domínio ou IP:
```nginx
server {
    listen 80;
    server_name seudominio.com.br www.seudominio.com.br;

    # Frontend Vue.js (SPA)
    location / {
        root /var/www/gestaoCondominio/frontend/dist;
        index index.html;
        try_files $uri $uri/ /index.html;
    }

    # Backend Django REST API
    location /api/ {
        include proxy_params;
        proxy_pass http://unix:/run/condogestao.sock;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Arquivos Estáticos do Django Admin / DRF
    location /static/ {
        alias /var/www/gestaoCondominio/backend/staticfiles/;
    }

    # Uploads de Mídia
    location /media/ {
        alias /var/www/gestaoCondominio/backend/media/;
    }

    # Super Painel Global (Opcional - via subcaminho /super-admin/)
    location /super-admin/ {
        alias /var/www/gestaoCondominio/admin-painel/;
        index index.html;
        try_files $uri $uri/ /super-admin/index.html;
    }

    # Configurações de segurança e tamanho de upload
    client_max_body_size 20M;
}
```

Ative o site e reinicie o Nginx:
```bash
sudo ln -s /etc/nginx/sites-available/condogestao /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

---

### 6. Certificado SSL Gratuito com Let's Encrypt

Para habilitar HTTPS gratuitamente com renovação automática:
```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d seudominio.com.br -d www.seudominio.com.br
```
O Certbot configurará automaticamente o redirecionamento HTTP para HTTPS e cuidará da renovação.

---

## 🐳 Deploy Alternativo com Docker e Docker Compose

Se preferir rodar toda a stack com contêineres Docker, crie um arquivo `docker-compose.yml` na raiz:

```yaml
version: '3.8'

services:
  db:
    image: postgres:15-alpine
    restart: always
    environment:
      POSTGRES_DB: condominio_db
      POSTGRES_USER: condominio_user
      POSTGRES_PASSWORD: senha_segura_aqui
    volumes:
      - postgres_data:/var/lib/postgresql/data

  backend:
    build: ./backend
    restart: always
    command: gunicorn --bind 0.0.0.0:8000 config.wsgi:application
    environment:
      - DEBUG=False
      - DB_ENGINE=postgresql
      - DB_NAME=condominio_db
      - DB_USER=condominio_user
      - DB_PASSWORD=senha_segura_aqui
      - DB_HOST=db
      - DB_PORT=5432
    depends_on:
      - db

  frontend:
    build: ./frontend
    restart: always
    ports:
      - "80:80"
    depends_on:
      - backend

volumes:
  postgres_data:
```

Execute para subir:
```bash
docker-compose up -d --build
```

---

## 🧪 Suíte de Testes Automatizados

O sistema conta com testes automatizados no backend (Django Test) e no frontend (Vitest), cobrindo regras financeiras, cobrança, autenticação, autorização por perfil, isolamento por condomínio, reservas, componentes e a integridade do Super Painel.

### Backend

```bash
cd backend
python manage.py test core financeiro --verbosity=2
```

Em CI e em reprodução local, use `DJANGO_TESTING=1`: força SQLite em memória e bloqueia qualquer acesso ao Turso. A suíte atual tem 101 testes (49 em `core/tests.py` e 52 em `financeiro/tests.py`). Exemplo de saída real da última execução local:

```text
Ran 101 tests in 73.065s

OK
```

### Frontend

```bash
cd frontend
npm test
```

O comando roda `vitest run`. Na última verificação local: 18 arquivos de teste aprovados e 210 testes aprovados, sem falhas esperadas. O arquivo `frontend/src/admin-painel.spec.js` valida também a compilação do template, a sintaxe do script inline e requisitos de acessibilidade do `admin-painel/index.html`.

### CI (GitHub Actions)

O workflow `.github/workflows/ci.yml` roda em push para `main` e `feature/**` e em pull requests para `main`:

- **Backend:** Python 3.12, `check --deploy --fail-level WARNING` com ambiente de produção simulado, `makemigrations --check --dry-run`, `spectacular --validate --fail-on-warn` e `manage.py test --verbosity=2` com `DJANGO_TESTING=1` e variáveis Turso inválidas.
- **Frontend:** Node 22, `npm ci`, `npm test`, `npm run build` e conferência de drift do `admin-painel/admin.css` gerando o CSS em `/tmp/admin.css` e comparando com `diff -u`.
- Ações fixadas: `actions/checkout@v7.0.1`, `actions/setup-python@v7.1.0`, `actions/setup-node@v7.2.0`.

Para reproduzir os comandos exatos, entender o drift do CSS e diagnosticar falhas (incluindo Turso em testes e WCAG do Super Painel), use [`docs/RUNBOOK_CI_TESTES.md`](docs/RUNBOOK_CI_TESTES.md).

---

## 📄 Licença

Este projeto é desenvolvido para fins de gestão condominial sob os termos de uso estabelecidos pela administração do condomínio.
