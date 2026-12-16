import json
import re
from bs4 import BeautifulSoup
import requests
from urllib.parse import urlparse
from .config import HEADERS, DEFAULT_TIMEOUT

def extract_media_info(url: str, timeout: int = DEFAULT_TIMEOUT) -> dict:
    """Extracts media info using a 3-tier strategy: OpenGraph, PWS JSON, and Regex HTML scanning."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout)
        resp.raise_for_status()
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 404:
            raise RuntimeError("Pin não encontrado ou removido (404).")
        elif e.response.status_code == 403:
            raise RuntimeError("Acesso negado ao Pin (possível Pin privado, restrito ou bloqueio anti-bot).")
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

    # TIER 1: OpenGraph meta tags
    og_video = soup.find("meta", property="og:video") or soup.find("meta", property="og:video:secure_url")
    if og_video and og_video.get("content"):
        media_type = "video"
        media_url = og_video["content"]

    if not media_url:
        og_image = soup.find("meta", property="og:image")
        if og_image and og_image.get("content"):
            media_type = "image"
            media_url = og_image["content"]
            media_url = re.sub(r'/\d+x/', '/originals/', media_url)

    # TIER 2: PWS JSON data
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
                        if best_vid and "url" in best_vid:
                            media_type = "video"
                            media_url = best_vid["url"]
                            resolution = f"{best_vid.get('width', '')}x{best_vid.get('height', '')}".strip('x')
                    
                    if not media_url:
                        images = pin_info.get("images") or pin_info.get("image_spec_fluids")
                        if images:
                            best_img = _select_best_image(images)
                            if best_img and "url" in best_img:
                                media_type = "image"
                                media_url = best_img["url"]
                                resolution = f"{best_img.get('width', '')}x{best_img.get('height', '')}".strip('x')
            except Exception:
                pass

    # TIER 3: Regex scanning in raw HTML text for original image/video URLs
    if not media_url:
        # Search for .mp4 video URLs first
        video_matches = re.findall(r'https?://[^\s<>"]+?\.mp4(?:\?[^\s<>"]*)?', resp.text)
        if video_matches:
            media_type = "video"
            media_url = video_matches[0]
        else:
            # Search for originals image URLs
            img_matches = re.findall(r'https://i\.pinimg\.com/originals/[a-zA-Z0-9/_-]+\.(?:jpg|png|webp|gif)', resp.text)
            if img_matches:
                media_type = "image"
                media_url = img_matches[0]
            else:
                # Any pinimg image URL
                any_img = re.findall(r'https://i\.pinimg\.com/[a-zA-Z0-9/_-]+\.(?:jpg|png|webp|gif)', resp.text)
                if any_img:
                    media_type = "image"
                    media_url = re.sub(r'/\d+x/', '/originals/', any_img[0])

    if not media_url:
        raise RuntimeError("Não foi possível extrair a mídia (imagem ou vídeo) deste Pin. Verifique se a URL é válida ou se o Pin é público.")

    # Determine extension
    if media_type == "video":
        ext = "mp4"
        if ".m3u8" in media_url:
            ext = "m3u8"
    else:
        parsed_url = urlparse(media_url)
        path = parsed_url.path
        if "." in path:
            ext = path.rsplit(".", 1)[1].split("?")[0].lower()
            if ext not in ["jpg", "jpeg", "png", "webp", "gif"]:
                ext = "jpg"
        else:
            ext = "jpg"

    return {
        "type": media_type,
        "url": media_url,
        "title": title or "pin_download",
        "ext": ext,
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
            if isinstance(v, dict) and "url" in v:
                res = v.get("width", 0) * v.get("height", 0)
                if res >= max_res:
                    max_res = res
                    best = v
        return best or list(videos.values())[0] if videos else None
    elif isinstance(videos, list) and videos:
        return max(videos, key=lambda x: x.get("width", 0) * x.get("height", 0))
    return None

def _select_best_image(images):
    if isinstance(images, dict):
        best = None
        max_res = 0
        for k, v in images.items():
            if isinstance(v, dict) and "url" in v:
                res = v.get("width", 0) * v.get("height", 0)
                if res >= max_res:
                    max_res = res
                    best = v
        return best or list(images.values())[0] if images else None
    return None
