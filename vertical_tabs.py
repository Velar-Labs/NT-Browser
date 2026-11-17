import os
from PyQt6.QtCore import Qt, pyqtSignal, QSize, QPointF, QRectF
from PyQt6.QtGui import (
    QIcon, QPixmap, QPainter, QColor, QPolygonF, QPen, QBrush, QPainterPath
)
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QScrollArea, QFrame, QMenu, QSizePolicy
)

VERTICAL_TABS_STYLE_DARK = """
QWidget#verticalTabsContainer {
    background-color: #18181b;
    border-right: 1px solid #27272a;
}
QScrollArea#vScrollArea {
    background-color: #18181b;
    border: none;
}
QWidget#vScrollContent {
    background-color: #18181b;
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
QPushButton#vHeaderToggleBtn {
    background-color: transparent;
    color: #e2e8f0;
    border: none;
    border-radius: 6px;
    font-size: 15px;
    min-width: 32px;
    max-width: 32px;
    min-height: 32px;
    max-height: 32px;
}
QPushButton#vHeaderToggleBtn:hover {
    background-color: rgba(255, 255, 255, 0.12);
    color: #ffffff;
}
QWidget#vTabItem {
    background-color: #27272a;
    border: 1px solid #3f3f46;
    border-radius: 8px;
}
QWidget#vTabItem:hover {
    background-color: #3f3f46;
    border: 1px solid #52525b;
}
QWidget#vTabItem[selected="true"] {
    background-color: #27272a;
    border: 2px solid #38bdf8;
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
    background-color: #3f3f46;
    max-height: 1px;
    min-height: 1px;
    margin: 4px 2px;
}
QPushButton#vNewTabBtn {
    background-color: #202023;
    color: #e2e8f0;
    border: 1px dashed #3f3f46;
    border-radius: 8px;
    font-size: 16px;
    font-weight: bold;
}
QPushButton#vNewTabBtn:hover {
    background-color: #2d2d32;
    border-color: #71717a;
    color: #ffffff;
}
"""

VERTICAL_TABS_STYLE_LIGHT = """
QWidget#verticalTabsContainer {
    background-color: #f8fafc;
    border-right: 1px solid #e2e8f0;
}
QScrollArea#vScrollArea {
    background-color: #f8fafc;
    border: none;
}
QWidget#vScrollContent {
    background-color: #f8fafc;
}
QScrollBar:vertical {
    border: none;
    background: transparent;
    width: 2px;
    margin: 0;
}
QScrollBar::handle:vertical {
    background: rgba(0, 0, 0, 0.2);
    min-height: 16px;
    border-radius: 1px;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    border: none;
    background: none;
}
QPushButton#vHeaderToggleBtn {
    background-color: transparent;
    color: #334155;
    border: none;
    border-radius: 6px;
    font-size: 15px;
    min-width: 32px;
    max-width: 32px;
    min-height: 32px;
    max-height: 32px;
}
QPushButton#vHeaderToggleBtn:hover {
    background-color: rgba(0, 0, 0, 0.08);
    color: #0f172a;
}
QWidget#vTabItem {
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
}
QWidget#vTabItem:hover {
    background-color: #f1f5f9;
    border: 1px solid #94a3b8;
}
QWidget#vTabItem[selected="true"] {
    background-color: #e0f2fe;
    border: 2px solid #0284c7;
}
QLabel#vTabTitle {
    color: #334155;
    font-size: 12px;
    font-weight: 500;
}
QLabel#vTabTitle[selected="true"] {
    color: #0369a1;
    font-weight: bold;
}
QPushButton#vTabClose {
    background-color: transparent;
    color: #64748b;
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
    background-color: #cbd5e1;
    max-height: 1px;
    min-height: 1px;
    margin: 4px 2px;
}
QPushButton#vNewTabBtn {
    background-color: #ffffff;
    color: #334155;
    border: 1px dashed #cbd5e1;
    border-radius: 8px;
    font-size: 16px;
    font-weight: bold;
}
QPushButton#vNewTabBtn:hover {
    background-color: #e2e8f0;
    border-color: #64748b;
    color: #0f172a;
}
"""

