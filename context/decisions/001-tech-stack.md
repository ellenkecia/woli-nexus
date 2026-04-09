# Decision: Tech Stack

## Context
Iniciando projeto web app Woli Nexus — plataforma B2B de Inteligência Comercial. Necessidade de escolher tecnologias que suportem scraping intensivo, processamento assíncrono, interface moderna e integração com o ambiente de infraestrutura da Woli (Porta80).

## Decision
- **Frontend:** React (Vite) + Tailwind CSS — SPA rápida e moderna
- **Backend:** Python (FastAPI) — API de alta performance com suporte assíncrono
- **Banco de Dados:** SQL Server (MSSQL) — persistência e integridade referencial
- **Conexão DB:** SQLAlchemy ou PyODBC com ODBC Driver for SQL Server
- **Infraestrutura:**
  - Fase de desenvolvimento: ambiente local (estação de trabalho Woli)
  - Fase de produção: servidor dedicado Porta80

## Rationale
- **Python:** Melhor desempenho para scraping e máxima compatibilidade com bibliotecas de IA (LangChain, Playwright, BeautifulSoup, etc.)
- **React:** A equipe da Woli já possui expertise no framework, reduzindo curva de aprendizado
- **Tailwind CSS:** Framework CSS moderno com alta produtividade no desenvolvimento de interfaces
- **SQL Server:** Já faz parte do ambiente tecnológico da Woli, facilitando integração e suporte
- **FastAPI:** Framework Python assíncrono de alta performance, ideal para APIs com operações de I/O intensivas (scraping)

## Alternatives Considered
- **.NET (C#)** — Descartado por ser menos eficiente para scraping e menor compatibilidade com o ecossistema de IA/Python

## Outcomes
*A ser atualizado após implementação na Fase: Learn*

## Related
- [Project Intent](../intent/project-intent.md)

## Status
- **Created**: 2026-04-07 (Phase: Intent)
- **Status**: Accepted
