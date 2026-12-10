import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any
from app.core.exceptions import MediaError
from app.core.logger import setup_logger

logger = setup_logger("shortlab.media_inspector")

SUPPORTED_MEDIA_EXTENSIONS: set[str] = {
    ".mp4",
    ".mov",
    ".mkv",
    ".avi",
    ".webm",
    ".mp3",
    ".wav",
    ".m4a",
    ".aac",
    ".flac",
}


def compute_sha256(file_path: Path) -> str:
    """Calcula o hash SHA-256 de um arquivo em blocos para nao estourar a RAM."""
    hasher = hashlib.sha256()
    with file_path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _parse_fps(rate_str: str | None) -> float | None:
    if not rate_str or rate_str in ("0/0", "N/A"):
        return None
    if "/" in rate_str:
        num_s, den_s = rate_str.split("/", 1)
        try:
            num = float(num_s)
            den = float(den_s)
            if den == 0:
                return None
            return round(num / den, 3)
        except ValueError:
            return None
    try:
        return round(float(rate_str), 3)
    except ValueError:
        return None


def inspect_media_file(file_path: Path, timeout_sec: int = 20) -> dict[str, Any]:
    """Inspeciona um arquivo de midia via ffprobe e retorna metadados tecnicos + SHA-256."""
    resolved = file_path.resolve()
    if not resolved.exists() or not resolved.is_file():
        raise MediaError(f"Arquivo de midia nao encontrado: {resolved}")

    ext = resolved.suffix.lower()
    if ext not in SUPPORTED_MEDIA_EXTENSIONS:
        raise MediaError(f"Formato de arquivo nao suportado na Fase 2: {ext}")

    ffprobe_path = shutil.which("ffprobe")
    if not ffprobe_path:
        raise MediaError("ffprobe nao encontrado no PATH do sistema. Reinicie o terminal ou instale o FFmpeg.")

    cmd = [
        ffprobe_path,
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(resolved),
    ]

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_sec,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise MediaError(f"Timeout ao inspecionar midia '{resolved.name}' ({timeout_sec}s).") from exc
    except OSError as exc:
        raise MediaError(f"Falha ao executar ffprobe: {exc}") from exc

    if proc.returncode != 0:
        err_msg = (proc.stderr or "").strip()
        raise MediaError(f"ffprobe falhou ao ler '{resolved.name}': {err_msg}")

    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise MediaError(f"Saida JSON invalida do ffprobe para '{resolved.name}'.") from exc

    streams = payload.get("streams") or []
    fmt = payload.get("format") or {}

    video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    width: int | None = None
    height: int | None = None
    fps: float | None = None

    if video_stream:
        w_val = video_stream.get("width")
        h_val = video_stream.get("height")
        width = int(w_val) if isinstance(w_val, (int, float)) and w_val > 0 else None
        height = int(h_val) if isinstance(h_val, (int, float)) and h_val > 0 else None
        fps = _parse_fps(video_stream.get("avg_frame_rate") or video_stream.get("r_frame_rate"))

    duration_sec: float | None = None
    raw_duration = fmt.get("duration") or (video_stream or {}).get("duration") or (audio_stream or {}).get("duration")
    if raw_duration is not None:
        try:
            dur = float(raw_duration)
            if dur >= 0:
                duration_sec = round(dur, 3)
        except (TypeError, ValueError):
            duration_sec = None

    has_audio = 1 if audio_stream is not None else 0
    sha256 = compute_sha256(resolved)

    metadata = {
        "file_name": resolved.name,
        "file_hash_sha256": sha256,
        "duration_sec": duration_sec,
        "width": width,
        "height": height,
        "fps": fps,
        "has_audio": has_audio,
    }
    logger.info(
        "Midia inspecionada: %s | %sx%s | %sfps | dur=%ss | audio=%s",
        resolved.name,
        width,
        height,
        fps,
        duration_sec,
        bool(has_audio),
    )
    return metadata