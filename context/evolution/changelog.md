# Changelog

## [MVP] — 2026-04-08

### Fase 3 — Dashboard React (Concluída)

**Added**
- `frontend/src/services/empresas.js` — client completo da API (busca CNPJ, listagem, dossiê, LMS scan, decisores)
- `frontend/src/components/Layout.jsx` — header + container base
- `frontend/src/components/LMSBadge.jsx` — badge colorido por LMS (7 plataformas)
- `frontend/src/components/BuscaCNPJ.jsx` — input com máscara e busca on-demand (AC 05)
- `frontend/src/components/FilterBar.jsx` — filtros por estado, CNAE e presença de LMS (AC 07)
- `frontend/src/components/EmpresaCard.jsx` — card de empresa com LMS badge na listagem
- `frontend/src/components/DecisorList.jsx` — lista de decisores + botão "Buscar no LinkedIn"
- `frontend/src/pages/HomePage.jsx` — busca por CNPJ + listagem paginada com filtros
- `frontend/src/pages/DossiePage.jsx` — Dossiê 360: empresa + LMS + decisores em tela única (AC 06)
- `frontend/src/App.jsx` atualizado com rotas `/` e `/empresa/:id`

**ACs atendidos nesta fase**
- AC 05 — Busca on-demand via BuscaCNPJ
- AC 06 — Dossiê 360 em tela única (DossiePage)
- AC 07 — Filtros de Mesh: estado, CNAE, com_lms (FilterBar)

---

## [0.1.0] — 2026-04-07

### Fase 1 — Setup de Ambiente + Modelagem do Banco (Concluída)

**Added**
- Projeto inicializado com Context Mesh
- `project-intent.md` com visão geral, ACs completos e roadmap de fases
- `decisions/001-tech-stack.md` — React (Vite) + Tailwind + FastAPI + SQL Server
- `database/001_create_tables.sql` — schema completo SQL Server
- `database/002_create_procedures.sql` — stored procedures
- `database/seed/001_seed_usuarios.sql` — seed de usuários
- `backend/` — Clean Architecture (core, domain, infrastructure, api), venv, requirements.txt
- `frontend/` — Vite + React + Tailwind + TanStack Query instalados e configurados

### Fase 2 — Engine de Mineração Python (Concluída)

**Added**
- `infrastructure/scrapers/cnpj_extractor.py` — BrasilAPI + fallback ReceitaWS (AC 01)
- `infrastructure/scrapers/lms_detector.py` — detecção em 3 níveis, 7 LMS (AC 03, AC 04)
- `infrastructure/scrapers/linkedin_mapper.py` — 4 abordagens em cascata com stealth (AC 02, AC 04, AC 14)
- Services: `firmografia_service`, `lms_service`, `linkedin_service`
- Repositories: `empresa_repository`, `decisor_repository`, `demo_repository`, `notificacao_repository`
- Routers FastAPI: `empresas`, `lms`, `decisores`
- `decisions/002 a 005` atualizadas com Outcomes reais
- Features MVP (`intent/feature-*.md`) marcadas como **Completed**
- Padrões: `knowledge/patterns/data-mesh.md`, `clean-architecture.md`, `modularity-ai-first.md`
- Features Fase 5 documentadas: rastreabilidade, timeline, notificações

---

### Trabalhos Futuros (Fase 4 e 5)
- Fase 4 — Migração e Deploy no Servidor Porta80
- Fase 5 — Rastreabilidade de Demos, Timeline de Relacionamento, Sistema de Notificações

---
*Last Updated: 2026-04-08*
