from typing import List, Optional, Dict, Any, Callable
from yt_dlp import YoutubeDL
from .config import AppConfig
import os
import sys

def _hook_factory(on_update: Optional[Callable[[Dict[str, Any]], None]] = None):
    def _hook(d: Dict[str, Any]):
        if on_update:
            on_update(d)
    return _hook

def build_ydl_opts(cfg: AppConfig, list_formats: bool = False) -> Dict[str, Any]:
    opts: Dict[str, Any] = {
        "outtmpl": os.path.join(cfg.output_dir, "%(title)s.%(ext)s"),
        "restrictfilenames": cfg.restrictfilenames,
        "retries": cfg.retries,
        "continuedl": cfg.continuedl,
        "concurrent_fragment_downloads": cfg.concurrent_fragments,
        "noprogress": False,
        "quiet": cfg.quiet,
        "verbose": cfg.verbose,
        "no_warnings": False,
    }

    if cfg.proxy:
        opts["proxy"] = cfg.proxy

    if list_formats:
        opts["listformats"] = True
        return opts

    # audio only vs video+audio
    if cfg.audio_only:
        opts["format"] = "bestaudio/best"
        opts["postprocessors"] = [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": cfg.audio_format,
            "preferredquality": cfg.audio_quality,
        }]
    else:
        opts["format"] = cfg.format_selector
        if cfg.merge_output_format:
            opts["merge_output_format"] = cfg.merge_output_format

    # subtítulos
    if cfg.write_subtitles or cfg.write_auto_sub:
        opts.update({
            "writesubtitles": cfg.write_subtitles,
            "writeautomaticsub": cfg.write_auto_sub,
            "subtitleslangs": cfg.subtitles_langs,
            "subtitlesformat": cfg.subtitles_format,
        })

    # playlist
    if cfg.yes_playlist:
        opts["yesplaylist"] = True
    else:
        opts["noplaylist"] = True

    return opts

def list_available_formats(url: str, cfg: AppConfig) -> None:
    with YoutubeDL(build_ydl_opts(cfg, list_formats=True)) as ydl:
        ydl.download([url])

def download_urls(urls: List[str], cfg: AppConfig, status_cb: Optional[Callable[[Dict[str, Any]], None]] = None):
    os.makedirs(cfg.output_dir, exist_ok=True)
    opts = build_ydl_opts(cfg)
    opts["progress_hooks"] = [_hook_factory(status_cb)]
    with YoutubeDL(opts) as ydl:
        try:
            ydl.download(urls)
        except Exception as e:
            print(f"[error] {e}", file=sys.stderr)
            raise
