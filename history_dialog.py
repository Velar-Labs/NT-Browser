import os
from PyQt6.QtCore import Qt, pyqtSignal, QUrl
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QScrollArea, QWidget, QFrame, QMessageBox
)
from history_manager import get_history_manager
from favicon_service import get_favicon_service

STYLE_HISTORY_PANEL = """
QDialog {
    background-color: #1b1324;
    border: 1px solid #3d2b52;
    border-radius: 8px;
}
QLabel#headerTitle {
    color: #f1f5f9;
    font-size: 15px;
    font-weight: bold;
}
QPushButton#iconBtn {
    background-color: transparent;
    color: #cbd5e1;
    border: none;
    border-radius: 4px;
    font-size: 14px;
    padding: 4px 6px;
}
QPushButton#iconBtn:hover {
    background-color: #352646;
    color: #ffffff;
}
QLineEdit#searchBox {
    background-color: #271c33;
    color: #ffffff;
    border: 1px solid #48345e;
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 12px;
}
QLineEdit#searchBox:focus {
    border: 1px solid #9333ea;
}
QPushButton#tabBtn {
    background-color: transparent;
    color: #94a3b8;
    border: none;
    border-bottom: 2px solid transparent;
    padding: 6px 8px;
    font-size: 11px;
    font-weight: 500;
}
QPushButton#tabBtn:hover {
    color: #e2e8f0;
}
QPushButton#tabBtn[active="true"] {
    color: #ffffff;
    border-bottom: 2px solid #a855f7;
    font-weight: bold;
}
QScrollArea {
    background-color: transparent;
    border: none;
}
QWidget#historyItem {
    background-color: transparent;
    border-radius: 6px;
    padding: 4px 6px;
}
QWidget#historyItem:hover {
    background-color: #2a1c38;
}
QLabel#itemTitle {
    color: #e2e8f0;
    font-size: 12px;
    font-weight: 500;
}
QLabel#itemUrl {
    color: #94a3b8;
    font-size: 10px;
}
QPushButton#deleteBtn {
    background-color: transparent;
    color: #64748b;
    border: none;
    font-size: 11px;
    padding: 2px 4px;
}
QPushButton#deleteBtn:hover {
    color: #ef4444;
}
"""

class HistoryItemWidget(QWidget):
    clicked = pyqtSignal(str)
    delete_requested = pyqtSignal(str, float)

    def __init__(self, item: dict, parent=None):
        super().__init__(parent)
        self.setObjectName("historyItem")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.url = item.get("url", "")
        self.timestamp = item.get("timestamp", 0)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 5, 6, 5)
        layout.setSpacing(10)

        # Favicon / Ícone
        self.icon_lbl = QLabel()
        self.icon_lbl.setFixedSize(18, 18)
        self._load_icon(self.url)
        layout.addWidget(self.icon_lbl)

        # Informações da página (Título e URL)
        info_layout = QVBoxLayout()
        info_layout.setContentsMargins(0, 0, 0, 0)
        info_layout.setSpacing(1)

        title = item.get("title") or self.url
        if len(title) > 42:
            title = title[:40] + "..."
        self.title_lbl = QLabel(title)
        self.title_lbl.setObjectName("itemTitle")
        info_layout.addWidget(self.title_lbl)

        url_short = self.url
        if len(url_short) > 45:
            url_short = url_short[:43] + "..."
        self.url_lbl = QLabel(url_short)
        self.url_lbl.setObjectName("itemUrl")
        info_layout.addWidget(self.url_lbl)

        layout.addLayout(info_layout, stretch=1)

        # Botão Excluir item individual (✕)
        self.btn_del = QPushButton("✕")
        self.btn_del.setObjectName("deleteBtn")
        self.btn_del.setToolTip("Remover do histórico")
        self.btn_del.clicked.connect(lambda: self.delete_requested.emit(self.url, self.timestamp))
        layout.addWidget(self.btn_del)

    def _load_icon(self, url: str):
        fav_svc = get_favicon_service()
        icon = fav_svc.get_favicon(url)
        if not icon.isNull():
            self.icon_lbl.setPixmap(icon.pixmap(16, 16))
        else:
            # Ícone padrão de globo web
            self.icon_lbl.setText("🌐")
            self.icon_lbl.setStyleSheet("font-size: 12px;")

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.url)


