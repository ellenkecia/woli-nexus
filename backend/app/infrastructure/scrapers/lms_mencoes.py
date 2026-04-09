import asyncio
import logging
import re
import time
import httpx
from bs4 import BeautifulSoup
from app.core.config import settings

logger = logging.getLogger(__name__)

# Brave free tier: 1 QPS. Throttle global para evitar 429.
_brave_last_call: float = 0.0
_BRAVE_MIN_INTERVAL: float = 1.2  # segundos entre chamadas


async def _throttle_brave() -> None:
    global _brave_last_call
    now = time.monotonic()
    wait = _BRAVE_MIN_INTERVAL - (now - _brave_last_call)
    if wait > 0:
        await asyncio.sleep(wait)
    _brave_last_call = time.monotonic()

_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "pt-BR,pt;q=0.9",
}

# ------------------------------------------------------------------ #
# Keywords de LMS / plataforma (só estas consomem chamadas de busca)  #
# ------------------------------------------------------------------ #
_KEYWORDS_LMS = [
    "EAD", "LMS", "Moodle", "treinamento online", "capacitação",
    "educação corporativa", "universidade corporativa", "portal de treinamento",
    "Totvs", "SuccessFactors", "TalentLMS", "Docebo", "woli",
]

_KEYWORDS_MIDIA = [
    "prêmio", "premiação", "case de sucesso", "inovação RH", "destaque",
]

# Portais de notícia brasileiros (usados na busca web fallback)
_PORTAIS_NOTICIAS = [
    "site:g1.globo.com",
    "site:valor.com.br",
    "site:exame.com",
    "site:folha.uol.com.br",
    "site:estadao.com.br",
    "site:infomoney.com.br",
    "site:r7.com",
    "site:uol.com.br",
]

# Plataformas que hospedam portais no padrão {slug}.plataforma.com.br
_PLATAFORMAS_SLUG = [
    "woli.com.br",
    "ead.com.br",
]

_SUFIXOS_JURIDICOS = re.compile(
    r"\b(s\.?a\.?|ltda\.?|me\.?|epp\.?|eireli\.?|s\/a"
    r"|transportes?|logistica|comercio|comercial|industria|industrias"
    r"|servicos|grupo|holding|do brasil|de brasil|brasil)\b",
    flags=re.IGNORECASE,
)


def _gerar_slugs(nome: str) -> list[str]:
    limpo = _SUFIXOS_JURIDICOS.sub("", nome.lower())
    limpo = re.sub(r"[^a-z0-9\s]", "", limpo).strip()
    palavras = [p for p in limpo.split() if p]
    if not palavras:
        return []
    slugs = [palavras[0], "".join(palavras), "-".join(palavras)]
    return list(dict.fromkeys(slugs))


# Sufixos jurídicos PUROS — não remove palavras do nome da empresa
_SUFIXOS_JURIDICOS_PUROS = re.compile(
    r"\b(s\.?a\.?|ltda\.?|me\.?|epp\.?|eireli\.?|s\/a|do brasil|de brasil)\b",
    flags=re.IGNORECASE,
)


def _nome_para_busca(nome: str) -> str:
    """
    Normaliza razão social / nome fantasia para usar em buscas web.
    Ex: "G10 - TRANSPORTES S.A." → "G10 Transportes"
        "MAGAZINE LUIZA S.A."    → "Magazine Luiza"
        "EMPRESA ABC LTDA"       → "Empresa Abc"
    Remove apenas sufixos jurídicos puros (S.A., LTDA), preservando
    palavras descritivas do negócio (Transportes, Logística, etc.).
    """
    # Remove apenas sufixos jurídicos puros
    limpo = _SUFIXOS_JURIDICOS_PUROS.sub("", nome)
    # Remove traço usado como separador estético em razões sociais
    limpo = re.sub(r"\s*-\s*", " ", limpo)
    # Remove pontuação restante
    limpo = re.sub(r"[^\w\s]", "", limpo)
    # Title case e compacta espaços
    limpo = " ".join(w.title() for w in limpo.split() if w)
    return limpo


