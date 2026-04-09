# Decision: Sistema de Notificações — Abordagem Técnica

## Context
Implementando o Sistema de Notificações para o Woli Nexus (Fase 5). Necessidade de alertar o comercial responsável em tempo real (até 5 minutos) quando um lead acessa a demonstração ou realiza ações de interesse.

## Decision
- **Protocolo:** WebSocket ou Server-Sent Events (SSE) para notificações em tempo real no dashboard React
- **Backend:** FastAPI (Python) com suporte nativo a WebSocket/SSE assíncrono
- **Trigger:** Evento de rastreamento recebido pela API dispara notificação para o usuário vinculado ao lead
- **Persistência:** Notificações armazenadas no SQL Server com status (lida/não lida) por usuário
- **Prazo:** SLA de 5 minutos entre evento do lead e notificação ao comercial (AC 12)
- **Contexto:** Notificação inclui qual módulo da demo foi visualizado por mais tempo (AC 13)

## Rationale
Python é a melhor escolha para o backend assíncrono e possui máxima compatibilidade com IA, permitindo evoluir para notificações inteligentes com scoring de urgência futuramente. FastAPI tem suporte nativo a WebSocket, simplificando a implementação.

## Alternatives Considered
- **.NET (C#)** — Descartado por menor eficiência e menor compatibilidade com IA
- **E-mail/SMS** — Avaliado como canal secundário, mas notificação interna no dashboard é mais imediata e contextual

## Outcomes
*A ser atualizado após implementação na Fase: Learn*

## Related
- [Project Intent](../intent/project-intent.md)
- [Feature: Sistema de Notificações](../intent/feature-sistema-notificacoes.md)
- [Decision: Tech Stack](001-tech-stack.md)

## Status
- **Created**: 2026-04-07 (Phase: Intent)
- **Status**: Accepted
