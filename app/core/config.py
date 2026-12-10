from pathlib import Path

BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent
APP_NAME: str = "SHORTLAB"
APP_VERSION: str = "0.1.0-alpha"

DATA_DIR: Path = BASE_DIR / "data"
PROJECTS_DIR: Path = DATA_DIR / "projects"
LOGS_DIR: Path = BASE_DIR / "logs"
DB_PATH: Path = DATA_DIR / "shortlab.db"
SCHEMA_PATH: Path = BASE_DIR / "app" / "db" / "schema.sql"

DEFAULT_EXPORT_CONFIG: dict[str, object] = {
    "width": 1080,
    "height": 1920,
    "aspect_ratio": "9:16",
    "fps": 30,
    "container": "mp4",
    "video_codec": "libx264",
    "audio_codec": "aac",
    "quality_preset": "high",
}

INITIAL_PRODUCTION_STYLES: list[str] = [
    "THE UNKNOWN FILES",
    "ODD STORIES",
    "VISUAL EXPERIMENTS",
    "LIVING PLANET",
]


def ensure_directories() -> None:
    """Garante que os diretorios essenciais da aplicacao existam."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PROJECTS_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)