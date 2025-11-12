import os
import sys
from InquirerPy import inquirer
from InquirerPy.separator import Separator
from typing import List
from colorama import init as colorama_init, Fore, Style

from .config import load_config, save_config, reset_config, AppConfig, DEFAULT_PATH
from .downloader import download_urls, list_available_formats

colorama_init(autoreset=True)

def input_urls() -> List[str]:
    mode = inquirer.select(
        message="Selecciona origen:",
        choices=[
            "URL única",
            "Varias URLs (separadas por coma)",
            "Archivo de texto con URLs (una por línea)",
            "Cancelar"
        ],
        default="URL única",
    ).execute()

    if mode == "Cancelar":
        return []

    if mode == "URL única":
        u = inquirer.text(message="Pega la URL:").execute().strip()
        return [u] if u else []

    if mode == "Varias URLs (separadas por coma)":
        s = inquirer.text(message="Pega URLs separadas por coma:").execute()
        return [u.strip() for u in s.split(",") if u.strip()]

    # archivo
    path = inquirer.filepath(
        message="Ruta del archivo .txt con URLs:",
        only_files=True
    ).execute()
    urls = []
    if path and os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                l = line.strip()
                if l:
                    urls.append(l)
    return urls

def view_formats(cfg: AppConfig):
    url = inquirer.text(message="URL para listar formatos:").execute().strip()
    if not url:
        return
    print(Fore.CYAN + "Listando formatos...\n" + Style.RESET_ALL)
    list_available_formats(url, cfg)
    print(Fore.YELLOW + "\nTip: copia el código (p.ej. 137+140) y colócalo en 'format_selector' en Configurar." + Style.RESET_ALL)

def configure(cfg: AppConfig) -> AppConfig:
    print(Fore.CYAN + f"Configuración actual en: {DEFAULT_PATH}\n" + Style.RESET_ALL)
    while True:
        choice = inquirer.select(
            message="Configurar:",
            choices=[
                "Carpeta de salida",
                "Selector de formato (format_selector)",
                "Formato de fusión (merge_output_format)",
                "Subtítulos",
                "Audio solo",
                "Playlist",
                "Red",
                "Verbosity",
                Separator(),
                "Guardar y volver",
                "Restaurar valores por defecto",
                "Cancelar cambios"
            ]
        ).execute()

        if choice == "Carpeta de salida":
            new_dir = inquirer.filepath(message="Nueva carpeta:", only_directories=True, default=cfg.output_dir).execute()
            if new_dir:
                cfg.output_dir = new_dir

        elif choice == "Selector de formato (format_selector)":
            fs = inquirer.text(
                message="format_selector (ej.: 'bv*+ba/b' o '137+140'):",
                default=cfg.format_selector
            ).execute()
            if fs:
                cfg.format_selector = fs

        elif choice == "Formato de fusión (merge_output_format)":
            m = inquirer.rawlist(
                message="merge_output_format:",
                choices=[ "mp4", "mkv", "webm", "none" ],
                default="mp4" if (cfg.merge_output_format or "mp4") == "mp4" else "mkv"
            ).execute()
            cfg.merge_output_format = None if m == "none" else m

        elif choice == "Subtítulos":
            writesub = inquirer.confirm(message="Guardar subtítulos (.srt)?", default=cfg.write_subtitles).execute()
            writeauto = inquirer.confirm(message="Guardar auto-sub si no hay manual?", default=cfg.write_auto_sub).execute()
            langs = inquirer.text(message="Idiomas separados por coma (ej.: es,en,pt):",
                                  default=",".join(cfg.subtitles_langs)).execute()
            sformat = inquirer.rawlist(message="Formato:", choices=["srt","vtt","ass"], default=cfg.subtitles_format).execute()
            cfg.write_subtitles = writesub
            cfg.write_auto_sub = writeauto
            cfg.subtitles_langs = [x.strip() for x in langs.split(",") if x.strip()]
            cfg.subtitles_format = sformat

        elif choice == "Audio solo":
            aonly = inquirer.confirm(message="Activar modo solo audio?", default=cfg.audio_only).execute()
            if aonly:
                acodec = inquirer.rawlist(message="Formato de audio:", choices=["mp3","m4a","opus","flac"], default=cfg.audio_format).execute()
                aq = inquirer.text(message="Calidad kbps (mp3/m4a):", default=cfg.audio_quality).execute()
                cfg.audio_only = True
                cfg.audio_format = acodec
                cfg.audio_quality = aq
            else:
                cfg.audio_only = False

        elif choice == "Playlist":
            yespl = inquirer.confirm(message="Procesar playlists completas si la URL lo es?", default=cfg.yes_playlist).execute()
            cfg.yes_playlist = yespl

        elif choice == "Red":
            proxy = inquirer.text(message="Proxy (vacío para limpiar):", default=cfg.proxy or "").execute()
            cfg.proxy = proxy or None
            retr = inquirer.number(message="Reintentos:", default=str(cfg.retries)).execute()
            cfg.retries = int(retr)
            conc = inquirer.number(message="Descargas de fragmentos concurrentes:", default=str(cfg.concurrent_fragments)).execute()
            cfg.concurrent_fragments = int(conc)

        elif choice == "Verbosity":
            quiet = inquirer.confirm(message="Quiet mode?", default=cfg.quiet).execute()
            verb = inquirer.confirm(message="Verbose?", default=cfg.verbose).execute()
            cfg.quiet = quiet
            cfg.verbose = verb

        elif choice == "Guardar y volver":
            save_config(cfg)
            print(Fore.GREEN + "Configuración guardada.\n" + Style.RESET_ALL)
            return cfg

        elif choice == "Restaurar valores por defecto":
            if inquirer.confirm(message="¿Seguro? Esto sobrescribe el archivo.", default=False).execute():
                cfg = reset_config()
                print(Fore.GREEN + "Restaurado por defecto.\n" + Style.RESET_ALL)

        elif choice == "Cancelar cambios":
            print(Fore.YELLOW + "Cambios descartados.\n" + Style.RESET_ALL)
            return load_config()

