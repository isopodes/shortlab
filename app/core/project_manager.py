import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from app.core.config import (
    DEFAULT_EXPORT_CONFIG,
    INITIAL_PRODUCTION_STYLES,
    PROJECTS_DIR,
    ensure_directories,
)
from app.core.exceptions import ProjectError, ProjectNotFoundError, ValidationError
from app.core.logger import setup_logger
from app.db.database import DatabaseManager

logger = setup_logger("shortlab.project_manager")


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _slugify_id(title: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9]+", "-", title.strip().lower()).strip("-")
    prefix = clean[:28] if clean else "projeto"
    short_hash = uuid.uuid4().hex[:8]
    return f"{prefix}-{short_hash}"


class ProjectManager:
    """Gerencia criacao, listagem, abertura e historico de projetos isolados."""

    def __init__(self, db: DatabaseManager, projects_root: Path = PROJECTS_DIR) -> None:
        self.db = db
        self.projects_root = projects_root

    def create_project(
        self,
        title: str,
        style_name: str = INITIAL_PRODUCTION_STYLES[0],
        source_url: str = "",
        creator_name: str = "",
        license_type: str = "manual_confirmed",
        permission_confirmed: bool = False,
        attribution_required: bool = False,
        attribution_text: str = "",
        notes: str = "",
    ) -> dict[str, Any]:
        clean_title = title.strip()
        if not clean_title:
            raise ValidationError("O titulo do projeto nao pode ficar vazio.")

        if style_name not in INITIAL_PRODUCTION_STYLES:
            raise ValidationError(f"Estilo de producao invalido: {style_name}")

        ensure_directories()
        self.projects_root.mkdir(parents=True, exist_ok=True)

        project_id = _slugify_id(clean_title)
        project_dir = self.projects_root / project_id

        if project_dir.exists():
            raise ProjectError(f"A pasta do projeto ja existe: {project_dir}")

        now = _utc_now_iso()
        export_config = dict(DEFAULT_EXPORT_CONFIG)

        try:
            (project_dir / "source").mkdir(parents=True, exist_ok=True)
            (project_dir / "assets").mkdir(parents=True, exist_ok=True)
            (project_dir / "renders").mkdir(parents=True, exist_ok=True)

            manifest = {
                "id": project_id,
                "title": clean_title,
                "style_name": style_name,
                "status": "draft",
                "export_config": export_config,
                "created_at": now,
                "updated_at": now,
            }
            (project_dir / "project.json").write_text(
                json.dumps(manifest, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )

            license_id = f"lic-{uuid.uuid4().hex[:12]}"

            with self.db.connection() as conn:
                conn.execute(
                    """
                    INSERT INTO projects (
                        id, title, style_name, status, project_dir,
                        export_config_json, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        project_id,
                        clean_title,
                        style_name,
                        "draft",
                        str(project_dir.resolve()),
                        json.dumps(export_config, ensure_ascii=False),
                        now,
                        now,
                    ),
                )

                conn.execute(
                    """
                    INSERT INTO licenses (
                        id, project_id, source_type, source_url, creator_name,
                        license_type, permission_confirmed, attribution_required,
                        attribution_text, notes, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        license_id,
                        project_id,
                        "manual_import",
                        source_url.strip() or None,
                        creator_name.strip() or None,
                        license_type.strip() or "unspecified",
                        1 if permission_confirmed else 0,
                        1 if attribution_required else 0,
                        attribution_text.strip() or None,
                        notes.strip() or None,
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
                        "project_created",
                        f"Projeto '{clean_title}' criado com estilo '{style_name}'.",
                        now,
                    ),
                )

            logger.info("Projeto criado com sucesso: %s (%s)", clean_title, project_id)
            return self.get_project(project_id)

        except Exception as exc:
            if project_dir.exists():
                for child in sorted(project_dir.rglob("*"), reverse=True):
                    if child.is_file():
                        child.unlink(missing_ok=True)
                    elif child.is_dir():
                        child.rmdir()
                project_dir.rmdir()
            logger.exception("Falha ao criar projeto '%s'", clean_title)
            if isinstance(exc, ProjectError):
                raise
            raise ProjectError(f"Nao foi possivel criar o projeto: {exc}") from exc

    def list_projects(self) -> list[dict[str, Any]]:
        with self.db.connection() as conn:
            rows = conn.execute(
                """
                SELECT id, title, style_name, status, project_dir,
                       export_config_json, created_at, updated_at
                FROM projects
                ORDER BY updated_at DESC
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def get_project(self, project_id: str) -> dict[str, Any]:
        with self.db.connection() as conn:
            row = conn.execute(
                """
                SELECT id, title, style_name, status, project_dir,
                       export_config_json, created_at, updated_at
                FROM projects
                WHERE id = ?
                """,
                (project_id,),
            ).fetchone()

        if row is None:
            raise ProjectNotFoundError(f"Projeto nao encontrado: {project_id}")

        project = dict(row)
        project_path = Path(project["project_dir"])
        if not project_path.exists():
            raise ProjectNotFoundError(f"Pasta do projeto ausente no disco: {project_path}")

        return project

    def get_project_license(self, project_id: str) -> dict[str, Any] | None:
        with self.db.connection() as conn:
            row = conn.execute(
                """
                SELECT id, project_id, source_type, source_url, creator_name,
                       license_type, permission_confirmed, attribution_required,
                       attribution_text, notes, created_at
                FROM licenses
                WHERE project_id = ?
                ORDER BY created_at ASC
                LIMIT 1
                """,
                (project_id,),
            ).fetchone()
        return dict(row) if row else None

    def get_project_history(self, project_id: str) -> list[dict[str, Any]]:
        with self.db.connection() as conn:
            rows = conn.execute(
                """
                SELECT id, project_id, action, details, created_at
                FROM project_history
                WHERE project_id = ?
                ORDER BY id DESC
                """,
                (project_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def record_history(self, project_id: str, action: str, details: str = "") -> None:
        self.get_project(project_id)
        now = _utc_now_iso()
        with self.db.connection() as conn:
            conn.execute(
                """
                INSERT INTO project_history (project_id, action, details, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (project_id, action, details, now),
            )
            conn.execute(
                "UPDATE projects SET updated_at = ? WHERE id = ?",
                (now, project_id),
            )