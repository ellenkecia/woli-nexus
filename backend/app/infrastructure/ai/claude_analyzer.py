"""
Análise Comercial IA — suporte a múltiplos providers.

Prioridade (usa o primeiro com chave configurada):
  1. OpenAI  — OPENAI_API_KEY  (gpt-4o-mini, melhor custo/benefício)
  2. Groq    — GROQ_API_KEY    (grátis: 14.400 req/dia, Llama 3.3 70B)
  3. Gemini  — GEMINI_API_KEY  (grátis: 1.500 req/dia)
  4. Claude  — ANTHROPIC_API_KEY (pago, melhor qualidade)

Setup:
  OpenAI: platform.openai.com → API Keys
  Groq:   console.groq.com    → API Keys → Create  (grátis)
  Gemini: aistudio.google.com → Get API key         (grátis)
"""
import json
import logging
from typing import Optional

import httpx
from app.core.config import settings

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """Você é um analista comercial sênior especializado em vendas B2B de plataformas de Educação Corporativa (LMS/EAD).

A empresa Woli oferece os seguintes produtos e serviços:
- Plataforma LMS (aprendizagem online, trilhas, gamificação, relatórios)
- Produção de conteúdo educacional (cursos, vídeos, e-learning sob medida)
- Consultoria em Educação Corporativa e estruturação de universidades corporativas
- Integrações com sistemas de RH (TOTVS, SAP, Protheus, etc.)

O produto principal é ideal para empresas com 200+ funcionários que possuem áreas de RH, T&D, DHO ou Educação Corporativa. Para clientes existentes, o foco é expansão: mais módulos, produção de conteúdo, novas turmas ou filiais.

REGRA CRÍTICA — CLIENTES EXISTENTES:
Se a empresa já usa a plataforma Woli (LMS detectado = Woli), NÃO classifique como "Baixa" oportunidade.
Clientes existentes têm alto potencial de expansão:
  - Produção de conteúdo educacional customizado
  - Novos módulos ou trilhas de aprendizagem
  - Expansão para outras unidades/filiais
  - Upsell de funcionalidades avançadas (gamificação, relatórios avançados, integrações)
  - Renovação e crescimento de licenças conforme expansão da empresa

Seu papel é produzir um parecer comercial objetivo, direto e acionável para o time de vendas.

IMPORTANTE: Responda SEMPRE em JSON válido, sem markdown, sem blocos de código. Apenas o objeto JSON."""

_PROMPT_TEMPLATE = """Analise os dados abaixo da empresa e retorne um JSON com esta estrutura exata:

{{
  "resumo": "2-3 frases descrevendo o negócio: o que faz, porte, setor",
  "ramo": "setor de atuação (ex: Transporte e Logística, Varejo, Saúde, Indústria, etc.)",
  "porte_estimado": "Pequeno / Médio / Grande / Enterprise",
  "tipo_oportunidade": "Novo Cliente / Expansão / Upsell / Reativação",
  "oportunidade_woli": "Alta / Média / Baixa",
  "score": 0,
  "justificativa": "Análise detalhada do potencial comercial — se já for cliente, foque nas oportunidades de expansão, novos conteúdos, módulos ou serviços (3-5 frases)",
  "servicos_recomendados": ["lista de produtos/serviços Woli mais relevantes para esta empresa: LMS, Produção de Conteúdo, Consultoria, Integração, etc."],
  "pontos_positivos": ["indicadores favoráveis para a venda"],
  "pontos_atencao": ["riscos ou obstáculos a considerar"],
  "proximos_passos": ["ações concretas e específicas para o comercial — mencione nomes de decisores quando disponíveis"],
  "decisores_chave": ["Nome — Cargo (priorize RH, T&D, DHO, Educação Corporativa e executivos C-level)"]
}}

Regras para o campo "score":
- Empresa sem LMS e grande porte → 70-90
- Empresa com LMS concorrente → 50-70 (oportunidade de migração)
- Empresa já cliente Woli → 60-85 (expansão/upsell — NUNCA abaixo de 50)
- Empresa pequena sem histórico → 20-40

DADOS DA EMPRESA:
{dados}"""


# ------------------------------------------------------------------ #
# Helpers                                                             #
# ------------------------------------------------------------------ #

