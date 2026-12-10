import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator
from app.core.config import DB_PATH, SCHEMA_PATH, ensure_directories
from app.core.exceptions import DatabaseError
from app.core.logger import setup_logger

logger = setup_logger("shortlab.db")


class DatabaseManager:
    """Gerencia conexoes e inicializacao do banco SQLite."""

    def __init__(self, db_path: Path = DB_PATH, schema_path: Path = SCHEMA_PATH) -> None:
        self.db_path = db_path
        self.schema_path = schema_path

    def initialize(self) -> None:
        """Cria diretorios, conecta ao banco e aplica o schema.sql."""
        ensure_directories()
        if not self.schema_path.exists():
            raise DatabaseError(f"Arquivo de schema nao encontrado: {self.schema_path}")

        try:
            schema_sql = self.schema_path.read_text(encoding="utf-8")
            with self.connection() as conn:
                conn.executescript(schema_sql)
            logger.info("Banco SQLite inicializado em: %s", self.db_path)
        except sqlite3.Error as exc:
            logger.exception("Falha ao inicializar o banco SQLite")
            raise DatabaseError(f"Erro ao inicializar banco de dados: {exc}") from exc

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        """Fornece uma conexao SQLite com commit automatico ou rollback em caso de erro."""
        conn: sqlite3.Connection | None = None
        try:
            ensure_directories()
            conn = sqlite3.connect(self.db_path, timeout=30.0)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute("PRAGMA journal_mode = WAL;")
            yield conn
            conn.commit()
        except sqlite3.Error as exc:
            if conn is not None:
                conn.rollback()
            logger.exception("Erro na transacao SQLite")
            raise DatabaseError(f"Erro de banco de dados: {exc}") from exc
        finally:
            if conn is not None:
                conn.close()