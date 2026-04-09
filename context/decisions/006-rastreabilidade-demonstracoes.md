# Decision: Rastreabilidade de Demonstrações — Abordagem Técnica

## Context
Implementando a feature de Rastreabilidade de Demonstrações para o Woli Nexus (Fase 5). Necessidade de monitorar quando leads cadastrados acessam demos da Woli, quais módulos visualizam e por quanto tempo, com integridade referencial garantida.

## Decision
- **Rastreamento:** Link único por lead gerado pelo Nexus, com token de identificação embutido
- **Coleta de eventos:** JavaScript snippet embutido na demo da Woli envia eventos (page view, time on module) para a API do Nexus
- **Backend:** FastAPI (Python) com endpoints assíncronos para recebimento de eventos em tempo real
- **Persistência:** SQL Server com integridade referencial — evento vinculado a contato e empresa cadastrados (AC 10)
- **Log:** Registro de data, hora, IP e módulo acessado para cada evento
- **Trigger de notificação:** Evento de primeiro acesso dispara notificação ao comercial responsável

## Rationale
Python é a melhor escolha para o backend de eventos e possui máxima compatibilidade com IA, permitindo análise de padrões de interesse futuramente. A integração via token embutido no link é a abordagem mais simples e portável.

## Alternatives Considered
- **.NET (C#)** — Descartado por menor eficiência e menor compatibilidade com IA

## Outcomes
*A ser atualizado após implementação na Fase: Learn*

## Related
- [Project Intent](../intent/project-intent.md)
- [Feature: Rastreabilidade de Demonstrações](../intent/feature-rastreabilidade-demonstracoes.md)
- [Decision: Tech Stack](001-tech-stack.md)

## Status
- **Created**: 2026-04-07 (Phase: Intent)
- **Status**: Accepted