def _limpar(texto: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", texto or "")).strip()


def _dedup(lista: list[dict]) -> list[dict]:
    seen = set()
    result = []
    for item in lista:
        url = item.get("url", "")
        if url and url not in seen:
            seen.add(url)
            result.append(item)
    return result


# ============================================================ #
# Motores de busca                                             #
# ============================================================ #

async def _brave_web(query: str) -> list[dict]:
    """Busca web via Brave Search API."""
    api_key = getattr(settings, "brave_api_key", "")
    if not api_key:
        return []
    await _throttle_brave()
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                "https://api.search.brave.com/res/v1/web/search",
                headers={"Accept": "application/json", "Accept-Encoding": "gzip", "X-Subscription-Token": api_key},
                params={"q": query, "count": 10, "country": "br"},
            )
            if resp.status_code != 200:
                logger.debug("[Mencoes] Brave web %d para query: %s", resp.status_code, query)
                return []
            return [
                {
                    "url":     item.get("url", ""),
                    "titulo":  _limpar(item.get("title", "")),
                    "snippet": _limpar(item.get("description", "")),
                    "fonte":   "Brave",
                }
                for item in resp.json().get("web", {}).get("results", [])
                if item.get("url")
            ]
    except Exception as e:
        logger.warning("[Mencoes] Brave web falhou: %s", e)
        return []


async def _brave_news(query: str) -> list[dict]:
    """Busca notícias via Brave News API (endpoint dedicado)."""
    api_key = getattr(settings, "brave_api_key", "")
    if not api_key:
        return []
    await _throttle_brave()
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                "https://api.search.brave.com/res/v1/news/search",
                headers={"Accept": "application/json", "Accept-Encoding": "gzip", "X-Subscription-Token": api_key},
                params={"q": query, "count": 20, "country": "br"},
            )
            if resp.status_code != 200:
                logger.debug("[Mencoes] Brave news %d para query: %s", resp.status_code, query)
                return []
            return [
                {
                    "url":     item.get("url", ""),
                    "titulo":  _limpar(item.get("title", "")),
                    "snippet": _limpar(item.get("description", "")),
                    "data":    item.get("age", ""),
                    "fonte":   item.get("meta_url", {}).get("hostname", "Brave News"),
                }
                for item in resp.json().get("results", [])
                if item.get("url")
            ]
    except Exception as e:
        logger.warning("[Mencoes] Brave news falhou: %s", e)
        return []


async def _google_cse(query: str) -> list[dict]:
    api_key = getattr(settings, "google_api_key", "")
    cx = getattr(settings, "google_cx", "")
    if not api_key or not cx:
        return []
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                "https://www.googleapis.com/customsearch/v1",
                params={"key": api_key, "cx": cx, "q": query, "num": 10, "gl": "br", "hl": "pt-BR"},
            )
            if resp.status_code != 200:
                return []
            return [
                {
                    "url":     item.get("link", ""),
                    "titulo":  _limpar(item.get("title", "")),
                    "snippet": _limpar(item.get("snippet", "")),
                    "fonte":   "Google",
                }
                for item in resp.json().get("items", [])
                if item.get("link")
            ]
    except Exception as e:
        logger.warning("[Mencoes] Google CSE falhou: %s", e)
        return []


async def _duckduckgo(query: str) -> list[dict]:
    try:
        async with httpx.AsyncClient(headers=_HEADERS, follow_redirects=True, timeout=12.0) as client:
            resp = await client.post("https://html.duckduckgo.com/html/", data={"q": query, "kl": "br-pt"})
            if resp.status_code != 200:
                return []
            soup = BeautifulSoup(resp.text, "lxml")
            resultados = []
            for r in soup.select(".result"):
                link_el = r.select_one(".result__title a")
                snippet_el = r.select_one(".result__snippet")
                if not link_el:
                    continue
                url = link_el.get("href", "")
                if not url or url.startswith("https://duckduckgo"):
                    continue
                resultados.append({
                    "url":     url,
                    "titulo":  _limpar(link_el.get_text()),
                    "snippet": _limpar(snippet_el.get_text()) if snippet_el else "",
                    "fonte":   "DuckDuckGo",
                })
            return resultados
    except Exception as e:
        logger.debug("[Mencoes] DuckDuckGo falhou: %s", e)
        return []


