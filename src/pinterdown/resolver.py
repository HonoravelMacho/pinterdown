import re
import requests
from urllib.parse import urlparse, urlunparse, parse_qs, unquote
from .config import HEADERS, DEFAULT_TIMEOUT

def resolve_url(url: str, timeout: int = DEFAULT_TIMEOUT, debug: bool = False) -> str:
    """Resolves short links (pin.it/...) and normalizes Pinterest URLs to canonical /pin/{id}/ format."""
    if not url.startswith("http://") and not url.startswith("https://"):
        url = "https://" + url

    if debug:
        print(f"[DEBUG] URL inicial: {url}")

    try:
        response = requests.get(url, headers=HEADERS, allow_redirects=True, timeout=timeout)
    except Exception as e:
        raise RuntimeError(f"Erro ao resolver URL: {e}")

    if debug:
        print(f"[DEBUG] URL final da requisição: {response.url}")
        print(f"[DEBUG] Histórico de redirecionamentos ({len(response.history)}):")
        for h in response.history:
            print(f"[DEBUG]   {h.status_code} -> {h.url} (Location: {h.headers.get('Location')})")

    candidates = [response.url]
    for h in response.history:
        if h.url:
            candidates.append(h.url)
        loc = h.headers.get("Location")
        if loc:
            candidates.append(loc)

    for c in list(candidates):
        try:
            parsed = urlparse(c)
            qs = parse_qs(parsed.query)
            if "next" in qs:
                candidates.append(unquote(qs["next"][0]))
        except Exception:
            pass

    pin_id = "unknown"
    for c in candidates:
        pid = extract_pin_id(c)
        if pid and pid != "unknown":
            pin_id = pid
            break

    if debug:
        print(f"[DEBUG] Pin ID extraído: {pin_id}")

    if pin_id == "unknown":
        raise RuntimeError("Não foi possível identificar o ID do Pin na URL fornecida.")

    canonical_url = f"https://www.pinterest.com/pin/{pin_id}/"
    if debug:
        print(f"[DEBUG] URL canônica resolvida: {canonical_url}")
    return canonical_url

def extract_pin_id(url: str) -> str:
    """Extracts the numeric Pin ID from a Pinterest URL or path string."""
    if not url:
        return "unknown"
    match = re.search(r'/pin/(\d+)', url)
    if match:
        return match.group(1)
    parts = [p for p in url.split('/') if p.isdigit()]
    if parts:
        return parts[-1]
    return "unknown"
