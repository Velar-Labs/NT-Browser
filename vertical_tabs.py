import os
from PyQt6.QtCore import Qt, pyqtSignal, QSize, QPointF, QRectF
from PyQt6.QtGui import (
    QIcon, QPixmap, QPainter, QColor, QPolygonF, QPen
)
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QScrollArea, QFrame, QMenu, QSizePolicy
)

VERTICAL_TABS_STYLE = """
QWidget#verticalTabsContainer {
    background-color: #2b1247;
    border-right: 1px solid #3d1a5e;
}
QScrollArea#vScrollArea {
    background-color: #2b1247;
    border: none;
}
QWidget#vScrollContent {
    background-color: #2b1247;
}
QScrollBar:vertical {
    border: none;
    background: transparent;
    width: 2px;
    margin: 0;
}
QScrollBar::handle:vertical {
    background: rgba(255, 255, 255, 0.2);
    min-height: 16px;
    border-radius: 1px;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    border: none;
    background: none;
}
QPushButton#vNavBtn {
    background-color: transparent;
    color: #e2e8f0;
    border: none;
    border-radius: 6px;
    font-size: 15px;
    font-weight: bold;
    min-width: 22px;
    max-width: 22px;
    min-height: 22px;
    max-height: 22px;
}
QPushButton#vNavBtn:hover {
    background-color: rgba(255, 255, 255, 0.15);
    color: #ffffff;
}
QPushButton#vChevronBtn {
    background-color: transparent;
    color: #cbd5e1;
    border: none;
    border-radius: 6px;
    font-size: 13px;
    font-weight: bold;
    min-width: 24px;
    max-width: 24px;
    min-height: 22px;
    max-height: 22px;
}
QPushButton#vChevronBtn:hover {
    background-color: rgba(255, 255, 255, 0.12);
    color: #ffffff;
}
QWidget#vTabItem {
    background-color: transparent;
    border-radius: 10px;
}
QWidget#vTabItem:hover {
    background-color: rgba(255, 255, 255, 0.08);
}
QWidget#vTabItem[selected="true"] {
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
    min-width: 16px;
    max-width: 16px;
    min-height: 16px;
    max-height: 16px;
}
QPushButton#vTabClose:hover {
    background-color: #ef4444;
    color: #ffffff;
}
QFrame#vSeparator {
    background-color: #4c267a;
    max-height: 1px;
    min-height: 1px;
    margin: 6px 6px;
}
QPushButton#vNewTabBtn {
    background-color: transparent;
    color: #e2e8f0;
    border: none;
    border-radius: 8px;
    font-size: 20px;
    font-weight: bold;
    min-width: 36px;
    max-width: 36px;
    min-height: 36px;
    max-height: 36px;
    margin: 4px 6px;
}
QPushButton#vNewTabBtn:hover {
    background-color: rgba(255, 255, 255, 0.12);
    color: #ffffff;
}
"""

def get_brand_icon(url_or_title: str, default_icon: QIcon = None) -> QIcon:
    """Retorna ícone de alta fidelidade para marcas conhecidas (YouTube, WhatsApp, SZ.chat)."""
    text = (url_or_title or "").lower()
    if "youtube.com" in text or "youtube" in text:
        pix = QPixmap(24, 24)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QColor("#ff0000"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(1, 4, 22, 16), 4, 4)
        p.setBrush(QColor("#ffffff"))
        poly = QPolygonF([QPointF(9, 8), QPointF(9, 16), QPointF(16, 12)])
        p.drawPolygon(poly)
        p.end()
        return QIcon(pix)

    if "whatsapp.com" in text or "whatsapp" in text:
        pix = QPixmap(24, 24)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QColor("#25d366"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QRectF(1, 1, 22, 22))
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QRectF(6, 6, 11, 11))
        p.end()
        return QIcon(pix)

    if "sz.chat" in text or "netfibratelecom" in text or "atendimento" in text:
        pix = QPixmap(24, 24)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QColor("#0284c7"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(1, 1, 22, 22), 5, 5)
        p.setPen(QPen(QColor("#ffffff"), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(7, 7), QPointF(17, 17))
        p.drawLine(QPointF(17, 7), QPointF(7, 17))
        p.end()
        return QIcon(pix)

    if default_icon and not default_icon.isNull():
        return default_icon

    # Ícone padrão de globo bonito
    pix = QPixmap(24, 24)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(QColor("#94a3b8"), 1.8))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawEllipse(QRectF(2, 2, 20, 20))
    p.drawLine(QPointF(2, 12), QPointF(22, 12))
    p.drawEllipse(QRectF(7, 2, 10, 20))
    p.end()
    return QIcon(pix)