async def _bing(query: str) -> list[dict]:
    try:
        async with httpx.AsyncClient(headers=_HEADERS, follow_redirects=True, timeout=12.0) as client:
            resp = await client.get("https://www.bing.com/search", params={"q": query, "setlang": "pt-BR", "count": "10"})
            if resp.status_code != 200:
                return []
            soup = BeautifulSoup(resp.text, "lxml")
            resultados = []
            for li in soup.select("li.b_algo"):
                h2 = li.select_one("h2 a")
                p = li.select_one("p, .b_caption p")
                if not h2:
                    continue
                url = h2.get("href", "")
                if not url:
                    continue
                resultados.append({
                    "url":     url,
                    "titulo":  _limpar(h2.get_text()),
                    "snippet": _limpar(p.get_text()) if p else "",
                    "fonte":   "Bing",
                })
            return resultados
    except Exception as e:
        logger.warning("[Mencoes] Bing falhou: %s", e)
        return []


async def _buscar(query: str) -> list[dict]:
    """Cascata de fontes: Brave → Google CSE → DuckDuckGo → Bing."""
    for fonte in [_brave_web, _google_cse, _duckduckgo, _bing]:
        resultado = await fonte(query)
        if resultado:
            return resultado
        await asyncio.sleep(0.2)
    return []


# ============================================================ #
# Sonda direta de subdomínios                                  #
# ============================================================ #

async def _sondar_subdominio_plataformas(empresa_nome: str) -> list[dict]:
    slugs = _gerar_slugs(empresa_nome)
    resultados = []

    async with httpx.AsyncClient(headers=_HEADERS, follow_redirects=True, timeout=8.0, verify=False) as client:
        for plataforma in _PLATAFORMAS_SLUG:
            for slug in slugs:
                url = f"https://{slug}.{plataforma}"
                try:
                    resp = await client.get(url)
                    if resp.status_code in (200, 301, 302, 403):
                        titulo = url
                        if resp.status_code == 200 and resp.text:
                            from bs4 import BeautifulSoup as _BS
                            soup = _BS(resp.text, "lxml")
                            tag = soup.find("title")
                            if tag and tag.get_text(strip=True):
                                titulo = tag.get_text(strip=True)
                        resultados.append({
                            "url":     str(resp.url),
                            "titulo":  titulo,
                            "snippet": f"Portal encontrado em {plataforma} para slug '{slug}'",
                            "keyword": plataforma,
                            "grupo":   "LMS / Plataforma",
                            "fonte":   "Sonda direta",
                        })
                        logger.info("[Mencoes] Sonda encontrou: %s", url)
                        break
                except Exception:
                    continue

    return resultados


# ============================================================ #
# Buscas especializadas                                        #
# ============================================================ #

async def _buscar_noticias(empresa_nome: str) -> list[dict]:
    """
    Busca notícias em portais jornalísticos.
    Usa Brave News API (endpoint dedicado) como fonte primária.
    Fallback: busca web restrita aos principais portais BR.
    """
    resultados = []

    # 1. Brave News API — mais preciso para notícias
    noticias = await _brave_news(empresa_nome)
    for r in noticias:
        r["keyword"] = "notícia"
        r["grupo"]   = "Notícias"
    resultados.extend(noticias)

    if len(resultados) >= 10:
        return resultados

    # 2. Fallback: busca web nos 4 maiores portais
    for portal in _PORTAIS_NOTICIAS[:4]:
        if len(resultados) >= 15:
            break
        query = f'"{empresa_nome}" {portal}'
        parcial = await _buscar(query)
        for r in parcial:
            r["keyword"] = portal.replace("site:", "")
            r["grupo"]   = "Notícias"
        resultados.extend(parcial)
        await asyncio.sleep(0.3)

    return resultados


async def _buscar_instagram(empresa_nome: str) -> list[dict]:
    """
    Busca perfil e posts da empresa no Instagram.
    Retorna o perfil oficial (se encontrado) + posts recentes.
    """
    resultados = []

    # Busca ampla: perfil + posts
    query = f'"{empresa_nome}" site:instagram.com'
    parcial = await _buscar(query)

    # Separa perfil (instagram.com/slug) de posts
    for r in parcial:
        url = r.get("url", "")
        # Perfil: instagram.com/slug (sem /p/)
        if re.match(r"https?://(www\.)?instagram\.com/[^/]+/?$", url):
            r["keyword"] = "Perfil Instagram"
            r["grupo"]   = "Instagram"
        else:
            r["keyword"] = "Post Instagram"
            r["grupo"]   = "Instagram"
        resultados.append(r)

    return resultados


