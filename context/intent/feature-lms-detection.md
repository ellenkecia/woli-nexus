# Feature: LMS Detection

## What
Script Python que analisa os sites das empresas-alvo para detectar se utilizam plataformas de Learning Management System (LMS), como Moodle, Totvs, SuccessFactors, entre outras. A detecção ocorre através de análise de diretórios, subdomínios e metadados dos sites corporativos.

## Why
Empresas que já possuem um LMS ativo são leads altamente qualificados para os produtos da Woli. Identificar essa tecnologia automaticamente permite priorizar empresas com estrutura de Educação Corporativa madura, aumentando a taxa de conversão comercial.

## Acceptance Criteria
- **AC 03:** O algoritmo deve identificar corretamente se a empresa utiliza Moodle ou Totvs em pelo menos 80% das URLs corporativas que possuam subdiretórios de treinamento visíveis.
- **AC 04:** O scraper deve realizar buscas sequenciais sem sofrer bloqueios de IP (stealth e delays randômicos).

## Related
- [Project Intent](project-intent.md)
- [Decision: LMS Detection](../decisions/003-lms-detection.md)
- [Decision: Tech Stack](../decisions/001-tech-stack.md)

## Status
- **Created**: 2026-04-07 (Phase: Intent)
- **Updated**: 2026-04-08 (Phase: Build)
- **Status**: Completed