def _montar_dados(empresa: dict, lms: Optional[dict], decisores: list, mencoes: list) -> str:
    partes = []

    partes.append("=== DADOS CADASTRAIS ===")
    partes.append(f"Razão Social: {empresa.get('razao_social', 'N/D')}")
    partes.append(f"Nome Fantasia: {empresa.get('nome_fantasia', 'N/D')}")
    partes.append(f"CNPJ: {empresa.get('cnpj', 'N/D')}")
    partes.append(f"CNAE Principal: {empresa.get('cnae_principal', 'N/D')}")
    partes.append(f"Endereço: {empresa.get('municipio', '')}, {empresa.get('uf', '')}")
    partes.append(f"Funcionários estimados: {empresa.get('funcionarios', 'N/D')}")
    partes.append(f"Website: {empresa.get('website', 'N/D')}")

    partes.append("\n=== DETECÇÃO DE LMS / PLATAFORMA EAD ===")
    if lms:
        partes.append(f"LMS Detectado: {lms.get('lms_detectado', 'Nenhum')}")
        partes.append(f"Confiança: {lms.get('confianca', 0)}%")
        partes.append(f"Classificação Comercial: {lms.get('classificacao_comercial', {}).get('label', 'N/D')}")
        if lms.get('evidencias'):
            partes.append(f"Evidências: {', '.join(lms.get('evidencias', [])[:3])}")
    else:
        partes.append("Nenhuma verificação de LMS realizada ainda.")

    partes.append("\n=== DECISORES / CONTATOS LINKEDIN ===")
    if decisores:
        for d in decisores[:8]:
            tipo = d.get('tipo_perfil', 'outro')
            seg = f" ({d.get('seguidores')} seguidores)" if d.get('seguidores') else ""
            partes.append(f"- [{tipo}] {d.get('nome', '')} — {d.get('cargo', 'cargo não identificado')}{seg}")
    else:
        partes.append("Nenhum decisor mapeado ainda.")

    partes.append("\n=== MENÇÕES NA WEB ===")
    grupos: dict = {}
    for m in mencoes:
        g = m.get("grupo", "Outros")
        grupos.setdefault(g, []).append(m)

    if grupos:
        for grupo, itens in grupos.items():
            partes.append(f"{grupo} ({len(itens)}):")
            for item in itens[:2]:
                partes.append(f"  - {(item.get('titulo') or item.get('url', ''))[:100]}")
    else:
        partes.append("Nenhuma menção encontrada ainda.")

    return "\n".join(partes)


def _extrair_json(raw: str) -> dict:
    """Extrai JSON da resposta, removendo possíveis blocos markdown ou texto extra."""
    raw = raw.strip()
    # Remove bloco markdown ```json ... ```
    if "```" in raw:
        partes = raw.split("```")
        for p in partes:
            p = p.strip()
            if p.startswith("json"):
                p = p[4:].strip()
            if p.startswith("{"):
                raw = p
                break
    # Extrai apenas o objeto JSON (do primeiro { ao último })
    inicio = raw.find("{")
    fim    = raw.rfind("}") + 1
    if inicio != -1 and fim > inicio:
        raw = raw[inicio:fim]
    return json.loads(raw)


# ------------------------------------------------------------------ #
# Providers                                                           #
# ------------------------------------------------------------------ #

async def _chamar_openai(prompt_user: str) -> tuple[str, str, int]:
    """Chama OpenAI API (gpt-4o-mini). Retorna (texto, modelo, tokens)."""
    api_key = getattr(settings, "openai_api_key", "")
    model = "gpt-4o-mini"
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user",   "content": prompt_user},
                ],
                "temperature": 0.3,
                "max_tokens": 1024,
                "response_format": {"type": "json_object"},
            },
        )
        resp.raise_for_status()
        data   = resp.json()
        texto  = data["choices"][0]["message"]["content"]
        tokens = data.get("usage", {}).get("total_tokens", 0)
        return texto, f"openai/{model}", tokens


async def _chamar_groq(prompt_user: str) -> tuple[str, str, int]:
    """Chama Groq API (OpenAI-compatible). Retorna (texto, modelo, tokens)."""
    api_key = getattr(settings, "groq_api_key", "")
    model = "llama-3.3-70b-versatile"
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user",   "content": prompt_user},
                ],
                "temperature": 0.3,
                "max_tokens": 1024,
            },
        )
        resp.raise_for_status()
        data = resp.json()
        texto  = data["choices"][0]["message"]["content"]
        tokens = data.get("usage", {}).get("total_tokens", 0)
        return texto, f"groq/{model}", tokens


