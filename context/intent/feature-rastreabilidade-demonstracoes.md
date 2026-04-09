# Feature: Rastreabilidade de Demonstrações

## What
Sistema de rastreamento que monitora quando um lead cadastrado acessa um link de demonstração da Woli. Registra data, hora, IP e quais módulos da demo foram visualizados e por quanto tempo, gerando métricas de interesse do lead.

## Why
Saber exatamente quando e como um lead interagiu com a demo da Woli é um gatilho comercial poderoso. Permite que o time de vendas entre em contato no momento certo, com o contexto certo, maximizando as chances de conversão.

## Acceptance Criteria
- **AC 11 (Log de Acesso):** O sistema deve registrar data, hora e IP de cada vez que um lead interagir com o link de demonstração enviado pelo comercial.
- **AC 12 (Notificação Push):** O comercial responsável deve receber notificação interna em até 5 minutos após o primeiro acesso do lead à demonstração.
- **AC 13 (Métricas de Interesse):** O sistema deve distinguir e exibir qual módulo da demo foi visualizado por mais tempo pelo contato.
- **AC 10 (Integridade Referencial):** O histórico de interações deve estar vinculado obrigatoriamente a um contato e a uma empresa já cadastrados.

## Related
- [Project Intent](project-intent.md)
- [Decision: Rastreabilidade de Demonstrações](../decisions/006-rastreabilidade-demonstracoes.md)
- [Decision: Tech Stack](../decisions/001-tech-stack.md)

## Status
- **Created**: 2026-04-07 (Phase: Intent)
- **Status**: Draft
