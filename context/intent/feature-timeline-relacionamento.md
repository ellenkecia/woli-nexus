# Feature: Timeline de Relacionamento

## What
Histórico centralizado de todas as buscas e interações comerciais com cada empresa e contato. Permite visualizar, em ordem cronológica, todas as ações realizadas com um lead: buscas, acessos à demo, anotações e marcos do relacionamento comercial.

## Why
O contexto histórico de um relacionamento comercial é essencial para uma abordagem consultiva. A Timeline evita repetições desnecessárias, mostra a evolução do interesse do lead e permite que qualquer membro do time comercial retome um relacionamento com contexto completo.

## Acceptance Criteria
- **AC 10 (Integridade Referencial):** O histórico de interações deve estar vinculado obrigatoriamente a um contato e a uma empresa já cadastrados.
- **AC 14 (LGPD):** Dados de pessoas físicas devem ser armazenados exclusivamente para fins de contato profissional B2B, com logs de acesso.
- **AC 15 (Isolamento de Base):** A base de dados deve ser inacessível para conexões externas sem autenticação/VPN.

## Related
- [Project Intent](project-intent.md)
- [Decision: Timeline de Relacionamento](../decisions/007-timeline-relacionamento.md)
- [Decision: Tech Stack](../decisions/001-tech-stack.md)

## Status
- **Created**: 2026-04-07 (Phase: Intent)
- **Status**: Draft
