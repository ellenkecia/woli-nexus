"""
Prospecção de empresas por critério usando Brasil.io (base Receita Federal).

Setup:
  1. Crie conta em brasil.io
  2. Acesse brasil.io/conta/tokens → gere um token
  3. Adicione no .env: BRASIL_IO_TOKEN=seu_token_aqui

API: https://brasil.io/api/dataset/cnpj/empresas/data/
Parâmetros aceitos:
  cnae_fiscal       — código CNAE (6 ou 7 dígitos, ex: "4921302")
  uf                — sigla do estado (ex: "MT")
  municipio         — nome do município em maiúsculas (ex: "CUIABA")
  situacao          — "ATIVA", "BAIXADA", etc.
  capital_social_min/max — faixa de capital social
  page              — paginação (100 registros por página)
"""
import logging
from typing import Optional

import httpx
from app.core.config import settings

logger = logging.getLogger(__name__)

_BASE_URL = "https://brasil.io/api/dataset/cnpj/empresas/data/"
_POR_PAGINA = 100


def _headers() -> dict:
    token = getattr(settings, "brasil_io_token", "")
    if not token:
        raise ValueError(
            "Token Brasil.io não configurado.\n"
            "1. Crie conta em brasil.io\n"
            "2. Acesse brasil.io/conta/tokens → gere um token\n"
            "3. Adicione no .env: BRASIL_IO_TOKEN=seu_token_aqui"
        )
    return {
        "Authorization": f"Token {token}",
        "User-Agent": "WoliNexus/1.0 (contato@woli.com.br)",
    }


async def buscar_empresas_por_criterio(
    cnae: Optional[str] = None,
    uf: Optional[str] = None,
    municipio: Optional[str] = None,
    situacao: str = "ATIVA",
    pagina: int = 1,
    por_pagina: int = 20,
) -> dict:
    """
    Busca empresas na base da Receita Federal via Brasil.io.

    Returns:
        {
          "empresas": [...],
          "total": int,
          "pagina": int,
          "por_pagina": int,
          "proxima_pagina": bool,
        }
    """
    if not cnae and not uf and not municipio:
        raise ValueError("Informe ao menos um critério: CNAE, UF ou Município.")

    params: dict = {"situacao": situacao, "page_size": por_pagina, "page": pagina}
    if cnae:
        params["cnae_fiscal"] = cnae.strip().replace(".", "").replace("/", "").replace("-", "")
    if uf:
        params["uf"] = uf.upper().strip()
    if municipio:
        # Brasil.io espera município em maiúsculas sem acento
        params["municipio"] = _normalizar_municipio(municipio)

    logger.info(
        "[Prospecção] Buscando Brasil.io: cnae=%s uf=%s municipio=%s pagina=%d",
        cnae, uf, municipio, pagina,
    )

    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.get(_BASE_URL, headers=_headers(), params=params)

        if resp.status_code == 401:
            raise ValueError("Token Brasil.io inválido ou expirado. Verifique BRASIL_IO_TOKEN no .env.")
        if resp.status_code == 429:
            raise ValueError("Limite de requisições Brasil.io atingido. Aguarde alguns minutos.")
        resp.raise_for_status()

        data = resp.json()

    empresas_raw = data.get("results", [])
    total        = data.get("count", len(empresas_raw))
    proxima      = bool(data.get("next"))

    empresas = [_mapear_empresa(e) for e in empresas_raw]

    logger.info("[Prospecção] %d empresas retornadas (total estimado: %d)", len(empresas), total)
    return {
        "empresas":      empresas,
        "total":         total,
        "pagina":        pagina,
        "por_pagina":    por_pagina,
        "proxima_pagina": proxima,
    }


def _mapear_empresa(raw: dict) -> dict:
    """Mapeia campos do Brasil.io para o padrão Woli Nexus."""
    cnpj = raw.get("cnpj", "")
    return {
        "cnpj":          _formatar_cnpj(cnpj),
        "cnpj_limpo":    cnpj,
        "razao_social":  (raw.get("razao_social") or "").title(),
        "nome_fantasia": (raw.get("nome_fantasia") or "").title() or None,
        "municipio":     (raw.get("municipio") or "").title(),
        "uf":            raw.get("uf", ""),
        "cnae_principal": raw.get("cnae_fiscal", ""),
        "cnae_descricao": raw.get("cnae_fiscal_descricao", ""),
        "situacao":      raw.get("situacao", ""),
        "capital_social": raw.get("capital_social", 0),
        "porte":         _mapear_porte(raw.get("porte", "")),
        "natureza_juridica": raw.get("natureza_juridica", ""),
        "data_abertura": raw.get("data_abertura", ""),
        "email":         raw.get("email", "") or None,
        "telefone":      _formatar_telefone(raw.get("ddd_telefone_1", ""), raw.get("telefone_1", "")),
    }


def _normalizar_municipio(nome: str) -> str:
    """Remove acentos e converte para maiúsculas (formato Brasil.io)."""
    import unicodedata
    nfkd = unicodedata.normalize("NFKD", nome)
    sem_acento = "".join(c for c in nfkd if not unicodedata.combining(c))
    return sem_acento.upper().strip()


def _formatar_cnpj(cnpj: str) -> str:
    """Formata CNPJ: 00.000.000/0000-00"""
    c = cnpj.strip().replace(".", "").replace("/", "").replace("-", "")
    if len(c) == 14:
        return f"{c[:2]}.{c[2:5]}.{c[5:8]}/{c[8:12]}-{c[12:14]}"
    return cnpj


def _formatar_telefone(ddd: str, numero: str) -> Optional[str]:
    ddd    = (ddd    or "").strip()
    numero = (numero or "").strip()
    if not ddd and not numero:
        return None
    return f"({ddd}) {numero}" if ddd else numero


def _mapear_porte(porte_raw: str) -> str:
    """Converte código de porte Receita Federal para label legível."""
    mapa = {
        "ME":    "Micro Empresa",
        "EPP":   "Pequena Empresa",
        "MEDIO": "Médio Porte",
        "DEMAIS": "Outro",
        "":      "Não informado",
    }
    return mapa.get(porte_raw.upper() if porte_raw else "", porte_raw or "Não informado")
