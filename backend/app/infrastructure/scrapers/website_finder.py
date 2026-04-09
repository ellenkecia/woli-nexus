import re
import logging
import httpx
from bs4 import BeautifulSoup
from typing import Optional
from urllib.parse import urlparse

from app.core.config import settings

logger = logging.getLogger(__name__)

# Domínios que NUNCA são o site oficial de uma empresa
_BLOCKLIST = re.compile(
    r"(linkedin|facebook|instagram|twitter|youtube|tiktok|"
    r"reclameaqui|glassdoor|indeed|catho|vagas\.com|"
    r"google|bing|yahoo|wikipedia|gov\.br|receita\.fazenda|"
    r"cnpj\.info|cnpja|cnpj\.ws|brasilapi|receitaws|"
    r"jusbrasil|escavador|econodata|dnb\.com|"
    r"maps\.google|goo\.gl|bit\.ly|tinyurl)",
    flags=re.IGNORECASE,
)

_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "pt-BR,pt;q=0.9",
}


def _validar_url(url: str) -> Optional[str]:
    """Normaliza e valida se a URL pode ser um site corporativo."""
    if not url:
        return None
    try:
        if not url.startswith("http"):
            url = "https://" + url
        parsed = urlparse(url)
        host = parsed.netloc or parsed.path
        if not host or "." not in host:
            return None
        if _BLOCKLIST.search(host):
            return None
        # Retorna só o domínio raiz (sem path)
        return f"https://{host.lstrip('www.')}"
    except Exception:
        return None


async def _buscar_google_cse(query: str) -> Optional[str]:
    """Busca via Google Custom Search API se chaves estiverem configuradas."""
    api_key = getattr(settings, "google_api_key", "")
    cx = getattr(settings, "google_cx", "")
    if not api_key or not cx:
        return None

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                "https://www.googleapis.com/customsearch/v1",
                params={"key": api_key, "cx": cx, "q": query, "num": 5, "gl": "br", "hl": "pt-BR"},
            )
            if resp.status_code != 200:
                return None
            for item in resp.json().get("items", []):
                url = _validar_url(item.get("link", ""))
                if url:
                    return url
    except Exception as e:
        logger.warning("[WebsiteFinder] Google CSE falhou: %s", e)
    return None


async def _buscar_duckduckgo(query: str) -> Optional[str]:
    """Busca via DuckDuckGo HTML."""
    try:
        async with httpx.AsyncClient(headers=_HEADERS, follow_redirects=True, timeout=12.0) as client:
            resp = await client.post(
                "https://html.duckduckgo.com/html/",
                data={"q": query, "kl": "br-pt"},
            )
            if resp.status_code != 200:
                return None
            soup = BeautifulSoup(resp.text, "lxml")
            for result in soup.select(".result"):
                link_el = result.select_one(".result__title a")
                if not link_el:
                    continue
                url = _validar_url(link_el.get("href", ""))
                if url:
                    return url
    except Exception as e:
        logger.warning("[WebsiteFinder] DuckDuckGo falhou: %s", e)
    return None


async def _buscar_bing(query: str) -> Optional[str]:
    """Busca via Bing."""
    try:
        async with httpx.AsyncClient(headers=_HEADERS, follow_redirects=True, timeout=12.0) as client:
            resp = await client.get(
                "https://www.bing.com/search",
                params={"q": query, "setlang": "pt-BR", "count": "5"},
            )
            if resp.status_code != 200:
                return None
            soup = BeautifulSoup(resp.text, "lxml")
            for li in soup.select("li.b_algo"):
                h2 = li.select_one("h2 a")
                if not h2:
                    continue
                url = _validar_url(h2.get("href", ""))
                if url:
                    return url
    except Exception as e:
        logger.warning("[WebsiteFinder] Bing falhou: %s", e)
    return None


async def encontrar_website(nome_empresa: str, cidade: str = None) -> Optional[str]:
    """
    Tenta descobrir o site oficial de uma empresa pelo nome.
    Ordem: Google CSE → DuckDuckGo → Bing.
    Retorna a URL normalizada ou None.
    """
    # Monta query específica para encontrar site oficial
    cidade_str = f" {cidade}" if cidade else ""
    query = f'"{nome_empresa}"{cidade_str} site oficial'

    logger.info("[WebsiteFinder] buscando site para: %s", nome_empresa)

    url = await _buscar_google_cse(query)
    if url:
        logger.info("[WebsiteFinder] Google CSE encontrou: %s", url)
        return url

    url = await _buscar_duckduckgo(query)
    if url:
        logger.info("[WebsiteFinder] DuckDuckGo encontrou: %s", url)
        return url

    url = await _buscar_bing(query)
    if url:
        logger.info("[WebsiteFinder] Bing encontrou: %s", url)
        return url

    logger.info("[WebsiteFinder] nenhum site encontrado para: %s", nome_empresa)
    return None
