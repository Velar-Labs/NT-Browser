import os
from PyQt6.QtCore import Qt, pyqtSignal, QSize
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QScrollArea, QFrame, QSizePolicy
)

VERTICAL_TABS_STYLE = """
QWidget#verticalTabsContainer {
    background-color: #1a0f2e;
    border-right: 1px solid #361f58;
}
QPushButton#vHeaderBtn {
    background-color: transparent;
    color: #e2e8f0;
    border: none;
    border-radius: 6px;
    font-size: 14px;
    font-weight: bold;
    min-width: 28px;
    max-width: 28px;
    min-height: 28px;
    max-height: 28px;
}
QPushButton#vHeaderBtn:hover {
    background-color: rgba(255, 255, 255, 0.12);
    color: #ffffff;
}
QWidget#verticalTabItem {
    background-color: transparent;
    border-radius: 8px;
    margin: 1px 4px;
}
QWidget#verticalTabItem:hover {
    background-color: rgba(255, 255, 255, 0.08);
}
QWidget#verticalTabItem[selected="true"] {
    background-color: #7e22ce;
}
QLabel#vTabTitle {
    color: #cbd5e1;
    font-size: 12px;
    font-weight: 500;
}
QLabel#vTabTitle[selected="true"] {
    color: #ffffff;
    font-weight: bold;
}
QPushButton#vTabClose {
    background-color: transparent;
    color: #94a3b8;
    border: none;
    border-radius: 4px;
    font-size: 11px;
    min-width: 18px;
    max-width: 18px;
    min-height: 18px;
    max-height: 18px;
}
QPushButton#vTabClose:hover {
    background-color: #ef4444;
    color: #ffffff;
}
QPushButton#vNewTabBtn {
    background-color: transparent;
    color: #cbd5e1;
    border: none;
    border-radius: 8px;
    font-size: 18px;
    font-weight: bold;
    min-height: 32px;
    max-height: 32px;
    margin: 4px 6px;
}
QPushButton#vNewTabBtn:hover {
    background-color: rgba(255, 255, 255, 0.1);
    color: #ffffff;
}
QScrollArea {
    background: transparent;
    border: none;
}
"""

class VerticalTabItem(QWidget):
    clicked = pyqtSignal(int)
    close_requested = pyqtSignal(int)

    def __init__(self, index: int, title: str, icon: QIcon, is_collapsed: bool = False, parent=None):
        super().__init__(parent)
        self.index = index
        self._is_collapsed = is_collapsed
        self.setObjectName("verticalTabItem")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(38)

        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(8, 4, 8, 4)
        self.layout.setSpacing(8)

        # Ícone do Favicon
        self.icon_lbl = QLabel()
        self.icon_lbl.setFixedSize(18, 18)
        self.icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.set_icon(icon)
        self.layout.addWidget(self.icon_lbl)

        # Título da Aba
        self.title_lbl = QLabel(title or "Nova Guia")
        self.title_lbl.setObjectName("vTabTitle")
        self.layout.addWidget(self.title_lbl, stretch=1)

        # Botão Fechar Aba (✕)
        self.btn_close = QPushButton("✕")
        self.btn_close.setObjectName("vTabClose")
        self.btn_close.setToolTip("Fechar guia (Ctrl+W)")
        self.btn_close.clicked.connect(lambda: self.close_requested.emit(self.index))
        self.layout.addWidget(self.btn_close)

        self.setToolTip(title)
        self.update_collapsed_state(is_collapsed)

    def set_icon(self, icon: QIcon):
        if icon and not icon.isNull():
            self.icon_lbl.setPixmap(icon.pixmap(18, 18))
        else:
            self.icon_lbl.setText("🌐")
            self.icon_lbl.setStyleSheet("font-size: 13px; color: #cbd5e1;")

    def set_title(self, title: str):
        short = title if len(title) <= 22 else title[:20] + ".."
        self.title_lbl.setText(short or "Nova Guia")
        self.setToolTip(title)

    def set_selected(self, selected: bool):
        val = "true" if selected else "false"
        self.setProperty("selected", val)
        self.title_lbl.setProperty("selected", val)
        self.style().unpolish(self)
        self.style().polish(self)
        self.title_lbl.style().unpolish(self.title_lbl)
        self.title_lbl.style().polish(self.title_lbl)

    def update_collapsed_state(self, is_collapsed: bool):
        self._is_collapsed = is_collapsed
        self.title_lbl.setVisible(not is_collapsed)
        self.btn_close.setVisible(not is_collapsed)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.index)
        elif event.button() == Qt.MouseButton.MiddleButton:
            self.close_requested.emit(self.index)


