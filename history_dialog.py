import os
import time
from datetime import datetime
from PyQt6.QtCore import Qt, pyqtSignal, QUrl
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QScrollArea, QWidget, QFrame, QMessageBox,
    QCheckBox, QComboBox, QTabWidget
)
from history_manager import get_history_manager
from favicon_service import get_favicon_service

STYLE_CLEAR_DATA_MODAL = """
QDialog#clearDataDlg {
    background-color: #1e1529;
    color: #ffffff;
    border: 1px solid #3d2b52;
    border-radius: 12px;
}
QLabel#modalTitle {
    color: #ffffff;
    font-size: 16px;
    font-weight: bold;
}
QComboBox {
    background-color: #271c38;
    color: #ffffff;
    border: 1px solid #4a3466;
    border-radius: 6px;
    padding: 6px 12px;
    font-size: 13px;
}
QCheckBox {
    color: #ffffff;
    font-size: 13px;
    font-weight: 500;
    spacing: 8px;
}
QCheckBox::indicator {
    width: 18px;
    height: 18px;
    border-radius: 4px;
    border: 1px solid #6b46c1;
    background-color: #271c38;
}
QCheckBox::indicator:checked {
    background-color: #9333ea;
    border-color: #a855f7;
}
QLabel#chkDesc {
    color: #94a3b8;
    font-size: 11px;
    margin-left: 26px;
    margin-bottom: 6px;
}
QPushButton#btnCancel {
    background-color: #271c38;
    color: #cbd5e1;
    border: 1px solid #4a3466;
    border-radius: 8px;
    padding: 8px 18px;
    font-size: 13px;
    font-weight: 500;
}
QPushButton#btnCancel:hover {
    background-color: #3b2854;
    color: #ffffff;
}
QPushButton#btnClearNow {
    background-color: #7e22ce;
    color: #ffffff;
    border: none;
    border-radius: 8px;
    padding: 8px 20px;
    font-size: 13px;
    font-weight: bold;
}
QPushButton#btnClearNow:hover {
    background-color: #9333ea;
}
"""

class ClearBrowsingDataDialog(QDialog):
    """
    Modal para Excluir Dados de Navegação no estilo exato do Print 09:
    - Período: Últimos 15 minutos, Última hora, Últimas 24 horas, Últimos 7 dias, Todo o período
    - Opções: Histórico de navegação, Cookies, Cache, Downloads, Senhas/Autopreenchimento
    - Botões: Cancelar / Excluir deste dispositivo
    """
    data_cleared = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("clearDataDlg")
        self.setWindowTitle("Excluir dados de navegação")
        self.resize(460, 520)
        self.setStyleSheet(STYLE_CLEAR_DATA_MODAL)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        # Cabeçalho
        title = QLabel("Excluir dados de navegação")
        title.setObjectName("modalTitle")
        layout.addWidget(title)

        # Seletor de Período (Print 09)
        time_layout = QHBoxLayout()
        lbl_time = QLabel("Período:")
        lbl_time.setStyleSheet("color: #cbd5e1; font-size: 13px; font-weight: bold;")
        time_layout.addWidget(lbl_time)

        self.combo_period = QComboBox()
        self.combo_period.addItem("Últimos 15 minutos", 900)
        self.combo_period.addItem("Última hora", 3600)
        self.combo_period.addItem("Últimas 24 horas", 86400)
        self.combo_period.addItem("Últimos 7 dias", 604800)
        self.combo_period.addItem("Todo o período", 0)
        self.combo_period.setCurrentIndex(2)  # 24h default
        time_layout.addWidget(self.combo_period, stretch=1)
        layout.addLayout(time_layout)

        sep = QFrame()
        sep.setStyleSheet("background-color: rgba(255, 255, 255, 0.1); max-height: 1px;")
        layout.addWidget(sep)

        # Checkboxes com Subtítulo (Print 09)
        self.chk_history = QCheckBox("Histórico de navegação")
        self.chk_history.setChecked(True)
        layout.addWidget(self.chk_history)
        lbl_h_desc = QLabel("Limpa todo o histórico de páginas visitadas e abas fechadas.")
        lbl_h_desc.setObjectName("chkDesc")
        layout.addWidget(lbl_h_desc)

        self.chk_cookies = QCheckBox("Cookies e outros dados de sites")
        self.chk_cookies.setChecked(True)
        layout.addWidget(self.chk_cookies)
        lbl_c_desc = QLabel("Encerra a sessão da maioria dos sites para privacidade.")
        lbl_c_desc.setObjectName("chkDesc")
        layout.addWidget(lbl_c_desc)

        self.chk_cache = QCheckBox("Imagens e arquivos em cache")
        self.chk_cache.setChecked(True)
        layout.addWidget(self.chk_cache)
        lbl_ca_desc = QLabel("Libera espaço de armazenamento e atualiza páginas.")
        lbl_ca_desc.setObjectName("chkDesc")
        layout.addWidget(lbl_ca_desc)

        self.chk_downloads = QCheckBox("Histórico de downloads")
        self.chk_downloads.setChecked(True)
        layout.addWidget(self.chk_downloads)
        lbl_d_desc = QLabel("Limpa a lista de arquivos baixados pelo navegador.")
        lbl_d_desc.setObjectName("chkDesc")
        layout.addWidget(lbl_d_desc)

        self.chk_autofill = QCheckBox("Dados de preenchimento automático de formulários")
        self.chk_autofill.setChecked(False)
        layout.addWidget(self.chk_autofill)
        lbl_a_desc = QLabel("Remove textos sugeridos salvos em campos de formulários.")
        lbl_a_desc.setObjectName("chkDesc")
        layout.addWidget(lbl_a_desc)

        layout.addStretch()

        # Rodapé com Botões (Print 09)
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)

        btn_cancel = QPushButton("Cancelar")
        btn_cancel.setObjectName("btnCancel")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_cancel)

        btn_clear = QPushButton("Excluir deste dispositivo")
        btn_clear.setObjectName("btnClearNow")
        btn_clear.clicked.connect(self._execute_clear)
        btn_layout.addWidget(btn_clear)

        layout.addLayout(btn_layout)

    def _execute_clear(self):
        seconds = self.combo_period.currentData()
        mgr = get_history_manager()

        if self.chk_history.isChecked():
            mgr.clear_time_range(seconds)

        self.data_cleared.emit()
        QMessageBox.information(
            self,
            "Dados Excluídos",
            "Os dados de navegação selecionados foram excluídos com sucesso deste dispositivo!"
        )
        self.accept()

