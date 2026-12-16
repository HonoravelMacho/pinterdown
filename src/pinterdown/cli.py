import argparse
import json
import sys
from . import __version__
from .resolver import resolve_url
from .extractor import extract_media_info
from .downloader import download_media
from .config import DEFAULT_TIMEOUT

def main():
    parser = argparse.ArgumentParser(
        description="Baixe imagens e vídeos do Pinterest em máxima resolução direto pelo terminal."
    )
    parser.add_argument("url", nargs="?", help="URL do Pin do Pinterest (ex: https://pin.it/... ou https://pinterest.com/pin/...)")
    parser.add_argument("-o", "--output", default=".", help="Diretório de destino (padrão: diretório atual .)")
    parser.add_argument("-n", "--name", help="Sobrescreve o nome padrão extraído do Pinterest")
    parser.add_argument("-c", "--cookie", help="String de cookies de sessão do Pinterest (ex: '_pinterest_sess=...; csrftoken=...')")
    
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--only-image", action="store_true", help="Baixa apenas se for imagem")
    group.add_argument("--only-video", action="store_true", help="Baixa apenas se for vídeo")

    parser.add_argument("--json", action="store_true", help="Retorna saída estruturada em JSON")
    parser.add_argument("-q", "--quiet", action="store_true", help="Modo silencioso (imprime apenas caminho final ou erro)")
    parser.add_argument("--force", action="store_true", help="Permite sobrescrever arquivo existente")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT, help=f"Timeout de rede em segundos (padrão: {DEFAULT_TIMEOUT})")
    parser.add_argument("--debug", action="store_true", help="Exibe informações detalhadas de diagnóstico")
    parser.add_argument("-v", "--version", action="version", version=f"%(prog)s {__version__}")

    args = parser.parse_args()

    if not args.url:
        parser.print_help()
        sys.exit(1)

    try:
        if not args.quiet and not args.json:
            print("[*] Resolvendo URL do Pinterest...")
        
        resolved_url = resolve_url(args.url, timeout=args.timeout, debug=args.debug)

        if not args.quiet and not args.json:
            print("[*] Extraindo informações da mídia...")

        media_info = extract_media_info(resolved_url, timeout=args.timeout, debug=args.debug, cookie_str=args.cookie)

        # Apply type filters
        if args.only_image and media_info["type"] != "image":
            raise RuntimeError("O Pin selecionado é um vídeo, mas foi solicitado apenas imagem (--only-image).")
        if args.only_video and media_info["type"] != "video":
            raise RuntimeError("O Pin selecionado é uma imagem, mas foi solicitado apenas vídeo (--only-video).")

        if not args.quiet and not args.json:
            print(f"[*] Baixando {media_info['type']} (Pin ID: {media_info['pin_id']}, resolução {media_info['resolution']}, formato .{media_info['ext']})...")

        filepath = download_media(
            media_info,
            output_dir=args.output,
            custom_name=args.name,
            force=args.force,
            timeout=args.timeout,
            debug=args.debug
        )

        if args.json:
            output_data = {
                "success": True,
                "pin_id": media_info["pin_id"],
                "type": media_info["type"],
                "resolution": media_info["resolution"],
                "format": media_info["ext"],
                "title": media_info["title"],
                "url": media_info["url"],
                "file_path": filepath
            }
            print(json.dumps(output_data, ensure_ascii=False))
        elif args.quiet:
            print(filepath)
        else:
            print(f"\n[Sucesso] {media_info['type'].capitalize()} salvo com sucesso!")
            print(f"Pin ID: {media_info['pin_id']} | Tipo: {media_info['type'].upper()} | Resolução: {media_info['resolution']} | Formato: .{media_info['ext']}")
            print(f"Destino: {filepath}")

    except Exception as e:
        if args.json:
            print(json.dumps({"success": False, "error": str(e)}, ensure_ascii=False))
        else:
            print(f"[Erro] {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