class VerticalTabBar(QWidget):
    """
    Barra de Abas Verticais (Vertical Tabs) no estilo oficial do Brave/Edge (Print 05).
    """
    tabSelected = pyqtSignal(int)
    tabCloseRequested = pyqtSignal(int)
    newTabRequested = pyqtSignal()
    toggleLayoutRequested = pyqtSignal()  # Alterna de volta para abas horizontais
    reloadRequested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("verticalTabsContainer")
        self.setStyleSheet(VERTICAL_TABS_STYLE)
        self.is_collapsed = False
        self.set_collapsed_width(False)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(4, 6, 4, 6)
        main_layout.setSpacing(4)

        # 1. Cabeçalho de Controle das Abas Verticais (Print 05)
        self.header_layout = QHBoxLayout()
        self.header_layout.setContentsMargins(4, 2, 4, 4)
        self.header_layout.setSpacing(4)

        # Botão Alternar Layout (Voltar para Abas no Topo)
        self.btn_toggle_layout = QPushButton("◫")
        self.btn_toggle_layout.setObjectName("vHeaderBtn")
        self.btn_toggle_layout.setToolTip("Alternar para Abas no Topo (Ctrl+Shift+V)")
        self.btn_toggle_layout.clicked.connect(self.toggleLayoutRequested.emit)
        self.header_layout.addWidget(self.btn_toggle_layout)

        # Botão Recarregar
        self.btn_reload = QPushButton("↻")
        self.btn_reload.setObjectName("vHeaderBtn")
        self.btn_reload.setToolTip("Recarregar página atual")
        self.btn_reload.clicked.connect(self.reloadRequested.emit)
        self.header_layout.addWidget(self.btn_reload)

        # Botão Expandir / Recolher abas verticais (Chevron v)
        self.btn_collapse = QPushButton("v")
        self.btn_collapse.setObjectName("vHeaderBtn")
        self.btn_collapse.setToolTip("Recolher / Expandir abas verticais")
        self.btn_collapse.clicked.connect(self.toggle_collapse)
        self.header_layout.addWidget(self.btn_collapse)

        main_layout.addLayout(self.header_layout)

        # Separador fino
        sep = QFrame()
        sep.setStyleSheet("background-color: #361f58; max-height: 1px; margin: 2px 4px;")
        main_layout.addWidget(sep)

        # 2. Área Rolável com as Abas Abertas
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll_content = QWidget()
        self.tabs_layout = QVBoxLayout(self.scroll_content)
        self.tabs_layout.setContentsMargins(0, 2, 0, 2)
        self.tabs_layout.setSpacing(2)
        self.tabs_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.scroll.setWidget(self.scroll_content)
        main_layout.addWidget(self.scroll, stretch=1)

        # 3. Botão Nova Guia (+) na base da barra vertical
        self.btn_new_tab = QPushButton("+")
        self.btn_new_tab.setObjectName("vNewTabBtn")
        self.btn_new_tab.setToolTip("Nova Guia (Ctrl+T)")
        self.btn_new_tab.clicked.connect(self.newTabRequested.emit)
        main_layout.addWidget(self.btn_new_tab)

        self.tab_items = []
        self.current_idx = 0

    def set_collapsed_width(self, collapsed: bool):
        self.is_collapsed = collapsed
        w = 54 if collapsed else 210
        self.setFixedWidth(w)

    def toggle_collapse(self):
        self.set_collapsed_width(not self.is_collapsed)
        self.btn_collapse.setText(">" if self.is_collapsed else "v")
        for item in self.tab_items:
            item.update_collapsed_state(self.is_collapsed)

    def sync_with_tabs(self, tabs_widget):
        """Sincroniza toda a lista de abas com o widget de abas principal."""
        while self.tabs_layout.count():
            w = self.tabs_layout.takeAt(0).widget()
            if w:
                w.deleteLater()
        self.tab_items.clear()

        count = tabs_widget.count()
        curr = tabs_widget.currentIndex()
        for i in range(count):
            title = tabs_widget.tab_bar.tabText(i)
            icon = tabs_widget.tab_bar.tabIcon(i)
            item = VerticalTabItem(i, title, icon, self.is_collapsed, self.scroll_content)
            item.clicked.connect(self.tabSelected.emit)
            item.close_requested.connect(self.tabCloseRequested.emit)
            item.set_selected(i == curr)
            self.tabs_layout.addWidget(item)
            self.tab_items.append(item)

        self.current_idx = curr

    def set_current_index(self, index: int):
        self.current_idx = index
        for i, item in enumerate(self.tab_items):
            item.index = i
            item.set_selected(i == index)

    def set_tab_title(self, index: int, title: str):
        if 0 <= index < len(self.tab_items):
            self.tab_items[index].set_title(title)

    def set_tab_icon(self, index: int, icon: QIcon):
        if 0 <= index < len(self.tab_items):
            self.tab_items[index].set_icon(icon)
