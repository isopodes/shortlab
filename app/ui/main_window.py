from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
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


class MainWindow(QMainWindow):
    """Janela principal inicial do SHORTLAB."""

    def __init__(self, project_manager: ProjectManager) -> None:
        super().__init__()
        self.project_manager = project_manager
        self.current_project_id: str | None = None

        self.setWindowTitle(f"{APP_NAME} v{APP_VERSION} - Estudio de Shorts")
        self.resize(1180, 740)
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
            self.stack.addWidget(self._create_module_page(title, description))
        root_layout.addWidget(self.stack, stretch=1)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Pronto - Fase 1 (Fundacao) ativa.")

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
            else:
                self.current_project_id = None
                self.project_summary_box.setPlainText(
                    "Nenhum projeto encontrado. Clique em '+ Novo' para criar o primeiro projeto."
                )
                self.project_history_box.clear()

        except ShortlabError as exc:
            logger.error("Falha ao listar projetos: %s", exc)
            QMessageBox.critical(self, "Erro ao carregar projetos", str(exc))

    def _on_project_selected(self, item: QListWidgetItem) -> None:
        project_id = item.data(Qt.ItemDataRole.UserRole)
        if project_id:
            self.current_project_id = str(project_id)
            self._render_project_details(self.current_project_id)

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