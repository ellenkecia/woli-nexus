import asyncio
import random
import re
import httpx
from bs4 import BeautifulSoup
from typing import Optional
from urllib.parse import parse_qs, urlparse, unquote
from playwright.async_api import async_playwright, Page, Browser

from app.core.config import settings


# ============================================================
# Configuração
# ============================================================

KEYWORDS_CARGO = [
    "RH", "DHO", "Treinamento", "T&D", "Desenvolvimento Humano",
    "Recursos Humanos", "People", "Educação Corporativa",
    "Gestão de Pessoas", "Capital Humano",
]

KEYWORDS_EXECUTIVO = [
    "CEO", "CTO", "COO", "CFO", "CMO", "CIO", "CHRO", "CPO",
    "Diretor", "Director", "VP", "Vice-Presidente", "Vice Presidente",
    "Fundador", "Founder", "Co-Founder", "Co Founder",
    "Presidente", "President", "Sócio", "Partner", "Head",
    "Gerente Geral", "General Manager",
]


def _classificar_perfil(cargo: str) -> str:
    """Classifica o perfil pelo cargo."""
    if not cargo:
        return "outro"
    cargo_lower = cargo.lower()
    if any(kw.lower() in cargo_lower for kw in KEYWORDS_CARGO):
        return "decisor_rh"
    if any(kw.lower() in cargo_lower for kw in KEYWORDS_EXECUTIVO):
        return "executivo"
    return "outro"


def _extrair_seguidores(texto: str) -> Optional[int]:
    """Extrai número de seguidores/conexões do snippet."""
    if not texto:
        return None
    match = re.search(
        r"([\d][,\.\d]*)\s*(?:K\s+)?(?:followers?|seguidores?|connections?|conexões?)",
        texto, re.IGNORECASE
    )
    if not match:
        return None
    try:
        num = match.group(1).replace(".", "").replace(",", "")
        valor = int(num)
        # "1.5K followers" → 1500
        if "K" in match.group(0).upper():
            valor *= 1000
        return valor
    except ValueError:
        return None

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
]

VIEWPORTS = [
    {"width": 1366, "height": 768},
    {"width": 1920, "height": 1080},
    {"width": 1440, "height": 900},
]


# ============================================================
# Helpers
# ============================================================

async def _delay(min_s: float = 1.5, max_s: float = 4.0):
    await asyncio.sleep(random.uniform(min_s, max_s))


def _keyword_no_cargo(cargo: str) -> bool:
    """Verifica se o cargo contém pelo menos uma keyword obrigatória (AC 02)."""
    cargo_lower = cargo.lower()
    return any(kw.lower() in cargo_lower for kw in KEYWORDS_CARGO)


def _limpar_texto(texto: str) -> str:
    return re.sub(r"\s+", " ", texto).strip()


def _extrair_linkedin_url(texto: str) -> Optional[str]:
    match = re.search(r"https?://[a-z]{2,3}\.linkedin\.com/in/[\w\-]+", texto)
    return match.group(0) if match else None


def _resolver_href(href: str) -> str:
    """
    Decodifica hrefs de redirect do DuckDuckGo para a URL real.
    //duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.linkedin.com%2Fin%2F...
    """
    if not href:
        return href
    if href.startswith("//"):
        href = "https:" + href
    try:
        parsed = urlparse(href)
        if "duckduckgo.com" in parsed.netloc:
            params = parse_qs(parsed.query)
            uddg = params.get("uddg", [None])[0]
            if uddg:
                return unquote(uddg)
    except Exception:
        pass
    return href


