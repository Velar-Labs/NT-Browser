import os
import ctypes
from ctypes import wintypes
from typing import Optional
from PyQt6.QtCore import QUrl, Qt, QSize, pyqtSignal, QPoint
from PyQt6.QtGui import QIcon, QAction, QKeySequence, QPixmap
from PyQt6.QtWidgets import (
    QMainWindow, QTabWidget, QToolBar, QLineEdit, QProgressBar,
    QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QLabel,
    QMessageBox, QDialog, QMenu, QToolButton, QScrollArea, QFileDialog,
    QTabBar, QStackedWidget
)
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEngineScript
from browser_tab import BrowserTab
from adblocker import NTShieldInterceptor, get_cosmetic_filtering_script
from settings_dialog import SettingsDialog
from favicon_service import get_favicon_service
from extension_manager import (
    ExtensionManager, load_extensions_config, toggle_extension,
    add_unpacked_extension, install_extension_from_file
)
import bookmarks_manager

WM_NCHITTEST = 0x0084

BRAVE_BURGUNDY_THEME = """
QMainWindow {
    background-color: #17070c;
}

/* Faixa de Abas no Topo (Sem barra cinza do Windows) */
QWidget#tabStrip {
    background-color: #1a060c;
    border-bottom: 1px solid #2d0e17;
}
QTabBar {
    background-color: transparent;
    qproperty-drawBase: 0;
}
QTabBar::tab {
    background-color: #200a11;
    color: #9e8d93;
    border: 1px solid #2d0e17;
    border-bottom: none;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    padding: 7px 16px;
    min-width: 120px;
    max-width: 210px;
    margin-right: 3px;
    font-size: 12px;
}
QTabBar::tab:selected {
    background-color: #2c0e17;
    color: #ffffff;
    border-color: #441723;
    border-bottom: 2px solid #ff5500;
}
QTabBar::tab:hover:!selected {
    background-color: #270c14;
    color: #e2e8f0;
}
QPushButton#newTabBtn {
    background-color: transparent;
    color: #cbd5e1;
    border: none;
    border-radius: 13px;
    font-size: 16px;
    font-weight: bold;
    padding: 0px;
}
QPushButton#newTabBtn:hover {
    background-color: rgba(255, 255, 255, 0.12);
    color: #ffffff;
}

/* Botões de Controle de Janela Integrados na Linha das Abas */
QPushButton#winBtnMin, QPushButton#winBtnMax {
    background-color: transparent;
    color: #cbd5e1;
    border: none;
    font-size: 13px;
    font-weight: bold;
}
QPushButton#winBtnMin:hover, QPushButton#winBtnMax:hover {
    background-color: rgba(255, 255, 255, 0.12);
    color: #ffffff;
}
QPushButton#winBtnClose {
    background-color: transparent;
    color: #cbd5e1;
    border: none;
    font-size: 13px;
}
QPushButton#winBtnClose:hover {
    background-color: #e81123;
    color: #ffffff;
}

/* Barra de Navegação Superior (Header Vinho Escuro do Brave) */
QToolBar#navBar, QWidget#navBar {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #331018, stop:1 #240b11);
    border-bottom: 1px solid #1a050b;
    padding: 4px 8px;
    spacing: 6px;
}

/* Barra de Favoritos */
QToolBar#bookmarksBar, QWidget#bookmarksBar {
    background-color: #1f090f;
    border-bottom: 1px solid #2d0e16;
    padding: 3px 8px;
    spacing: 5px;
}
QToolBar QPushButton, QToolBar QToolButton {
    background-color: transparent;
    color: #e2e8f0;
    border: none;
    border-radius: 6px;
    padding: 5px 8px;
    font-size: 13px;
    font-weight: 500;
}
QToolBar QPushButton:hover, QToolBar QToolButton:hover {
    background-color: rgba(255, 255, 255, 0.09);
    color: #ffffff;
}
QToolBar QPushButton:pressed, QToolBar QToolButton:pressed {
    background-color: rgba(255, 255, 255, 0.16);
}

/* Barra de Endereços Arredondada (Omnibox do Brave) */
QLineEdit#urlBar {
    background-color: #110609;
    color: #ffffff;
    border: 1px solid #421622;
    border-radius: 16px;
    padding: 6px 14px;
    font-size: 13px;
    selection-background-color: #ff5500;
}
QLineEdit#urlBar:focus {
    border: 1.5px solid #ff5500;
    background-color: #16080d;
}

/* Linha de Progresso Fina */
QProgressBar {
    background-color: transparent;
    border: none;
    height: 2px;
}
QProgressBar::chunk {
    background-color: #ff5500;
}

/* Botão Escudo */
QPushButton#shieldBtn {
    background-color: transparent;
    color: #ff5500;
    border: 1px solid rgba(255, 85, 0, 0.25);
    border-radius: 6px;
    font-weight: bold;
    padding: 4px 8px;
    font-size: 13px;
}
QPushButton#shieldBtn:hover {
    background-color: rgba(255, 85, 0, 0.15);
    border-color: #ff5500;
}

/* Botão Extensões */
QPushButton#extensionsBtn {
    background-color: transparent;
    color: #e2e8f0;
    border-radius: 6px;
    padding: 4px 8px;
    font-size: 13px;
}
QPushButton#extensionsBtn:hover {
    background-color: rgba(255, 255, 255, 0.09);
}

/* Botão Favoritar */
QPushButton#bookmarkBtn {
    font-size: 14px;
    padding: 5px 8px;
    border-radius: 6px;
}

/* Menus de Contexto Dark Vinho */
QMenu {
    background-color: #240b12;
    color: #f1f5f9;
    border: 1px solid #3d141e;
    padding: 4px;
    border-radius: 6px;
}
QMenu::item {
    padding: 6px 20px;
    border-radius: 4px;
    font-size: 12px;
}
QMenu::item:selected {
    background-color: #ff5500;
    color: #ffffff;
}
QMenu::separator {
    height: 1px;
    background-color: #38121c;
    margin: 4px 8px;
}
"""

