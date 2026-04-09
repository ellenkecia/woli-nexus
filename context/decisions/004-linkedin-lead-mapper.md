# Decision: LinkedIn Lead Mapper — Abordagem Técnica

## Context
Implementando a feature de LinkedIn Lead Mapper para o Woli Nexus. Necessidade de identificar e mapear decisores estratégicos (RH, DHO, T&D) nas empresas-alvo através do LinkedIn, respeitando LGPD e evitando bloqueios.

## Decision
- **Engine:** Python com Playwright para automação de browser com comportamento humano
- **Stealth:** Delays randômicos, rotação de User-Agent, simulação de movimentos de mouse e padrões de digitação humana
- **Filtros de cargo:** Palavras-chave obrigatórias: "RH", "DHO", "Treinamento", "T&D", "Desenvolvimento Humano"
- **LGPD:** Armazenar apenas dados profissionais públicos (nome, cargo, empresa, perfil URL) com log de acesso
- **Persistência:** Repository Pattern com SQL Server, vinculado à empresa já cadastrada

## Rationale
Python é a melhor escolha para scraping e possui máxima compatibilidade com IA, permitindo evoluir o mapeamento com análise de perfis via NLP futuramente. O comportamento "human-like" é crítico para sustentabilidade do scraper a longo prazo.

## Alternatives Considered
- **.NET (C#)** — Descartado por menor eficiência em scraping e menor compatibilidade com IA
- **LinkedIn API oficial** — Avaliada, mas com restrições severas para uso comercial de scraping de perfis

## Outcomes
- Implementado `linkedin_mapper.py` com 4 abordagens em cascata: Google Custom Search API → DuckDuckGo HTML → Bing → LinkedIn direto (Playwright)
- Filtro de cargo aplicado em todas as abordagens via `_keyword_no_cargo()` (AC 02 atendido)
- Stealth: delays randômicos (1.5–7s), rotação de User-Agent, viewport aleatório (AC 04 atendido)
- Log LGPD de acesso registrado via `usuario_id` em todos os endpoints (AC 14 atendido)
- Google CSE configurável via `.env` (GOOGLE_API_KEY + GOOGLE_CX) — 100 buscas/dia grátis

## Related
- [Project Intent](../intent/project-intent.md)
- [Feature: LinkedIn Lead Mapper](../intent/feature-linkedin-lead-mapper.md)
- [Decision: Tech Stack](001-tech-stack.md)

## Status
- **Created**: 2026-04-07 (Phase: Intent)
- **Updated**: 2026-04-08 (Phase: Learn)
- **Status**: Completed
