"""
Prospecção de empresas via Casa dos Dados (casadosdados.com.br).
API pública — sem autenticação necessária.

Endpoint: POST https://api.casadosdados.com.br/v2/public/cnpj/pesquisa

Filtros suportados:
  cnae_fiscal_principal — lista de CNAEs (ex: ["4921302"])
  uf                    — lista de UFs (ex: ["MT", "SP"])
  municipio             — lista de municípios em maiúsculas (ex: ["CUIABA"])
  porte                 — lista: "ME", "EPP", "MEDIO", "DEMAIS"
  situacao_cadastral    — "ATIVA", "BAIXADA", etc.
  capital_social min    — capital social mínimo em R$
"""
import asyncio
import logging
import unicodedata
from typing import Optional

import cloudscraper

logger = logging.getLogger(__name__)

_URL = "https://api.casadosdados.com.br/v2/public/cnpj/pesquisa"

_PORTE_LABEL = {
    "ME":     "Micro Empresa",
    "EPP":    "Pequena Empresa",
    "MEDIO":  "Médio Porte",
    "DEMAIS": "Grande / Outro",
}


def _sem_acento(texto: str) -> str:
    nfkd = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in nfkd if not unicodedata.combining(c)).upper().strip()


async def buscar_por_criterio(
    cnae:             Optional[str]   = None,
    uf:               Optional[str]   = None,
    municipio:        Optional[str]   = None,
    portes:           Optional[list]  = None,   # ["ME","EPP","MEDIO","DEMAIS"]
    capital_minimo:   Optional[float] = None,
    situacao:         str             = "ATIVA",
    pagina:           int             = 1,
) -> dict:
    """
    Busca empresas na base da Receita Federal via Casa dos Dados.

    Returns:
        {
          "empresas": [...],
          "total": int,
          "pagina": int,
          "proxima_pagina": bool,
        }
    """
    if not any([cnae, uf, municipio]):
        raise ValueError("Informe ao menos um critério: CNAE, UF ou Município.")

    query: dict = {}
    if situacao:
        query["situacao_cadastral"] = situacao
    if cnae:
        query["cnae_fiscal_principal"] = [cnae.strip().replace(".", "").replace("/", "").replace("-", "")]
    if uf:
        query["uf"] = [uf.upper().strip()]
    if municipio:
        query["municipio"] = [_sem_acento(municipio)]
    if portes:
        query["porte"] = portes

    body: dict = {"query": query, "page": pagina}

    if capital_minimo and capital_minimo > 0:
        body["range_query"] = {"capital_social": {"gte": capital_minimo}}

    logger.info(
        "[CasaDados] Buscando: cnae=%s uf=%s municipio=%s portes=%s capital_min=%s pagina=%d",
        cnae, uf, municipio, portes, capital_minimo, pagina,
    )

    # cloudscraper é síncrono — roda em thread para não bloquear o event loop
    loop    = asyncio.get_event_loop()
    scraper = cloudscraper.create_scraper(browser={"browser": "chrome", "platform": "windows", "mobile": False})

    def _fazer_request():
        return scraper.post(_URL, json=body, headers={"Content-Type": "application/json"}, timeout=20)

    resp = await loop.run_in_executor(None, _fazer_request)

    if resp.status_code == 429:
        raise ValueError("Limite de requisições atingido. Aguarde alguns minutos e tente novamente.")
    if resp.status_code >= 400:
        raise ValueError(f"Erro na API Casa dos Dados: {resp.status_code} — {resp.text[:200]}")

    data = resp.json()

    if not data.get("success", True) is False and "data" not in data:
        raise ValueError(f"Resposta inesperada da API: {str(data)[:200]}")

    inner     = data.get("data", {})
    registros = inner.get("cnpj", [])
    total     = inner.get("count", len(registros))

    # Casa dos Dados retorna 20 por página
    proxima = (pagina * 20) < total

    empresas = [_mapear(r) for r in registros]

    logger.info("[CasaDados] %d empresas retornadas (total: %d)", len(empresas), total)
    return {
        "empresas":       empresas,
        "total":          total,
        "pagina":         pagina,
        "proxima_pagina": proxima,
    }


def _mapear(raw: dict) -> dict:
    cnpj = (raw.get("cnpj") or "").replace(".", "").replace("/", "").replace("-", "").strip()
    porte_raw = raw.get("porte", "") or ""
    return {
        "cnpj":          _fmt_cnpj(cnpj),
        "cnpj_limpo":    cnpj,
        "razao_social":  (raw.get("razao_social") or "").title(),
        "nome_fantasia": (raw.get("nome_fantasia") or "").title() or None,
        "municipio":     (raw.get("municipio") or "").title(),
        "uf":            raw.get("uf", ""),
        "cnae_principal": raw.get("cnae_fiscal", "") or raw.get("cnae_fiscal_principal", ""),
        "cnae_descricao": raw.get("cnae_fiscal_descricao", "") or "",
        "situacao":       raw.get("situacao_cadastral", ""),
        "capital_social": raw.get("capital_social", 0) or 0,
        "porte":          _PORTE_LABEL.get(porte_raw.upper(), porte_raw or "Não informado"),
        "porte_codigo":   porte_raw.upper(),
        "data_abertura":  raw.get("data_inicio_atividade", "") or "",
        "email":          raw.get("email", "") or None,
        "telefone":       raw.get("ddd_telefone_1", "") or None,
    }


def _fmt_cnpj(c: str) -> str:
    if len(c) == 14:
        return f"{c[:2]}.{c[2:5]}.{c[5:8]}/{c[8:12]}-{c[12:14]}"
    return c
