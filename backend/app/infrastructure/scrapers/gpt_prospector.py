"""
Prospecção via GPT — pede ao modelo uma lista de empresas reais
que correspondam aos filtros informados, com CNPJ.

Fluxo:
  1. Monta prompt com os filtros (CNAE, UF, cidade, porte, capital)
  2. Chama GPT-4o-mini pedindo JSON com lista de empresas + CNPJs
  3. Valida cada CNPJ na Receita Federal via BrasilAPI (gratuita, sem auth)
  4. Retorna apenas os CNPJs que existem de fato
"""
import json
import logging
import re
from typing import Optional

import httpx
from app.core.config import settings

logger = logging.getLogger(__name__)

_CNAES_DESCRICAO = {
    "8599604": "Treinamento e Desenvolvimento Profissional",
    "7020400": "Consultoria em Gestão Empresarial",
    "4921302": "Transporte Rodoviário Coletivo de Passageiros",
    "6201500": "Desenvolvimento de Programas de Computador Sob Encomenda",
    "8630501": "Atividade Médica Ambulatorial",
    "4711302": "Comércio Varejista de Mercadorias em Geral (Supermercados)",
    "4120400": "Construção de Edifícios",
    "3511500": "Geração de Energia Elétrica",
}

_PORTE_DESCRICAO = {
    "ME":     "Microempresa (faturamento até R$ 360k/ano)",
    "EPP":    "Empresa de Pequeno Porte (faturamento até R$ 4,8M/ano)",
    "MEDIO":  "Médio Porte (faturamento entre R$ 4,8M e R$ 300M/ano)",
    "DEMAIS": "Grande Empresa (faturamento acima de R$ 300M/ano)",
}


async def buscar_via_gpt(
    cnae:           Optional[str]  = None,
    uf:             Optional[str]  = None,
    municipio:      Optional[str]  = None,
    portes:         Optional[list] = None,
    capital_minimo: Optional[float] = None,
    quantidade:     int = 15,
) -> dict:
    """
    Consulta GPT para obter sugestões de empresas reais que batem com os filtros.
    Cada CNPJ é validado na Receita Federal antes de retornar.
    """
    api_key = getattr(settings, "openai_api_key", "")
    if not api_key:
        raise ValueError("OPENAI_API_KEY não configurada.")

    # Monta descrição dos filtros
    partes = []
    if cnae:
        desc = _CNAES_DESCRICAO.get(cnae, f"CNAE {cnae}")
        partes.append(f"- Setor/CNAE: {desc} (código {cnae})")
    if uf:
        partes.append(f"- Estado: {uf}")
    if municipio:
        partes.append(f"- Cidade: {municipio}")
    if portes:
        descs = [_PORTE_DESCRICAO.get(p, p) for p in portes]
        partes.append(f"- Porte: {', '.join(descs)}")
    if capital_minimo:
        partes.append(f"- Capital social mínimo: R$ {capital_minimo:,.0f}")

    filtros_texto = "\n".join(partes) if partes else "- Sem filtros específicos (empresas gerais)"

    prompt = f"""Você é um especialista em empresas brasileiras com acesso ao Cadastro Nacional de Pessoas Jurídicas (CNPJ).

Preciso de uma lista de {quantidade} empresas reais que atendam ao seguinte perfil:

{filtros_texto}

INSTRUÇÕES:
- Liste apenas empresas que realmente existem no Brasil
- Prefira empresas de médio e grande porte, com presença conhecida
- Inclua o CNPJ completo (14 dígitos, sem formatação) quando tiver certeza
- Se não tiver certeza do CNPJ exato, coloque null no campo cnpj
- Não invente CNPJs — é preferível null a um CNPJ errado
- Varie as empresas: filiais, matrizes, diferentes cidades do estado

Retorne APENAS um JSON válido, sem markdown, neste formato exato:
{{
  "empresas": [
    {{
      "razao_social": "NOME DA EMPRESA LTDA",
      "cnpj": "12345678000190",
      "cidade": "CUIABÁ",
      "uf": "MT",
      "porte_estimado": "Médio"
    }}
  ]
}}"""

    logger.info("[GPT Prospecção] Consultando GPT: cnae=%s uf=%s municipio=%s portes=%s", cnae, uf, municipio, portes)

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": "gpt-4o-mini",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.3,
                "max_tokens": 2000,
                "response_format": {"type": "json_object"},
            },
        )
        resp.raise_for_status()
        data  = resp.json()
        raw   = data["choices"][0]["message"]["content"]
        tokens = data.get("usage", {}).get("total_tokens", 0)

    try:
        resultado = json.loads(raw)
        empresas_gpt = resultado.get("empresas", [])
    except json.JSONDecodeError as e:
        raise ValueError(f"GPT retornou JSON inválido: {e}")

    logger.info("[GPT Prospecção] GPT sugeriu %d empresas (%d tokens)", len(empresas_gpt), tokens)

    # Valida cada CNPJ na Receita Federal
    empresas_validadas = []
    async with httpx.AsyncClient(timeout=10.0) as client:
        for emp in empresas_gpt:
            cnpj_raw = emp.get("cnpj")
            if not cnpj_raw:
                # CNPJ desconhecido — retorna a sugestão sem validação
                empresas_validadas.append({
                    **emp,
                    "cnpj_limpo": None,
                    "validado": False,
                    "ja_importada": False,
                })
                continue

            cnpj_limpo = re.sub(r"\D", "", str(cnpj_raw))
            if len(cnpj_limpo) != 14:
                continue

            try:
                r = await client.get(
                    f"https://brasilapi.com.br/api/cnpj/v1/{cnpj_limpo}",
                    headers={"User-Agent": "WoliNexus/1.0"},
                )
                if r.status_code == 200:
                    dados_rf = r.json()
                    empresas_validadas.append({
                        "razao_social":  dados_rf.get("razao_social", emp["razao_social"]),
                        "nome_fantasia": dados_rf.get("nome_fantasia") or None,
                        "cnpj":          _fmt_cnpj(cnpj_limpo),
                        "cnpj_limpo":    cnpj_limpo,
                        "cidade":        dados_rf.get("municipio", emp.get("cidade", "")),
                        "uf":            dados_rf.get("uf", emp.get("uf", "")),
                        "porte_estimado": emp.get("porte_estimado", ""),
                        "validado":      True,
                        "ja_importada":  False,
                    })
                    logger.debug("[GPT Prospecção] CNPJ %s validado ✓", cnpj_limpo)
                else:
                    logger.debug("[GPT Prospecção] CNPJ %s inválido (status %d)", cnpj_limpo, r.status_code)
            except Exception:
                pass  # ignora erros de validação individuais

    logger.info("[GPT Prospecção] %d/%d CNPJs validados na Receita Federal",
                sum(1 for e in empresas_validadas if e.get("validado")),
                len(empresas_gpt))

    return {
        "empresas":        empresas_validadas,
        "total":           len(empresas_validadas),
        "tokens_usados":   tokens,
        "sugestoes_gpt":   len(empresas_gpt),
        "validados_rf":    sum(1 for e in empresas_validadas if e.get("validado")),
    }


def _fmt_cnpj(c: str) -> str:
    if len(c) == 14:
        return f"{c[:2]}.{c[2:5]}.{c[5:8]}/{c[8:12]}-{c[12:14]}"
    return c