def run_download(cfg: AppConfig):
    urls = input_urls()
    if not urls:
        print(Fore.YELLOW + "Sin URLs." + Style.RESET_ALL)
        return

    def on_status(d):
        # compacto y claro
        st = d.get("status")
        if st == "downloading":
            eta = d.get("eta")
            spd = d.get("speed")
            pct = d.get("_percent_str", "").strip()
            size = d.get("_total_bytes_str") or d.get("_total_bytes_estimate_str") or ""
            print(f"[descargando] {pct} {size} @ {spd} ETA {eta}s", end="\r")
        elif st == "finished":
            fn = d.get("filename", "")
            print("\n" + Fore.GREEN + f"[ok] Guardado: {fn}" + Style.RESET_ALL)

    print(Fore.CYAN + "Iniciando descarga..." + Style.RESET_ALL)
    download_urls(urls, cfg, status_cb=on_status)
    print(Style.RESET_ALL + Fore.GREEN + "\nFinalizado." + Style.RESET_ALL)

def main():
    cfg = load_config()
    while True:
        choice = inquirer.select(
            message="Menú",
            choices=[
                "Descargar",
                "Listar formatos de una URL",
                "Mostrar configuración actual",
                "Configurar",
                "Salir"
            ],
            default="Descargar"
        ).execute()

        if choice == "Descargar":
            run_download(cfg)
        elif choice == "Listar formatos de una URL":
            view_formats(cfg)
        elif choice == "Mostrar configuración actual":
            print("\nArchivo:", DEFAULT_PATH)
            print(cfg)
            print()
        elif choice == "Configurar":
            cfg = configure(cfg)
        else:
            sys.exit(0)

if __name__ == "__main__":
    main()
