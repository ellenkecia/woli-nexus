import pyodbc
from app.infrastructure.scrapers.lms_detector import detectar_lms
from app.infrastructure.scrapers.lms_mencoes import buscar_mencoes_lms
from app.infrastructure.repositories.empresa_repository import EmpresaRepository

# LMS que são produtos da própria Woli
_LMS_WOLI = {"Woli"}

# LMS de concorrentes diretos
_LMS_CONCORRENTES = {"Moodle", "Totvs", "SuccessFactors", "Cornerstone", "TalentLMS", "Docebo", "Saber"}


def _classificar_comercial(lms_detectado: str | None) -> dict:
    """
    Traduz o LMS detectado em oportunidade comercial para o time Woli.
    """
    if not lms_detectado:
        return {
            "classificacao": "sem_lms",
            "label":         "Sem LMS",
            "oportunidade":  "Empresa sem plataforma identificada — potencial novo cliente Woli.",
        }
    if lms_detectado in _LMS_WOLI:
        return {
            "classificacao": "cliente_woli",
            "label":         "Já é cliente Woli",
            "oportunidade":  "Empresa já utiliza a plataforma Woli. Foco em expansão ou upsell.",
        }
    if lms_detectado in _LMS_CONCORRENTES:
        return {
            "classificacao": "cliente_concorrente",
            "label":         f"Usa {lms_detectado}",
            "oportunidade":  f"Empresa utiliza {lms_detectado}. Alvo de migração para Woli.",
        }
    return {
        "classificacao": "lms_outro",
        "label":         lms_detectado,
        "oportunidade":  f"Plataforma {lms_detectado} detectada. Avaliar estratégia de abordagem.",
    }


class LMSService:

    def __init__(self, conn: pyodbc.Connection):
        self.repo = EmpresaRepository(conn)

    async def scan(self, empresa_id: int, website_override: str = None) -> dict:
        """
        Executa detecção de LMS no site da empresa.
        Salva resultado via sp_SaveLMSResult e retorna o resultado.
        """
        empresa = self._get_empresa(empresa_id)
        website = website_override or empresa.get("website")
        nome_empresa = empresa.get("nome_fantasia") or empresa.get("razao_social")

        resultado = await detectar_lms(website=website, nome_empresa=nome_empresa)

        if not website and not resultado:
            return {
                "empresa_id":            empresa_id,
                "razao_social":          empresa.get("razao_social"),
                "status":                "sem_website",
                "lms_detectado":         None,
                "classificacao_comercial": _classificar_comercial(None),
            }

        if not resultado:
            return {
                "empresa_id":            empresa_id,
                "razao_social":          empresa.get("razao_social"),
                "website":               website,
                "status":                "nao_detectado",
                "lms_detectado":         None,
                "classificacao_comercial": _classificar_comercial(None),
            }

        self.repo.save_lms(
            empresa_id=empresa_id,
            lms_detectado=resultado["lms"],
            url=resultado["url"],
            confianca=resultado["confianca"],
        )

        return {
            "empresa_id":            empresa_id,
            "razao_social":          empresa.get("razao_social"),
            "website":               website,
            "status":                "detectado",
            "lms_detectado":         resultado["lms"],
            "url_detectada":         resultado["url"],
            "confianca":             resultado["confianca"],
            "nivel_deteccao":        resultado["nivel"],
            "classificacao_comercial": _classificar_comercial(resultado["lms"]),
        }

    async def mencoes(self, empresa_id: int) -> dict:
        """Busca na web menções da empresa em contexto de LMS/EAD."""
        empresa = self._get_empresa(empresa_id)
        nome = empresa.get("nome_fantasia") or empresa.get("razao_social", "")
        resultados = await buscar_mencoes_lms(nome)
        return {
            "empresa_id":   empresa_id,
            "razao_social": empresa.get("razao_social"),
            "nome_busca":   nome,
            "total":        len(resultados),
            "resultados":   resultados,
        }

    def historico(self, empresa_id: int) -> dict:
        empresa = self._get_empresa(empresa_id)
        scans = self.repo.get_dossie360(empresa_id)["lms"]
        return {
            "empresa_id": empresa_id,
            "razao_social": empresa.get("razao_social"),
            "scans": scans,
        }

    def _get_empresa(self, empresa_id: int) -> dict:
        # Busca pelo ID direto via dossie (retorna dados da empresa)
        dossie = self.repo.get_dossie360(empresa_id)
        empresa = dossie.get("empresa")
        if not empresa:
            raise ValueError(f"Empresa {empresa_id} não encontrada.")
        return empresa
