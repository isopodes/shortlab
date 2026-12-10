import shutil
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from app.core.exceptions import MediaError
from app.core.logger import setup_logger
from app.core.media_inspector import inspect_media_file
from app.core.project_manager import ProjectManager
from app.db.database import DatabaseManager

logger = setup_logger("shortlab.media_manager")

VIDEO_THUMB_EXTENSIONS: set[str] = {".mp4", ".mov", ".mkv", ".avi", ".webm"}


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class MediaManager:
    """Gerencia importacao de midia, geracao de miniaturas e persistencia no SQLite."""

    def __init__(self, db: DatabaseManager, project_manager: ProjectManager) -> None:
        self.db = db
        self.project_manager = project_manager

    def _unique_target_path(self, target_dir: Path, file_name: str) -> Path:
        candidate = target_dir / file_name
        if not candidate.exists():
            return candidate
        stem = candidate.stem
        suffix = candidate.suffix
        idx = 1
        while True:
            alt = target_dir / f"{stem}_{idx}{suffix}"
            if not alt.exists():
                return alt
            idx += 1

    def generate_thumbnail(
        self,
        media_path: Path,
        thumb_path: Path,
        seek_sec: float = 1.0,
        timeout_sec: int = 30,
    ) -> Path | None:
        """Gera uma miniatura em JPG/PNG via ffmpeg para arquivos de video."""
        if media_path.suffix.lower() not in VIDEO_THUMB_EXTENSIONS:
            return None

        ffmpeg_path = shutil.which("ffmpeg")
        if not ffmpeg_path:
            logger.warning("ffmpeg nao encontrado; miniatura ignorada para %s", media_path.name)
            return None

        thumb_path.parent.mkdir(parents=True, exist_ok=True)
        safe_seek = max(0.0, seek_sec)

        cmd = [
            ffmpeg_path,
            "-y",
            "-ss",
            str(safe_seek),
            "-i",
            str(media_path),
            "-frames:v",
            "1",
            "-vf",
            "scale=360:-1:force_original_aspect_ratio=decrease",
            "-q:v",
            "3",
            str(thumb_path),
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
        except (subprocess.TimeoutExpired, OSError) as exc:
            logger.warning("Falha ao gerar miniatura para %s: %s", media_path.name, exc)
            return None

        if proc.returncode != 0 or not thumb_path.exists():
            # Fallback para o inicio do video caso seek_sec ultrapasse a duracao
            fallback_cmd = [
                ffmpeg_path,
                "-y",
                "-i",
                str(media_path),
                "-frames:v",
                "1",
                "-vf",
                "scale=360:-1:force_original_aspect_ratio=decrease",
                "-q:v",
                "3",
                str(thumb_path),
            ]
            try:
                fb_proc = subprocess.run(
                    fallback_cmd,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=timeout_sec,
                    check=False,
                )
                if fb_proc.returncode == 0 and thumb_path.exists():
                    return thumb_path
            except (subprocess.TimeoutExpired, OSError):
                pass
            logger.warning("ffmpeg nao gerou miniatura para %s: %s", media_path.name, (proc.stderr or "").strip())
            return None

        return thumb_path

    def import_media(self, project_id: str, source_file: Path) -> dict[str, Any]:
        """Inspeciona, copia para a pasta isolada do projeto, gera miniatura e salva no SQLite."""
        project = self.project_manager.get_project(project_id)
        project_dir = Path(str(project["project_dir"]))
        source_dir = project_dir / "source"
        assets_dir = project_dir / "assets"
        source_dir.mkdir(parents=True, exist_ok=True)
        assets_dir.mkdir(parents=True, exist_ok=True)

        metadata = inspect_media_file(source_file)
        target_file = self._unique_target_path(source_dir, str(metadata["file_name"]))

        try:
            shutil.copy2(source_file.resolve(), target_file)
        except OSError as exc:
            raise MediaError(f"Falha ao copiar midia para o projeto: {exc}") from exc

        media_id = f"med-{uuid.uuid4().hex[:12]}"
        thumb_file = assets_dir / f"{media_id}_thumb.jpg"
        generated_thumb = self.generate_thumbnail(target_file, thumb_file)

        license_row = self.project_manager.get_project_license(project_id)
        license_id = str(license_row["id"]) if license_row else None

        relative_path = target_file.relative_to(project_dir).as_posix()
        now = _utc_now_iso()

        try:
            with self.db.connection() as conn:
                conn.execute(
                    """
                    INSERT INTO media_sources (
                        id, project_id, license_id, file_name, relative_path,
                        file_hash_sha256, duration_sec, width, height, fps,
                        has_audio, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        media_id,
                        project_id,
                        license_id,
                        target_file.name,
                        relative_path,
                        metadata["file_hash_sha256"],
                        metadata["duration_sec"],
                        metadata["width"],
                        metadata["height"],
                        metadata["fps"],
                        metadata["has_audio"],
                        now,
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO project_history (project_id, action, details, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        project_id,
                        "media_imported",
                        f"Midia '{target_file.name}' importada ({relative_path}).",
                        now,
                    ),
                )
                conn.execute(
                    "UPDATE projects SET updated_at = ? WHERE id = ?",
                    (now, project_id),
                )
        except Exception as exc:
            target_file.unlink(missing_ok=True)
            if generated_thumb and generated_thumb.exists():
                generated_thumb.unlink(missing_ok=True)
            raise MediaError(f"Falha ao registrar midia no banco: {exc}") from exc

        item = self.get_media(media_id)
        if item is not None:
            item["thumbnail_path"] = str(generated_thumb.resolve()) if generated_thumb else None
        return item or {}

    def list_project_media(self, project_id: str) -> list[dict[str, Any]]:
        self.project_manager.get_project(project_id)
        project = self.project_manager.get_project(project_id)
        project_dir = Path(str(project["project_dir"]))
        assets_dir = project_dir / "assets"

        with self.db.connection() as conn:
            rows = conn.execute(
                """
                SELECT id, project_id, license_id, file_name, relative_path,
                       file_hash_sha256, duration_sec, width, height, fps,
                       has_audio, created_at
                FROM media_sources
                WHERE project_id = ?
                ORDER BY created_at DESC
                """,
                (project_id,),
            ).fetchall()

        result: list[dict[str, Any]] = []
        for row in rows:
            d = dict(row)
            thumb = assets_dir / f"{d['id']}_thumb.jpg"
            d["thumbnail_path"] = str(thumb.resolve()) if thumb.exists() else None
            result.append(d)
        return result

    def get_media(self, media_id: str) -> dict[str, Any] | None:
        with self.db.connection() as conn:
            row = conn.execute(
                """
                SELECT id, project_id, license_id, file_name, relative_path,
                       file_hash_sha256, duration_sec, width, height, fps,
                       has_audio, created_at
                FROM media_sources
                WHERE id = ?
                """,
                (media_id,),
            ).fetchone()
        return dict(row) if row else None