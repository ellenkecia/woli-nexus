# Project Intent: Woli Nexus

## What
O Woli Nexus é uma plataforma de Inteligência Comercial e Rastreabilidade B2B desenvolvida para a Woli. A plataforma transforma dados públicos e interações de usuários em oportunidades de vendas altamente qualificadas, focando em empresas que possuem estruturas de Educação Corporativa e DHO (Desenvolvimento Humano Organizacional).

## Why
Melhorar a eficiência e assertividade do time comercial da Woli, permitindo que os vendedores cheguem ao contato certo, na empresa certa, com o contexto certo — reduzindo o ciclo de vendas e aumentando a taxa de conversão em segmentos de alto valor (Educação Corporativa e DHO).

## Acceptance Criteria

### 1. Inteligência de Dados e Mineração (Python Engine)
- **AC 01 (Precisão de Firmografia):** O sistema deve retornar dados de CNPJ, Razão Social, CNAE e Endereço com 95% de precisão em relação às bases públicas consultadas.
- **AC 02 (Mapeamento LinkedIn):** A busca por contatos deve retornar perfis que contenham pelo menos uma das palavras-chave obrigatórias no cargo: "RH", "DHO", "Treinamento", "T&D" ou "Desenvolvimento Humano".
- **AC 03 (Detecção de LMS):** O algoritmo de Tech Stack deve identificar corretamente se a empresa alvo utiliza Moodle ou Totvs em pelo menos 80% das URLs corporativas que possuam subdiretórios de treinamento visíveis.
- **AC 04 (Resiliência):** O scraper deve ser capaz de realizar buscas sequenciais sem sofrer bloqueios de IP (implementação de stealth e delays randômicos).

### 2. Interface e UX (React + Tailwind)
- **AC 05 (Performance de Busca):** O carregamento de uma busca "On-demand" não deve exceder 15 segundos para exibir o dossiê inicial.
- **AC 06 (Visualização 360º):** O dashboard deve apresentar, em uma única tela, os dados cadastrais, a lista de decisores e o resumo de notícias da empresa sem necessidade de múltiplos cliques.
- **AC 07 (Filtros de Mesh):** O usuário deve conseguir filtrar resultados por "Domínio de Dados" (ex: mostrar apenas empresas com LMS identificado).

### 3. Banco de Dados e Infra (SQL Server - Porta80)
- **AC 08 (Persistência):** Todo lead minerado deve ser salvo automaticamente no SQL Server com um ID único, evitando duplicidade de registros para o mesmo CNPJ.
- **AC 09 (Portabilidade):** O sistema deve funcionar perfeitamente no ambiente local (Fase 1) e ser migrado para a Porta80 (Fase 4) apenas através da alteração das variáveis de ambiente (.env), sem necessidade de refatoração de código.
- **AC 10 (Integridade Referencial):** O histórico de interações (demonstrações) deve estar vinculado obrigatoriamente a um contato e a uma empresa já cadastrados.

### 4. Integração e Rastreabilidade
- **AC 11 (Log de Acesso):** O sistema deve registrar data, hora e IP de cada vez que um lead interagir com o link de demonstração enviado pelo comercial.
- **AC 12 (Notificação Push):** O comercial responsável pelo lead deve receber uma notificação interna em até 5 minutos após o primeiro acesso do lead à demonstração.
- **AC 13 (Métricas de Interesse):** O sistema deve ser capaz de distinguir e exibir qual módulo da demo foi visualizado por mais tempo pelo contato.

### 5. Segurança e Compliance (LGPD)
- **AC 14 (Proteção de Dados):** Dados de pessoas físicas (LinkedIn) devem ser armazenados exclusivamente para fins de contato profissional B2B, com logs de quem acessou a informação e quando.
- **AC 15 (Isolamento de Base):** A base de dados do Woli Nexus deve ser inacessível para conexões externas à rede da Porta80 sem a devida autenticação/VPN.

## Scope

### MVP (Fases 1–3)
- [Mineração de Firmografia](feature-mineracao-firmografia.md)
- [LMS Detection](feature-lms-detection.md)
- [LinkedIn Lead Mapper](feature-linkedin-lead-mapper.md)
- [Dossiê 360](feature-dossie-360.md)

### Trabalhos Futuros (Fase 5)
- [Rastreabilidade de Demonstrações](feature-rastreabilidade-demonstracoes.md)
- [Timeline de Relacionamento](feature-timeline-relacionamento.md)
- [Sistema de Notificações](feature-sistema-notificacoes.md)

## Roadmap de Fases
- **Fase 1:** Setup de Ambiente e Modelagem do Banco SQL Server Local
- **Fase 2:** Desenvolvimento da Engine de Mineração e Scrapers (Python)
- **Fase 3:** Construção do Dashboard de busca e visualização (React)
- **Fase 4:** Migração e Deploy no Servidor Porta80
- **Fase 5:** Implementação da Rastreabilidade de Demos e Notificações

## Status
- **Created**: 2026-04-07 (Phase: Intent)
- **Status**: Draft
