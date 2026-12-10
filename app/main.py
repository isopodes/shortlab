import sys
from PySide6.QtWidgets import QApplication
from app.core.config import APP_NAME, ensure_directories
from app.core.exceptions import ShortlabError
from app.core.logger import setup_logger
from app.core.media_manager import MediaManager
from app.core.project_manager import ProjectManager
from app.db.database import DatabaseManager
from app.ui.main_window import MainWindow

logger = setup_logger("shortlab.main")


def main() -> int:
    try:
        ensure_directories()
        db = DatabaseManager()
        db.initialize()

        project_manager = ProjectManager(db=db)
        media_manager = MediaManager(db=db, project_manager=project_manager)

        app = QApplication(sys.argv)
        app.setApplicationName(APP_NAME)

        window = MainWindow(
            project_manager=project_manager,
            media_manager=media_manager,
        )
        window.show()

        logger.info("SHORTLAB iniciado com sucesso.")
        return app.exec()
    except ShortlabError as exc:
        logger.critical("Erro fatal de inicializacao no SHORTLAB: %s", exc)
        return 1
    except Exception:
        logger.exception("Erro inesperado nao tratado no SHORTLAB")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())