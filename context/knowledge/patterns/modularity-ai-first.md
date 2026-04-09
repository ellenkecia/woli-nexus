# Pattern: Modularity & AI First

## Description
O sistema deve ser projetado para integrar novos módulos de scraping, APIs de terceiros ou capacidades de IA sem impactar o núcleo da aplicação. Cada componente deve ser testável isoladamente. A arquitetura deve priorizar compatibilidade com ferramentas de IA (LLMs, embeddings, classificadores) como primeira classe, não como addon.

## When to Use
- Ao projetar qualquer novo módulo ou serviço
- Ao definir interfaces entre componentes
- Ao escolher bibliotecas e dependências
- Ao planejar a evolução de um scraper ou fonte de dados
- Sempre que houver a opção de uma abordagem "hardcoded" vs. uma abordagem extensível via IA

## Pattern

```python
# Interface base para qualquer extrator — novo extrator = nova implementação
class BaseExtractor(ABC):
    @abstractmethod
    async def extract(self, target: str) -> dict:
        pass

# Registro de módulos — adicionar novo scraper sem tocar no core
EXTRACTORS = {
    "cnpj": CNPJExtractor,
    "linkedin": LinkedInExtractor,
    "lms": LMSDetector,
    # Novo módulo: apenas adicionar aqui
    "google_maps": GoogleMapsExtractor,
}

# AI First: scoring e classificação via modelo, não regras hardcoded
class FitScorer:
    def __init__(self, model: LLMClient):  # Injeção do modelo de IA
        self.model = model

    async def score(self, empresa: dict) -> float:
        # Classificação via prompt, facilmente ajustável
        return await self.model.classify(empresa, prompt=FIT_SCORE_PROMPT)
```

## Example

**Adicionando um novo domínio de dados (ex: Glassdoor):**

1. Criar `infrastructure/scrapers/glassdoor_extractor.py` implementando `BaseExtractor`
2. Registrar em `EXTRACTORS["glassdoor"] = GlassdoorExtractor`
3. Criar `context/intent/feature-glassdoor.md` e `context/decisions/009-glassdoor.md`
4. Zero impacto nos módulos existentes

## Related
- [Project Intent](../../intent/project-intent.md)
- [Decision: Tech Stack](../../decisions/001-tech-stack.md)
- [Pattern: Data Mesh](data-mesh.md)
- [Pattern: Clean Architecture](clean-architecture.md)

## Status
- **Created**: 2026-04-07
- **Status**: Active
