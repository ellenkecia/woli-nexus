# Decision: Timeline de Relacionamento — Abordagem Técnica

## Context
Implementando a Timeline de Relacionamento para o Woli Nexus (Fase 5). Necessidade de centralizar o histórico de buscas e interações comerciais por empresa/contato em ordem cronológica, com conformidade LGPD e isolamento de base.

## Decision
- **Modelo de dados:** Tabela de eventos com FK para empresa e contato (integridade referencial obrigatória)
- **Tipos de evento:** busca realizada, acesso à demo, módulo visualizado, anotação comercial, marcos do relacionamento
- **Backend:** FastAPI (Python) com endpoints paginados para consulta de histórico
- **Frontend:** Componente React de timeline vertical com filtros por tipo de evento e período
- **LGPD:** Log de acesso a dados de pessoas físicas — registra usuário e timestamp de cada consulta
- **Segurança:** Acesso à base restrito por autenticação + VPN (AC 15)

## Rationale
Python é a melhor escolha para o backend e possui máxima compatibilidade com IA, permitindo análise de padrões de relacionamento futuramente. O modelo de eventos genérico permite extensibilidade para novos tipos de interação sem refatoração.

## Alternatives Considered
- **.NET (C#)** — Descartado por menor eficiência e menor compatibilidade com IA

## Outcomes
*A ser atualizado após implementação na Fase: Learn*

## Related
- [Project Intent](../intent/project-intent.md)
- [Feature: Timeline de Relacionamento](../intent/feature-timeline-relacionamento.md)
- [Decision: Tech Stack](001-tech-stack.md)

## Status
- **Created**: 2026-04-07 (Phase: Intent)
- **Status**: Accepted
