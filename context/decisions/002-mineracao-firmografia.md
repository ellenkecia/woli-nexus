# Decision: Mineração de Firmografia — Abordagem Técnica

## Context
Implementando a feature de Mineração de Firmografia para o Woli Nexus. Necessidade de capturar dados de CNPJ, Razão Social, CNAE, endereço e geolocalização de empresas-alvo de forma automatizada e confiável.

## Decision
- **Fonte primária:** APIs públicas da Receita Federal / bases CNPJ públicas para dados cadastrais
- **Geolocalização:** Google Maps para enriquecimento de endereço e localização
- **Engine:** Python com bibliotecas de scraping (Playwright/Selenium + BeautifulSoup)
- **Persistência:** Repository Pattern com SQL Server (sem duplicidade por CNPJ)
- **Portabilidade:** Configuração 100% via variáveis de ambiente (.env)

## Rationale
Python é a melhor escolha para scraping e possui máxima compatibilidade com o ecossistema de IA, permitindo enriquecimento futuro dos dados com modelos de linguagem. A abordagem com Repository Pattern garante portabilidade entre ambiente local e Porta80.

## Alternatives Considered
- **.NET (C#)** — Descartado por menor eficiência em scraping e menor compatibilidade com IA

## Outcomes
- Implementado `cnpj_extractor.py` com BrasilAPI como fonte primária e ReceitaWS como fallback
- Repository Pattern implementado em `infrastructure/repositories/empresa_repository.py`
- Deduplicação por CNPJ garantida no nível do banco (constraint UNIQUE) e no service
- Configuração 100% via `.env` — portabilidade para Porta80 sem refatoração (AC 09 atendido)
- API REST: `GET /empresas/{cnpj}` (busca/cria) e `GET /empresas` (lista com filtros)

## Related
- [Project Intent](../intent/project-intent.md)
- [Feature: Mineração de Firmografia](../intent/feature-mineracao-firmografia.md)
- [Decision: Tech Stack](001-tech-stack.md)

## Status
- **Created**: 2026-04-07 (Phase: Intent)
- **Updated**: 2026-04-08 (Phase: Learn)
- **Status**: Completed
