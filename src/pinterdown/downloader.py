import os
import re
import shutil
import subprocess
import requests
from .config import HEADERS, DEFAULT_TIMEOUT

def sanitize_filename(name: str) -> str:
    """Sanitizes a string to be safely used as a filename across operating systems."""
    name = re.sub(r'[\\/*?:"<>|#!]', "", name)
    name = re.sub(r'\s+', "_", name).strip("_")
    if not name:
        name = "pin_download"
    if len(name) > 150:
        name = name[:150]
    return name

def get_unique_filepath(output_dir: str, base_name: str, ext: str, force: bool = False) -> str:
    """Returns a unique file path, appending _1, _2 etc. if file exists and force is False."""
    os.makedirs(output_dir, exist_ok=True)
    filename = f"{base_name}.{ext}"
    filepath = os.path.join(output_dir, filename)

    if force or not os.path.exists(filepath):
        return filepath

    counter = 1
    while True:
        filename = f"{base_name}_{counter}.{ext}"
        filepath = os.path.join(output_dir, filename)
        if not os.path.exists(filepath):
            return filepath
        counter += 1

def download_media(media_info: dict, output_dir: str = ".", custom_name: str = None, force: bool = False, timeout: int = DEFAULT_TIMEOUT, debug: bool = False) -> str:
    """Downloads the media file (image or video) with stream and robust naming based on pin ID or title."""
    url = media_info["url"]
    ext = media_info["ext"]
    pin_id = media_info.get("pin_id", "unknown")
    
    if custom_name:
        raw_name = custom_name
    elif media_info.get("title") and media_info["title"] != f"pin_{pin_id}" and not media_info["title"].startswith("Pinterest"):
        raw_name = media_info["title"]
    else:
        raw_name = f"pin_{pin_id}"

    base_name = sanitize_filename(raw_name)
    filepath = get_unique_filepath(output_dir, base_name, ext, force=force)

    if debug:
        print(f"[DEBUG] URL de download final: {url}")
        print(f"[DEBUG] Caminho do arquivo de destino: {filepath}")

    if ext == "m3u8" or ".m3u8" in url:
        if not shutil.which("ffmpeg"):
            raise RuntimeError("Este vídeo requer conversão HLS (.m3u8), mas o 'ffmpeg' não foi encontrado no sistema.")
        cmd = ["ffmpeg", "-y", "-i", url, "-c", "copy", "-bsf:a", "aac_adtstoasc", filepath]
        try:
            result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=120)
            if result.returncode != 0:
                raise RuntimeError(f"Erro no ffmpeg: {result.stderr.strip()}")
            return filepath
        except subprocess.TimeoutExpired:
            raise RuntimeError("Timeout ao baixar stream de vídeo com ffmpeg.")
        except Exception as e:
            raise RuntimeError(f"Falha ao executar ffmpeg: {e}")

    try:
        response = requests.get(url, headers=HEADERS, stream=True, timeout=timeout)
        response.raise_for_status()

        with open(filepath, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
        return filepath
    except Exception as e:
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except Exception:
                pass
        raise RuntimeError(f"Erro durante o download do arquivo: {e}")