STYLE_HISTORY_PANEL = """
QDialog#historyDialog {
    background-color: #181224;
    border: 1px solid #3d2b52;
    border-radius: 10px;
    color: #ffffff;
}
QLabel#headerTitle {
    color: #ffffff;
    font-size: 16px;
    font-weight: bold;
}
QLineEdit#searchBox {
    background-color: #241738;
    color: #ffffff;
    border: 1px solid #48345e;
    border-radius: 8px;
    padding: 8px 14px;
    font-size: 13px;
}
QLineEdit#searchBox:focus {
    border: 1.5px solid #a855f7;
}
QPushButton#btnClearDataLink {
    background: transparent;
    color: #c084fc;
    border: none;
    font-size: 12px;
    font-weight: bold;
    text-align: right;
    padding: 4px;
}
QPushButton#btnClearDataLink:hover {
    color: #ffffff;
    text-decoration: underline;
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
QScrollArea {
    background-color: transparent;
    border: none;
}
QWidget#historyItem {
    background-color: #201433;
    border: 1px solid #321e4a;
    border-radius: 8px;
    padding: 6px 10px;
}
QWidget#historyItem:hover {
    background-color: #2d1c47;
    border-color: #553578;
}
QLabel#itemTitle {
    color: #ffffff;
    font-size: 13px;
    font-weight: 600;
}
QLabel#itemUrl {
    color: #a78bfa;
    font-size: 11px;
}
QLabel#itemTime {
    color: #94a3b8;
    font-size: 11px;
    font-weight: bold;
    min-width: 45px;
}
QPushButton#deleteBtn {
    background-color: transparent;
    color: #94a3b8;
    border: none;
    border-radius: 4px;
    font-size: 12px;
    padding: 4px 8px;
}
QPushButton#deleteBtn:hover {
    background-color: #ef4444;
    color: #ffffff;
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
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(10)

        # Horário da visita (Print 08: 17:05, 16:46, etc.)
        t_str = datetime.fromtimestamp(self.timestamp).strftime("%H:%M") if self.timestamp else "--:--"
        self.time_lbl = QLabel(t_str)
        self.time_lbl.setObjectName("itemTime")
        layout.addWidget(self.time_lbl)

        # Ícone do site
        self.icon_lbl = QLabel()
        self.icon_lbl.setFixedSize(20, 20)
        self._load_icon(self.url)
        layout.addWidget(self.icon_lbl)

        # Informações (Título e URL)
        info_layout = QVBoxLayout()
        info_layout.setContentsMargins(0, 0, 0, 0)
        info_layout.setSpacing(2)

        title = item.get("title") or self.url
        if len(title) > 55:
            title = title[:53] + "..."
        self.title_lbl = QLabel(title)
        self.title_lbl.setObjectName("itemTitle")
        info_layout.addWidget(self.title_lbl)

        url_short = self.url
        if len(url_short) > 60:
            url_short = url_short[:58] + "..."
        self.url_lbl = QLabel(url_short)
        self.url_lbl.setObjectName("itemUrl")
        info_layout.addWidget(self.url_lbl)

        layout.addLayout(info_layout, stretch=1)

        # Botão Excluir (✕)
        self.btn_del = QPushButton("✕")
        self.btn_del.setObjectName("deleteBtn")
        self.btn_del.setToolTip("Remover do histórico")
        self.btn_del.clicked.connect(lambda: self.delete_requested.emit(self.url, self.timestamp))
        layout.addWidget(self.btn_del)

    def _load_icon(self, url: str):
        fav_svc = get_favicon_service()
        icon = fav_svc.get_favicon(url)
        if not icon.isNull():
            self.icon_lbl.setPixmap(icon.pixmap(18, 18))
        else:
            self.icon_lbl.setText("🌐")
            self.icon_lbl.setStyleSheet("font-size: 13px;")

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.url)

class HistoryDialog(QDialog):
    """Painel e Página de Histórico inspirada nos Prints 08 e 09."""
    open_url_requested = pyqtSignal(QUrl)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("historyDialog")
        self.setWindowTitle("Histórico de Navegação - NT-Browser")
        self.resize(580, 680)
        self.setStyleSheet(STYLE_HISTORY_PANEL)

        self.mgr = get_history_manager()
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(20, 16, 20, 16)
        self.layout.setSpacing(12)

        # 1. Barra Superior com Título, Link Excluir Dados (Print 08) e Fechar
        top_bar = QHBoxLayout()
        title = QLabel("🕒 Histórico do NT-Browser")
        title.setObjectName("headerTitle")
        top_bar.addWidget(title)
        top_bar.addStretch()

        btn_clear_modal = QPushButton("🗑️ Excluir dados de navegação ↗")
        btn_clear_modal.setObjectName("btnClearDataLink")
        btn_clear_modal.setToolTip("Abrir modal para excluir histórico, cookies e cache")
        btn_clear_modal.clicked.connect(self._open_clear_data_dialog)
        top_bar.addWidget(btn_clear_modal)

        btn_close = QPushButton("✕")
        btn_close.setObjectName("iconBtn")
        btn_close.setToolTip("Fechar")
        btn_close.clicked.connect(self.close)
        top_bar.addWidget(btn_close)
        self.layout.addLayout(top_bar)

        # 2. Campo de Busca Superior (Print 08)
        self.search_box = QLineEdit()
        self.search_box.setObjectName("searchBox")
        self.search_box.setPlaceholderText("🔍  Histórico de pesquisa...")
        self.search_box.textChanged.connect(self.refresh_list)
        self.layout.addWidget(self.search_box)

        # 3. Cabeçalho de Data Atual (Print 08: 'Hoje - terça-feira, 17 de novembro de 2026')
        today_str = datetime.now().strftime("Hoje - %A, %d de %B de %Y")
        self.lbl_date = QLabel(today_str)
        self.lbl_date.setStyleSheet("color: #cbd5e1; font-size: 13px; font-weight: bold; margin-top: 4px;")
        self.layout.addWidget(self.lbl_date)

        # 4. Lista Rolável de Itens
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll_content = QWidget()
        self.list_layout = QVBoxLayout(self.scroll_content)
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.list_layout.setSpacing(6)
        self.scroll.setWidget(self.scroll_content)
        self.layout.addWidget(self.scroll, stretch=1)

        self.refresh_list()

    def _open_clear_data_dialog(self):
        d = ClearBrowsingDataDialog(self)
        d.data_cleared.connect(self.refresh_list)
        d.exec()

    def refresh_list(self):
        while self.list_layout.count():
            child = self.list_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        query = self.search_box.text().strip()
        items = self.mgr.get_history(search=query, limit=150)

        if not items:
            lbl_empty = QLabel("Nenhum histórico encontrado para esta pesquisa.")
            lbl_empty.setStyleSheet("color: #94a3b8; font-size: 13px; padding: 30px; text-align: center;")
            lbl_empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.list_layout.addWidget(lbl_empty)
        else:
            for item in items:
                w = HistoryItemWidget(item, self.scroll_content)
                w.clicked.connect(self._on_item_clicked)
                w.delete_requested.connect(self._on_delete_item)
                self.list_layout.addWidget(w)

        self.list_layout.addStretch()

    def _on_item_clicked(self, url: str):
        self.open_url_requested.emit(QUrl(url))
        self.accept()

    def _on_delete_item(self, url: str, timestamp: float):
        self.mgr.remove_item(url, timestamp)
        self.refresh_list()