class VerticalTabItem(QWidget):
    clicked = pyqtSignal(int)
    close_requested = pyqtSignal(int)

    def __init__(self, index: int, title: str, icon: QIcon, is_collapsed: bool = True, parent=None):
        super().__init__(parent)
        self.index = index
        self._is_collapsed = is_collapsed
        self._raw_title = title or "Nova Guia"
        self._raw_icon = icon

        self.setObjectName("vTabItem")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(6, 4, 6, 4)
        self.layout.setSpacing(8)

        # Ícone do Favicon / Marca (sempre centralizado)
        self.icon_lbl = QLabel()
        self.icon_lbl.setFixedSize(24, 24)
        self.icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.layout.addWidget(self.icon_lbl, alignment=Qt.AlignmentFlag.AlignCenter)

        # Título da Aba (visível apenas quando expandido)
        self.title_lbl = QLabel(self._raw_title)
        self.title_lbl.setObjectName("vTabTitle")
        self.layout.addWidget(self.title_lbl, stretch=1)

        # Botão Fechar Aba (✕)
        self.btn_close = QPushButton("✕")
        self.btn_close.setObjectName("vTabClose")
        self.btn_close.setToolTip("Fechar guia (Ctrl+W)")
        self.btn_close.clicked.connect(lambda: self.close_requested.emit(self.index))
        self.layout.addWidget(self.btn_close)

        self.set_icon(icon)
        self.setToolTip(self._raw_title)
        self.update_collapsed_state(is_collapsed)

    def set_icon(self, icon: QIcon):
        self._raw_icon = icon
        effective_icon = get_brand_icon(self._raw_title, icon)
        pix = effective_icon.pixmap(22, 22)
        if not pix.isNull():
            self.icon_lbl.setPixmap(pix)

    def set_title(self, title: str):
        self._raw_title = title or "Nova Guia"
        short = self._raw_title if len(self._raw_title) <= 22 else self._raw_title[:20] + ".."
        self.title_lbl.setText(short)
        self.setToolTip(self._raw_title)
        self.set_icon(self._raw_icon)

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
        if is_collapsed:
            # Pílula compacta de 40x40 exatamente como no Print 02
            self.setFixedSize(40, 40)
        else:
            self.setFixedSize(200, 40)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.index)
        elif event.button() == Qt.MouseButton.MiddleButton:
            self.close_requested.emit(self.index)

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        menu.setStyleSheet("background-color: #271a3d; color: #ffffff; border: 1px solid #48345e; border-radius: 6px;")
        a_close = menu.addAction("✕  Fechar guia")
        a_close.triggered.connect(lambda: self.close_requested.emit(self.index))
        menu.exec(event.globalPos())