def _extrair_cargo_snippet(snippet: str) -> Optional[str]:
    """
    Extrai cargo de snippets do LinkedIn no padrão:
    "Cargo na Empresa · Cidade" ou "Nome · Cargo na Empresa · Cidade"
    Retorna None se o snippet não tiver o padrão "X na/at Empresa" (evita extrair cidade como cargo).
    """
    if not snippet:
        return None
    texto = _limpar_texto(snippet)

    # Exige o padrão "algo na/no/em/at Empresa" — caso contrário não há cargo confiável
    m = re.match(r"^(.+?)\s+(?:na|no|em|at|@)\s+\S", texto, re.IGNORECASE)
    if not m:
        return None

    candidate = m.group(1).strip()

    # Se o candidato tem separador, pode ser "Nome · Cargo", "N seguidores · Cargo" ou "Cargo · extra"
    for sep in (" · ", " - ", " – "):
        if sep in candidate:
            partes = candidate.split(sep)
            primeira = partes[0].strip()
            segunda  = partes[1].strip() if len(partes) > 1 else ""
            # Caso "N seguidores/followers · Cargo": primeira parte é numérica — pega segunda
            if re.match(r"^\d", primeira):
                candidate = segunda
            # Caso "Nome Próprio · Cargo": primeira parece nome próprio — pega segunda
            elif re.match(r"^[A-ZÀ-Ú]\S+(\s+[A-ZÀ-Ú]\S+)+$", primeira):
                candidate = segunda
            else:
                candidate = primeira
            break

    # Cargo não deve ser um parágrafo — limita a 100 caracteres
    if candidate and len(candidate) > 100:
        return None
    return candidate if candidate else None


def _parsear_snippet(titulo: str, snippet: str, url: str) -> Optional[dict]:
    """
    Extrai nome, cargo, tipo_perfil e seguidores de um resultado de busca.
    - Nome: sempre vem do título ("Nome - Empresa | LinkedIn")
    - Cargo: snippet tem prioridade (cargo real); título é fallback
    """
    url = _resolver_href(url)

    if not url or "linkedin.com/in/" not in url:
        return None

    linkedin_url = _extrair_linkedin_url(url) or url
    seguidores = _extrair_seguidores(snippet) or _extrair_seguidores(titulo)

    # 1. Extrai nome do título (padrão: "Nome - Empresa | LinkedIn")
    nome = None
    cargo_titulo = None
    if titulo:
        texto = _limpar_texto(titulo)
        texto = re.sub(r"\s*[\|·]\s*linkedin.*$", "", texto, flags=re.IGNORECASE).strip()
        for sep in (" - ", " · ", " – ", " | "):
            if sep in texto:
                partes = texto.split(sep, 1)
                nome = partes[0].strip()
                cargo_titulo = partes[1].strip() if len(partes) > 1 else ""
                cargo_titulo = re.sub(r"\s*(na|no|em|at|@)\s+.*$", "", cargo_titulo, flags=re.IGNORECASE).strip() or None
                break
        if not nome:
            nome = _limpar_texto(re.sub(r"\s*[\|·\-–]\s*linkedin.*$", "", titulo, flags=re.IGNORECASE)) or None

    # 2. Extrai cargo do snippet (qualidade superior — contém o cargo real)
    cargo_snippet = _extrair_cargo_snippet(snippet)

    # 3. Escolhe o melhor cargo: snippet com keyword > título com keyword > snippet > título
    def _score(c):
        if not c:
            return 0
        return 2 if _classificar_perfil(c) != "outro" else 1

    if _score(cargo_snippet) >= _score(cargo_titulo):
        cargo = cargo_snippet or cargo_titulo
    else:
        cargo = cargo_titulo or cargo_snippet

    if nome:
        return {
            "nome":         nome,
            "cargo":        cargo,
            "linkedin_url": linkedin_url,
            "tipo_perfil":  _classificar_perfil(cargo) if cargo else "outro",
            "seguidores":   seguidores,
        }

    return None


# ============================================================
# Abordagem 0: Brave Search API
# Gratuito: 2.000 buscas/mês — requer BRAVE_API_KEY no .env
# Setup: brave.com/search/api → criar conta → copiar chave
# ============================================================

_BRAVE_HEADERS = lambda key: {
    "Accept": "application/json",
    "Accept-Encoding": "gzip",
    "X-Subscription-Token": key,
}

