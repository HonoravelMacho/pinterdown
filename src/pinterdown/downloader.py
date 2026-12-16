import os
import re
import shutil
import subprocess
import requests
from .config import HEADERS, DEFAULT_TIMEOUT

def sanitize_filename(name: str) -> str:
    """Sanitizes a string to be safely used as a filename across operating systems."""
    # Remove invalid characters and punctuation
    name = re.sub(r'[\\/*?:"<>|#!]', "", name)
    name = re.sub(r'\s+', "_", name).strip("_")
    if not name:
        name = "pin_download"
    # Limit length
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

def download_media(media_info: dict, output_dir: str = ".", custom_name: str = None, force: bool = False, timeout: int = DEFAULT_TIMEOUT) -> str:
    """Downloads the media file (image or video) with stream and progress/status."""
    url = media_info["url"]
    ext = media_info["ext"]
    media_type = media_info["type"]
    
    raw_name = custom_name if custom_name else media_info["title"]
    base_name = sanitize_filename(raw_name)

    filepath = get_unique_filepath(output_dir, base_name, ext, force=force)

    # Handle HLS .m3u8 streams if ffmpeg is available
    if ext == "m3u8" or ".m3u8" in url:
        if not shutil.which("ffmpeg"):
            raise RuntimeError("Este vídeo requer conversão HLS (.m3u8), mas o 'ffmpeg' não foi encontrado no sistema.")
        
        # Use ffmpeg to download and merge stream
        cmd = [
            "ffmpeg", "-y", "-i", url, "-c", "copy", "-bsf:a", "aac_adtstoasc", filepath
        ]
        try:
            result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=120)
            if result.returncode != 0:
                raise RuntimeError(f"Erro no ffmpeg: {result.stderr.strip()}")
            return filepath
        except subprocess.TimeoutExpired:
            raise RuntimeError("Timeout ao baixar stream de vídeo com ffmpeg.")
        except Exception as e:
            raise RuntimeError(f"Falha ao executar ffmpeg: {e}")

    # Standard stream download for images and mp4 videos
    try:
        response = requests.get(url, headers=HEADERS, stream=True, timeout=timeout)
        response.raise_for_status()

        total_size = int(response.headers.get('content-length', 0))
        downloaded = 0

        with open(filepath, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
        
        return filepath
    except Exception as e:
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except Exception:
                pass
        raise RuntimeError(f"Erro durante o download do arquivo: {e}")
