# Pattern: Data Mesh

## Description
Cada domínio de dados (LinkedIn, CNPJ, Tech Stack/LMS, Engagement) é tratado como um produto de dados independente, com sua própria lógica de extração, processamento e armazenamento. Nenhum domínio depende diretamente da implementação interna de outro.

## When to Use
- Ao criar um novo módulo de scraping ou coleta de dados
- Ao definir a estrutura de um novo repositório de dados
- Ao integrar uma nova fonte de dados ao sistema
- Ao refatorar lógica que mistura responsabilidades de diferentes domínios

## Pattern

```
domain/
├── extractor.py      # Lógica de extração (scraping, API, etc.)
├── processor.py      # Transformação e enriquecimento dos dados
├── repository.py     # Persistência isolada no SQL Server
└── schema.py         # Modelos de dados do domínio (Pydantic)
```

Cada domínio expõe uma interface clara e é testável de forma independente antes da integração.

## Example

```python
# Domínio: CNPJ (Firmografia)
# extractor.py
class CNPJExtractor:
    async def fetch(self, cnpj: str) -> dict:
        # Lógica de busca na API pública da Receita Federal
        ...

# repository.py
class EmpresaRepository:
    def save(self, empresa: EmpresaSchema) -> None:
        # INSERT com verificação de duplicidade por CNPJ
        ...

# Domínio: LinkedIn — completamente independente
class LinkedInExtractor:
    async def fetch_decisores(self, empresa_nome: str) -> list:
        # Scraping independente do domínio CNPJ
        ...
```

## Related
- [Project Intent](../../intent/project-intent.md)
- [Decision: Tech Stack](../../decisions/001-tech-stack.md)
- [Pattern: Clean Architecture](clean-architecture.md)

## Status
- **Created**: 2026-04-07
- **Status**: Active
