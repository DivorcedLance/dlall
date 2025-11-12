import json
import os
from dataclasses import dataclass, asdict, field
from typing import List, Optional

DEFAULT_DIR = os.path.join(os.path.expanduser("~"), ".ytdlp_cli")
DEFAULT_PATH = os.path.join(DEFAULT_DIR, "config.json")

@dataclass
class AppConfig:
    # Descarga
    output_dir: str = os.path.join(os.path.expanduser("~"), "Downloads", "yt-dlp")
    format_selector: str = "bv*+ba/b"         # mejor video+audio, fallback mejor disponible
    merge_output_format: Optional[str] = "mp4"
    restrictfilenames: bool = True
    retries: int = 10
    continuedl: bool = True
    concurrent_fragments: int = 5

    # Subtítulos
    write_subtitles: bool = True
    write_auto_sub: bool = True
    subtitles_langs: List[str] = field(default_factory=lambda: ["es", "en"])
    subtitles_format: str = "srt"

    # Audio-only
    audio_only: bool = False
    audio_format: str = "mp3"
    audio_quality: str = "192"

    # Playlist
    yes_playlist: bool = True

    # Red
    proxy: Optional[str] = None   # p.ej. "http://127.0.0.1:3128"

    # Varios
    quiet: bool = False
    verbose: bool = False

def ensure_config_dir():
    os.makedirs(DEFAULT_DIR, exist_ok=True)

def load_config(path: str = DEFAULT_PATH) -> AppConfig:
    ensure_config_dir()
    if not os.path.exists(path):
        cfg = AppConfig()
        save_config(cfg, path)
        return cfg
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    # rellena faltantes con defaults
    base = AppConfig()
    for k, v in asdict(base).items():
        data.setdefault(k, v)
    return AppConfig(**data)

def save_config(cfg: AppConfig, path: str = DEFAULT_PATH):
    ensure_config_dir()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(asdict(cfg), f, ensure_ascii=False, indent=2)

def reset_config(path: str = DEFAULT_PATH) -> AppConfig:
    cfg = AppConfig()
    save_config(cfg, path)
    return cfg