def _limpar_html(texto: str) -> str:
    """Remove tags HTML de snippets do Brave."""
    return re.sub(r"<[^>]+>", "", texto or "").strip()


async def _buscar_brave(empresa_nome: str) -> list[dict]:
    """
    Busca perfis LinkedIn via Brave Search API.
    Query ampla por empresa + keyword de cargo — filtra no parsing.
    """
    api_key = getattr(settings, "brave_api_key", "")
    if not api_key:
        return []

    resultados = []

    for keyword in KEYWORDS_CARGO[:5] + [k for k in KEYWORDS_EXECUTIVO[:4]]:
        query = f'"{empresa_nome}" {keyword} linkedin'
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(
                    "https://api.search.brave.com/res/v1/web/search",
                    headers=_BRAVE_HEADERS(api_key),
                    params={"q": query, "count": 10},
                )
                if resp.status_code != 200:
                    continue

                for item in resp.json().get("web", {}).get("results", []):
                    url     = item.get("url", "")
                    titulo  = _limpar_html(item.get("title", ""))
                    snippet = _limpar_html(item.get("description", ""))
                    perfil  = _parsear_snippet(titulo, snippet, url)
                    if perfil and not any(r["linkedin_url"] == perfil["linkedin_url"] for r in resultados):
                        resultados.append(perfil)

                if len(resultados) >= 15:
                    return resultados

        except (httpx.RequestError, httpx.TimeoutException):
            continue

        await _delay(0.2, 0.5)

    return resultados


# ============================================================
# Abordagem 1: Google Custom Search JSON API
# Gratuito: 100 buscas/dia — requer GOOGLE_API_KEY + GOOGLE_CX no .env
# Setup: console.cloud.google.com → Custom Search JSON API → API Key
#        cse.google.com → novo Search Engine → "Pesquisar na web inteira" → CX
# ============================================================

async def _buscar_google_api(empresa_nome: str) -> list[dict]:
    """
    Busca via Google Custom Search API (100/dia grátis).
    Busca pela empresa sem keyword no query — filtra pelo cargo no parsing.
    Isso evita resultados zero por query muito restritiva.
    """
    api_key = getattr(settings, "google_api_key", "")
    cx = getattr(settings, "google_cx", "")
    if not api_key or not cx:
        return []

    resultados = []
    # Uma única query ampla por empresa — retorna até 100 resultados em páginas de 10
    query = f'site:linkedin.com/in "{empresa_nome}"'

    for start in range(1, 51, 10):   # páginas 1, 11, 21, 31, 41 → até 50 resultados
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(
                    "https://www.googleapis.com/customsearch/v1",
                    params={
                        "key": api_key,
                        "cx": cx,
                        "q": query,
                        "num": 10,
                        "start": start,
                        "hl": "pt-BR",
                        "gl": "br",
                    },
                )
                if resp.status_code != 200:
                    break

                data = resp.json()
                items = data.get("items", [])
                if not items:
                    break

                for item in items:
                    perfil = _parsear_snippet(item.get("title", ""), item.get("snippet", ""), item.get("link", ""))
                    if perfil and not any(r["linkedin_url"] == perfil["linkedin_url"] for r in resultados):
                        resultados.append(perfil)

                if len(resultados) >= 15:
                    return resultados

        except (httpx.RequestError, httpx.TimeoutException):
            break

        await _delay(0.2, 0.5)

    return resultados


# ============================================================
# Abordagem 1: DuckDuckGo HTML (httpx — sem Playwright, sem CAPTCHA)
# ============================================================

