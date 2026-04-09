# Woli Nexus — Inteligência Comercial B2B

Plataforma interna da Woli para prospecção, enriquecimento e gestão de oportunidades comerciais. Consolida dados de firmografia, detecção de LMS, mapeamento de decisores e análise de IA em um único ambiente operacional para o time de vendas.

---

## Contexto de Desenvolvimento — IA First com Context Mesh

Este projeto foi desenvolvido com a metodologia **Context Mesh**, uma abordagem IA First onde o assistente de IA (Claude Code) opera com contexto estruturado e persistente do produto, da arquitetura e das decisões de negócio.

A lógica central do Context Mesh é: antes de escrever qualquer linha de código, o assistente recebe o contexto completo do que já existe — intenção de produto, padrões técnicos, decisões passadas e restrições — e passa a agir como um membro do time que conhece o projeto desde o início. Isso elimina o retrabalho de "re-explicar" o projeto a cada sessão e garante consistência entre funcionalidades.

Na prática:

- Arquivos em `/context/` documentam intenção de produto, padrões de código, decisões de arquitetura e base de conhecimento do domínio
- `AGENTS.md` define como o assistente deve se comportar, o que verificar antes de alterar código, e o "definition of done" de cada tarefa
- Memória persistente (`memory/`) registra aprendizados entre sessões — preferências do time, decisões que não ficam no código, erros já cometidos

O resultado é desenvolvimento contínuo com alta velocidade e baixo drift — o assistente não toma decisões genéricas, toma decisões baseadas no contexto específico do Woli Nexus.

---

## Visão Geral

```
woli-nexus/
├── backend/        Python 3.12 + FastAPI
├── frontend/       React 18 + Vite + Tailwind CSS
├── database/       Migrations SQL Server (006 arquivos)
└── context/        Base de conhecimento do projeto (Context Mesh)
```

---

## Funcionalidades

| Módulo | Descrição |
|---|---|
| **Firmografia** | Busca CNPJ na Receita Federal via BrasilAPI, salva dados cadastrais completos, descobre website automaticamente via Google Custom Search |
| **Detecção de LMS** | Scan em 4 níveis: plataformas hospedadas (`uni{slug}.woli.com.br`, `grupo{slug}.woli.com.br`), subdomínios, análise de HTML/headers, Playwright para JS pesado |
| **Mapeamento de Decisores** | Busca perfis LinkedIn de RH, T&D, DHO e C-Level da empresa |
| **Menções na Web** | Pesquisa notícias, Instagram, LinkedIn e menções de LMS/EAD via Google CSE + DuckDuckGo |
| **Prospecção Manual** | Importação em lote de até 50 CNPJs com enriquecimento automático |
| **Prospecção Automática** | GPT sugere empresas reais por filtros (CNAE, UF, porte, capital) → valida CNPJ na RF → salva e enriquece em paralelo |
| **Análise IA** | IA gera score de oportunidade (0–100), classifica Alta/Média/Baixa, justifica com pontos positivos, riscos e próximos passos comerciais |
| **Dossiê 360** | Perfil completo da empresa: firmografia + LMS + decisores + histórico de demos + análise IA |
| **Dashboard** | Resumo de empresas por oportunidade IA, LMS detectado e score médio — cada card filtra a lista |
| **Demo Links** | Gera URLs assinadas para demonstração do produto com rastreamento de acesso por módulo |
| **Conformidade LGPD** | Auditoria de acesso a dados sensíveis com log de usuário, tipo de dado e ação |

---

## Stack Técnica

### Backend

| Tecnologia | Versão | Uso |
|---|---|---|
| Python | 3.12 | Runtime |
| FastAPI | 0.115 | Framework web async |
| pyodbc | 5.2 | Driver SQL Server |
| Pydantic | 2.10 | Validação de dados e settings |
| httpx | 0.28 | Cliente HTTP async |
| BeautifulSoup4 | 4.12 | Parsing HTML |
| Playwright | 1.49 | Fallback JS para detecção de LMS |
| cloudscraper | 1.2 | Bypass de proteções anti-bot |

### Frontend

| Tecnologia | Versão | Uso |
|---|---|---|
| React | 18.3 | UI |
| Vite | 6.0 | Build/dev server |
| Tailwind CSS | 3.4 | Estilização |
| TanStack Query | 5.64 | Cache e sincronização de dados |
| React Router | 7.1 | Navegação SPA |
| Axios | 1.7 | Cliente HTTP |

### Banco de Dados

- **SQL Server** (local com Windows Auth ou remoto com usuário/senha)
- Toda lógica de acesso via Stored Procedures — sem SQL inline nos serviços
- Padrão: `CREATE OR ALTER PROCEDURE sp_NomeAção`

---

## APIs Externas

