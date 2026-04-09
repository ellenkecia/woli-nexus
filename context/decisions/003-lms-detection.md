# Decision: LMS Detection — Abordagem Técnica

## Context
Implementando a feature de LMS Detection para o Woli Nexus. Necessidade de identificar automaticamente se empresas-alvo utilizam plataformas de treinamento (Moodle, Totvs, SuccessFactors, etc.) através da análise de seus sites corporativos.

## Decision
- **Abordagem:** Análise de diretórios, subdomínios e metadados dos sites corporativos
- **Técnicas:** Fingerprinting de LMS via padrões de URL (ex: `/moodle/`, `/lms/`), meta tags, headers HTTP e estrutura de links
- **Engine:** Python com Playwright (para sites com JavaScript) + BeautifulSoup (parsing HTML)
- **Stealth:** Implementação de delays randômicos e rotação de User-Agent para evitar bloqueios
- **Score:** Resultado armazenado como atributo do perfil da empresa no SQL Server

## Rationale
Python é a melhor escolha para scraping e possui máxima compatibilidade com IA, permitindo evoluir o algoritmo de detecção com modelos de classificação futuramente. A indicação foi baseada em análise de IA sobre as melhores ferramentas para este caso de uso.

## Alternatives Considered
- **.NET (C#)** — Descartado por menor eficiência em scraping e menor compatibilidade com IA

## Outcomes
- Implementado `lms_detector.py` com detecção em 3 níveis: subdomínios/paths (httpx), HTML da homepage, Playwright como fallback
- 7 LMS suportados: Moodle, Totvs, SuccessFactors, Cornerstone, TalentLMS, Docebo, Saber
- Score de confiança retornado junto ao LMS detectado (0–95%)
- Stealth via User-Agent fixo e `verify=False` para TLS corporativos (AC 04 atendido)
- API REST: `POST /empresas/{id}/lms/scan` e `GET /empresas/{id}/lms`

## Related
- [Project Intent](../intent/project-intent.md)
- [Feature: LMS Detection](../intent/feature-lms-detection.md)
- [Decision: Tech Stack](001-tech-stack.md)

## Status
- **Created**: 2026-04-07 (Phase: Intent)
- **Updated**: 2026-04-08 (Phase: Learn)
- **Status**: Completed
