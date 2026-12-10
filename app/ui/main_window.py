from pathlib import Path
from PySide6.QtCore import QThread, Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QStatusBar,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)
from app.core.config import APP_NAME, APP_VERSION, INITIAL_PRODUCTION_STYLES
from app.core.exceptions import ShortlabError
from app.core.logger import setup_logger
from app.core.media_inspector import SUPPORTED_MEDIA_EXTENSIONS
from app.core.media_manager import MediaManager
from app.core.project_manager import ProjectManager
from app.ui.widgets.project_dialog import NewProjectDialog

logger = setup_logger("shortlab.ui")

MODULES = [
    ("Dashboard", "Visao geral dos projetos, licencas e etapas do SHORTLAB."),
    ("Finder", "Descoberta organizada de fontes autorizadas e registro de licencas (Fase 6)."),
    ("Media Library", "Importacao de midia, metadados tecnicos e miniaturas por projeto (Fase 2)."),
    ("Video Analyzer", "Deteccao de cenas, analise de audio e transcricao (Fase 3)."),
    ("Editor", "Linha do tempo, montagem, tipografia, composicao e mixagem (Fase 4/5)."),
    ("Export Studio", "Renderizacao 1080x1920 (9:16, 30 fps, MP4/H.264/AAC) e revisao (Fase 7)."),
]


class MediaImportWorker(QThread):
    """Executa inspecao, copia e geracao de miniatura fora da thread principal da UI."""

    finished_ok = Signal(dict)
    failed = Signal(str)

    def __init__(self, media_manager: MediaManager, project_id: str, file_path: Path) -> None:
        super().__init__()
        self.media_manager = media_manager
        self.project_id = project_id
        self.file_path = file_path

    def run(self) -> None:
        try:
            imported = self.media_manager.import_media(self.project_id, self.file_path)
            self.finished_ok.emit(imported)
        except Exception as exc:
            logger.exception("Falha no worker de importacao de midia")
            self.failed.emit(str(exc))


