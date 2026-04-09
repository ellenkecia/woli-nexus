# Feature: Mineração de Firmografia

## What
Captura automatizada de dados cadastrais e firmográficos de empresas a partir de fontes públicas. Inclui CNPJ, Razão Social, CNAE, endereço e localização via Google Maps, enriquecendo o perfil da empresa-alvo para qualificação comercial.

## Why
O time comercial precisa de dados confiáveis e atualizados sobre empresas-alvo antes de qualquer abordagem. A mineração automática elimina o trabalho manual de pesquisa, aumentando a produtividade e a precisão na qualificação de leads.

## Acceptance Criteria
- **AC 01:** Retornar dados de CNPJ, Razão Social, CNAE e Endereço com 95% de precisão em relação às bases públicas consultadas.
- **AC 08:** Todo lead minerado deve ser salvo automaticamente no SQL Server com ID único, evitando duplicidade para o mesmo CNPJ.
- **AC 09:** O sistema deve funcionar no ambiente local e na Porta80 apenas alterando variáveis de ambiente (.env), sem refatoração de código.

## Related
- [Project Intent](project-intent.md)
- [Decision: Mineração de Firmografia](../decisions/002-mineracao-firmografia.md)
- [Decision: Tech Stack](../decisions/001-tech-stack.md)

## Status
- **Created**: 2026-04-07 (Phase: Intent)
- **Updated**: 2026-04-08 (Phase: Build)
- **Status**: Completed