async def _buscar_linkedin_empresa(empresa_nome: str) -> list[dict]:
    """Busca página oficial da empresa no LinkedIn."""
    query = f'"{empresa_nome}" site:linkedin.com/company'
    parcial = await _buscar(query)
    for r in parcial:
        r["keyword"] = "LinkedIn Empresa"
        r["grupo"]   = "LinkedIn"
    return parcial


async def _buscar_lms(empresa_nome: str) -> list[dict]:
    """Busca menções de plataformas LMS/EAD relacionadas à empresa."""
    resultados = []
    for keyword in _KEYWORDS_LMS:
        query = f'"{empresa_nome}" {keyword}'
        parcial = await _buscar(query)
        for r in parcial:
            r["keyword"] = keyword
            r["grupo"]   = "LMS / Plataforma"
        resultados.extend(parcial)
        await asyncio.sleep(0.3)
        if len(resultados) >= 20:
            break
    return resultados


async def _buscar_midia(empresa_nome: str) -> list[dict]:
    """Busca prêmios, cases e destaque em mídia."""
    resultados = []
    for keyword in _KEYWORDS_MIDIA:
        query = f'"{empresa_nome}" {keyword}'
        parcial = await _buscar(query)
        for r in parcial:
            r["keyword"] = keyword
            r["grupo"]   = "Mídia / Prêmios"
        resultados.extend(parcial)
        await asyncio.sleep(0.3)
        if len(resultados) >= 10:
            break
    return resultados


# ============================================================ #
# Função principal                                             #
# ============================================================ #

async def buscar_mencoes_lms(empresa_nome: str, max_resultados: int = 60) -> list[dict]:  # noqa: C901
    """
    Busca menções da empresa em múltiplas fontes:
    - Sonda direta de subdomínios (ex: g10.woli.com.br)
    - Notícias em portais jornalísticos (Brave News + portais BR)
    - Instagram (perfil + posts)
    - LinkedIn Empresa
    - Plataformas LMS / EAD
    - Mídia / Prêmios

    Retorna lista de {url, titulo, snippet, keyword, grupo, fonte, data?}.
    """
    # Nome normalizado para buscas em redes sociais / notícias
    nome_busca = _nome_para_busca(empresa_nome)
    logger.info("[Mencoes] Buscando '%s' (de '%s')", nome_busca, empresa_nome)

    todos = []

    # 1. Sonda direta — usa nome original para gerar slugs
    sondas = await _sondar_subdominio_plataformas(empresa_nome)
    todos.extend(sondas)
    logger.info("[Mencoes] Sonda: %d", len(sondas))

    # 2. Instagram — nome normalizado (ex: "G10 Transportes" em vez de "G10 - TRANSPORTES S.A.")
    insta = await _buscar_instagram(nome_busca)
    todos.extend(insta)
    logger.info("[Mencoes] Instagram: %d", len(insta))

    # 3. LinkedIn Empresa — nome normalizado
    linkedin = await _buscar_linkedin_empresa(nome_busca)
    todos.extend(linkedin)
    logger.info("[Mencoes] LinkedIn: %d", len(linkedin))

    # 4. Notícias — nome normalizado
    noticias = await _buscar_noticias(nome_busca)
    todos.extend(noticias)
    logger.info("[Mencoes] Noticias: %d", len(noticias))

    # 5. LMS / Plataforma — nome original (mais preciso para buscas técnicas)
    lms = await _buscar_lms(empresa_nome)
    todos.extend(lms)
    logger.info("[Mencoes] LMS: %d", len(lms))

    # 6. Mídia / Prêmios — nome normalizado
    midia = await _buscar_midia(nome_busca)
    todos.extend(midia)
    logger.info("[Mencoes] Midia: %d", len(midia))

    total = _dedup(todos)[:max_resultados]
    logger.info("[Mencoes] Total final: %d", len(total))
    return total