class VerticalTabBar(QWidget):
    """
    Barra Lateral de Abas Verticais idêntica ao Print 02:
    - 50px de largura
    - Topo: Botões [ ← ] [ ↻ ] lado a lado
    - Abaixo: Botão [ v ]
    - Lista de abas com ícones 40x40 e destaque em pílula roxa (#7e22ce) na aba ativa
    - Separador fino
    - Botão [ + ] na base para nova guia
    """
    tabSelected = pyqtSignal(int)
    tabCloseRequested = pyqtSignal(int)
    newTabRequested = pyqtSignal()
    toggleLayoutRequested = pyqtSignal()
    backRequested = pyqtSignal()
    reloadRequested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("verticalTabsContainer")
        self.setStyleSheet(VERTICAL_TABS_STYLE)
        self.is_collapsed = True

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(4, 8, 4, 8)
        main_layout.setSpacing(4)
        main_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        # 1. Topo: [ ← ] e [ ↻ ] exatamente como no Print 02
        self.nav_row = QHBoxLayout()
        self.nav_row.setContentsMargins(2, 0, 2, 2)
        self.nav_row.setSpacing(4)
        self.nav_row.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.btn_back = QPushButton("←")
        self.btn_back.setObjectName("vNavBtn")
        self.btn_back.setToolTip("Voltar página (Alt+Esquerda)")
        self.btn_back.clicked.connect(self.backRequested.emit)
        self.nav_row.addWidget(self.btn_back)

        self.btn_reload = QPushButton("↻")
        self.btn_reload.setObjectName("vNavBtn")
        self.btn_reload.setToolTip("Recarregar página (Ctrl+R / F5)")
        self.btn_reload.clicked.connect(self.reloadRequested.emit)
        self.nav_row.addWidget(self.btn_reload)

        main_layout.addLayout(self.nav_row)

        # 2. Botão Chevron [ v ]
        self.chevron_layout = QHBoxLayout()
        self.chevron_layout.setContentsMargins(0, 0, 0, 4)
        self.chevron_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.btn_collapse = QPushButton("v")
        self.btn_collapse.setObjectName("vChevronBtn")
        self.btn_collapse.setToolTip("Recolher / Expandir barra lateral")
        self.btn_collapse.clicked.connect(self.toggle_collapse)
        self.chevron_layout.addWidget(self.btn_collapse)

        main_layout.addLayout(self.chevron_layout)

        # 3. Área Rolável com as Abas Abertas
        self.scroll = QScrollArea()
        self.scroll.setObjectName("vScrollArea")
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self.scroll_content = QWidget()
        self.scroll_content.setObjectName("vScrollContent")
        self.tabs_layout = QVBoxLayout(self.scroll_content)
        self.tabs_layout.setContentsMargins(0, 2, 0, 2)
        self.tabs_layout.setSpacing(4)
        self.tabs_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        self.scroll.setWidget(self.scroll_content)
        main_layout.addWidget(self.scroll, stretch=1)

        # 4. Separador Fino
        self.sep = QFrame()
        self.sep.setObjectName("vSeparator")
        main_layout.addWidget(self.sep)

        # 5. Botão Nova Guia [ + ] na base
        self.btn_new_tab = QPushButton("+")
        self.btn_new_tab.setObjectName("vNewTabBtn")
        self.btn_new_tab.setToolTip("Nova Guia (Ctrl+T)")
        self.btn_new_tab.clicked.connect(self.newTabRequested.emit)
        main_layout.addWidget(self.btn_new_tab, alignment=Qt.AlignmentFlag.AlignCenter)

        self.tab_items = []
        self.current_idx = 0
        self.set_collapsed_width(True)

    def set_collapsed_width(self, collapsed: bool):
        self.is_collapsed = collapsed
        w = 50 if collapsed else 210
        self.setFixedWidth(w)
        self.btn_collapse.setText(">" if not collapsed else "v")
        for item in self.tab_items:
            item.update_collapsed_state(collapsed)

    def toggle_collapse(self):
        self.set_collapsed_width(not self.is_collapsed)

    def sync_with_tabs(self, tabs_widget):
        """Sincroniza toda a lista de abas com o widget de abas principal."""
        while self.tabs_layout.count():
            item = self.tabs_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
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
            self.tabs_layout.addWidget(item, alignment=Qt.AlignmentFlag.AlignCenter if self.is_collapsed else Qt.AlignmentFlag.AlignLeft)
            self.tab_items.append(item)

        # Adiciona stretch no fim para impedir que os itens estiquem verticalmente!
        self.tabs_layout.addStretch(1)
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
