import httpx
import re
from urllib.parse import urlparse
from bs4 import BeautifulSoup
from typing import Optional


# ============================================================
# Assinaturas de cada LMS
# ============================================================

LMS_SIGNATURES = {
    # subdomains: apenas nomes EXCLUSIVOS dessa plataforma.
    # Termos genéricos (ead, lms, learn, treinamento) ficam em SUBDOMINIO_GENERICO
    # e não disparam detecção por nome — exigem evidência no HTML/headers.
    "Moodle": {
        "subdomains":    ["moodle"],
        "paths":         ["/moodle/", "/course/view.php", "/mod/forum/"],
        "meta_generator": ["moodle"],
        "html_keywords": ["MoodleSession", "moodleSessionTest", "M.cfg", "/moodle/lib/"],
        "headers":       [],
    },
    "Totvs": {
        "subdomains":    ["totvs", "rm", "rmeducacional"],
        "paths":         ["/rmeducacional", "/educacional", "/totvs", "/RM/"],
        "meta_generator": [],
        "html_keywords": ["TOTVS", "RM.Net", "rmeducacional", "portaleducacional"],
        "headers":       ["x-powered-by-totvs"],
    },
    "SuccessFactors": {
        "subdomains":    ["successfactors", "sfsf"],
        "paths":         ["/learning/", "/sf/", "/successfactors"],
        "meta_generator": [],
        "html_keywords": ["successfactors.com", "SAP SuccessFactors", "sfsf.com"],
        "headers":       [],
    },
    "Cornerstone": {
        "subdomains":    ["csod"],
        "paths":         ["/so/", "/ui/", "/saml/"],
        "meta_generator": [],
        "html_keywords": ["csod.com", "cornerstoneondemand.com", "CsodLearning"],
        "headers":       [],
    },
    "TalentLMS": {
        "subdomains":    ["talentlms"],
        "paths":         ["/index/user:logout", "/catalog/"],
        "meta_generator": ["talentlms"],
        "html_keywords": ["talentlms.com", "TalentLMS"],
        "headers":       [],
    },
    "Docebo": {
        "subdomains":    ["docebo"],
        "paths":         ["/learn/", "/docebo/"],
        "meta_generator": ["docebo"],
        "html_keywords": ["docebo.com", "DoceboLMS"],
        "headers":       [],
    },
    "Saber": {
        "subdomains":    ["saber"],
        "paths":         ["/saber/"],
        "meta_generator": [],
        "html_keywords": ["plataformasaber.com.br", "Saber LMS"],
        "headers":       [],
    },
    "Woli": {
        "subdomains":    [],          # padrão é {cliente}.woli.com.br — tratado separadamente
        "paths":         [],
        "meta_generator": ["woli"],
        "html_keywords": ["woli.com.br", "Woli EAD", "plataforma woli", "woli.com"],
        "headers":       [],
    },
}

# Plataformas que hospedam portais no padrão {slug}.plataforma
# Cada entrada: (dominio_plataforma, nome_lms, confianca)
PLATAFORMAS_HOSPEDAGEM = [
    ("woli.com.br",  "Woli",     95.0),
    ("ead.com.br",   "EAD",      75.0),
]

_SUFIXOS_JURIDICOS = re.compile(
    r"\b(s\.?a\.?|ltda\.?|me\.?|epp\.?|eireli\.?|s\/a"
    r"|transportes?|logistica|comercio|comercial|industria|industrias"
    r"|servicos|grupo|holding|do\s+brasil|de\s+brasil|brasil)\b",
    flags=re.IGNORECASE,
)

SUBDOMINIO_GENERICO = ["ead", "lms", "treinamento", "capacitacao", "aprendizado", "learn", "academy", "universidade"]

HEADERS_STEALTH = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
}


# ============================================================
# Helpers
# ============================================================

def _extrair_dominio(website: str) -> Optional[str]:
    if not website:
        return None
    if not website.startswith("http"):
        website = "https://" + website
    try:
        parsed = urlparse(website)
        host = parsed.netloc or parsed.path
        # Remove www.
        return re.sub(r"^www\.", "", host).strip("/")
    except Exception:
        return None