| API | Uso | Plano/Custo |
|---|---|---|
| **BrasilAPI** | Consulta de CNPJ na Receita Federal | Gratuito, sem chave |
| **Google Custom Search** | Descoberta de website da empresa; busca de menções | 100 req/dia grátis — `GOOGLE_API_KEY` + `GOOGLE_CX` |
| **OpenAI (GPT-4o-mini)** | Prospecção automática (sugestão de empresas) + análise comercial IA | Pago — `OPENAI_API_KEY` |
| **Groq (Llama 3.3 70B)** | Análise comercial IA (fallback gratuito) | 14.400 req/dia grátis — `GROQ_API_KEY` |
| **Google Gemini** | Análise comercial IA (segundo fallback gratuito) | 1.500 req/dia grátis — `GEMINI_API_KEY` |
| **Anthropic Claude** | Análise comercial IA (fallback pago, maior qualidade) | Pago — `ANTHROPIC_API_KEY` |
| **LinkedIn** | Mapeamento de decisores (scraping) | Sem chave — scraping público |
| **DuckDuckGo / Bing** | Busca de menções complementar | Sem chave |

> **Prioridade de IA para análise**: OpenAI → Groq → Gemini → Claude. Usa o primeiro com chave configurada.

---

## Estrutura do Banco de Dados

### Tabelas Principais

| Tabela | Descrição |
|---|---|
| `empresas` | Cadastro completo: CNPJ, firmografia, website, `ia_score`, `ia_oportunidade` |
| `empresas_lms` | Histórico de scans LMS por empresa |
| `empresas_analise_ia` | Parecer completo da IA: score, justificativa, serviços recomendados, próximos passos |
| `decisores` | Contatos LinkedIn mapeados por empresa |
| `demo_links` | URLs assinadas para demos de produto |
| `demo_acessos` | Log de acesso às demos (IP, timestamp, módulos vistos) |
| `notificacoes` | Notificações internas do time comercial |
| `auditoria_acesso` | Log LGPD de acesso a dados sensíveis |
| `prospeccao_config` | Configurações globais: enriquecimento + automação |
| `prospeccao_filtros` | Filtros salvos para prospecção automática |
| `prospeccao_execucoes` | Histórico de execuções automáticas |
| `prospeccao_execucao_log` | Logs linha a linha de cada execução |

### Migrations

```
database/
├── 001_create_tables.sql           Esquema principal
├── 002_create_procedures.sql       Stored Procedures core (CRUD, dossiê, demo, LGPD)
├── 003_prospeccao_automatica.sql   Tabelas e SPs de prospecção automática
├── 004_auto_prospeccao_gpt.sql     Ajustes para integração GPT
├── 005_analise_ia.sql              Tabela de pareceres IA + filtros na listagem
└── 006_dashboard.sql               SP de agregados para o dashboard
```

---

## Arquitetura Backend

```
app/
├── main.py                         Inicialização FastAPI, CORS, registro de routers
├── core/
│   ├── config.py                   Settings via pydantic-settings (.env)
│   └── database.py                 Gerenciamento de conexão pyodbc
│
├── api/routers/
│   ├── empresas.py                 GET/PATCH/POST /empresas/*
│   ├── lms.py                      POST /empresas/{id}/lms/scan|mencoes
│   ├── decisores.py                POST/GET /empresas/{id}/decisores/*
│   ├── prospeccao.py               POST /prospeccao/importar|importar-lote
│   └── auto_prospeccao.py          GET/POST /auto-prospeccao/config|filtros|executar|status
│
├── domain/services/
│   ├── firmografia_service.py      Enriquecimento de firmografia + website
│   ├── lms_service.py              Orquestra scan LMS + classificação comercial
│   ├── enriquecimento_service.py   Enriquecimento paralelo (LMS + decisores + IA)
│   ├── analise_ia_service.py       Orquestra análise IA
│   ├── prospeccao_service.py       Importação manual (unitária e lote)
│   └── auto_prospeccao_service.py  Prospecção automática via GPT
│
├── infrastructure/
│   ├── repositories/               Acesso a dados via Stored Procedures
│   ├── scrapers/                   Integrações externas (CNPJ, LMS, LinkedIn, GPT)
│   └── ai/                         Providers de IA (multi-provider com fallback)
```

### Padrão de Enriquecimento

Toda empresa importada — seja via busca manual por CNPJ ou pela prospecção automática — passa pelo mesmo `EnriquecimentoService`. As configurações em `prospeccao_config` são globais e controlam o que é executado:

```
Importação (qualquer origem)
  └─> Firmografia (BrasilAPI + website finder)
        └─> EnriquecimentoService [paralelo via asyncio.gather]
              ├─> LMS scan (4 níveis)
              ├─> Decisores LinkedIn
              └─> Análise IA → persiste score + parecer no banco
```

---

## API — Endpoints Principais

```
GET    /empresas/dashboard                     Agregados para o dashboard
GET    /empresas                               Listagem com filtros (estado, CNAE, LMS, oportunidade IA)
GET    /empresas/{cnpj}                        Busca/importa empresa pelo CNPJ
GET    /empresas/{id}/dossie                   Dossiê 360 completo
POST   /empresas/{id}/lms/scan                 Scan LMS manual
POST   /empresas/{id}/lms/mencoes              Busca menções na web
POST   /empresas/{id}/decisores/buscar         Mapeamento LinkedIn
POST   /empresas/{id}/analise-ia               Gera/regera análise IA

POST   /prospeccao/importar                    Importa CNPJ único
POST   /prospeccao/importar-lote               Importa até 50 CNPJs

GET    /auto-prospeccao/config                 Configurações globais
POST   /auto-prospeccao/config                 Salva configurações
GET    /auto-prospeccao/filtros                Lista filtros de busca
POST   /auto-prospeccao/filtros                Cria/atualiza filtro
DELETE /auto-prospeccao/filtros/{id}           Remove filtro
POST   /auto-prospeccao/executar               Dispara execução automática
GET    /auto-prospeccao/status                 Status da execução em andamento

GET    /health                                 Health check + conectividade DB
```

