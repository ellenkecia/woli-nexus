# AGENTS.md — Woli Nexus

## Setup Commands
- Install (backend): `pip install -r requirements.txt`
- Install (frontend): `npm install`
- Dev (backend): `uvicorn app.main:app --reload`
- Dev (frontend): `npm run dev`
- Test (backend): `pytest`
- Test (frontend): `npm test`
- Build (frontend): `npm run build`

## Variáveis de Ambiente
Copiar `.env.example` para `.env` e configurar:
- `DATABASE_URL` — string de conexão SQL Server (local ou Porta80)
- `ODBC_DRIVER` — driver ODBC instalado (ex: `ODBC Driver 17 for SQL Server`)

> A troca entre ambiente local e Porta80 deve ser feita APENAS via `.env`, sem refatoração de código (AC 09).

## Code Style
- **Backend (Python):** PEP 8, type hints obrigatórios, async/await para I/O
- **Frontend (React):** Functional components + hooks, Tailwind para estilos
- Seguir padrões de `@context/knowledge/patterns/`
- Repository Pattern obrigatório para toda interação com banco de dados
- Nenhum dado sensível hardcoded — sempre via `.env`

## Context Files to Load

Antes de iniciar qualquer tarefa, carregar:
- `@context/.context-mesh-framework.md` (sempre — regras do framework)
- `@context/intent/project-intent.md` (sempre)
- `@context/intent/feature-[nome].md` (feature em trabalho)
- `@context/decisions/[nnn]-[nome].md` (decisions relevantes à tarefa)
- `@context/knowledge/patterns/*.md` (padrões a seguir)

## Project Structure
```
woli-nexus/
├── AGENTS.md
├── context/
│   ├── .context-mesh-framework.md
│   ├── intent/
│   │   ├── project-intent.md
│   │   ├── feature-mineracao-firmografia.md
│   │   ├── feature-lms-detection.md
│   │   ├── feature-linkedin-lead-mapper.md
│   │   ├── feature-dossie-360.md
│   │   ├── feature-rastreabilidade-demonstracoes.md
│   │   ├── feature-timeline-relacionamento.md
│   │   └── feature-sistema-notificacoes.md
│   ├── decisions/
│   │   ├── 001-tech-stack.md
│   │   ├── 002-mineracao-firmografia.md
│   │   ├── 003-lms-detection.md
│   │   ├── 004-linkedin-lead-mapper.md
│   │   ├── 005-dossie-360.md
│   │   ├── 006-rastreabilidade-demonstracoes.md
│   │   ├── 007-timeline-relacionamento.md
│   │   └── 008-sistema-notificacoes.md
│   ├── knowledge/
│   │   ├── patterns/
│   │   │   ├── data-mesh.md
│   │   │   ├── clean-architecture.md
│   │   │   └── modularity-ai-first.md
│   │   └── anti-patterns/
│   ├── agents/
│   └── evolution/
│       └── changelog.md
├── backend/          (Python / FastAPI)
└── frontend/         (React / Vite / Tailwind)
```

## AI Agent Rules

### Always
- Carregar context antes de implementar
- Seguir decisões de `@context/decisions/`
- Usar padrões de `@context/knowledge/patterns/`
- Usar Repository Pattern para toda interação com SQL Server
- Usar `.env` para configurações de ambiente
- Seguir o ciclo **Plan → Approve → Execute** antes de implementar
- Atualizar context após implementação

### Never
- Ignorar decisões documentadas em `decisions/`
- Usar anti-patterns de `@context/knowledge/anti-patterns/`
- Hardcodar strings de conexão ou credenciais
- Armazenar dados além do necessário para contato profissional B2B (LGPD)
- Implementar sem aprovação prévia do usuário

### After Implementation (Crítico)
Após qualquer entrega, o agente DEVE:
- [ ] Marcar feature como `Completed` no arquivo `intent/feature-[nome].md`
- [ ] Adicionar outcomes ao arquivo de decision correspondente
- [ ] Atualizar `evolution/changelog.md`
- [ ] Criar `knowledge/patterns/` ou `knowledge/anti-patterns/` se insights significativos foram obtidos

## Definition of Done (Fase Build)

Antes de concluir qualquer implementação:
- [ ] ADR (Decision file) existia ANTES da implementação
- [ ] Código segue padrões de `@context/knowledge/patterns/`
- [ ] Repository Pattern utilizado para acesso ao banco
- [ ] Variáveis de ambiente usadas para configuração
- [ ] Testes passando
- [ ] Context Mesh atualizado (intent, decision, changelog)
- [ ] Critérios de Aceitação da feature atendidos

---

**Note**: Padrões ativos: Data Mesh, Clean Architecture, Modularity & AI First.
Ver detalhes em `context/knowledge/patterns/`.