async def _buscar_duckduckgo(empresa_nome: str) -> list[dict]:
    """
    Busca perfis LinkedIn via DuckDuckGo HTML (não bloqueia scrapers).
    """
    resultados = []
    headers = {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept-Language": "pt-BR,pt;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }

    for keyword in KEYWORDS_CARGO[:5]:
        query = f'site:linkedin.com/in "{empresa_nome}" "{keyword}"'
        url = f"https://html.duckduckgo.com/html/?q={query.replace(' ', '+')}&kl=br-pt"

        try:
            async with httpx.AsyncClient(headers=headers, follow_redirects=True, timeout=12.0) as client:
                resp = await client.post(
                    "https://html.duckduckgo.com/html/",
                    data={"q": query, "kl": "br-pt"},
                )
                if resp.status_code != 200:
                    continue

                soup = BeautifulSoup(resp.text, "lxml")

                for result in soup.select(".result"):
                    titulo_el = result.select_one(".result__title a")
                    snippet_el = result.select_one(".result__snippet")

                    if not titulo_el:
                        continue

                    href = _resolver_href(titulo_el.get("href", ""))
                    titulo = _limpar_texto(titulo_el.get_text())
                    snippet = _limpar_texto(snippet_el.get_text()) if snippet_el else ""

                    perfil = _parsear_snippet(titulo, snippet, href)
                    if perfil:
                        url_ja_existe = any(r["linkedin_url"] == perfil["linkedin_url"] for r in resultados)
                        if not url_ja_existe:
                            resultados.append(perfil)

                    if len(resultados) >= 15:
                        return resultados

        except (httpx.RequestError, httpx.TimeoutException):
            continue

        await _delay(1.5, 3.0)

    return resultados


# ============================================================
# Abordagem 2: Bing Search (httpx)
# ============================================================

async def _buscar_bing(empresa_nome: str) -> list[dict]:
    """Busca perfis LinkedIn via Bing. Query ampla, filtra cargo no parsing."""
    resultados = []
    headers = {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept-Language": "pt-BR,pt;q=0.9",
    }

    for keyword in KEYWORDS_CARGO[:4]:
        # keyword ainda na query do Bing porque ele lida bem com isso
        # sem aspas duplas para não ser tão restritivo
        query = f'site:linkedin.com/in "{empresa_nome}" {keyword}'

        try:
            async with httpx.AsyncClient(headers=headers, follow_redirects=True, timeout=12.0) as client:
                resp = await client.get(
                    "https://www.bing.com/search",
                    params={"q": query, "setlang": "pt-BR", "count": "20"},
                )
                if resp.status_code != 200:
                    continue

                soup = BeautifulSoup(resp.text, "lxml")

                for li in soup.select("li.b_algo"):
                    h2 = li.select_one("h2 a")
                    p = li.select_one("p, .b_caption p")

                    if not h2:
                        continue

                    href = h2.get("href", "")
                    titulo = _limpar_texto(h2.get_text())
                    snippet = _limpar_texto(p.get_text()) if p else ""

                    perfil = _parsear_snippet(titulo, snippet, href)
                    if perfil:
                        url_ja_existe = any(r["linkedin_url"] == perfil["linkedin_url"] for r in resultados)
                        if not url_ja_existe:
                            resultados.append(perfil)

                    if len(resultados) >= 15:
                        return resultados

        except (httpx.RequestError, httpx.TimeoutException):
            continue

        await _delay(1.5, 3.0)

    return resultados


# ============================================================
# Abordagem 3: LinkedIn Search direto via Playwright (fallback)
# ============================================================