def _gerar_urls_para_checar(dominio: str) -> list[tuple[str, str]]:
    """
    Retorna lista de (url, descricao) para verificar presença de LMS.
    """
    urls = []

    # Subdomínios genéricos de LMS
    for sub in SUBDOMINIO_GENERICO:
        urls.append((f"https://{sub}.{dominio}", f"subdomain:{sub}"))

    # Subdomínios específicos de cada LMS
    for lms_nome, sig in LMS_SIGNATURES.items():
        for sub in sig["subdomains"]:
            urls.append((f"https://{sub}.{dominio}", lms_nome))

    # Paths no próprio domínio
    base = f"https://{dominio}"
    for lms_nome, sig in LMS_SIGNATURES.items():
        for path in sig["paths"]:
            urls.append((f"{base}{path}", lms_nome))

    # Remove duplicatas
    seen = set()
    unique = []
    for item in urls:
        if item[0] not in seen:
            seen.add(item[0])
            unique.append(item)
    return unique


def _analisar_html(html: str, url: str) -> Optional[tuple[str, float]]:
    """Analisa o HTML e retorna (lms_detectado, confiança) ou None."""
    soup = BeautifulSoup(html, "lxml")

    # Meta generator
    meta = soup.find("meta", attrs={"name": "generator"})
    if meta and meta.get("content"):
        content = meta["content"].lower()
        for lms_nome, sig in LMS_SIGNATURES.items():
            for kw in sig["meta_generator"]:
                if kw in content:
                    return (lms_nome, 95.0)

    html_lower = html.lower()
    url_lower = url.lower()

    for lms_nome, sig in LMS_SIGNATURES.items():
        html_hits = sum(1 for kw in sig["html_keywords"] if kw.lower() in html_lower)

        # Exige pelo menos 1 keyword no HTML — path na URL sozinho não prova nada
        if html_hits == 0:
            continue

        score = html_hits * 30

        # Path na URL reforça, mas não é suficiente sem HTML
        for path in sig["paths"]:
            if path.lower() in url_lower:
                score += 20

        if score >= 30:
            confianca = min(score, 90.0)
            return (lms_nome, float(confianca))

    return None


def _checar_headers(headers: dict) -> Optional[tuple[str, float]]:
    """Verifica headers HTTP por assinaturas de LMS."""
    headers_lower = {k.lower(): v.lower() for k, v in headers.items()}

    for lms_nome, sig in LMS_SIGNATURES.items():
        for h in sig["headers"]:
            if h in headers_lower:
                return (lms_nome, 80.0)

    powered_by = headers_lower.get("x-powered-by", "")
    server = headers_lower.get("server", "")

    for lms_nome in ["Moodle", "Totvs"]:
        if lms_nome.lower() in powered_by or lms_nome.lower() in server:
            return (lms_nome, 80.0)

    return None


# ============================================================
# Níveis de detecção
# ============================================================

async def _nivel1_subdomains(dominio: str, client: httpx.AsyncClient) -> Optional[dict]:
    """Nível 1: Checa subdomínios e paths conhecidos via httpx."""
    urls = _gerar_urls_para_checar(dominio)

    for url, hint in urls:
        try:
            resp = await client.get(url, follow_redirects=True, timeout=8.0)

            if resp.status_code not in (200, 301, 302, 403):
                continue

            # Checa headers primeiro
            resultado = _checar_headers(dict(resp.headers))
            if resultado:
                return {"lms": resultado[0], "url": str(resp.url), "confianca": resultado[1], "nivel": 1}

            # Checa HTML — exige evidência real no conteúdo
            if resp.status_code == 200 and resp.text:
                resultado = _analisar_html(resp.text, str(resp.url))
                if resultado:
                    return {"lms": resultado[0], "url": str(resp.url), "confianca": resultado[1], "nivel": 1}

        except (httpx.RequestError, httpx.TimeoutException):
            continue

    return None


async def _nivel2_site_principal(website: str, client: httpx.AsyncClient) -> Optional[dict]:
    """Nível 2: Analisa o site principal da empresa buscando links para LMS."""
    try:
        resp = await client.get(website, follow_redirects=True, timeout=10.0)
        if resp.status_code != 200 or not resp.text:
            return None

        # Checa headers
        resultado = _checar_headers(dict(resp.headers))
        if resultado:
            return {"lms": resultado[0], "url": website, "confianca": resultado[1], "nivel": 2}

        # Analisa HTML da homepage
        resultado = _analisar_html(resp.text, website)
        if resultado:
            return {"lms": resultado[0], "url": website, "confianca": resultado[1], "nivel": 2}

        # Busca links no HTML que apontem para LMS
        soup = BeautifulSoup(resp.text, "lxml")
        for tag in soup.find_all(href=True):
            href = tag.get("href", "").lower()
            for lms_nome, sig in LMS_SIGNATURES.items():
                for kw in sig["html_keywords"]:
                    if kw.lower() in href:
                        return {"lms": lms_nome, "url": href, "confianca": 75.0, "nivel": 2}

    except (httpx.RequestError, httpx.TimeoutException):
        pass

    return None


