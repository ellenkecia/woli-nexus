import httpx
import re
from typing import Optional


BRASILAPI_URL = "https://brasilapi.com.br/api/cnpj/v1/{cnpj}"
RECEITAWS_URL = "https://receitaws.com.br/v1/cnpj/{cnpj}"


def _limpar_cnpj(cnpj: str) -> str:
    return re.sub(r"\D", "", cnpj)


def _formatar_cnpj(cnpj: str) -> str:
    c = _limpar_cnpj(cnpj)
    return f"{c[:2]}.{c[2:5]}.{c[5:8]}/{c[8:12]}-{c[12:14]}"


def _normalizar(raw: dict, fonte: str) -> dict:
    if fonte == "brasilapi":
        return {
            "cnpj":            _formatar_cnpj(raw.get("cnpj", "")),
            "razao_social":    raw.get("razao_social", "").strip(),
            "nome_fantasia":   raw.get("nome_fantasia", "").strip() or None,
            "cnae_principal":  raw.get("cnae_fiscal", ""),
            "cnae_descricao":  raw.get("cnae_fiscal_descricao", "").strip() or None,
            "logradouro":      raw.get("logradouro", "").strip() or None,
            "numero":          raw.get("numero", "").strip() or None,
            "complemento":     raw.get("complemento", "").strip() or None,
            "bairro":          raw.get("bairro", "").strip() or None,
            "cidade":          raw.get("municipio", "").strip() or None,
            "estado":          raw.get("uf", "").strip() or None,
            "cep":             re.sub(r"\D", "", raw.get("cep", "")) or None,
            "telefone":        raw.get("ddd_telefone_1", "").strip() or None,
            "website":         None,
        }

    if fonte == "receitaws":
        return {
            "cnpj":            _formatar_cnpj(raw.get("cnpj", "")),
            "razao_social":    raw.get("nome", "").strip(),
            "nome_fantasia":   raw.get("fantasia", "").strip() or None,
            "cnae_principal":  raw.get("atividade_principal", [{}])[0].get("code", "").replace(".", "").replace("-", "") or None,
            "cnae_descricao":  raw.get("atividade_principal", [{}])[0].get("text", "").strip() or None,
            "logradouro":      raw.get("logradouro", "").strip() or None,
            "numero":          raw.get("numero", "").strip() or None,
            "complemento":     raw.get("complemento", "").strip() or None,
            "bairro":          raw.get("bairro", "").strip() or None,
            "cidade":          raw.get("municipio", "").strip() or None,
            "estado":          raw.get("uf", "").strip() or None,
            "cep":             re.sub(r"\D", "", raw.get("cep", "")) or None,
            "telefone":        raw.get("telefone", "").strip() or None,
            "website":         None,
        }

    raise ValueError(f"Fonte desconhecida: {fonte}")


async def buscar_cnpj(cnpj: str) -> Optional[dict]:
    """
    Busca dados do CNPJ na BrasilAPI com fallback para ReceitaWS.
    Retorna dict normalizado ou None se não encontrado.
    """
    cnpj_limpo = _limpar_cnpj(cnpj)

    if len(cnpj_limpo) != 14:
        raise ValueError(f"CNPJ inválido: {cnpj}")

    async with httpx.AsyncClient(timeout=15.0) as client:
        # Tentativa 1: BrasilAPI
        try:
            resp = await client.get(BRASILAPI_URL.format(cnpj=cnpj_limpo))
            if resp.status_code == 200:
                return _normalizar(resp.json(), "brasilapi")
        except httpx.RequestError:
            pass

        # Fallback: ReceitaWS
        try:
            resp = await client.get(RECEITAWS_URL.format(cnpj=cnpj_limpo))
            if resp.status_code == 200:
                data = resp.json()
                if data.get("status") != "ERROR":
                    return _normalizar(data, "receitaws")
        except httpx.RequestError:
            pass

    return None