class HistoryDialog(QDialog):
    """Painel de Histórico no estilo exato do Print 02."""
    open_url_requested = pyqtSignal(QUrl)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Histórico - NT-Browser")
        self.resize(380, 560)
        self.setStyleSheet(STYLE_HISTORY_PANEL)
        self.setWindowFlags(Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)

        self.mgr = get_history_manager()
        self.current_tab = "recent"  # "all", "recent", "devices"

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(12, 12, 12, 12)
        self.layout.setSpacing(10)

        # Cabeçalho: Título + Botão Limpar + Botão Fechar
        top_bar = QHBoxLayout()
        title = QLabel("Histórico")
        title.setObjectName("headerTitle")
        top_bar.addWidget(title)
        top_bar.addStretch()

        self.btn_clear = QPushButton("🗑️")
        self.btn_clear.setObjectName("iconBtn")
        self.btn_clear.setToolTip("Limpar todo o histórico de navegação")
        self.btn_clear.clicked.connect(self.clear_all_history)
        top_bar.addWidget(self.btn_clear)

        self.btn_close = QPushButton("✕")
        self.btn_close.setObjectName("iconBtn")
        self.btn_close.setToolTip("Fechar")
        self.btn_close.clicked.connect(self.close)
        top_bar.addWidget(self.btn_close)

        self.layout.addLayout(top_bar)

        # Campo de Busca
        self.search_box = QLineEdit()
        self.search_box.setObjectName("searchBox")
        self.search_box.setPlaceholderText("🔍 Pesquisar no histórico...")
        self.search_box.textChanged.connect(self.refresh_list)
        self.layout.addWidget(self.search_box)

        # Abas de Navegação (Tudo, Fechadas recentemente, Guias de outros dispositivos)
        tabs_layout = QHBoxLayout()
        tabs_layout.setSpacing(8)

        self.btn_tab_all = QPushButton("Tudo")
        self.btn_tab_all.setObjectName("tabBtn")
        self.btn_tab_all.clicked.connect(lambda: self.switch_tab("all"))

        self.btn_tab_recent = QPushButton("Fechadas recentemente")
        self.btn_tab_recent.setObjectName("tabBtn")
        self.btn_tab_recent.clicked.connect(lambda: self.switch_tab("recent"))

        self.btn_tab_devices = QPushButton("Outros dispositivos")
        self.btn_tab_devices.setObjectName("tabBtn")
        self.btn_tab_devices.clicked.connect(lambda: self.switch_tab("devices"))

        tabs_layout.addWidget(self.btn_tab_all)
        tabs_layout.addWidget(self.btn_tab_recent)
        tabs_layout.addWidget(self.btn_tab_devices)
        tabs_layout.addStretch()

        self.layout.addLayout(tabs_layout)

        # Área rolável com a lista de itens
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.list_container = QWidget()
        self.list_layout = QVBoxLayout(self.list_container)
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.list_layout.setSpacing(4)
        self.list_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.scroll.setWidget(self.list_container)

        self.layout.addWidget(self.scroll, stretch=1)

        self.switch_tab("recent")

    def switch_tab(self, tab_id: str):
        self.current_tab = tab_id
        self.btn_tab_all.setProperty("active", "true" if tab_id == "all" else "false")
        self.btn_tab_recent.setProperty("active", "true" if tab_id == "recent" else "false")
        self.btn_tab_devices.setProperty("active", "true" if tab_id == "devices" else "false")

        for b in (self.btn_tab_all, self.btn_tab_recent, self.btn_tab_devices):
            b.style().unpolish(b)
            b.style().polish(b)

        self.refresh_list()

    def refresh_list(self):
        # Limpa widgets anteriores
        while self.list_layout.count():
            item = self.list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        query = self.search_box.text()

        if self.current_tab == "recent":
            items = self.mgr.get_recently_closed(query)
            empty_msg = "Nenhuma guia fechada recentemente."
        elif self.current_tab == "all":
            items = self.mgr.get_history(query)
            empty_msg = "Nenhum histórico de navegação encontrado."
        else:
            items = []
            empty_msg = "Nenhum dispositivo sincronizado."

        if not items:
            lbl = QLabel(empty_msg)
            lbl.setStyleSheet("color: #64748b; font-size: 12px; padding: 20px; text-align: center;")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.list_layout.addWidget(lbl)
            return

        for it in items:
            widget = HistoryItemWidget(it, self.list_container)
            widget.clicked.connect(self.on_item_clicked)
            widget.delete_requested.connect(self.on_item_delete)
            self.list_layout.addWidget(widget)

    def on_item_clicked(self, url: str):
        self.open_url_requested.emit(QUrl(url))
        self.close()

    def on_item_delete(self, url: str, timestamp: float):
        self.mgr.remove_item(url, timestamp)
        self.refresh_list()

    def clear_all_history(self):
        resp = QMessageBox.question(
            self,
            "Limpar Histórico",
            "Deseja realmente limpar todo o histórico de navegação e guias fechadas?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if resp == QMessageBox.StandardButton.Yes:
            self.mgr.clear_all()
            self.refresh_list()
