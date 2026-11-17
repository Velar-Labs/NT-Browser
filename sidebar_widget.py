import os
from PyQt6.QtCore import Qt, pyqtSignal, QUrl
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QPushButton, QLabel, QFrame,
    QInputDialog, QMessageBox
)

SIDEBAR_STYLE = """
QWidget#sideBarContainer {
    background-color: #241738;
    border-left: 1px solid #3c265e;
    min-width: 48px;
    max-width: 48px;
}
QPushButton#sideBtn {
    background-color: transparent;
    border: none;
    border-radius: 8px;
    min-width: 36px;
    max-width: 36px;
    min-height: 36px;
    max-height: 36px;
    font-size: 16px;
    color: #e2e8f0;
    margin: 2px 6px;
}
QPushButton#sideBtn:hover {
    background-color: #3d275e;
    color: #ffffff;
}
QPushButton#sideBtn[active="true"] {
    background-color: #6b21a8;
    color: #ffffff;
}
QFrame#sideSeparator {
    background-color: #3d275e;
    max-height: 1px;
    margin: 6px 8px;
}
"""

class NavigationSidebar(QWidget):
    """Barra lateral com atalhos rápidos e ferramentas inspirada no Print 08."""
    open_url_requested = pyqtSignal(QUrl, str)  # url, title
    settings_requested = pyqtSignal()
    back_requested = pyqtSignal()
    reload_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sideBarContainer")
        self.setStyleSheet(SIDEBAR_STYLE)

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 8, 0, 8)
        self.layout.setSpacing(4)
        self.layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        # Botão Voltar (←)
        self.btn_back = QPushButton("←")
        self.btn_back.setObjectName("sideBtn")
        self.btn_back.setToolTip("Voltar página")
        self.btn_back.clicked.connect(self.back_requested.emit)
        self.layout.addWidget(self.btn_back)

        # Botão Recarregar (⟳)
        self.btn_reload = QPushButton("⟳")
        self.btn_reload.setObjectName("sideBtn")
        self.btn_reload.setToolTip("Recarregar página")
        self.btn_reload.clicked.connect(self.reload_requested.emit)
        self.layout.addWidget(self.btn_reload)

        # Separador
        sep1 = QFrame()
        sep1.setObjectName("sideSeparator")
        self.layout.addWidget(sep1)

        # WhatsApp Web
        self.btn_wa = QPushButton("💬")
        self.btn_wa.setObjectName("sideBtn")
        self.btn_wa.setToolTip("WhatsApp Web")
        self.btn_wa.setStyleSheet("color: #22c55e;")
        self.btn_wa.clicked.connect(lambda: self.open_url_requested.emit(QUrl("https://web.whatsapp.com"), "WhatsApp"))
        self.layout.addWidget(self.btn_wa)

        # YouTube
        self.btn_yt = QPushButton("▶")
        self.btn_yt.setObjectName("sideBtn")
        self.btn_yt.setToolTip("YouTube")
        self.btn_yt.setStyleSheet("color: #ef4444;")
        self.btn_yt.clicked.connect(lambda: self.open_url_requested.emit(QUrl("https://www.youtube.com"), "YouTube"))
        self.layout.addWidget(self.btn_yt)

        # SZ.chat / Atendimento
        self.btn_sz = QPushButton("🌐")
        self.btn_sz.setObjectName("sideBtn")
        self.btn_sz.setToolTip("SZ.chat / Atendimento")
        self.btn_sz.setStyleSheet("color: #38bdf8;")
        self.btn_sz.clicked.connect(lambda: self.open_url_requested.emit(QUrl("https://netfibratelecom.sz.chat/user/agent#"), "SZ.chat"))
        self.layout.addWidget(self.btn_sz)

        # Separador
        sep2 = QFrame()
        sep2.setObjectName("sideSeparator")
        self.layout.addWidget(sep2)

        # Configurações
        self.btn_cfg = QPushButton("⚙️")
        self.btn_cfg.setObjectName("sideBtn")
        self.btn_cfg.setToolTip("Configurações")
        self.btn_cfg.clicked.connect(self.settings_requested.emit)
        self.layout.addWidget(self.btn_cfg)

        # Adicionar novo atalho (+)
        self.btn_add = QPushButton("+")
        self.btn_add.setObjectName("sideBtn")
        self.btn_add.setToolTip("Adicionar atalho rápido à barra lateral")
        self.btn_add.clicked.connect(self.add_custom_shortcut)
        self.layout.addWidget(self.btn_add)

        self.layout.addStretch()

    def add_custom_shortcut(self):
        url, ok = QInputDialog.getText(self, "Novo Atalho Lateral", "Digite o endereço do site (Ex: https://github.com):")
        if ok and url.strip():
            url_str = url.strip()
            if not url_str.startswith("http://") and not url_str.startswith("https://"):
                url_str = "https://" + url_str
            btn = QPushButton("📌")
            btn.setObjectName("sideBtn")
            btn.setToolTip(url_str)
            btn.clicked.connect(lambda: self.open_url_requested.emit(QUrl(url_str), "Atalho"))
            # Insere antes do botão +
            idx = self.layout.indexOf(self.btn_add)
            self.layout.insertWidget(idx, btn)