class DraggableTabStrip(QWidget):
    """Faixa de abas que permite arrastar e maximizar a janela sem borda ao clicar no espaço vazio."""
    def __init__(self, window, parent=None):
        super().__init__(parent)
        self.window_ref = window
        self._drag_pos = None

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.window_ref.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self._drag_pos is not None and event.buttons() == Qt.MouseButton.LeftButton:
            if self.window_ref.isMaximized():
                self.window_ref.showNormal()
            self.window_ref.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._drag_pos = None

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.window_ref.toggle_maximize()
            event.accept()


class BraveTabs(QWidget):
    tabCloseRequested = pyqtSignal(int)
    currentChanged = pyqtSignal(int)

    def __init__(self, main_window, parent=None):
        super().__init__(parent)
        self.main_window = main_window
        self.stack = QStackedWidget()

        # Faixa de abas no topo da janela (sem a barra cinza do Windows)
        self.tab_strip = DraggableTabStrip(main_window)
        self.tab_strip.setObjectName("tabStrip")
        strip_layout = QHBoxLayout(self.tab_strip)
        strip_layout.setContentsMargins(8, 2, 0, 0)
        strip_layout.setSpacing(4)

        # Logotipo Oficial NT-Browser no topo esquerdo
        self.logo_lbl = QLabel()
        base_dir = os.path.dirname(os.path.abspath(__file__))
        logo_path = os.path.join(base_dir, "logo_256.png")
        if os.path.exists(logo_path):
            pix = QPixmap(logo_path).scaled(20, 20, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self.logo_lbl.setPixmap(pix)
            self.logo_lbl.setToolTip("NT-Browser")
            strip_layout.addWidget(self.logo_lbl)
            strip_layout.addSpacing(4)

        # Barra de Abas
        self.tab_bar = QTabBar()
        self.tab_bar.setTabsClosable(True)
        self.tab_bar.setMovable(True)
        self.tab_bar.setDrawBase(False)
        self.tab_bar.tabCloseRequested.connect(self.tabCloseRequested.emit)
        self.tab_bar.currentChanged.connect(self._on_current_changed)
        self.tab_bar.tabMoved.connect(self._on_tab_moved)

        # Botão Nova Guia (+)
        self.btn_new_tab = QPushButton("+")
        self.btn_new_tab.setObjectName("newTabBtn")
        self.btn_new_tab.setToolTip("Nova Guia (Ctrl + T)")
        self.btn_new_tab.setFixedSize(26, 26)

        strip_layout.addWidget(self.tab_bar)
        strip_layout.addWidget(self.btn_new_tab)
        strip_layout.addStretch()

        # Botões de Controle de Janela Integrados na mesma linha das Abas
        self.btn_win_min = QPushButton("—")
        self.btn_win_min.setObjectName("winBtnMin")
        self.btn_win_min.setToolTip("Minimizar")
        self.btn_win_min.setFixedSize(36, 28)
        self.btn_win_min.clicked.connect(main_window.showMinimized)

        self.btn_win_max = QPushButton("□")
        self.btn_win_max.setObjectName("winBtnMax")
        self.btn_win_max.setToolTip("Maximizar / Restaurar")
        self.btn_win_max.setFixedSize(36, 28)
        self.btn_win_max.clicked.connect(main_window.toggle_maximize)

        self.btn_win_close = QPushButton("✕")
        self.btn_win_close.setObjectName("winBtnClose")
        self.btn_win_close.setToolTip("Fechar")
        self.btn_win_close.setFixedSize(42, 28)
        self.btn_win_close.clicked.connect(main_window.close)

        strip_layout.addWidget(self.btn_win_min)
        strip_layout.addWidget(self.btn_win_max)
        strip_layout.addWidget(self.btn_win_close)

    def _on_current_changed(self, index: int):
        if 0 <= index < self.stack.count():
            self.stack.setCurrentIndex(index)
        self.currentChanged.emit(index)

    def _on_tab_moved(self, from_idx: int, to_idx: int):
        w = self.stack.widget(from_idx)
        if w:
            self.stack.removeWidget(w)
            self.stack.insertWidget(to_idx, w)

    def addTab(self, widget: QWidget, text: str) -> int:
        idx = self.tab_bar.addTab(text)
        self.stack.addWidget(widget)
        return idx

    def insertTab(self, index: int, widget: QWidget, text: str) -> int:
        idx = self.tab_bar.insertTab(index, text)
        self.stack.insertWidget(idx, widget)
        return idx

    def removeTab(self, index: int):
        self.tab_bar.removeTab(index)
        w = self.stack.widget(index)
        if w:
            self.stack.removeWidget(w)

    def count(self) -> int:
        return self.tab_bar.count()

    def currentIndex(self) -> int:
        return self.tab_bar.currentIndex()

    def setCurrentIndex(self, index: int):
        self.tab_bar.setCurrentIndex(index)
        if 0 <= index < self.stack.count():
            self.stack.setCurrentIndex(index)

    def widget(self, index: int) -> Optional[QWidget]:
        return self.stack.widget(index)

    def currentWidget(self) -> Optional[QWidget]:
        return self.stack.currentWidget()

    def indexOf(self, widget: QWidget) -> int:
        return self.stack.indexOf(widget)

    def setTabIcon(self, index: int, icon: QIcon):
        self.tab_bar.setTabIcon(index, icon)

    def setTabText(self, index: int, text: str):
        self.tab_bar.setTabText(index, text)

    def setTabsClosable(self, closable: bool):
        self.tab_bar.setTabsClosable(closable)

    def setMovable(self, movable: bool):
        self.tab_bar.setMovable(movable)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("NT-Browser")
        self.resize(1280, 840)

        # Remove a faixa cinza do Windows (Janela Moderna Sem Borda)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setStyleSheet(BRAVE_BURGUNDY_THEME)

        self.current_search_engine = "DuckDuckGo"
        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.new_tab_url = QUrl.fromLocalFile(os.path.join(base_dir, "newtab.html"))

        # Configura Ícone Oficial da Janela
        logo_path = os.path.join(base_dir, "logo.png")
        if os.path.exists(logo_path):
            self.setWindowIcon(QIcon(logo_path))

        # Configura Perfil de Navegação Otimizado
        self.profile = QWebEngineProfile.defaultProfile()
        self.profile.setHttpUserAgent(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 NT-Browser/2.2"
        )

        # Configura o Bloqueador de Anúncios e Pop-ups (NT-Shield)
        self.shield_interceptor = NTShieldInterceptor(self)
        self.shield_interceptor.set_stats_listener(self.on_ad_blocked)
        self.profile.setUrlRequestInterceptor(self.shield_interceptor)
        self.profile.scripts().insert(get_cosmetic_filtering_script())

        # Gerenciador de Extensões do Usuário
        self.extension_mgr = ExtensionManager(self.profile, self)
        self.extension_mgr.reload_extensions_in_profile()

        # Serviço Assíncrono de Favicons reais da internet
        self.favicon_service = get_favicon_service()
        self.favicon_service.favicon_loaded.connect(self.on_favicon_loaded)

        self.init_ui()
        self.load_bookmarks_bar()

    def toggle_maximize(self):
        if self.isMaximized():
            self.showNormal()
            self.tabs.btn_win_max.setText("□")
        else:
            self.showMaximized()
            self.tabs.btn_win_max.setText("❐")

    def changeEvent(self, event):
        if event.type() == event.Type.WindowStateChange:
            if self.isMaximized():
                self.tabs.btn_win_max.setText("❐")
            else:
                self.tabs.btn_win_max.setText("□")
        super().changeEvent(event)

    def nativeEvent(self, eventType, message):
        """Permite redimensionar a janela sem bordas pelas laterais e cantos no Windows."""
        if eventType == b"windows_generic_MSG":
            try:
                msg = ctypes.wintypes.MSG.from_address(message.__int__())
                if msg.message == WM_NCHITTEST:
                    x = (msg.lParam & 0xFFFF)
                    y = ((msg.lParam >> 16) & 0xFFFF)
                    if x >= 0x8000: x -= 0x10000
                    if y >= 0x8000: y -= 0x10000
                    pt = self.mapFromGlobal(QPoint(x, y))
                    border = 6
                    w = self.width()
                    h = self.height()
                    
                    left = pt.x() < border
                    right = pt.x() > w - border
                    top = pt.y() < border
                    bottom = pt.y() > h - border
                    
                    if top and left: return True, 13
                    if top and right: return True, 14
                    if bottom and left: return True, 16
                    if bottom and right: return True, 17
                    if left: return True, 10
                    if right: return True, 11
                    if top: return True, 12
                    if bottom: return True, 15
            except Exception:
                pass
        return super().nativeEvent(eventType, message)

    def init_ui(self):
        # 1. Gerenciador de Abas com Controles de Janela Embutidos
        self.tabs = BraveTabs(self, self)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self.on_tab_changed)
        self.tabs.btn_new_tab.clicked.connect(lambda: self.add_new_tab())

        # 2. Barra de Carregamento
        self.progress_bar = QProgressBar(self)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.hide()

        # 3. Barra Principal de Navegação (Ordem exata do Brave)
        self.toolbar = QToolBar("Navegação", self)
        self.toolbar.setObjectName("navBar")
        self.toolbar.setMovable(False)

        # Painel Lateral / Split View (◨)
        self.btn_side_panel = QPushButton("◨")
        self.btn_side_panel.setToolTip("Alternar Painel Lateral / Divisão de Tela")
        self.btn_side_panel.clicked.connect(self.toggle_split_view)
        self.toolbar.addWidget(self.btn_side_panel)

        # Voltar (‹)
        self.btn_back = QPushButton("‹")
        self.btn_back.setToolTip("Voltar (Alt + Esquerda)")
        self.btn_back.clicked.connect(self.navigate_back)
        self.toolbar.addWidget(self.btn_back)

        # Avançar (›)
        self.btn_forward = QPushButton("›")
        self.btn_forward.setToolTip("Avançar (Alt + Direita)")
        self.btn_forward.clicked.connect(self.navigate_forward)
        self.toolbar.addWidget(self.btn_forward)

        # Recarregar (↻)
        self.btn_reload = QPushButton("↻")
        self.btn_reload.setToolTip("Recarregar (Ctrl + R / F5)")
        self.btn_reload.clicked.connect(self.navigate_reload)
        self.toolbar.addWidget(self.btn_reload)

        # Botão Favoritar Página Atual (🔖)
        self.btn_bookmark = QPushButton("🔖")
        self.btn_bookmark.setObjectName("bookmarkBtn")
        self.btn_bookmark.setToolTip("Adicionar aos Favoritos (Ctrl + D)")
        self.btn_bookmark.clicked.connect(self.toggle_bookmark_current_page)
        self.toolbar.addWidget(self.btn_bookmark)

        # Barra de Endereço / Busca (Omnibox do Brave)
        self.url_bar = QLineEdit()
        self.url_bar.setObjectName("urlBar")
        self.url_bar.setPlaceholderText("Pesquise na web ou digite um endereço...")
        self.url_bar.returnPressed.connect(self.navigate_to_url)

        self.action_site_security = self.url_bar.addAction(
            QIcon(), QLineEdit.ActionPosition.LeadingPosition
        )
        self.action_site_security.setText("🔒")
        self.action_site_security.setToolTip("Informações de segurança do site e NT-Shield")
        self.action_site_security.triggered.connect(self.show_site_security_info)
        self.toolbar.addWidget(self.url_bar)

        # Botão Escudo Brave (🦁)
        self.btn_shield = QPushButton("🦁")
        self.btn_shield.setObjectName("shieldBtn")
        self.btn_shield.setToolTip("Escudos Brave NT-Shield")
        self.btn_shield.clicked.connect(self.show_shield_menu)
        self.toolbar.addWidget(self.btn_shield)

        # Botão de Extensões (🧩)
        self.btn_extensions = QPushButton("🧩")
        self.btn_extensions.setObjectName("extensionsBtn")
        self.btn_extensions.setToolTip("Extensões")
        self.btn_extensions.clicked.connect(self.show_extensions_menu)
        self.toolbar.addWidget(self.btn_extensions)

        # Botão de Downloads (📥)
        self.btn_downloads = QPushButton("📥")
        self.btn_downloads.setToolTip("Downloads")
        self.btn_downloads.clicked.connect(self.show_downloads_menu)
        self.toolbar.addWidget(self.btn_downloads)

        # Botão de Dividir Aba (◫ Split View)
        self.btn_split = QPushButton("◫")
        self.btn_split.setToolTip("Dividir Aba (Split View: duas páginas lado a lado)")
        self.btn_split.clicked.connect(self.toggle_split_view)
        self.toolbar.addWidget(self.btn_split)

        # Menu Hambúrguer (≡)
        self.btn_menu = QPushButton("≡")
        self.btn_menu.setToolTip("Personalizar e controlar o NT-Browser")
        self.btn_menu.clicked.connect(self.show_hamburger_menu)
        self.toolbar.addWidget(self.btn_menu)

        # 4. Barra de Favoritos (Abaixo da navegação)
        self.bookmarks_toolbar = QToolBar("Favoritos", self)
        self.bookmarks_toolbar.setObjectName("bookmarksBar")
        self.bookmarks_toolbar.setMovable(False)

        # Layout Central:
        # Topo: Faixa de Abas com controles de janela -> Navegação -> Progresso -> Favoritos -> Conteúdo Web
        central_widget = QWidget()
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        layout.addWidget(self.tabs.tab_strip)
        layout.addWidget(self.toolbar)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.bookmarks_toolbar)
        layout.addWidget(self.tabs.stack, 1)

        self.setCentralWidget(central_widget)
        self.statusBar().setSizeGripEnabled(False)
        self.statusBar().showMessage("NT-Browser • Fluidez Máxima e Áudio Cristalino", 4000)

        self.setup_shortcuts()
        self.add_new_tab()

    def setup_shortcuts(self):
        # Ctrl + T
        a_new_tab = QAction(self)
        a_new_tab.setShortcut(QKeySequence("Ctrl+T"))
        a_new_tab.triggered.connect(lambda: self.add_new_tab())
        self.addAction(a_new_tab)

        # Ctrl + W
        a_close_tab = QAction(self)
        a_close_tab.setShortcut(QKeySequence("Ctrl+W"))
        a_close_tab.triggered.connect(lambda: self.close_tab(self.tabs.currentIndex()))
        self.addAction(a_close_tab)

        # Ctrl + L
        a_focus_url = QAction(self)
        a_focus_url.setShortcut(QKeySequence("Ctrl+L"))
        a_focus_url.triggered.connect(lambda: self.url_bar.setFocus() or self.url_bar.selectAll())
        self.addAction(a_focus_url)

        # Ctrl + R
        a_reload = QAction(self)
        a_reload.setShortcut(QKeySequence("Ctrl+R"))
        a_reload.triggered.connect(self.navigate_reload)
        self.addAction(a_reload)

        # Ctrl + D
        a_bookmark = QAction(self)
        a_bookmark.setShortcut(QKeySequence("Ctrl+D"))
        a_bookmark.triggered.connect(self.toggle_bookmark_current_page)
        self.addAction(a_bookmark)

        # Ctrl + Shift + B
        a_toggle_bm = QAction(self)
        a_toggle_bm.setShortcut(QKeySequence("Ctrl+Shift+B"))
        a_toggle_bm.triggered.connect(self.toggle_bookmarks_bar)
        self.addAction(a_toggle_bm)

        # Ctrl + Shift + D
        a_split = QAction(self)
        a_split.setShortcut(QKeySequence("Ctrl+Shift+D"))
        a_split.triggered.connect(self.toggle_split_view)
        self.addAction(a_split)

        # Ctrl + ,
        a_settings = QAction(self)
        a_settings.setShortcut(QKeySequence("Ctrl+,"))
        a_settings.triggered.connect(self.open_settings)
        self.addAction(a_settings)

    def load_bookmarks_bar(self):
        self.bookmarks_toolbar.clear()
        bms = bookmarks_manager.load_bookmarks()
        if not bms:
            btn_imp = QPushButton("⭐ Importar Favoritos do Brave / Edge")
            btn_imp.setStyleSheet("color: #ff5500; font-size: 11px;")
            btn_imp.clicked.connect(self.open_settings)
            self.bookmarks_toolbar.addWidget(btn_imp)
            return

        for bm in bms[:18]:
            title = bm.get("title", "Favorito")
            url = bm.get("url", "")
            display_title = title if len(title) <= 16 else title[:14] + ".."

            icon = self.favicon_service.get_favicon(url)
            btn = QPushButton(display_title)
            if not icon.isNull():
                btn.setIcon(icon)
                btn.setIconSize(QSize(14, 14))
            else:
                btn.setText(f"🔖 {display_title}")

            btn.setToolTip(f"{title}\n{url}")
            btn.setStyleSheet("""
                QPushButton {
                    font-size: 11px;
                    color: #cbd5e1;
                    padding: 3px 8px;
                    border-radius: 4px;
                }
                QPushButton:hover {
                    background-color: rgba(255, 255, 255, 0.08);
                    color: #ffffff;
                }
            """)
            btn.clicked.connect(lambda checked, target_url=url: self.open_bookmark_url(target_url))
            self.bookmarks_toolbar.addWidget(btn)

        if len(bms) > 18:
            btn_more = QPushButton(f"» ({len(bms) - 18} mais)")
            btn_more.setStyleSheet("color: #a18a91; font-size: 11px;")
            btn_more.clicked.connect(self.show_all_bookmarks_menu)
            self.bookmarks_toolbar.addWidget(btn_more)

    def open_bookmark_url(self, target_url: str):
        tab = self.current_tab()
        if tab:
            tab.setUrl(QUrl(target_url))

    def on_favicon_loaded(self, domain: str, icon: QIcon):
        self.load_bookmarks_bar()
        for i in range(self.tabs.count()):
            tab = self.tabs.widget(i)
            if tab and domain in tab.url().host().lower():
                self.tabs.setTabIcon(i, icon)

    def show_all_bookmarks_menu(self):
        menu = QMenu(self)
        bms = bookmarks_manager.load_bookmarks()
        for bm in bms[18:]:
            title = bm.get("title", "Favorito")
            url = bm.get("url", "")
            action = menu.addAction(title[:32])
            icon = self.favicon_service.get_favicon(url)
            if not icon.isNull():
                action.setIcon(icon)
            action.triggered.connect(lambda checked, target_url=url: self.open_bookmark_url(target_url))
        menu.exec(self.bookmarks_toolbar.mapToGlobal(self.bookmarks_toolbar.rect().bottomRight()))

    def toggle_bookmark_current_page(self):
        tab = self.current_tab()
        if not tab:
            return

        url = tab.url().toString()
        title = tab.title() or url
        if not url or url.startswith("file://"):
            return

        bms = bookmarks_manager.load_bookmarks()
        is_bookmarked = any(b.get("url") == url for b in bms)

        if is_bookmarked:
            bookmarks_manager.remove_bookmark(url)
            self.btn_bookmark.setText("🔖")
            self.btn_bookmark.setToolTip("Adicionar aos Favoritos (Ctrl + D)")
            self.statusBar().showMessage("Favorito removido.", 2500)
        else:
            bookmarks_manager.add_bookmark(title, url)
            self.btn_bookmark.setText("⭐")
            self.btn_bookmark.setToolTip("Página Favoritada!")
            self.statusBar().showMessage(f"'{title[:25]}' adicionado aos favoritos!", 2500)

        self.load_bookmarks_bar()

    def update_bookmark_icon_state(self, url_str: str):
        bms = bookmarks_manager.load_bookmarks()
        if any(b.get("url") == url_str for b in bms):
            self.btn_bookmark.setText("⭐")
            self.btn_bookmark.setToolTip("Página Favoritada (Clique para remover)")
        else:
            self.btn_bookmark.setText("🔖")
            self.btn_bookmark.setToolTip("Adicionar aos Favoritos (Ctrl + D)")

    def toggle_bookmarks_bar(self):
        self.bookmarks_toolbar.setVisible(not self.bookmarks_toolbar.isVisible())

    def toggle_split_view(self):
        tab = self.current_tab()
        if tab:
            tab.toggle_split()

    def add_new_tab(self, qurl: QUrl = None, label: str = "Nova Guia"):
        if qurl is None:
            qurl = self.new_tab_url

        tab = BrowserTab(self.profile, self.new_tab_url, self)
        index = self.tabs.addTab(tab, label)
        self.tabs.setCurrentIndex(index)

        tab.loadProgress.connect(self.on_load_progress)
        tab.urlChanged.connect(self.on_url_changed)
        tab.titleChanged.connect(self.on_title_changed)
        tab.iconChanged.connect(self.on_icon_changed)
        tab.new_tab_requested.connect(self.add_new_tab)

        tab.setUrl(qurl)
        return tab

    def close_tab(self, index: int):
        if self.tabs.count() > 1:
            tab = self.tabs.widget(index)
            self.tabs.removeTab(index)
            if tab:
                tab.deleteLater()
        else:
            current = self.current_tab()
            if current:
                current.setUrl(self.new_tab_url)

    def current_tab(self) -> Optional[BrowserTab]:
        widget = self.tabs.currentWidget()
        if isinstance(widget, BrowserTab):
            return widget
        return None

    def on_tab_changed(self, index: int):
        for i in range(self.tabs.count()):
            t = self.tabs.widget(i)
            if i != index and isinstance(t, BrowserTab):
                t.freeze_inactive()

        tab = self.current_tab()
        if tab:
            self.update_url_bar(tab.url())
            self.update_bookmark_icon_state(tab.url().toString())

    def on_url_changed(self, qurl: QUrl):
        if self.sender() == self.current_tab():
            self.update_url_bar(qurl)
            self.update_bookmark_icon_state(qurl.toString())

    def update_url_bar(self, qurl: QUrl):
        if qurl == self.new_tab_url or qurl.toString().startswith("file://"):
            self.url_bar.setText("")
        else:
            self.url_bar.setText(qurl.toString())

    def on_title_changed(self, title: str):
        sender_tab = self.sender()
        if sender_tab:
            index = self.tabs.indexOf(sender_tab)
            if index != -1:
                display_title = title if len(title) <= 18 else title[:16] + ".."
                self.tabs.setTabText(index, display_title or "Nova Guia")

    def on_icon_changed(self, icon: QIcon):
        sender_tab = self.sender()
        if sender_tab and not icon.isNull():
            index = self.tabs.indexOf(sender_tab)
            if index != -1:
                self.tabs.setTabIcon(index, icon)

    def on_load_progress(self, progress: int):
        if self.sender() == self.current_tab():
            if progress < 100:
                self.progress_bar.show()
                self.progress_bar.setValue(progress)
            else:
                self.progress_bar.hide()

    def on_ad_blocked(self, count: int):
        self.btn_shield.setToolTip(f"Escudos Brave NT-Shield ({count} bloqueados)")

    def navigate_to_url(self):
        text = self.url_bar.text().strip()
        if not text:
            return

        if not text.startswith("http://") and not text.startswith("https://"):
            if "." in text and " " not in text:
                url = QUrl("https://" + text)
            else:
                if self.current_search_engine == "Google":
                    url = QUrl(f"https://www.google.com/search?q={text}")
                elif self.current_search_engine == "Bing":
                    url = QUrl(f"https://www.bing.com/search?q={text}")
                else:
                    url = QUrl(f"https://duckduckgo.com/?q={text}")
        else:
            url = QUrl(text)

        tab = self.current_tab()
        if tab:
            tab.setUrl(url)

    def navigate_back(self):
        tab = self.current_tab()
        if tab:
            tab.back()

    def navigate_forward(self):
        tab = self.current_tab()
        if tab:
            tab.forward()

    def navigate_reload(self):
        tab = self.current_tab()
        if tab:
            tab.reload()

    def purge_ram(self):
        self.profile.clearMemoryCaches()
        for i in range(self.tabs.count()):
            t = self.tabs.widget(i)
            if isinstance(t, BrowserTab):
                t.freeze_inactive()

    def open_settings(self):
        dialog = SettingsDialog(self, self.current_search_engine)
        dialog.bookmarks_changed.connect(self.load_bookmarks_bar)
        dialog.search_engine_changed.connect(lambda engine: setattr(self, 'current_search_engine', engine))
        dialog.clear_ram_requested.connect(self.purge_ram)
        dialog.exec()

    def show_site_security_info(self):
        tab = self.current_tab()
        url = tab.url().toString() if tab else "Página local"
        is_secure = url.startswith("https://")
        status = "Conexão Segura (HTTPS)" if is_secure else "Conexão Padrão"
        QMessageBox.information(
            self,
            "Segurança do Site",
            f"<b>Status:</b> {status}<br>"
            f"<b>Endereço:</b> {url[:50]}...<br><br>"
            f"<b>Escudos NT-Shield:</b> Ativos para este domínio."
        )

    def show_shield_menu(self):
        menu = QMenu(self)
        menu.addAction(f"🦁 Escudos NT-Shield: Ativos")
        menu.addAction(f"🛡️ Bloqueados: {self.shield_interceptor.blocked_count} anúncios")
        menu.addSeparator()
        action_settings = menu.addAction("Configurações de Proteção...")
        action_settings.triggered.connect(self.open_settings)
        menu.exec(self.btn_shield.mapToGlobal(self.btn_shield.rect().bottomRight()))

    def show_extensions_menu(self):
        menu = QMenu(self)
        action_manage = menu.addAction("🧩 Gerenciar Extensões...")
        action_manage.triggered.connect(self.open_settings)

        action_store = menu.addAction("🌐 Obter Extensões (Chrome Web Store)")
        action_store.triggered.connect(lambda: self.add_new_tab(QUrl("https://chromewebstore.google.com")))

        menu.addSeparator()
        extensions = load_extensions_config()
        if not extensions:
            action_empty = menu.addAction("Nenhuma extensão instalada")
            action_empty.setEnabled(False)
        else:
            for ext in extensions:
                status = "✓" if ext.get("enabled", True) else "✕"
                name = ext.get("name", "Extensão")
                a = menu.addAction(f"{status} {name}")
                a.triggered.connect(lambda checked, eid=ext.get("id"), cur=ext.get("enabled", True): self.toggle_extension_state(eid, not cur))

        menu.exec(self.btn_extensions.mapToGlobal(self.btn_extensions.rect().bottomRight()))

    def toggle_extension_state(self, ext_id: str, new_state: bool):
        toggle_extension(ext_id, new_state)
        self.extension_mgr.reload_extensions_in_profile()

    def show_downloads_menu(self):
        menu = QMenu(self)
        action_folder = menu.addAction("📁 Abrir Pasta de Downloads")
        downloads_dir = os.path.join(os.path.expanduser("~"), "Downloads")
        action_folder.triggered.connect(lambda: os.startfile(downloads_dir) if os.path.exists(downloads_dir) else None)
        menu.exec(self.btn_downloads.mapToGlobal(self.btn_downloads.rect().bottomRight()))

    def show_hamburger_menu(self):
        menu = QMenu(self)
        action_new_tab = menu.addAction("➕ Nova Guia (Ctrl+T)")
        action_new_tab.triggered.connect(lambda: self.add_new_tab())

        action_split = menu.addAction("◫ Dividir Aba Atual (Ctrl+Shift+D)")
        action_split.triggered.connect(self.toggle_split_view)

        menu.addSeparator()

        action_bookmarks = menu.addAction("⭐ Barra de Favoritos (Ctrl+Shift+B)")
        action_bookmarks.triggered.connect(self.toggle_bookmarks_bar)

        action_extensions = menu.addAction("🧩 Extensões...")
        action_extensions.triggered.connect(self.show_extensions_menu)

        menu.addSeparator()

        action_clear_ram = menu.addAction("🧹 Liberar Memória RAM Agora")
        action_clear_ram.triggered.connect(self.purge_ram)

        action_settings = menu.addAction("⚙️ Configurações (Ctrl+,)")
        action_settings.triggered.connect(self.open_settings)

        menu.addSeparator()

        action_about = menu.addAction("ℹ️ Sobre o NT-Browser")
        action_about.triggered.connect(self.show_about)

        menu.exec(self.btn_menu.mapToGlobal(self.btn_menu.rect().bottomRight()))

    def show_about(self):
        QMessageBox.about(
            self,
            "Sobre o NT-Browser",
            "<h3>NT-Browser v2.2</h3>"
            "<p>Navegador moderno de alto desempenho, ágil e livre de anúncios.</p>"
            "<p>Design vinho escuro e interface baseada no Brave Browser, sem serviços pesados em segundo plano.</p>"
            "<p>Desenvolvido por <a href='https://github.com/NataNpg'>NataNpg</a>.</p>"
        )
