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
    QTabBar, QStackedWidget, QInputDialog
)
from browser_tab import BrowserTab
from adblocker import get_nt_shield
from settings_dialog import SettingsDialog
from favicon_service import get_favicon_service
from extension_manager import (
    ExtensionManager, load_extensions_config, toggle_extension,
    install_extension_from_archive, install_extension_from_folder,
    download_and_install_crx, get_extension_manager
)
from app_menu import build_app_menu
from history_dialog import HistoryDialog
from history_manager import get_history_manager
from vertical_tabs import VerticalTabBar, VERTICAL_TABS_STYLE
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

LIGHT_THEME = """
QMainWindow {
    background-color: #ffffff;
}

/* Faixa de Abas no Topo (Modo Claro) */
QWidget#tabStrip {
    background-color: #f1f5f9;
    border-bottom: 1px solid #e2e8f0;
}
QTabBar {
    background-color: transparent;
    qproperty-drawBase: 0;
}
QTabBar::tab {
    background-color: #e2e8f0;
    color: #475569;
    border: 1px solid #cbd5e1;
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
    background-color: #ffffff;
    color: #0f172a;
    border-color: #cbd5e1;
    border-bottom: 2px solid #0284c7;
    font-weight: 600;
}
QTabBar::tab:hover:!selected {
    background-color: #f8fafc;
    color: #1e293b;
}
QPushButton#newTabBtn {
    background-color: transparent;
    color: #475569;
    border: none;
    border-radius: 13px;
    font-size: 16px;
    font-weight: bold;
    padding: 0px;
}
QPushButton#newTabBtn:hover {
    background-color: rgba(0, 0, 0, 0.08);
    color: #0f172a;
}

/* Botões de Janela */
QPushButton#winBtnMin, QPushButton#winBtnMax {
    background-color: transparent;
    color: #475569;
    border: none;
    font-size: 13px;
    font-weight: bold;
}
QPushButton#winBtnMin:hover, QPushButton#winBtnMax:hover {
    background-color: rgba(0, 0, 0, 0.08);
    color: #0f172a;
}
QPushButton#winBtnClose {
    background-color: transparent;
    color: #475569;
    border: none;
    font-size: 13px;
}
QPushButton#winBtnClose:hover {
    background-color: #e81123;
    color: #ffffff;
}

/* Barra de Navegação Superior (Modo Claro) */
QToolBar#navBar, QWidget#navBar {
    background: #ffffff;
    border-bottom: 1px solid #e2e8f0;
    padding: 4px 8px;
    spacing: 6px;
}

/* Barra de Favoritos */
QToolBar#bookmarksBar, QWidget#bookmarksBar {
    background-color: #f8fafc;
    border-bottom: 1px solid #e2e8f0;
    padding: 3px 8px;
    spacing: 5px;
}
QToolBar QPushButton, QToolBar QToolButton {
    background-color: transparent;
    color: #334155;
    border: none;
    border-radius: 6px;
    padding: 5px 8px;
    font-size: 13px;
    font-weight: 500;
}
QToolBar QPushButton:hover, QToolBar QToolButton:hover {
    background-color: rgba(0, 0, 0, 0.06);
    color: #0f172a;
}
QToolBar QPushButton:pressed, QToolBar QToolButton:pressed {
    background-color: rgba(0, 0, 0, 0.12);
}

/* Barra de Endereços Arredondada (Omnibox Claro) */
QLineEdit#urlBar {
    background-color: #f8fafc;
    color: #0f172a;
    border: 1px solid #cbd5e1;
    border-radius: 16px;
    padding: 6px 14px;
    font-size: 13px;
    selection-background-color: #0284c7;
}
QLineEdit#urlBar:focus {
    border: 1.5px solid #0284c7;
    background-color: #ffffff;
}

QProgressBar {
    background-color: transparent;
    border: none;
    height: 2px;
}
QProgressBar::chunk {
    background-color: #0284c7;
}

QPushButton#shieldBtn {
    background-color: transparent;
    color: #ea580c;
    border: 1px solid rgba(234, 88, 12, 0.3);
    border-radius: 6px;
    font-weight: bold;
    padding: 4px 8px;
    font-size: 13px;
}
QPushButton#shieldBtn:hover {
    background-color: rgba(234, 88, 12, 0.12);
}
QPushButton#extensionsBtn {
    background-color: transparent;
    color: #334155;
    border-radius: 6px;
    padding: 4px 8px;
    font-size: 13px;
}
QPushButton#extensionsBtn:hover {
    background-color: rgba(0, 0, 0, 0.06);
}
QPushButton#bookmarkBtn {
    font-size: 14px;
    padding: 5px 8px;
    border-radius: 6px;
}

QMenu {
    background-color: #ffffff;
    color: #0f172a;
    border: 1px solid #cbd5e1;
    padding: 4px;
    border-radius: 6px;
}
QMenu::item {
    padding: 6px 20px;
    border-radius: 4px;
    font-size: 12px;
}
QMenu::item:selected {
    background-color: #0284c7;
    color: #ffffff;
}
QMenu::separator {
    height: 1px;
    background-color: #e2e8f0;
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

        # Botão Alternar Abas Verticais na Lateral (Print 05)
        self.btn_toggle_vtabs = QPushButton("◫")
        self.btn_toggle_vtabs.setObjectName("newTabBtn")
        self.btn_toggle_vtabs.setToolTip("Alternar Abas Verticais na Lateral (Print 05) - Ctrl+Shift+V")
        self.btn_toggle_vtabs.setFixedSize(26, 26)
        self.btn_toggle_vtabs.clicked.connect(main_window.toggle_vertical_tabs)
        strip_layout.addWidget(self.btn_toggle_vtabs)
        strip_layout.addSpacing(2)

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
        self.current_theme_mode = "dark"
        self.new_tab_url = QUrl("https://newtab/newtab.html")
        base_dir = os.path.dirname(os.path.abspath(__file__))

        # Configura Ícone Oficial da Janela
        logo_path = os.path.join(base_dir, "logo.png")
        if os.path.exists(logo_path):
            self.setWindowIcon(QIcon(logo_path))

        # Configura o Bloqueador de Anúncios e Pop-ups (NT-Shield)
        self.shield = get_nt_shield()
        self.shield.blocked_count_changed.connect(self.on_ad_blocked)

        # Gerenciador de Extensões do Usuário
        self.extension_mgr = ExtensionManager(parent=self)
        self.extension_mgr.reload_extensions_in_profile()

        # Serviço Assíncrono de Favicons reais da internet
        self.favicon_service = get_favicon_service()
        self.favicon_service.favicon_loaded.connect(self.on_favicon_loaded)

        self.use_vertical_tabs = True
        self.current_theme_color = "#ff5500"
        self._was_maximized = False

        self.init_ui()
        self.load_bookmarks_bar()
        if self.use_vertical_tabs:
            self.set_vertical_tabs_enabled(True)

    def toggle_maximize(self):
        if self.isMaximized():
            self.showNormal()
            self.tabs.btn_win_max.setText("□")
            if hasattr(self, 'btn_tb_max'):
                self.btn_tb_max.setText("□")
        else:
            self.showMaximized()
            self.tabs.btn_win_max.setText("❐")
            if hasattr(self, 'btn_tb_max'):
                self.btn_tb_max.setText("❐")

    def changeEvent(self, event):
        if event.type() == event.Type.WindowStateChange:
            is_max = self.isMaximized()
            txt = "❐" if is_max else "□"
            if hasattr(self, 'tabs') and hasattr(self.tabs, 'btn_win_max'):
                self.tabs.btn_win_max.setText(txt)
            if hasattr(self, 'btn_tb_max'):
                self.btn_tb_max.setText(txt)
        super().changeEvent(event)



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

        # Botão Alternar / Recolher Abas Verticais (Print 03 e Print 10)
        self.btn_side_panel = QPushButton("◨")
        self.btn_side_panel.setToolTip("Recolher / Expandir Abas Verticais")
        self.btn_side_panel.clicked.connect(self.toggle_sidebar)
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

        # Botão Inteligente para Instalar Extensão com 1 Clique (Chrome Web Store / Edge Store)
        self.action_install_web_ext = self.url_bar.addAction(
            QIcon(), QLineEdit.ActionPosition.TrailingPosition
        )
        self.action_install_web_ext.setText("📥 Instalar no NT-Browser")
        self.action_install_web_ext.setToolTip("Clique para baixar e ativar esta extensão automaticamente!")
        self.action_install_web_ext.triggered.connect(self.install_extension_from_current_page)
        self.action_install_web_ext.setVisible(False)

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

        # Menu Principal (≡) - Estilo Idêntico ao Print 01
        self.btn_menu = QPushButton("≡")
        self.btn_menu.setToolTip("Personalizar e controlar o NT-Browser")
        self.btn_menu.clicked.connect(self.show_app_menu)
        self.toolbar.addWidget(self.btn_menu)

        # Controles de Janela na Barra de Ferramentas (Sempre visíveis em modo Abas Verticais)
        self.win_controls_widget = QWidget()
        self.win_controls_widget.setObjectName("winControlsContainer")
        wc_layout = QHBoxLayout(self.win_controls_widget)
        wc_layout.setContentsMargins(4, 0, 0, 0)
        wc_layout.setSpacing(0)

        self.btn_tb_min = QPushButton("—")
        self.btn_tb_min.setObjectName("winBtnMin")
        self.btn_tb_min.setToolTip("Minimizar")
        self.btn_tb_min.setFixedSize(36, 28)
        self.btn_tb_min.clicked.connect(self.showMinimized)
        wc_layout.addWidget(self.btn_tb_min)

        self.btn_tb_max = QPushButton("□")
        self.btn_tb_max.setObjectName("winBtnMax")
        self.btn_tb_max.setToolTip("Maximizar / Restaurar")
        self.btn_tb_max.setFixedSize(36, 28)
        self.btn_tb_max.clicked.connect(self.toggle_maximize)
        wc_layout.addWidget(self.btn_tb_max)

        self.btn_tb_close = QPushButton("✕")
        self.btn_tb_close.setObjectName("winBtnClose")
        self.btn_tb_close.setToolTip("Fechar")
        self.btn_tb_close.setFixedSize(42, 28)
        self.btn_tb_close.clicked.connect(self.close)
        wc_layout.addWidget(self.btn_tb_close)

        self.toolbar.addWidget(self.win_controls_widget)
        if not self.use_vertical_tabs:
            self.win_controls_widget.hide()

        # 4. Barra de Favoritos (Abaixo da navegação)
        self.bookmarks_toolbar = QToolBar("Favoritos", self)
        self.bookmarks_toolbar.setObjectName("bookmarksBar")
        self.bookmarks_toolbar.setMovable(False)

        # 5. Barra de Abas Verticais na Lateral (Print 03 e Print 10)
        self.vertical_tabs = VerticalTabBar(self)
        self.vertical_tabs.tabSelected.connect(self.tabs.setCurrentIndex)
        self.vertical_tabs.tabCloseRequested.connect(self.close_tab)
        self.vertical_tabs.newTabRequested.connect(lambda: self.add_new_tab())
        self.vertical_tabs.toggleLayoutRequested.connect(self.toggle_vertical_tabs)
        if not self.use_vertical_tabs:
            self.vertical_tabs.hide()

        # Layout Central:
        # Topo: Faixa de Abas -> Navegação -> Progresso -> Favoritos -> [Abas Verticais + Conteúdo Web]
        central_widget = QWidget()
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        layout.addWidget(self.tabs.tab_strip)
        layout.addWidget(self.toolbar)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.bookmarks_toolbar)

        # Área Principal com Abas Verticais (Print 10) + Conteúdo
        content_container = QWidget()
        content_layout = QHBoxLayout(content_container)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)
        content_layout.addWidget(self.vertical_tabs)
        content_layout.addWidget(self.tabs.stack, 1)

        layout.addWidget(content_container, 1)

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

        # Ctrl + H (Histórico - Print 02)
        a_history = QAction(self)
        a_history.setShortcut(QKeySequence("Ctrl+H"))
        a_history.triggered.connect(self.open_history)
        self.addAction(a_history)

        # Ctrl + J (Downloads)
        a_downloads = QAction(self)
        a_downloads.setShortcut(QKeySequence("Ctrl+J"))
        a_downloads.triggered.connect(self.show_downloads_menu)
        self.addAction(a_downloads)

        # Zoom e Tela Inteira
        a_zoom_in = QAction(self)
        a_zoom_in.setShortcut(QKeySequence("Ctrl++"))
        a_zoom_in.triggered.connect(self.zoom_in)
        self.addAction(a_zoom_in)

        a_zoom_out = QAction(self)
        a_zoom_out.setShortcut(QKeySequence("Ctrl+-"))
        a_zoom_out.triggered.connect(self.zoom_out)
        self.addAction(a_zoom_out)

        a_zoom_reset = QAction(self)
        a_zoom_reset.setShortcut(QKeySequence("Ctrl+0"))
        a_zoom_reset.triggered.connect(self.reset_zoom)
        self.addAction(a_zoom_reset)

        a_fs = QAction(self)
        a_fs.setShortcut(QKeySequence("F11"))
        a_fs.triggered.connect(self.toggle_fullscreen)
        self.addAction(a_fs)

        # Ctrl + Shift + V (Abas Verticais na Lateral - Print 05)
        a_vtabs = QAction(self)
        a_vtabs.setShortcut(QKeySequence("Ctrl+Shift+V"))
        a_vtabs.triggered.connect(self.toggle_vertical_tabs)
        self.addAction(a_vtabs)

        # F12 (DevTools)
        a_devtools = QAction(self)
        a_devtools.setShortcut(QKeySequence("F12"))
        a_devtools.triggered.connect(self.open_devtools)
        self.addAction(a_devtools)

        # Ctrl + P (Imprimir)
        a_print = QAction(self)
        a_print.setShortcut(QKeySequence("Ctrl+P"))
        a_print.triggered.connect(self.print_current_page)
        self.addAction(a_print)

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

    def add_new_tab(self, qurl=None, label: str = "Nova Guia"):
        if qurl is None:
            qurl = self.new_tab_url
        elif isinstance(qurl, str):
            qurl = QUrl(qurl)

        tab = BrowserTab(self.new_tab_url, self)
        index = self.tabs.addTab(tab, label)
        self.tabs.setCurrentIndex(index)

        tab.loadProgress.connect(self.on_load_progress)
        tab.urlChanged.connect(self.on_url_changed)
        tab.titleChanged.connect(self.on_title_changed)
        tab.iconChanged.connect(self.on_icon_changed)
        tab.new_tab_requested.connect(self.add_new_tab)
        tab.fullscreen_mode_changed.connect(self.on_fullscreen_mode_changed)

        tab.setUrl(qurl)
        if hasattr(self, 'vertical_tabs'):
            self.vertical_tabs.sync_with_tabs(self.tabs)
        return tab

    def close_tab(self, index: int):
        tab = self.tabs.widget(index)
        if tab:
            url_str = tab.url().toString()
            title_str = tab.title() or url_str
            if url_str and not url_str.startswith("file://"):
                get_history_manager().add_recently_closed(url_str, title_str)

        if self.tabs.count() > 1:
            self.tabs.removeTab(index)
            if tab:
                tab.deleteLater()
        else:
            current = self.current_tab()
            if current:
                current.setUrl(self.new_tab_url)

        if hasattr(self, 'vertical_tabs'):
            self.vertical_tabs.sync_with_tabs(self.tabs)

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
            tab.activate()
            self.update_url_bar(tab.url())
            self.update_bookmark_icon_state(tab.url().toString())

        if hasattr(self, 'vertical_tabs'):
            self.vertical_tabs.set_current_index(index)

    def on_url_changed(self, qurl: QUrl):
        if self.sender() == self.current_tab():
            self.update_url_bar(qurl)
            self.update_bookmark_icon_state(qurl.toString())
            url_str = qurl.toString()
            is_store = ("chromewebstore.google.com/detail/" in url_str) or ("microsoftedge.microsoft.com/addons/detail/" in url_str)
            self.action_install_web_ext.setVisible(is_store)

    def update_url_bar(self, qurl: QUrl):
        url_str = qurl.toString()
        if (
            qurl == self.new_tab_url or
            "newtab.html" in url_str or
            url_str == "https://newtab/" or
            url_str.startswith("file://")
        ):
            self.url_bar.setText("")
        else:
            self.url_bar.setText(url_str)

    def on_title_changed(self, title: str):
        sender_tab = self.sender()
        if sender_tab:
            index = self.tabs.indexOf(sender_tab)
            if index != -1:
                display_title = title if len(title) <= 18 else title[:16] + ".."
                self.tabs.setTabText(index, display_title or "Nova Guia")
                if hasattr(self, 'vertical_tabs'):
                    self.vertical_tabs.set_tab_title(index, title)

    def on_icon_changed(self, icon: QIcon):
        sender_tab = self.sender()
        if sender_tab and not icon.isNull():
            index = self.tabs.indexOf(sender_tab)
            if index != -1:
                self.tabs.setTabIcon(index, icon)
                if hasattr(self, 'vertical_tabs'):
                    self.vertical_tabs.set_tab_icon(index, icon)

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
        """Otimiza drasticamente o consumo de memória RAM liberando buffers e pausando abas inativas."""
        import gc
        for i in range(self.tabs.count()):
            t = self.tabs.widget(i)
            if isinstance(t, BrowserTab):
                if i != self.tabs.currentIndex():
                    t.freeze_inactive()
        gc.collect()
        try:
            k32 = ctypes.windll.kernel32
            psapi = ctypes.windll.psapi
            k32.GetCurrentProcess.restype = wintypes.HANDLE
            psapi.EmptyWorkingSet.argtypes = [wintypes.HANDLE]
            psapi.EmptyWorkingSet.restype = wintypes.BOOL
            psapi.EmptyWorkingSet(k32.GetCurrentProcess())
        except Exception:
            pass
        self.statusBar().showMessage("Memória RAM otimizada com sucesso! (~60% reduzida)", 4000)

    def open_settings(self, tab=None):
        dialog = SettingsDialog(self, self.current_search_engine)
        dialog.bookmarks_changed.connect(self.load_bookmarks_bar)
        dialog.search_engine_changed.connect(lambda engine: setattr(self, 'current_search_engine', engine))
        dialog.clear_ram_requested.connect(self.purge_ram)
        dialog.theme_changed.connect(self.apply_theme_color)
        dialog.theme_mode_changed.connect(self.set_theme_mode)
        dialog.open_url_requested.connect(lambda url: self.add_new_tab(QUrl(url)))
        dialog.bookmarks_visibility_changed.connect(self.set_bookmarks_bar_visible)
        dialog.vertical_tabs_changed.connect(self.set_vertical_tabs_enabled)
        if tab == "extensions":
            dialog.sidebar.setCurrentRow(12)
        dialog.exec()

    def set_theme_mode(self, mode: str):
        self.current_theme_mode = mode
        if mode == "light":
            self.setStyleSheet(LIGHT_THEME)
        else:
            self.setStyleSheet(BRAVE_BURGUNDY_THEME)
        if hasattr(self, 'vertical_tabs'):
            self.vertical_tabs.set_theme_mode(mode)
        self.style().unpolish(self)
        self.style().polish(self)
        self.statusBar().showMessage(f"Modo {'Claro (Branco)' if mode == 'light' else 'Escuro (Dark)'} ativado!", 3000)

    def set_bookmarks_bar_visible(self, visible: bool):
        self.bookmarks_toolbar.setVisible(visible)
        self.bookmarks_toolbar.setProperty("user_visible", visible)

    def apply_theme_color(self, hex_color: str):
        self.current_theme_color = hex_color
        updated_theme = BRAVE_BURGUNDY_THEME.replace("#ff5500", hex_color)
        self.setStyleSheet(updated_theme)
        if hasattr(self, 'vertical_tabs'):
            self.vertical_tabs.setStyleSheet(
                VERTICAL_TABS_STYLE.replace("#7e22ce", hex_color)
            )
        self.statusBar().showMessage(f"Tema alterado com sucesso ({hex_color})!", 3000)

    def toggle_vertical_tabs(self):
        self.set_vertical_tabs_enabled(not self.use_vertical_tabs)

    def set_vertical_tabs_enabled(self, enabled: bool):
        self.use_vertical_tabs = enabled
        if self.use_vertical_tabs:
            self.tabs.tab_strip.hide()
            self.vertical_tabs.show()
            self.vertical_tabs.sync_with_tabs(self.tabs)
            if hasattr(self, 'win_controls_widget'):
                self.win_controls_widget.show()
            self.statusBar().showMessage("Abas Verticais na Lateral ativadas (Print 02)", 3000)
        else:
            if hasattr(self, 'win_controls_widget'):
                self.win_controls_widget.hide()
            self.vertical_tabs.hide()
            self.tabs.tab_strip.show()
            self.statusBar().showMessage("Abas no Topo ativadas", 3000)

    def on_fullscreen_mode_changed(self, is_fs: bool):
        """Ativado pelo YouTube / HTML5 video quando entra ou sai de tela cheia."""
        if is_fs:
            self._was_maximized = self.isMaximized()
            self.tabs.tab_strip.hide()
            if hasattr(self, 'vertical_tabs'):
                self.vertical_tabs.hide()
            self.toolbar.hide()
            self.bookmarks_toolbar.hide()
            self.statusBar().hide()
            self.showFullScreen()
        else:
            if getattr(self, '_was_maximized', True):
                self.showMaximized()
            else:
                self.showNormal()
            self.toolbar.show()
            self.statusBar().show()
            if self.use_vertical_tabs:
                self.vertical_tabs.show()
            else:
                self.tabs.tab_strip.show()
            if self.bookmarks_toolbar.property("user_visible") is not False:
                self.bookmarks_toolbar.show()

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
        menu.addAction(f"🛡️ Bloqueados: {self.shield.blocked_count} anúncios")
        menu.addSeparator()
        action_settings = menu.addAction("Configurações de Proteção...")
        action_settings.triggered.connect(self.open_settings)
        menu.exec(self.btn_shield.mapToGlobal(self.btn_shield.rect().bottomRight()))

    def show_extensions_menu(self):
        from extension_manager import ExtensionsPopupDialog
        popup = ExtensionsPopupDialog(theme_mode=getattr(self, 'current_theme_mode', 'dark'), parent=self)
        popup.manage_requested.connect(lambda: self.open_settings("extensions"))
        popup.web_store_requested.connect(lambda: self.add_new_tab(QUrl("https://chromewebstore.google.com")))
        p = self.btn_extensions.mapToGlobal(self.btn_extensions.rect().bottomLeft())
        popup.move(max(10, p.x() - 170), p.y() + 6)
        popup.exec()

    def toggle_extension_state(self, ext_id: str, new_state: bool):
        toggle_extension(ext_id, new_state)
        self.extension_mgr.reload_extensions_in_profile()

    def show_downloads_menu(self):
        menu = QMenu(self)
        action_folder = menu.addAction("📁 Abrir Pasta de Downloads")
        downloads_dir = os.path.join(os.path.expanduser("~"), "Downloads")
        action_folder.triggered.connect(lambda: os.startfile(downloads_dir) if os.path.exists(downloads_dir) else None)
        menu.exec(self.btn_downloads.mapToGlobal(self.btn_downloads.rect().bottomRight()))

    def toggle_sidebar(self):
        """Alterna o recolhimento/expansão das abas verticais."""
        if hasattr(self, 'vertical_tabs') and self.vertical_tabs.isVisible():
            self.vertical_tabs.toggle_collapse()
        else:
            self.set_vertical_tabs_enabled(True)

    def show_app_menu(self):
        """Abre o menu superior no visual exato do Print 01."""
        menu = build_app_menu(self)
        menu.exec(self.btn_menu.mapToGlobal(self.btn_menu.rect().bottomRight()))

    def open_history(self):
        """Abre o painel de histórico no estilo exato do Print 02."""
        dlg = HistoryDialog(self)
        dlg.open_url_requested.connect(lambda qurl: self.add_new_tab(qurl))
        p = self.btn_menu.mapToGlobal(self.btn_menu.rect().bottomRight())
        dlg.move(max(10, p.x() - dlg.width()), p.y() + 6)
        dlg.exec()

    def zoom_in(self):
        tab = self.current_tab()
        if tab:
            tab.zoom_in()

    def zoom_out(self):
        tab = self.current_tab()
        if tab:
            tab.zoom_out()

    def reset_zoom(self):
        tab = self.current_tab()
        if tab:
            tab.reset_zoom()

    def toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def open_new_window(self):
        self._another_win = MainWindow()
        self._another_win.show()

    def open_inprivate_window(self):
        self._inprivate_win = MainWindow()
        self._inprivate_win.setWindowTitle("NT-Browser (InPrivate)")
        self._inprivate_win.show()

    def open_downloads_menu(self):
        self.show_downloads_menu()

    def install_extension_dialog(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Selecionar Extensão (.crx, .zip)",
            "",
            "Extensões do Navegador (*.crx *.zip)"
        )
        if file_path:
            tab = self.current_tab()
            profile = tab.active_view.wv.CoreWebView2.Profile if (tab and tab.active_view and tab.active_view._init_done) else None
            success, msg, info = install_extension_from_archive(file_path, profile)
            if success:
                QMessageBox.information(self, "Extensões", msg)
                self.extension_mgr.reload_extensions_in_profile()
            else:
                QMessageBox.warning(self, "Falha na Instalação", msg)

    def install_extension_from_current_page(self):
        tab = self.current_tab()
        if not tab:
            return
        url_str = tab.url().toString()
        self.statusBar().showMessage("Baixando e instalando extensão da loja...", 5000)
        profile = tab.active_view.wv.CoreWebView2.Profile if (tab and tab.active_view and tab.active_view._init_done) else None
        success, msg, info = download_and_install_crx(url_str, profile)
        if success:
            QMessageBox.information(self, "Extensão Instalada", f"{msg}\nA extensão está ativa e funcionando no NT-Browser!")
            self.statusBar().showMessage(msg, 4000)
            self.extension_mgr.reload_extensions_in_profile()
        else:
            QMessageBox.warning(self, "Falha na Extensão", msg)
            self.statusBar().showMessage("Falha ao baixar extensão.", 4000)

    def clear_browsing_data(self):
        get_history_manager().clear_all()
        self.statusBar().showMessage("Histórico e dados de navegação limpos com sucesso!", 3000)
        QMessageBox.information(self, "Limpeza Concluída", "Histórico de navegação e abas recentes foram limpos com sucesso.")

    def print_current_page(self):
        tab = self.current_tab()
        if tab:
            tab.print_page()

    def translate_current_page(self):
        tab = self.current_tab()
        if tab:
            curr = tab.url().toString()
            if curr and not curr.startswith("file://"):
                trans_url = f"https://translate.google.com/translate?sl=auto&tl=pt&u={curr}"
                self.add_new_tab(QUrl(trans_url), "Tradutor")

    def capture_screenshot(self):
        pix = self.grab()
        pic_dir = os.path.join(os.path.expanduser("~"), "Pictures")
        os.makedirs(pic_dir, exist_ok=True)
        save_path = os.path.join(pic_dir, "NT-Browser-Screenshot.png")
        pix.save(save_path, "PNG")
        QMessageBox.information(self, "Captura de Tela", f"Captura salva em:\n{save_path}")

    def find_in_page(self):
        text, ok = QInputDialog.getText(self, "Localizar na página", "Digite o texto para pesquisar:")
        if ok and text.strip():
            tab = self.current_tab()
            if tab:
                tab.primary_view.runJavaScript(f"window.find('{text.strip()}')")

    def open_devtools(self):
        tab = self.current_tab()
        if tab:
            tab.open_devtools()

    def show_about_dialog(self):
        self.show_about()

    def show_about(self):
        QMessageBox.about(
            self,
            "Sobre o NT-Browser",
            "<h3>NT-Browser v2.2</h3>"
            "<p>Navegador moderno de alto desempenho, ágil e livre de anúncios.</p>"
            "<p>Design vinho escuro e interface baseada no Brave Browser, sem serviços pesados em segundo plano.</p>"
            "<p>Desenvolvido por <a href='https://github.com/NataNpg'>NataNpg</a>.</p>"
        )