async def _nivel3_playwright(website: str) -> Optional[dict]:
    """Nível 3: Playwright para sites com JS pesado."""
    try:
        from playwright.async_api import async_playwright

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page(extra_http_headers=HEADERS_STEALTH)

            await page.goto(website, timeout=15000, wait_until="networkidle")
            content = await page.content()
            final_url = page.url

            resultado = _analisar_html(content, final_url)
            await browser.close()

            if resultado:
                return {"lms": resultado[0], "url": final_url, "confianca": resultado[1], "nivel": 3}

    except Exception:
        pass

    return None


# ============================================================
# Nível 0: Sonda em plataformas de hospedagem conhecidas
# ============================================================

def _gerar_slugs(nome: str) -> list[str]:
    """
    Gera candidatos de slug a partir do nome da empresa.
    "Zema Financeira S.A." → ["zema", "zemafinanceira", "zema-financeira",
                               "unizema", "unizemafinanceira", "uni-zema"]
    O prefixo "uni" é comum em universidades corporativas (ex: unizema.woli.com.br).
    """
    limpo = _SUFIXOS_JURIDICOS.sub("", nome.lower())
    limpo = re.sub(r"[^a-z0-9\s]", "", limpo).strip()
    palavras = [p for p in limpo.split() if p]
    if not palavras:
        return []

    base       = palavras[0]
    composto   = "".join(palavras)
    hifenizado = "-".join(palavras)

    return list(dict.fromkeys([
        base,
        composto,
        hifenizado,
        f"uni{base}",
        f"uni{composto}",
        f"uni-{base}",
        f"grupo{base}",
        f"grupo{composto}",
        f"grupo-{base}",
    ]))


async def _nivel0_plataformas(nome_empresa: str, client: httpx.AsyncClient) -> Optional[dict]:
    """
    Nível 0: testa {slug}.plataforma para cada plataforma de hospedagem conhecida.
    Se g10.woli.com.br responde → empresa usa Woli como LMS.
    """
    slugs = _gerar_slugs(nome_empresa)

    for dominio_plataforma, nome_lms, confianca in PLATAFORMAS_HOSPEDAGEM:
        for slug in slugs:
            url = f"https://{slug}.{dominio_plataforma}"
            try:
                resp = await client.get(url, follow_redirects=True, timeout=8.0)
                if resp.status_code in (200, 301, 302, 403):
                    return {
                        "lms":       nome_lms,
                        "url":       str(resp.url),
                        "confianca": confianca,
                        "nivel":     0,
                    }
            except (httpx.RequestError, httpx.TimeoutException):
                continue

    return None


# ============================================================
# Função principal
# ============================================================

async def detectar_lms(website: str = None, nome_empresa: str = None) -> Optional[dict]:
    """
    Detecta LMS da empresa em 4 níveis:
      0 — sonda {slug}.plataforma conhecida (ex: g10.woli.com.br)
      1 — subdomínios e paths do site da empresa
      2 — análise do site principal
      3 — Playwright (fallback para JS pesado)

    nome_empresa é opcional mas habilita o Nível 0.
    Retorna dict com lms, url, confianca, nivel — ou None se não detectado.
    """
    async with httpx.AsyncClient(headers=HEADERS_STEALTH, verify=False) as client:
        # Nível 0: plataformas de hospedagem (slug do nome → URL direta)
        if nome_empresa:
            resultado = await _nivel0_plataformas(nome_empresa, client)
            if resultado:
                return resultado

        if not website:
            return None

        if not website.startswith("http"):
            website = "https://" + website

        dominio = _extrair_dominio(website)
        if not dominio:
            return None

        # Nível 1: subdomínios e paths
        resultado = await _nivel1_subdomains(dominio, client)
        if resultado:
            return resultado

        # Nível 2: site principal
        resultado = await _nivel2_site_principal(website, client)
        if resultado:
            return resultado

    # Nível 3: Playwright (fallback)
    resultado = await _nivel3_playwright(website)
    return resultado
