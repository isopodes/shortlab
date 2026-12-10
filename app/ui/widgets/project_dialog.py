from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QLineEdit,
    QMessageBox,
    QTextEdit,
    QVBoxLayout,
)
from app.core.config import INITIAL_PRODUCTION_STYLES


class NewProjectDialog(QDialog):
    """Dialogo para criar um novo projeto no SHORTLAB com registro inicial de origem/licenca."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Novo Projeto - SHORTLAB")
        self.setMinimumWidth(480)
        self._result_data: dict[str, object] | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        header = QLabel(
            "Crie um projeto isolado. Cada projeto guarda seus proprios arquivos, "
            "historico e registro de autorizacao/licenca."
        )
        header.setWordWrap(True)
        layout.addWidget(header)

        project_group = QGroupBox("Dados do Projeto")
        project_form = QFormLayout(project_group)

        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Ex.: Prato Japones Incomum em Kyoto")
        project_form.addRow("Titulo*:", self.title_input)

        self.style_combo = QComboBox()
        self.style_combo.addItems(INITIAL_PRODUCTION_STYLES)
        project_form.addRow("Estilo Inicial:", self.style_combo)

        layout.addWidget(project_group)

        license_group = QGroupBox("Origem e Direitos de Uso (Conformidade)")
        license_form = QFormLayout(license_group)

        self.source_url_input = QLineEdit()
        self.source_url_input.setPlaceholderText("URL de origem ou referencia (opcional)")
        license_form.addRow("URL / Origem:", self.source_url_input)

        self.creator_input = QLineEdit()
        self.creator_input.setPlaceholderText("Nome do criador ou banco de midia")
        license_form.addRow("Criador / Fonte:", self.creator_input)

        self.license_combo = QComboBox()
        self.license_combo.addItems([
            "explicit_permission",
            "creative_commons",
            "stock_licensed",
            "original_content",
            "pending_verification",
        ])
        license_form.addRow("Tipo de Licenca:", self.license_combo)

        self.permission_checkbox = QCheckBox(
            "Confirmo que possuo autorizacao ou licenca valida para usar este material"
        )
        license_form.addRow("", self.permission_checkbox)

        self.attribution_checkbox = QCheckBox("Exige atribuicao / credito")
        license_form.addRow("", self.attribution_checkbox)

        self.attribution_input = QLineEdit()
        self.attribution_input.setPlaceholderText("Texto de atribuicao obrigatoria (se aplicavel)")
        license_form.addRow("Atribuicao:", self.attribution_input)

        self.notes_input = QTextEdit()
        self.notes_input.setMaximumHeight(65)
        self.notes_input.setPlaceholderText("Observacoes sobre permissao, escopo ou restricoes...")
        license_form.addRow("Notas:", self.notes_input)

        layout.addWidget(license_group)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            orientation=Qt.Orientation.Horizontal,
            parent=self,
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Criar Projeto")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _on_accept(self) -> None:
        title = self.title_input.text().strip()
        if not title:
            QMessageBox.warning(self, "Titulo obrigatorio", "Informe um titulo para o projeto.")
            self.title_input.setFocus()
            return

        self._result_data = {
            "title": title,
            "style_name": self.style_combo.currentText(),
            "source_url": self.source_url_input.text().strip(),
            "creator_name": self.creator_input.text().strip(),
            "license_type": self.license_combo.currentText(),
            "permission_confirmed": self.permission_checkbox.isChecked(),
            "attribution_required": self.attribution_checkbox.isChecked(),
            "attribution_text": self.attribution_input.text().strip(),
            "notes": self.notes_input.toPlainText().strip(),
        }
        self.accept()

    def get_project_data(self) -> dict[str, object] | None:
        return self._result_data