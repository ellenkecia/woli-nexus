import pyodbc
from app.infrastructure.scrapers.cnpj_extractor import buscar_cnpj
from app.infrastructure.scrapers.website_finder import encontrar_website
from app.infrastructure.repositories.empresa_repository import EmpresaRepository


class FirmografiaService:

    def __init__(self, conn: pyodbc.Connection):
        self.conn = conn
        self.repo = EmpresaRepository(conn)

    async def buscar(self, cnpj: str, forcar_atualizacao: bool = False) -> dict:
        """
        Busca empresa pelo CNPJ.
        - Se existir no banco e não forçar atualização: retorna do banco.
        - Se não existir ou forçar: busca na API pública, enriquece com website e salva.
        """
        if not forcar_atualizacao:
            empresa = self.repo.get_by_cnpj(cnpj)
            if empresa:
                return {"fonte": "banco", "empresa": empresa}

        dados_api = await buscar_cnpj(cnpj)

        if not dados_api:
            raise ValueError(f"CNPJ {cnpj} não encontrado nas bases públicas.")

        # Se a API pública não retornou website, busca pelo nome
        if not dados_api.get("website"):
            nome = dados_api.get("nome_fantasia") or dados_api.get("razao_social", "")
            cidade = dados_api.get("cidade")
            website = await encontrar_website(nome, cidade)
            if website:
                dados_api["website"] = website

        resultado = self.repo.upsert(dados_api)
        empresa = self.repo.get_by_cnpj(dados_api["cnpj"])

        return {
            "fonte": "api_publica",
            "operacao": resultado.get("operacao"),
            "empresa": empresa,
        }

    def listar(
        self,
        cidade: str = None,
        estado: str = None,
        cnae_principal: str = None,
        com_lms: bool = None,
        oportunidade_ia: str = None,
        pagina: int = 1,
        por_pagina: int = 20,
    ) -> dict:
        return self.repo.list(
            cidade=cidade,
            estado=estado,
            cnae_principal=cnae_principal,
            com_lms=com_lms,
            oportunidade_ia=oportunidade_ia,
            pagina=pagina,
            por_pagina=por_pagina,
        )

    def dashboard(self) -> dict:
        return self.repo.get_dashboard()

    def atualizar_website(self, empresa_id: int, website: str) -> dict:
        empresa = self.repo.update_website(empresa_id, website)
        if not empresa:
            raise ValueError(f"Empresa {empresa_id} não encontrada.")
        return {"empresa": empresa}

    def dossie360(self, empresa_id: int, usuario_id: int = None) -> dict:
        dossie = self.repo.get_dossie360(empresa_id, usuario_id)
        if not dossie["empresa"]:
            raise ValueError(f"Empresa {empresa_id} não encontrada.")
        return dossie