VERTICAL_TABS_STYLE = VERTICAL_TABS_STYLE_DARK

def get_brand_icon(url_or_title: str, default_icon: QIcon = None) -> QIcon:
    """Gera ícone de alta fidelidade para marcas conhecidas ou com a inicial colorida do site."""
    if default_icon and not default_icon.isNull():
        return default_icon

    text = (url_or_title or "").lower()

    # 1. YouTube
    if "youtube.com" in text or "youtube" in text:
        pix = QPixmap(26, 26)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QColor("#ff0000"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(1, 4, 24, 18), 4, 4)
        p.setBrush(QColor("#ffffff"))
        poly = QPolygonF([QPointF(10, 8), QPointF(10, 18), QPointF(18, 13)])
        p.drawPolygon(poly)
        p.end()
        return QIcon(pix)

    # 2. WhatsApp
    if "whatsapp.com" in text or "whatsapp" in text:
        pix = QPixmap(26, 26)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QColor("#25d366"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QRectF(1, 1, 24, 24))
        path = QPainterPath()
        path.moveTo(7, 18)
        path.lineTo(4, 22)
        path.lineTo(10, 20)
        p.fillPath(path, QBrush(QColor("#25d366")))
        p.setPen(QPen(QColor("#ffffff"), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p_phone = QPainterPath()
        p_phone.moveTo(9, 9)
        p_phone.cubicTo(8, 11, 11, 17, 17, 16)
        p.drawPath(p_phone)
        p.end()
        return QIcon(pix)

    # 3. SZ.chat / Netfibra Atendimento
    if "sz.chat" in text or "netfibratelecom" in text or "atendimento" in text:
        pix = QPixmap(26, 26)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QColor("#0284c7"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(1, 1, 24, 24), 6, 6)
        p.setPen(QPen(QColor("#ffffff"), 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(7, 7), QPointF(19, 19))
        p.drawLine(QPointF(19, 7), QPointF(7, 19))
        p.end()
        return QIcon(pix)

    # 4. Google Planilhas / Docs / Relatório
    if "planilhas" in text or "sheets" in text or "spreadsheets" in text or "relatório" in text or "relatorio" in text:
        pix = QPixmap(26, 26)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QColor("#0f9d58"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(2, 2, 22, 22), 5, 5)
        p.setPen(QPen(QColor("#ffffff"), 1.8))
        p.drawLine(QPointF(6, 9), QPointF(20, 9))
        p.drawLine(QPointF(6, 13), QPointF(20, 13))
        p.drawLine(QPointF(6, 17), QPointF(20, 17))
        p.drawLine(QPointF(11, 6), QPointF(11, 20))
        p.end()
        return QIcon(pix)

    # 5. Google / Pesquisa
    if "google.com" in text or "google" in text:
        pix = QPixmap(26, 26)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QColor("#ffffff"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(1, 1, 24, 24), 6, 6)
        p.setPen(QPen(QColor("#4285f4"), 2.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(QRectF(5, 5, 16, 16), 45 * 16, 270 * 16)
        p.drawLine(QPointF(13, 13), QPointF(20, 13))
        p.end()
        return QIcon(pix)

    # 6. Globo / G1
    if "globo" in text or "g1" in text:
        pix = QPixmap(26, 26)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QColor("#0055ff"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(2, 2, 22, 22), 6, 6)
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QRectF(7, 7, 12, 12))
        p.setBrush(QColor("#0055ff"))
        p.drawEllipse(QRectF(10, 10, 6, 6))
        p.end()
        return QIcon(pix)

    # 7. Alibaba / AliExpress
    if "alibaba" in text or "aliexpress" in text:
        pix = QPixmap(26, 26)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QColor("#ff6000"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(2, 2, 22, 22), 6, 6)
        p.setPen(QPen(QColor("#ffffff"), 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(QRectF(7, 7, 12, 12), 40 * 16, 270 * 16)
        p.end()
        return QIcon(pix)

    # 8. ChatGPT / IA
    if "chatgpt" in text or "openai" in text:
        pix = QPixmap(26, 26)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QColor("#10a37f"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(2, 2, 22, 22), 6, 6)
        p.setPen(QPen(QColor("#ffffff"), 2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QRectF(8, 8, 10, 10))
        p.end()
        return QIcon(pix)

    # 9. DuckDuckGo
    if "duckduckgo" in text:
        pix = QPixmap(26, 26)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QColor("#de5833"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(2, 2, 22, 22), 6, 6)
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QRectF(8, 7, 10, 10))
        p.end()
        return QIcon(pix)

    # 10. Ícone moderno com a inicial do site (Print 01 sem bugs)
    first_char = "?"
    for word in (url_or_title or "Nova Guia").split():
        clean = "".join(c for c in word if c.isalnum())
        if clean:
            first_char = clean[0].upper()
            break
    
    # Cores agradáveis baseadas na inicial
    colors_map = {
        'A': '#f97316', 'B': '#3b82f6', 'C': '#06b6d4', 'D': '#8b5cf6',
        'E': '#10b981', 'F': '#2563eb', 'G': '#ef4444', 'H': '#ec4899',
        'I': '#6366f1', 'J': '#f59e0b', 'K': '#84cc16', 'L': '#14b8a6',
        'M': '#e11d48', 'N': '#9333ea', 'O': '#ea580c', 'P': '#0284c7',
        'Q': '#7c3aed', 'R': '#16a34a', 'S': '#0891b2', 'T': '#059669',
        'U': '#d97706', 'V': '#4f46e5', 'W': '#25d366', 'X': '#18181b',
        'Y': '#dc2626', 'Z': '#0284c7'
    }
    bg_color = colors_map.get(first_char, "#3f3f46")

    pix = QPixmap(26, 26)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QColor(bg_color))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(QRectF(2, 2, 22, 22), 6, 6)
    p.setPen(QColor("#ffffff"))
    font = p.font()
    font.setBold(True)
    font.setPixelSize(13)
    p.setFont(font)
    p.drawText(QRectF(2, 2, 22, 22), Qt.AlignmentFlag.AlignCenter, first_char)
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

        # Ícone do Favicon / Marca (centralizado)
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
            self.setFixedSize(38, 38)
        else:
            self.setFixedSize(200, 38)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.index)
        elif event.button() == Qt.MouseButton.MiddleButton:
            self.close_requested.emit(self.index)

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        menu.setStyleSheet("background-color: #27272a; color: #ffffff; border: 1px solid #3f3f46; border-radius: 6px;")
        a_close = menu.addAction("✕  Fechar guia")
        a_close.triggered.connect(lambda: self.close_requested.emit(self.index))
        menu.exec(event.globalPos())

class VerticalTabBar(QWidget):
    """
    Barra Lateral de Abas Verticais inspirada no Print 03 e Print 10:
    - 52px de largura (colapsada) / 210px (expandida)
    - Topo: Botão [ ◨ ] para alternar/expandir
    - Abas em caixas arredondadas (38x38px) com destaque na ativa
    - Botão [+] e separador logo abaixo das abas (sem esticar)
    """
    tabSelected = pyqtSignal(int)
    tabCloseRequested = pyqtSignal(int)
    newTabRequested = pyqtSignal()
    toggleLayoutRequested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("verticalTabsContainer")
        self.setStyleSheet(VERTICAL_TABS_STYLE_DARK)
        self.is_collapsed = True
        self.current_theme = "dark"

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(6, 8, 6, 8)
        main_layout.setSpacing(6)
        main_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        # 1. Topo: Cabeçalho com título e botão de recolher (visível quando expandido)
        self.header_layout = QHBoxLayout()
        self.header_layout.setContentsMargins(4, 0, 4, 4)

        self.header_title = QLabel("Guias")
        self.header_title.setStyleSheet("font-size: 12px; font-weight: bold; color: #e2e8f0;")
        self.header_layout.addWidget(self.header_title)
        self.header_layout.addStretch()

        self.btn_toggle = QPushButton("«")
        self.btn_toggle.setObjectName("vHeaderToggleBtn")
        self.btn_toggle.setToolTip("Recolher barra lateral")
        self.btn_toggle.clicked.connect(self.toggle_collapse)
        self.header_layout.addWidget(self.btn_toggle)

        main_layout.addLayout(self.header_layout)

        # 2. Área Rolável com as Abas + Separador + [+]
        self.scroll = QScrollArea()
        self.scroll.setObjectName("vScrollArea")
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self.scroll_content = QWidget()
        self.scroll_content.setObjectName("vScrollContent")
        self.tabs_layout = QVBoxLayout(self.scroll_content)
        self.tabs_layout.setContentsMargins(0, 2, 0, 2)
        self.tabs_layout.setSpacing(6)
        self.tabs_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        self.scroll.setWidget(self.scroll_content)
        main_layout.addWidget(self.scroll, stretch=1)

        self.tab_items = []
        self.current_idx = 0
        self._cached_tabs_widget = None
        self.set_collapsed_width(True)

    def set_theme_mode(self, mode: str, accent_color: str = "#9333ea"):
        self.current_theme = mode
        self.update_theme_style(accent_color, mode == "light")

    def update_theme_style(self, hex_color: str = "#9333ea", is_light: bool = False):
        if is_light:
            base = VERTICAL_TABS_STYLE_LIGHT.replace("#0284c7", hex_color)
        else:
            base = VERTICAL_TABS_STYLE_DARK.replace("#38bdf8", hex_color)
        self.setStyleSheet(base)
        self.style().unpolish(self)
        self.style().polish(self)
        if self._cached_tabs_widget:
            self.sync_with_tabs(self._cached_tabs_widget)

    def set_collapsed_width(self, collapsed: bool):
        self.is_collapsed = collapsed
        w = 52 if collapsed else 210
        self.setFixedWidth(w)
        # Oculta cabeçalho no modo compacto (52px) evitando botões duplicados do Print 01
        self.btn_toggle.setVisible(not collapsed)
        if hasattr(self, 'header_title'):
            self.header_title.setVisible(not collapsed)
        if self._cached_tabs_widget:
            self.sync_with_tabs(self._cached_tabs_widget)

    def toggle_collapse(self):
        self.set_collapsed_width(not self.is_collapsed)

    def sync_with_tabs(self, tabs_widget):
        """Sincroniza as abas e coloca [+] logo abaixo das abas (Print 10 com seta vermelha)."""
        self._cached_tabs_widget = tabs_widget

        # Limpa layout anterior
        while self.tabs_layout.count():
            item = self.tabs_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.tab_items.clear()

        count = tabs_widget.count()
        curr = tabs_widget.currentIndex()

        # 1. Adiciona itens de abas
        for i in range(count):
            title = tabs_widget.tab_bar.tabText(i)
            icon = tabs_widget.tab_bar.tabIcon(i)
            item = VerticalTabItem(i, title, icon, self.is_collapsed, self.scroll_content)
            item.clicked.connect(self.tabSelected.emit)
            item.close_requested.connect(self.tabCloseRequested.emit)
            item.set_selected(i == curr)
            self.tabs_layout.addWidget(item, alignment=Qt.AlignmentFlag.AlignCenter if self.is_collapsed else Qt.AlignmentFlag.AlignLeft)
            self.tab_items.append(item)

        # 2. Separador fino logo após as abas (Print 10)
        sep = QFrame(self.scroll_content)
        sep.setObjectName("vSeparator")
        sep.setFixedWidth(36 if self.is_collapsed else 194)
        self.tabs_layout.addWidget(sep, alignment=Qt.AlignmentFlag.AlignCenter)

        # 3. Botão [+] Nova Guia logo abaixo das abas (onde aponta a seta vermelha do Print 10)
        btn_add = QPushButton(self.scroll_content)
        btn_add.setObjectName("vNewTabBtn")
        btn_add.setToolTip("Nova Guia (Ctrl+T)")
        if self.is_collapsed:
            btn_add.setText("+")
            btn_add.setFixedSize(38, 38)
        else:
            btn_add.setText("+  Nova Guia")
            btn_add.setFixedSize(200, 36)
        btn_add.clicked.connect(self.newTabRequested.emit)
        self.tabs_layout.addWidget(btn_add, alignment=Qt.AlignmentFlag.AlignCenter if self.is_collapsed else Qt.AlignmentFlag.AlignLeft)

        # 4. Stretch no final para preencher o espaço restante abaixo do [+]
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
