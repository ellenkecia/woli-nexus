# Feature: LinkedIn Lead Mapper

## What
Módulo de scraping do LinkedIn que identifica e mapeia decisores estratégicos nas empresas-alvo. Foca em profissionais com cargos relacionados a RH, DHO, Treinamento & Desenvolvimento (T&D) e Desenvolvimento Humano, retornando nome, cargo, perfil e empresa.

## Why
Chegar ao decisor certo é crítico para o ciclo de vendas B2B. O LinkedIn Lead Mapper elimina horas de pesquisa manual, entregando diretamente os contatos com poder de decisão sobre investimentos em Educação Corporativa.

## Acceptance Criteria
- **AC 02:** A busca deve retornar perfis que contenham pelo menos uma das palavras-chave obrigatórias no cargo: "RH", "DHO", "Treinamento", "T&D" ou "Desenvolvimento Humano".
- **AC 04:** O scraper deve realizar buscas sequenciais sem sofrer bloqueios de IP (stealth e delays randômicos).
- **AC 14:** Dados de pessoas físicas (LinkedIn) devem ser armazenados exclusivamente para fins de contato profissional B2B, com logs de quem acessou a informação e quando.

## Related
- [Project Intent](project-intent.md)
- [Decision: LinkedIn Lead Mapper](../decisions/004-linkedin-lead-mapper.md)
- [Decision: Tech Stack](../decisions/001-tech-stack.md)

## Status
- **Created**: 2026-04-07 (Phase: Intent)
- **Updated**: 2026-04-08 (Phase: Build)
- **Status**: Completed