class MainWindow(QMainWindow):
    """Janela principal do SHORTLAB."""

    def __init__(
        self,
        project_manager: ProjectManager,
        media_manager: MediaManager | None = None,
    ) -> None:
        super().__init__()
        self.project_manager = project_manager
        self.media_manager = media_manager
        self.current_project_id: str | None = None
        self._import_worker: MediaImportWorker | None = None
        self._current_media_items: list[dict] = []

        self.setWindowTitle(f"{APP_NAME} v{APP_VERSION} - Estudio de Shorts")
        self.resize(1220, 780)
        self._apply_base_style()
        self._build_ui()
        self._refresh_projects_list()

    def _apply_base_style(self) -> None:
        self.setStyleSheet("""
            QMainWindow {
                background-color: #12151c;
                color: #e6ebf2;
            }
            QGroupBox {
                border: 1px solid #262d3d;
                border-radius: 6px;
                margin-top: 10px;
                padding-top: 12px;
                font-weight: bold;
                color: #f0f4fa;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 4px;
            }
            QPushButton {
                background-color: #2563eb;
                color: #ffffff;
                border: none;
                border-radius: 5px;
                padding: 7px 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #3b82f6;
            }
            QPushButton:disabled {
                background-color: #334155;
                color: #94a3b8;
            }
            QPushButton#secondaryBtn {
                background-color: #222938;
                color: #e6ebf2;
                border: 1px solid #343e54;
            }
            QPushButton#secondaryBtn:hover {
                background-color: #2c3548;
            }
            QListWidget {
                background-color: #181d27;
                border: 1px solid #262d3d;
                border-radius: 6px;
                padding: 4px;
            }
            QListWidget::item:selected {
                background-color: #2563eb;
                color: #ffffff;
                border-radius: 4px;
            }
            QTextEdit {
                background-color: #181d27;
                border: 1px solid #262d3d;
                border-radius: 6px;
                padding: 6px;
                color: #d6dde8;
            }
        """)

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QHBoxLayout(central)
        root_layout.setContentsMargins(12, 12, 12, 12)
        root_layout.setSpacing(12)

        left_panel = QVBoxLayout()
        left_panel.setSpacing(10)

        brand_label = QLabel(f"{APP_NAME}")
        brand_label.setStyleSheet("font-size: 20px; font-weight: bold; color: #60a5fa;")
        left_panel.addWidget(brand_label)

        subtitle_label = QLabel(f"Estudio Desktop  v{APP_VERSION}")
        subtitle_label.setStyleSheet("color: #94a3b8; font-size: 12px;")
        left_panel.addWidget(subtitle_label)

        self.nav_list = QListWidget()
        self.nav_list.setMaximumWidth(230)
        for name, _ in MODULES:
            self.nav_list.addItem(QListWidgetItem(name))
        self.nav_list.setCurrentRow(0)
        self.nav_list.currentRowChanged.connect(self._on_nav_changed)
        left_panel.addWidget(self.nav_list)

        projects_group = QGroupBox("Projetos")
        projects_layout = QVBoxLayout(projects_group)

        btn_row = QHBoxLayout()
        self.new_project_btn = QPushButton("+ Novo")
        self.new_project_btn.clicked.connect(self._on_new_project)
        btn_row.addWidget(self.new_project_btn)

        self.refresh_btn = QPushButton("Atualizar")
        self.refresh_btn.setObjectName("secondaryBtn")
        self.refresh_btn.clicked.connect(self._refresh_projects_list)
        btn_row.addWidget(self.refresh_btn)
        projects_layout.addLayout(btn_row)

        self.projects_list = QListWidget()
        self.projects_list.setMaximumWidth(230)
        self.projects_list.itemClicked.connect(self._on_project_selected)
        projects_layout.addWidget(self.projects_list)

        left_panel.addWidget(projects_group)
        root_layout.addLayout(left_panel)

        self.stack = QStackedWidget()
        for title, description in MODULES:
            if title == "Media Library":
                self.stack.addWidget(self._create_media_library_page(title, description))
            else:
                self.stack.addWidget(self._create_module_page(title, description))
        root_layout.addWidget(self.stack, stretch=1)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Pronto - Fase 2 (Midia e Miniaturas) ativa.")

    def _create_media_library_page(self, title: str, description: str) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(10)

        top_row = QHBoxLayout()
        title_box = QVBoxLayout()
        title_lbl = QLabel(title)
        title_lbl.setStyleSheet("font-size: 22px; font-weight: bold;")
        title_box.addWidget(title_lbl)

        desc_lbl = QLabel(description)
        desc_lbl.setStyleSheet("color: #94a3b8;")
        desc_lbl.setWordWrap(True)
        title_box.addWidget(desc_lbl)
        top_row.addLayout(title_box, stretch=1)

        self.import_media_btn = QPushButton("Importar Midia...")
        self.import_media_btn.clicked.connect(self._on_import_media_clicked)
        top_row.addWidget(self.import_media_btn)
        layout.addLayout(top_row)

        content_row = QHBoxLayout()
        content_row.setSpacing(12)

        media_list_group = QGroupBox("Midias do Projeto")
        media_list_layout = QVBoxLayout(media_list_group)
        self.media_list_widget = QListWidget()
        self.media_list_widget.itemClicked.connect(self._on_media_item_selected)
        media_list_layout.addWidget(self.media_list_widget)
        content_row.addWidget(media_list_group, stretch=1)

        preview_group = QGroupBox("Miniatura e Metadados Tecnicos")
        preview_layout = QVBoxLayout(preview_group)

        self.thumb_label = QLabel("Sem miniatura")
        self.thumb_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.thumb_label.setMinimumHeight(200)
        self.thumb_label.setStyleSheet(
            "background-color: #181d27; border: 1px solid #262d3d; border-radius: 6px; color: #94a3b8;"
        )
        preview_layout.addWidget(self.thumb_label)

        self.media_meta_box = QTextEdit()
        self.media_meta_box.setReadOnly(True)
        self.media_meta_box.setPlainText("Selecione ou importe uma midia para ver os metadados.")
        preview_layout.addWidget(self.media_meta_box, stretch=1)

        content_row.addWidget(preview_group, stretch=1)
        layout.addLayout(content_row, stretch=1)
        return page

    def _create_module_page(self, title: str, description: str) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(10)

        title_lbl = QLabel(title)
        title_lbl.setStyleSheet("font-size: 22px; font-weight: bold;")
        layout.addWidget(title_lbl)

        desc_lbl = QLabel(description)
        desc_lbl.setStyleSheet("color: #94a3b8;")
        desc_lbl.setWordWrap(True)
        layout.addWidget(desc_lbl)

        info_group = QGroupBox("Projeto Selecionado e Conformidade")
        info_layout = QVBoxLayout(info_group)
        self.project_summary_box = QTextEdit()
        self.project_summary_box.setReadOnly(True)
        self.project_summary_box.setMaximumHeight(190)
        info_layout.addWidget(self.project_summary_box)
        layout.addWidget(info_group)

        history_group = QGroupBox("Historico do Projeto")
        history_layout = QVBoxLayout(history_group)
        self.project_history_box = QTextEdit()
        self.project_history_box.setReadOnly(True)
        history_layout.addWidget(self.project_history_box)
        layout.addWidget(history_group, stretch=1)

        if title == "Dashboard":
            styles_lbl = QLabel(
                "Estilos iniciais configurados: " + "  ".join(INITIAL_PRODUCTION_STYLES)
            )
            styles_lbl.setStyleSheet("color: #cbd5e1; font-size: 12px;")
            styles_lbl.setWordWrap(True)
            layout.addWidget(styles_lbl)

        return page

    def _on_nav_changed(self, index: int) -> None:
        if 0 <= index < self.stack.count():
            self.stack.setCurrentIndex(index)
            module_name = MODULES[index][0]
            self.status_bar.showMessage(f"Modulo ativo: {module_name}")
            if module_name == "Media Library" and self.current_project_id:
                self._refresh_media_list(self.current_project_id)

    def _on_new_project(self) -> None:
        dialog = NewProjectDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        data = dialog.get_project_data()
        if not data:
            return

        try:
            project = self.project_manager.create_project(
                title=str(data["title"]),
                style_name=str(data["style_name"]),
                source_url=str(data["source_url"]),
                creator_name=str(data["creator_name"]),
                license_type=str(data["license_type"]),
                permission_confirmed=bool(data["permission_confirmed"]),
                attribution_required=bool(data["attribution_required"]),
                attribution_text=str(data["attribution_text"]),
                notes=str(data["notes"]),
            )
            self.current_project_id = str(project["id"])
            self._refresh_projects_list(select_id=self.current_project_id)
            self._render_project_details(self.current_project_id)
            self.status_bar.showMessage(f"Projeto criado: {project['title']}")
        except ShortlabError as exc:
            logger.error("Erro ao criar projeto: %s", exc)
            QMessageBox.critical(self, "Erro ao criar projeto", str(exc))

    def _refresh_projects_list(self, select_id: str | None = None) -> None:
        try:
            projects = self.project_manager.list_projects()
            self.projects_list.clear()

            target_row = -1
            for idx, proj in enumerate(projects):
                item = QListWidgetItem(f"{proj['title']} [{proj['style_name']}]")
                item.setData(Qt.ItemDataRole.UserRole, proj["id"])
                self.projects_list.addItem(item)
                if select_id and proj["id"] == select_id:
                    target_row = idx

            if projects and target_row == -1:
                target_row = 0

            if target_row >= 0:
                self.projects_list.setCurrentRow(target_row)
                first_id = self.projects_list.item(target_row).data(Qt.ItemDataRole.UserRole)
                self.current_project_id = str(first_id)
                self._render_project_details(self.current_project_id)
                self._refresh_media_list(self.current_project_id)
            else:
                self.current_project_id = None
                self.project_summary_box.setPlainText(
                    "Nenhum projeto encontrado. Clique em '+ Novo' para criar o primeiro projeto."
                )
                self.project_history_box.clear()
                self.media_list_widget.clear()
                self.media_meta_box.clear()
                self.thumb_label.setText("Sem projeto selecionado")

        except ShortlabError as exc:
            logger.error("Falha ao listar projetos: %s", exc)
            QMessageBox.critical(self, "Erro ao carregar projetos", str(exc))

    def _on_project_selected(self, item: QListWidgetItem) -> None:
        project_id = item.data(Qt.ItemDataRole.UserRole)
        if project_id:
            self.current_project_id = str(project_id)
            self._render_project_details(self.current_project_id)
            self._refresh_media_list(self.current_project_id)

    def _on_import_media_clicked(self) -> None:
        if not self.current_project_id:
            QMessageBox.warning(self, "Projeto necessario", "Crie ou selecione um projeto antes de importar midia.")
            return
        if not self.media_manager:
            QMessageBox.warning(self, "Indisponivel", "Gerenciador de midia nao inicializado.")
            return
        if self._import_worker and self._import_worker.isRunning():
            QMessageBox.information(self, "Em andamento", "Ja existe uma importacao de midia em andamento.")
            return

        exts = " ".join(f"*{ext}" for ext in sorted(SUPPORTED_MEDIA_EXTENSIONS))
        file_str, _ = QFileDialog.getOpenFileName(
            self,
            "Selecionar Arquivo de Midia Autorizado",
            "",
            f"Midias Suportadas ({exts});;Todos os Arquivos (*.*)",
        )
        if not file_str:
            return

        self.import_media_btn.setEnabled(False)
        self.status_bar.showMessage("Importando midia, inspecionando e gerando miniatura...")

        self._import_worker = MediaImportWorker(
            media_manager=self.media_manager,
            project_id=self.current_project_id,
            file_path=Path(file_str),
        )
        self._import_worker.finished_ok.connect(self._on_media_imported)
        self._import_worker.failed.connect(self._on_media_import_failed)
        self._import_worker.start()

    def _on_media_imported(self, imported: dict) -> None:
        self.import_media_btn.setEnabled(True)
        if self.current_project_id:
            self._refresh_media_list(self.current_project_id, select_media_id=str(imported.get("id", "")))
            self._render_project_details(self.current_project_id)
        file_name = imported.get("file_name", "midia")
        self.status_bar.showMessage(f"Midia importada: {file_name}")
        QMessageBox.information(self, "Importacao concluida", f"Midia '{file_name}' importada com sucesso.")

    def _on_media_import_failed(self, error_msg: str) -> None:
        self.import_media_btn.setEnabled(True)
        self.status_bar.showMessage("Falha ao importar midia.")
        QMessageBox.critical(self, "Erro na importacao de midia", error_msg)

    def _refresh_media_list(self, project_id: str, select_media_id: str | None = None) -> None:
        if not self.media_manager:
            return
        try:
            items = self.media_manager.list_project_media(project_id)
        except ShortlabError as exc:
            logger.error("Erro ao listar midias do projeto %s: %s", project_id, exc)
            return

        self._current_media_items = items
        self.media_list_widget.clear()

        target_row = -1
        for idx, item in enumerate(items):
            res = f"{item['width']}x{item['height']}" if item.get("width") and item.get("height") else "Audio/N/A"
            dur = f"{item['duration_sec']}s" if item.get("duration_sec") is not None else "N/A"
            label = f"{item['file_name']}  ({res} | {dur})"
            lw_item = QListWidgetItem(label)
            lw_item.setData(Qt.ItemDataRole.UserRole, item["id"])
            self.media_list_widget.addItem(lw_item)
            if select_media_id and item["id"] == select_media_id:
                target_row = idx

        if items and target_row == -1:
            target_row = 0

        if target_row >= 0:
            self.media_list_widget.setCurrentRow(target_row)
            self._render_media_item(items[target_row])
        else:
            self.thumb_label.setPixmap(QPixmap())
            self.thumb_label.setText("Nenhuma midia importada neste projeto")
            self.media_meta_box.setPlainText(
                "Clique em 'Importar Midia...' para adicionar um arquivo de video ou audio autorizado."
            )

    def _on_media_item_selected(self, item: QListWidgetItem) -> None:
        media_id = str(item.data(Qt.ItemDataRole.UserRole))
        for m in self._current_media_items:
            if str(m.get("id")) == media_id:
                self._render_media_item(m)
                break

    def _render_media_item(self, item: dict) -> None:
        thumb_path = item.get("thumbnail_path")
        if thumb_path and Path(str(thumb_path)).exists():
            pixmap = QPixmap(str(thumb_path))
            if not pixmap.isNull():
                scaled = pixmap.scaled(
                    self.thumb_label.width() - 16 if self.thumb_label.width() > 24 else 320,
                    220,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                self.thumb_label.setPixmap(scaled)
                self.thumb_label.setText("")
            else:
                self.thumb_label.setPixmap(QPixmap())
                self.thumb_label.setText("Falha ao carregar miniatura")
        else:
            self.thumb_label.setPixmap(QPixmap())
            self.thumb_label.setText("Sem miniatura (ex.: arquivo de audio)")

        lines = [
            f"Arquivo: {item.get('file_name')}",
            f"ID: {item.get('id')}",
            f"Caminho no projeto: {item.get('relative_path')}",
            f"Resolucao: {item.get('width') or 'N/A'} x {item.get('height') or 'N/A'}",
            f"FPS: {item.get('fps') if item.get('fps') is not None else 'N/A'}",
            f"Duracao: {item.get('duration_sec') if item.get('duration_sec') is not None else 'N/A'} s",
            f"Possui audio: {'Sim' if item.get('has_audio') else 'Nao'}",
            f"SHA-256: {item.get('file_hash_sha256')}",
        ]
        self.media_meta_box.setPlainText("\n".join(lines))

    def _render_project_details(self, project_id: str) -> None:
        try:
            proj = self.project_manager.get_project(project_id)
            lic = self.project_manager.get_project_license(project_id)
            history = self.project_manager.get_project_history(project_id)

            perm_text = "SIM" if (lic and lic["permission_confirmed"]) else "NAO CONFIRMADA"
            attr_text = "SIM" if (lic and lic["attribution_required"]) else "NAO"

            summary_lines = [
                f"Titulo: {proj['title']}",
                f"ID: {proj['id']}",
                f"Estilo: {proj['style_name']}",
                f"Status: {proj['status']}",
                f"Pasta isolada: {proj['project_dir']}",
                f"Licenca: {lic['license_type'] if lic else 'N/A'} | Permissao confirmada: {perm_text}",
                f"Criador/Fonte: {lic['creator_name'] if (lic and lic['creator_name']) else 'Nao informado'}",
                f"Exige atribuicao: {attr_text}",
            ]
            self.project_summary_box.setPlainText("\n".join(summary_lines))

            hist_lines = [
                f"[{h['created_at']}] {h['action']} - {h['details'] or ''}"
                for h in history
            ]
            self.project_history_box.setPlainText("\n".join(hist_lines))
        except ShortlabError as exc:
            logger.error("Erro ao exibir detalhes do projeto %s: %s", project_id, exc)
            QMessageBox.warning(self, "Aviso", str(exc))