---

## Configuração

### Variáveis de Ambiente

**Backend** — `backend/.env`:

```env
# Banco de dados
DB_SERVER=localhost
DB_NAME=WoliNexus
DB_TRUSTED_CONNECTION=true        # false para usar usuário/senha
DB_USER=
DB_PASSWORD=
ODBC_DRIVER=ODBC Driver 17 for SQL Server

# Google
GOOGLE_API_KEY=                   # console.cloud.google.com
GOOGLE_CX=                        # programmablesearchengine.google.com

# IA — pelo menos uma deve estar preenchida
OPENAI_API_KEY=                   # platform.openai.com
GROQ_API_KEY=                     # console.groq.com (gratuito)
GEMINI_API_KEY=                   # aistudio.google.com (gratuito)
ANTHROPIC_API_KEY=                # console.anthropic.com
```

**Frontend** — `frontend/.env`:

```env
VITE_API_URL=http://localhost:8000
```

---

## Como Rodar

### Pré-requisitos

- Python 3.12+
- Node.js 18+
- SQL Server (local ou remoto) com ODBC Driver 17
- Pelo menos uma chave de IA configurada

### Banco de Dados

Execute as migrations em ordem no SQL Server Management Studio ou via `sqlcmd`:

```bash
sqlcmd -S localhost -d WoliNexus -E -i database/001_create_tables.sql
sqlcmd -S localhost -d WoliNexus -E -i database/002_create_procedures.sql
sqlcmd -S localhost -d WoliNexus -E -i database/003_prospeccao_automatica.sql
sqlcmd -S localhost -d WoliNexus -E -i database/004_auto_prospeccao_gpt.sql
sqlcmd -S localhost -d WoliNexus -E -i database/005_analise_ia.sql
sqlcmd -S localhost -d WoliNexus -E -i database/006_dashboard.sql
```

### Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
playwright install chromium  # Para detecção de LMS com JS
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Ou use o `start.bat` na raiz do projeto para subir tudo de uma vez.

---

## Páginas do Frontend

| Rota | Página | Descrição |
|---|---|---|
| `/` | Empresas | Dashboard de métricas + lista filtrada de empresas |
| `/empresa/:id` | Dossiê | Perfil 360: firmografia, LMS, decisores, menções, análise IA |
| `/prospeccao` | Importação | Importação em lote por CNPJ |
| `/auto-prospeccao` | Prospecção Auto | Filtros GPT, histórico e log de execução |
| `/configuracoes` | Configurações | Enriquecimento global (LMS, decisores, IA) + parâmetros de automação |

---

## Detecção de LMS — Como Funciona

O scanner opera em 4 níveis, do mais rápido ao mais pesado:

| Nível | Estratégia | Exemplo |
|---|---|---|
| **0 — Hospedagem** | Testa slugs derivados do nome da empresa em plataformas conhecidas | `unizema.woli.com.br`, `grupozema.woli.com.br` |
| **1 — Subdomínios** | Verifica subdomínios específicos de cada LMS + genéricos | `moodle.empresa.com.br`, `ead.empresa.com.br` |
| **2 — HTML/Headers** | Analisa o site principal buscando keywords e assinaturas HTTP | `MoodleSession`, `woli.com.br` no HTML |
| **3 — Playwright** | Renderiza o site com Chromium headless para JS pesado | SPAs que carregam LMS via JavaScript |

Regra de confiança: **pelo menos 1 keyword de HTML é obrigatória** para declarar um LMS. Match de URL ou subdomain sozinho não é suficiente.

---

## Análise IA — Campos Gerados

Para cada empresa analisada, a IA produz:

| Campo | Tipo | Descrição |
|---|---|---|
| `score` | 0–100 | Score de oportunidade para a Woli |
| `oportunidade_woli` | Alta / Média / Baixa | Classificação consolidada |
| `resumo` | texto | Descrição do negócio em 2–3 frases |
| `ramo` | texto | Setor de atuação |
| `tipo_oportunidade` | texto | Novo Cliente / Expansão / Upsell / Reativação |
| `justificativa` | texto longo | Análise comercial detalhada |
| `servicos_recomendados` | lista | Produtos Woli mais relevantes para o perfil |
| `pontos_positivos` | lista | Indicadores favoráveis à venda |
| `pontos_atencao` | lista | Riscos ou obstáculos |
| `proximos_passos` | lista | Ações concretas para o comercial |
| `decisores_chave` | lista | Perfis prioritários para abordagem |

Empresas com score abaixo do limiar configurado ficam sinalizadas para revisão — nunca são descartadas.
