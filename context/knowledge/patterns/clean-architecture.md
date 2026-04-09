# Pattern: Clean Architecture com Repository Pattern

## Description
Separação clara entre três camadas: Regras de Negócio (core), Camada de Dados (Repository Pattern) e Interface de Usuário (React). Nenhuma camada conhece os detalhes de implementação da outra — apenas suas interfaces. O Repository Pattern isola toda interação com o SQL Server em classes dedicadas.

## When to Use
- Ao criar qualquer nova funcionalidade que envolva banco de dados
- Ao definir a estrutura de um novo serviço backend
- Ao criar um novo endpoint FastAPI
- Sempre — é a arquitetura base do projeto

## Pattern

```
backend/
├── domain/           # Regras de negócio puras (sem dependências externas)
│   ├── entities/     # Modelos de domínio
│   └── services/     # Lógica de negócio
├── infrastructure/   # Implementações concretas
│   ├── repositories/ # Acesso ao SQL Server
│   └── scrapers/     # Scrapers e integrações externas
└── api/              # Interface HTTP (FastAPI)
    └── routers/      # Endpoints organizados por domínio

frontend/
├── components/       # Componentes React reutilizáveis
├── pages/            # Páginas da aplicação
├── services/         # Chamadas à API (axios/fetch)
└── hooks/            # Hooks customizados
```

## Example

```python
# domain/services/empresa_service.py
class EmpresaService:
    def __init__(self, repo: EmpresaRepository):  # Injeção de dependência
        self.repo = repo

    async def buscar_empresa(self, cnpj: str) -> Empresa:
        empresa = await self.repo.find_by_cnpj(cnpj)
        if not empresa:
            raise EmpresaNaoEncontradaError(cnpj)
        return empresa

# infrastructure/repositories/empresa_repository.py
class EmpresaRepository:
    def __init__(self, db: Session):
        self.db = db

    async def find_by_cnpj(self, cnpj: str) -> Optional[Empresa]:
        # Única camada que conhece SQL Server
        return self.db.query(EmpresaModel).filter_by(cnpj=cnpj).first()

# api/routers/empresas.py
@router.get("/empresas/{cnpj}")
async def get_empresa(cnpj: str, service: EmpresaService = Depends()):
    return await service.buscar_empresa(cnpj)
```

## Related
- [Project Intent](../../intent/project-intent.md)
- [Decision: Tech Stack](../../decisions/001-tech-stack.md)
- [Pattern: Data Mesh](data-mesh.md)
- [Pattern: Modularity AI First](modularity-ai-first.md)

## Status
- **Created**: 2026-04-07
- **Status**: Active