async def _chamar_gemini(prompt_user: str) -> tuple[str, str, int]:
    """Chama Google Gemini API com fallback entre modelos. Retorna (texto, modelo, tokens)."""
    api_key = getattr(settings, "gemini_api_key", "")
    # Tenta modelos em ordem — o lite tem quota separada e menos concorrência
    modelos = ["gemini-2.0-flash-lite", "gemini-2.0-flash", "gemini-flash-latest"]

    async with httpx.AsyncClient(timeout=30.0) as client:
        for model in modelos:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            try:
                resp = await client.post(
                    url,
                    headers={"X-goog-api-key": api_key, "Content-Type": "application/json"},
                    json={
                        "system_instruction": {"parts": [{"text": _SYSTEM_PROMPT}]},
                        "contents": [{"parts": [{"text": prompt_user}]}],
                        "generationConfig": {"temperature": 0.3, "maxOutputTokens": 1024},
                    },
                )
                if resp.status_code in (429, 503):
                    logger.debug("[AnaliseIA] Gemini %s indisponível (%d), tentando próximo...", model, resp.status_code)
                    continue
                resp.raise_for_status()
                data  = resp.json()
                # Extrai texto (ignora thoughtSignature e outros campos extras)
                texto = next(
                    p["text"] for p in data["candidates"][0]["content"]["parts"] if "text" in p
                )
                tokens = data.get("usageMetadata", {}).get("totalTokenCount", 0)
                return texto, f"gemini/{model}", tokens
            except httpx.HTTPStatusError:
                continue

    raise ValueError("Todos os modelos Gemini indisponíveis (429/503). Tente novamente em alguns minutos.")


async def _chamar_claude(prompt_user: str) -> tuple[str, str, int]:
    """Chama Anthropic Claude API. Retorna (texto, modelo, tokens)."""
    import anthropic
    api_key = getattr(settings, "anthropic_api_key", "")
    model = "claude-haiku-4-5-20251001"
    client = anthropic.AsyncAnthropic(api_key=api_key)
    message = await client.messages.create(
        model=model,
        max_tokens=1024,
        system=_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt_user}],
    )
    texto  = message.content[0].text
    tokens = message.usage.input_tokens + message.usage.output_tokens
    return texto, f"anthropic/{model}", tokens


# ------------------------------------------------------------------ #
# Função principal                                                     #
# ------------------------------------------------------------------ #

async def analisar_empresa(
    empresa: dict,
    lms: Optional[dict] = None,
    decisores: Optional[list] = None,
    mencoes: Optional[list] = None,
) -> dict:
    """
    Gera análise comercial da empresa via IA.
    Usa o primeiro provider com chave configurada no .env:
      GROQ_API_KEY   → Groq / Llama 3.3 70B (grátis)
      GEMINI_API_KEY → Google Gemini 1.5 Flash (grátis)
      ANTHROPIC_API_KEY → Claude Haiku (pago)
    """
    dados_texto = _montar_dados(empresa, lms, decisores or [], mencoes or [])
    prompt_user = _PROMPT_TEMPLATE.format(dados=dados_texto)

    # Seleciona provider disponível
    openai_key    = getattr(settings, "openai_api_key", "")
    groq_key      = getattr(settings, "groq_api_key", "")
    gemini_key    = getattr(settings, "gemini_api_key", "")
    anthropic_key = getattr(settings, "anthropic_api_key", "")

    if openai_key:
        chamar, provider_label = _chamar_openai, "OpenAI"
    elif groq_key:
        chamar, provider_label = _chamar_groq, "Groq"
    elif gemini_key:
        chamar, provider_label = _chamar_gemini, "Gemini"
    elif anthropic_key:
        chamar, provider_label = _chamar_claude, "Claude"
    else:
        raise ValueError(
            "Nenhuma chave de IA configurada. Adicione ao .env:\n"
            "  OPENAI_API_KEY (platform.openai.com)\n"
            "  GROQ_API_KEY   (grátis em console.groq.com)\n"
            "  GEMINI_API_KEY (grátis em aistudio.google.com)"
        )

    try:
        raw, model_id, tokens = await chamar(prompt_user)
        analise = _extrair_json(raw)
        analise["model"]        = model_id
        analise["tokens_usados"] = tokens
        logger.info(
            "[AnaliseIA] %s via %s — oportunidade=%s score=%s tokens=%d",
            empresa.get("razao_social"), provider_label,
            analise.get("oportunidade_woli"), analise.get("score"), tokens,
        )
        return analise

    except json.JSONDecodeError as e:
        logger.error("[AnaliseIA] Resposta não é JSON válido (%s): %s", provider_label, e)
        raise ValueError(f"A IA retornou resposta inválida: {e}")
    except httpx.HTTPStatusError as e:
        if e.response is None:
            raise ValueError(str(e))
        body = e.response.text[:300]
        logger.error("[AnaliseIA] Erro HTTP %s (%s): %s", e.response.status_code, provider_label, body)
        if e.response.status_code == 429:
            raise ValueError(f"Limite de requisições atingido na {provider_label}. Aguarde alguns minutos e tente novamente.")
        if e.response.status_code == 503:
            raise ValueError(f"Serviço {provider_label} temporariamente indisponível. Tente novamente em instantes.")
        if "credit" in body.lower() or "billing" in body.lower():
            raise ValueError(f"Saldo insuficiente na conta {provider_label}.")
        raise ValueError(f"Erro na API {provider_label}: {e.response.status_code}")
    except Exception as e:
        logger.error("[AnaliseIA] Erro inesperado (%s): %s", provider_label, e)
        raise
