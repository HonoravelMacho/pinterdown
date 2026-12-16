import json
import os
import re
from bs4 import BeautifulSoup
import requests
from urllib.parse import urlparse
from .config import HEADERS, DEFAULT_TIMEOUT
from .resolver import extract_pin_id

def parse_cookie_string(cookie_str: str) -> dict:
    """Parses a cookie string into a dictionary."""
    cookies = {}
    if not cookie_str:
        return cookies
    for item in cookie_str.split(';'):
        if '=' in item:
            k, v = item.split('=', 1)
            cookies[k.strip()] = v.strip()
    return cookies

def is_valid_media_url(url: str) -> bool:
    """Validates that a media URL is a real pin media asset and not a placeholder, avatar, or UI icon."""
    if not url or not isinstance(url, str):
        return False
    lower = url.lower()
    
    invalid_keywords = [
        'avatar', 'profile', 'user', '140x140', '75x75', 'icon', 'logo', 
        'emoji', 'badge', 'placeholder', 'default', 'blank', 'loading',
        'sprite', 'button', 'banner'
    ]
    for kw in invalid_keywords:
        if kw in lower:
            return False
            
    if 'i.pinimg.com' in lower or '.mp4' in lower or '.m3u8' in lower:
        return True
        
    return False

def extract_media_info(url: str, timeout: int = DEFAULT_TIMEOUT, debug: bool = False, cookie_str: str = None) -> dict:
    """Extracts confirmed real media info for a Pinterest Pin, prioritizing video streams over thumbnails."""
    pin_id = extract_pin_id(url)
    if debug:
        print(f"[DEBUG] Extraindo mídia para URL: {url} (Pin ID: {pin_id})")

    raw_cookies = cookie_str or os.environ.get("PINTEREST_COOKIES", "")
    cookies = parse_cookie_string(raw_cookies)

    try:
        resp = requests.get(url, headers=HEADERS, cookies=cookies, timeout=timeout)
        resp.raise_for_status()
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            raise RuntimeError("Pin não encontrado ou removido (404).")
        elif e.response.status_code == 403:
            raise RuntimeError("Acesso negado ao Pin (Pin privado ou bloqueio anti-bot do Pinterest).")
        else:
            raise RuntimeError(f"Erro HTTP {e.response.status_code} ao acessar o Pin.")
    except Exception as e:
        raise RuntimeError(f"Erro de rede ao extrair dados do Pin: {e}")

    soup = BeautifulSoup(resp.text, 'html.parser')

    # Extract title
    title = ""
    og_title = soup.find("meta", property="og:title")
    if og_title and og_title.get("content"):
        title = og_title["content"].strip()
    if not title:
        title_tag = soup.find("title")
        if title_tag:
            title = title_tag.text.split('|')[0].strip()

    media_type = "image"
    media_url = None
    resolution = "original"
    source_method = None

    # PRIORITY 1: Check for video first (og:video, .mp4 regex in HTML, PWS JSON videos)
    og_video = soup.find("meta", property="og:video") or soup.find("meta", property="og:video:secure_url") or soup.find("meta", property="og:video:url")
    if og_video and og_video.get("content"):
        vid_url = og_video["content"]
        if is_valid_media_url(vid_url):
            media_type = "video"
            media_url = vid_url
            source_method = "OpenGraph og:video"

    # Check raw HTML for .mp4 video URLs if not found in og:video
    if not media_url:
        mp4_matches = re.findall(r'https?://[^\s<>"]+?\.mp4(?:\?[^\s<>"]*)?', resp.text)
        valid_mp4s = [v for v in mp4_matches if is_valid_media_url(v)]
        if valid_mp4s:
            media_type = "video"
            media_url = valid_mp4s[0]
            source_method = "HTML Regex .mp4"

    # Check PWS JSON for videos
    if not media_url:
        script_tag = soup.find("script", id="__PWS_DATA__")
        if script_tag and script_tag.string:
            try:
                pws_data = json.loads(script_tag.string)
                pin_info = _find_pin_in_json(pws_data)
                if pin_info:
                    videos = pin_info.get("videos") or pin_info.get("video_list")
                    if videos:
                        best_vid = _select_best_video(videos)
                        if best_vid and "url" in best_vid and is_valid_media_url(best_vid["url"]):
                            media_type = "video"
                            media_url = best_vid["url"]
                            resolution = f"{best_vid.get('width', '')}x{best_vid.get('height', '')}".strip('x')
                            source_method = "PWS JSON video"
            except Exception:
                pass

    # PRIORITY 2: If no video found, check for image (OpenGraph og:image or PWS JSON images)
    if not media_url:
        og_image = soup.find("meta", property="og:image")
        if og_image and og_image.get("content"):
            img_url = og_image["content"]
            img_url = re.sub(r'/\d+x/', '/originals/', img_url)
            if is_valid_media_url(img_url):
                media_type = "image"
                media_url = img_url
                source_method = "OpenGraph og:image"

    if not media_url and script_tag and script_tag.string:
        try:
            pws_data = json.loads(script_tag.string)
            pin_info = _find_pin_in_json(pws_data)
            if pin_info:
                images = pin_info.get("images") or pin_info.get("image_spec_fluids")
                if images:
                    best_img = _select_best_image(images)
                    if best_img and "url" in best_img:
                        img_url = best_img["url"]
                        img_url = re.sub(r'/\d+x/', '/originals/', img_url)
                        if is_valid_media_url(img_url):
                            media_type = "image"
                            media_url = img_url
                            resolution = f"{best_img.get('width', '')}x{best_img.get('height', '')}".strip('x')
                            source_method = "PWS JSON image"
        except Exception:
            pass

    if debug:
        print(f"[DEBUG] Tipo detectado: {media_type}")
        print(f"[DEBUG] Método de extração utilizado: {source_method}")
        print(f"[DEBUG] URL de mídia confirmada: {media_url}")

    if not media_url or not is_valid_media_url(media_url):
        raise RuntimeError("Não foi possível confirmar a mídia real (vídeo ou imagem) deste Pin.")

    return {
        "pin_id": pin_id,
        "type": media_type,
        "url": media_url,
        "title": title if title and title != "Pinterest" else f"pin_{pin_id}",
        "ext": "mp4" if media_type == "video" else media_url.rsplit(".", 1)[1].split("?")[0].lower(),
        "resolution": resolution or "original"
    }

