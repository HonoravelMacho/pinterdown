import re
import requests
from urllib.parse import urlparse, urlunparse, parse_qs
from .config import HEADERS, DEFAULT_TIMEOUT

def resolve_url(url: str, timeout: int = DEFAULT_TIMEOUT) -> str:
    """Resolves short links (pin.it/...) and normalizes Pinterest URLs to canonical /pin/{id}/ format."""
    if not url.startswith("http://") and not url.startswith("https://"):
        url = "https://" + url

    try:
        response = requests.head(url, headers=HEADERS, allow_redirects=True, timeout=timeout)
        final_url = response.url
    except Exception:
        # Fallback to GET if HEAD fails
        try:
            response = requests.get(url, headers=HEADERS, allow_redirects=True, timeout=timeout, stream=True)
            final_url = response.url
            response.close()
        except Exception as e:
            raise RuntimeError(f"Erro ao resolver URL: {e}")

    # Extract Pin ID and build canonical pin URL
    pin_id = extract_pin_id(final_url)
    if pin_id and pin_id != "unknown":
        return f"https://www.pinterest.com/pin/{pin_id}/"

    # Fallback to general clean URL if no pin id found
    parsed = urlparse(final_url)
    clean_path = parsed.path.rstrip('/')
    cleaned = urlunparse((parsed.scheme, parsed.netloc, clean_path, '', '', ''))
    return cleaned

def extract_pin_id(url: str) -> str:
    """Extracts the Pin ID from a normalized Pinterest URL."""
    match = re.search(r'/pin/(\d+)', url)
    if match:
        return match.group(1)
    # fallback to any digits sequence in path
    parts = [p for p in url.split('/') if p.isdigit()]
    if parts:
        return parts[-1]
    return "unknown"
