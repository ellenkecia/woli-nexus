from app.infrastructure.repositories.base import BaseRepository


class EmpresaRepository(BaseRepository):

    def upsert(self, dados: dict) -> dict:
        """Salva empresa sem duplicar CNPJ (AC 08)."""
        return self._exec("sp_UpsertEmpresa", **dados)[0]

    def get_by_cnpj(self, cnpj: str) -> dict | None:
        rows = self._exec("sp_GetEmpresaByCNPJ", cnpj=cnpj)
        return rows[0] if rows else None

    def list(
        self,
        cidade: str = None,
        estado: str = None,
        cnae_principal: str = None,
        com_lms: bool = None,
        oportunidade_ia: str = None,
        pagina: int = 1,
        por_pagina: int = 20,
    ) -> dict:
        params = {
            "cidade": cidade,
            "estado": estado,
            "cnae_principal": cnae_principal,
            "com_lms": (1 if com_lms else 0) if com_lms is not None else None,
            "oportunidade_ia": oportunidade_ia,
            "pagina": pagina,
            "por_pagina": por_pagina,
        }
        result_sets = self._exec_many("sp_ListEmpresas", **params)
        empresas = result_sets[0] if result_sets else []
        total = result_sets[1][0]["total"] if len(result_sets) > 1 and result_sets[1] else 0
        return {"empresas": empresas, "total": total, "pagina": pagina, "por_pagina": por_pagina}

    def update_website(self, empresa_id: int, website: str) -> dict | None:
        rows = self._exec("sp_UpdateEmpresaWebsite", empresa_id=empresa_id, website=website)
        return rows[0] if rows else None

    def save_lms(self, empresa_id: int, lms_detectado: str, url: str = None, confianca: float = 0) -> int:
        return self._exec_scalar(
            "sp_SaveLMSResult",
            empresa_id=empresa_id,
            lms_detectado=lms_detectado,
            url_detectada=url,
            confianca=confianca,
        )

    def get_dossie360(self, empresa_id: int, usuario_id: int = None) -> dict:
        result_sets = self._exec_many(
            "sp_GetDossie360",
            empresa_id=empresa_id,
            usuario_id=usuario_id,
        )
        return {
            "empresa":       result_sets[0][0] if result_sets[0] else None,
            "lms":           result_sets[1] if len(result_sets) > 1 else [],
            "decisores":     result_sets[2] if len(result_sets) > 2 else [],
            "ultimo_acesso": result_sets[3][0] if len(result_sets) > 3 and result_sets[3] else None,
            "analise_ia":    result_sets[4][0] if len(result_sets) > 4 and result_sets[4] else None,
        }

    def get_dashboard(self) -> dict:
        rows = self._exec("sp_GetDashboard")
        return rows[0] if rows else {}

    def save_analise_ia(self, empresa_id: int, analise: dict) -> None:
        import json
        def _json(v):
            return json.dumps(v, ensure_ascii=False) if isinstance(v, list) else v
        self._exec(
            "sp_SaveAnaliseIA",
            empresa_id=empresa_id,
            score=analise.get("score"),
            oportunidade=analise.get("oportunidade_woli"),
            resumo=analise.get("resumo"),
            ramo=analise.get("ramo"),
            tipo_oportunidade=analise.get("tipo_oportunidade"),
            porte_estimado=analise.get("porte_estimado"),
            justificativa=analise.get("justificativa"),
            servicos_recomendados=_json(analise.get("servicos_recomendados")),
            pontos_positivos=_json(analise.get("pontos_positivos")),
            pontos_atencao=_json(analise.get("pontos_atencao")),
            proximos_passos=_json(analise.get("proximos_passos")),
            decisores_chave=_json(analise.get("decisores_chave")),
            model_ia=analise.get("model"),
            tokens_usados=analise.get("tokens_usados", 0),
        )