def _find_pin_in_json(data):
    if isinstance(data, dict):
        if "images" in data or "videos" in data or "pinJoin" in data:
            if "images" in data or "videos" in data:
                return data
        for k, v in data.items():
            res = _find_pin_in_json(v)
            if res:
                return res
    elif isinstance(data, list):
        for item in data:
            res = _find_pin_in_json(item)
            if res:
                return res
    return None

def _select_best_video(videos):
    if isinstance(videos, dict):
        best = None
        max_res = 0
        for k, v in videos.items():
            if isinstance(v, dict) and "url" in v and is_valid_media_url(v["url"]):
                res = v.get("width", 0) * v.get("height", 0)
                if res >= max_res:
                    max_res = res
                    best = v
        return best or list(videos.values())[0] if videos else None
    elif isinstance(videos, list) and videos:
        valid = [x for x in videos if isinstance(x, dict) and "url" in x and is_valid_media_url(x["url"])]
        if valid:
            return max(valid, key=lambda x: x.get("width", 0) * x.get("height", 0))
    return None

def _select_best_image(images):
    if isinstance(images, dict):
        best = None
        max_res = 0
        for k, v in images.items():
            if isinstance(v, dict) and "url" in v:
                url = v["url"]
                if is_valid_media_url(url):
                    res = v.get("width", 0) * v.get("height", 0)
                    if res >= max_res:
                        max_res = res
                        best = v
        return best or list(images.values())[0] if images else None
    return None