async def _buscar_linkedin_direto(empresa_nome: str) -> list[dict]:
    """Fallback: LinkedIn Search direto com stealth Playwright."""
    resultados = []

    async with async_playwright() as p:
        ua = random.choice(USER_AGENTS)
        vp = random.choice(VIEWPORTS)

        browser = await p.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-blink-features=AutomationControlled"],
        )
        context = await browser.new_context(
            user_agent=ua,
            viewport=vp,
            locale="pt-BR",
        )
        await context.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', { get: () => undefined });"
        )
        page = await context.new_page()

        try:
            for keyword in KEYWORDS_CARGO[:3]:
                query = f"{empresa_nome} {keyword}"
                search_url = (
                    f"https://www.linkedin.com/search/results/people/"
                    f"?keywords={query.replace(' ', '%20')}&origin=GLOBAL_SEARCH_HEADER"
                )

                await page.goto(search_url, wait_until="domcontentloaded", timeout=20000)
                await _delay(3, 6)

                if "login" in page.url or "authwall" in page.url:
                    break

                cards = await page.query_selector_all(
                    "li.reusable-search__result-container, div.entity-result"
                )

                for card in cards:
                    try:
                        texto = await card.inner_text()
                        linhas = [l.strip() for l in texto.split("\n") if l.strip()]
                        nome = linhas[0] if linhas else None
                        cargo = linhas[1] if len(linhas) > 1 else None

                        link_el = await card.query_selector("a[href*='/in/']")
                        href = await link_el.get_attribute("href") if link_el else ""
                        linkedin_url = _extrair_linkedin_url(href) or href

                        if nome and cargo and _keyword_no_cargo(cargo):
                            url_ja_existe = any(r["linkedin_url"] == linkedin_url for r in resultados)
                            if not url_ja_existe:
                                resultados.append({"nome": nome, "cargo": cargo, "linkedin_url": linkedin_url})

                    except Exception:
                        continue

                    if len(resultados) >= 15:
                        break

                await _delay(4, 7)

        finally:
            await browser.close()

    return resultados


# ============================================================
# Função principal
# ============================================================

async def mapear_decisores(empresa_nome: str, max_resultados: int = 15) -> list[dict]:
    """
    Mapeia decisores de RH/DHO/T&D no LinkedIn.
    Ordem: Google Custom Search API → DuckDuckGo → Bing → LinkedIn direto.

    Para produção: configure GOOGLE_API_KEY + GOOGLE_CX no .env
    (gratuito: 100 buscas/dia em console.cloud.google.com)
    """
    import logging
    logger = logging.getLogger(__name__)

    resultados = []

    def _merge(novos: list[dict]):
        for r in novos:
            if r["linkedin_url"] not in [x["linkedin_url"] for x in resultados]:
                resultados.append(r)

    # 0. Brave Search API (primária — 2k/mês grátis, sem bloqueio)
    try:
        _merge(await _buscar_brave(empresa_nome))
        logger.info("[LinkedIn] Brave: %d resultado(s)", len(resultados))
    except Exception as e:
        logger.warning("[LinkedIn] Brave falhou: %s", e)

    if len(resultados) >= max_resultados:
        return resultados[:max_resultados]

    # 1. Google Custom Search API (fallback)
    try:
        _merge(await _buscar_google_api(empresa_nome))
        logger.info("[LinkedIn] Google CSE: %d resultado(s)", len(resultados))
    except Exception as e:
        logger.warning("[LinkedIn] Google CSE falhou: %s", e)

    if len(resultados) >= max_resultados:
        return resultados[:max_resultados]

    # 2. DuckDuckGo
    try:
        _merge(await _buscar_duckduckgo(empresa_nome))
        logger.info("[LinkedIn] DuckDuckGo: %d resultado(s)", len(resultados))
    except Exception as e:
        logger.warning("[LinkedIn] DuckDuckGo falhou: %s", e)

    if len(resultados) >= max_resultados:
        return resultados[:max_resultados]

    # 3. Bing
    try:
        _merge(await _buscar_bing(empresa_nome))
        logger.info("[LinkedIn] Bing: %d resultado(s)", len(resultados))
    except Exception as e:
        logger.warning("[LinkedIn] Bing falhou: %s", e)

    if len(resultados) >= 2:
        return resultados[:max_resultados]

    # 4. LinkedIn direto via Playwright (último recurso)
    try:
        _merge(await _buscar_linkedin_direto(empresa_nome))
        logger.info("[LinkedIn] Playwright direto: %d resultado(s)", len(resultados))
    except Exception as e:
        logger.warning("[LinkedIn] Playwright direto falhou: %s", e)

    return resultados[:max_resultados]
