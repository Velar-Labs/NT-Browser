import os
from PyQt6.QtCore import QUrl, Qt, QSize
from PyQt6.QtGui import QIcon, QAction, QKeySequence
from PyQt6.QtWidgets import (
    QMainWindow, QTabWidget, QToolBar, QLineEdit, QProgressBar,
    QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QLabel,
    QMessageBox, QDialog, QMenu, QToolButton, QScrollArea
)
from PyQt6.QtWebEngineCore import QWebEngineProfile
from browser_tab import BrowserTab
from adblocker import NTShieldInterceptor, get_cosmetic_filtering_script
from settings_dialog import SettingsDialog
import bookmarks_manager

MODERN_CLEAN_THEME = """
QMainWindow {
    background-color: #111216;
}
QToolBar#navBar {
    background-color: #17181d;
    border-bottom: 1px solid #23252c;
    padding: 4px 8px;
    spacing: 5px;
}
QToolBar#bookmarksBar {
    background-color: #14151a;
    border-bottom: 1px solid #1f2128;
    padding: 2px 8px;
    spacing: 4px;
}
QToolBar QPushButton, QToolBar QToolButton {
    background-color: transparent;
    color: #e2e8f0;
    border: none;
    border-radius: 6px;
    padding: 5px 9px;
    font-size: 13px;
    font-weight: 500;
}
QToolBar QPushButton:hover, QToolBar QToolButton:hover {
    background-color: #242630;
}
QToolBar QPushButton:pressed {
    background-color: #313442;
}
QLineEdit#urlBar {
    background-color: #0c0d10;
    color: #f8fafc;
    border: 1px solid #282a33;
    border-radius: 8px;
    padding: 6px 12px;
    font-size: 13px;
    selection-background-color: #4f46e5;
}
QLineEdit#urlBar:focus {
    border: 1px solid #6366f1;
    background-color: #14161d;
}
QTabWidget::pane {
    border: none;
    background-color: #111216;
}
QTabBar::tab {
    background-color: #15161b;
    color: #94a3b8;
    border: 1px solid #20222a;
    border-bottom: none;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    padding: 7px 16px;
    min-width: 110px;
    max-width: 200px;
    margin-right: 2px;
    font-size: 12px;
}
QTabBar::tab:selected {
    background-color: #1a1b22;
    color: #ffffff;
    border-color: #2c2f3a;
    border-bottom: 2px solid #6366f1;
}
QTabBar::tab:hover:!selected {
    background-color: #1c1d25;
    color: #cbd5e1;
}
QProgressBar {
    background-color: transparent;
    border: none;
    height: 2px;
}
QProgressBar::chunk {
    background-color: #6366f1;
}
QPushButton#shieldBtn {
    background-color: rgba(16, 185, 129, 0.12);
    color: #10b981;
    border: 1px solid rgba(16, 185, 129, 0.25);
    border-radius: 6px;
    font-weight: bold;
    padding: 4px 9px;
    font-size: 12px;
}
QPushButton#shieldBtn:hover {
    background-color: rgba(16, 185, 129, 0.22);
}
QPushButton#splitBtn {
    background-color: rgba(99, 102, 241, 0.12);
    color: #a5b4fc;
    border: 1px solid rgba(99, 102, 241, 0.25);
    border-radius: 6px;
    font-weight: 500;
    padding: 4px 9px;
    font-size: 12px;
}
QPushButton#splitBtn:hover {
    background-color: rgba(99, 102, 241, 0.25);
}
"""

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("NT-Browser")
        self.resize(1260, 840)
        self.setStyleSheet(MODERN_CLEAN_THEME)

        self.current_search_engine = "DuckDuckGo"
        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.new_tab_url = QUrl.fromLocalFile(os.path.join(base_dir, "newtab.html"))

        # Configura Perfil de Navegação
        self.profile = QWebEngineProfile.defaultProfile()
        self.profile.setHttpUserAgent(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 NT-Browser/2.0"
        )

        # Configura o Bloqueador de Anúncios e Pop-ups (NT-Shield)
        self.shield_interceptor = NTShieldInterceptor(self)
        self.shield_interceptor.set_stats_listener(self.on_ad_blocked)
        self.profile.setUrlRequestInterceptor(self.shield_interceptor)
        self.profile.scripts().insert(get_cosmetic_filtering_script())

        self.init_ui()
        self.load_bookmarks_bar()

    def init_ui(self):
        # 1. Barra de Carregamento
        self.progress_bar = QProgressBar(self)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.hide()

        # 2. Barra Principal de Navegação
        self.toolbar = QToolBar("Navegação", self)
        self.toolbar.setObjectName("navBar")
        self.toolbar.setMovable(False)
        self.addToolBar(self.toolbar)

        # Voltar
        self.btn_back = QPushButton("◀")
        self.btn_back.setToolTip("Voltar")
        self.btn_back.clicked.connect(self.navigate_back)
        self.toolbar.addWidget(self.btn_back)

        # Avançar
        self.btn_forward = QPushButton("▶")
        self.btn_forward.setToolTip("Avançar")
        self.btn_forward.clicked.connect(self.navigate_forward)
        self.toolbar.addWidget(self.btn_forward)

        # Recarregar
        self.btn_reload = QPushButton("↻")
        self.btn_reload.setToolTip("Recarregar (Ctrl + R / F5)")
        self.btn_reload.clicked.connect(self.navigate_reload)
        self.toolbar.addWidget(self.btn_reload)

        # Início
        self.btn_home = QPushButton("🏠")
        self.btn_home.setToolTip("Página Inicial")
        self.btn_home.clicked.connect(self.navigate_home)
        self.toolbar.addWidget(self.btn_home)

        # Barra de Endereço / Busca
        self.url_bar = QLineEdit()
        self.url_bar.setObjectName("urlBar")
        self.url_bar.setPlaceholderText("Pesquise na web ou digite um endereço...")
        self.url_bar.returnPressed.connect(self.navigate_to_url)
        self.toolbar.addWidget(self.url_bar)

        # Botão Favoritar Página Atual (⭐)
        self.btn_bookmark = QPushButton("⭐")
        self.btn_bookmark.setToolTip("Adicionar aos Favoritos")
        self.btn_bookmark.clicked.connect(self.bookmark_current_page)
        self.toolbar.addWidget(self.btn_bookmark)

        # Botão de Dividir Aba (◫ Split View - 2 páginas na mesma aba!)
        self.btn_split = QPushButton("◫ Dividir Aba")
        self.btn_split.setObjectName("splitBtn")
        self.btn_split.setToolTip("Abrir outra página lado a lado nesta mesma aba (Split View)")
        self.btn_split.clicked.connect(self.toggle_split_view)
        self.toolbar.addWidget(self.btn_split)

        # Botão Escudo NT-Shield
        self.btn_shield = QPushButton("🛡️ 0")
        self.btn_shield.setObjectName("shieldBtn")
        self.btn_shield.setToolTip("NT-Shield: Bloqueador de Anúncios e Pop-ups")
        self.btn_shield.clicked.connect(self.show_shield_menu)
        self.toolbar.addWidget(self.btn_shield)

        # Botão Nova Aba (+)
        self.btn_new_tab = QPushButton("➕")
        self.btn_new_tab.setToolTip("Nova Aba (Ctrl + T)")
        self.btn_new_tab.clicked.connect(lambda: self.add_new_tab())
        self.toolbar.addWidget(self.btn_new_tab)

        # Botão Configurações (⚙️)
        self.btn_settings = QPushButton("⚙️")
        self.btn_settings.setToolTip("Configurações & Importar Favoritos")
        self.btn_settings.clicked.connect(self.open_settings)
        self.toolbar.addWidget(self.btn_settings)

        # 3. Barra de Favoritos (Abaixo da navegação)
        self.bookmarks_toolbar = QToolBar("Favoritos", self)
        self.bookmarks_toolbar.setObjectName("bookmarksBar")
        self.bookmarks_toolbar.setMovable(False)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.bookmarks_toolbar)

        # 4. Abas
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self.on_tab_changed)

        # Layout Central
        central_widget = QWidget()
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.tabs)
        self.setCentralWidget(central_widget)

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

        # Ctrl + Shift + B (Exibir/Ocultar Barra de Favoritos)
        a_toggle_bm = QAction(self)
        a_toggle_bm.setShortcut(QKeySequence("Ctrl+Shift+B"))
        a_toggle_bm.triggered.connect(self.toggle_bookmarks_bar)
        self.addAction(a_toggle_bm)

        # Ctrl + Shift + D (Dividir Aba Atual)
        a_split = QAction(self)
        a_split.setShortcut(QKeySequence("Ctrl+Shift+D"))
        a_split.triggered.connect(self.toggle_split_view)
        self.addAction(a_split)

    def load_bookmarks_bar(self):
        """Carrega e exibe os favoritos importados na barra superior."""
        self.bookmarks_toolbar.clear()

        # Botão Importar Rápido se a barra estiver vazia
        bms = bookmarks_manager.load_bookmarks()
        if not bms:
            btn_imp = QPushButton("⭐ Importar Favoritos do Brave / Edge")
            btn_imp.setStyleSheet("color: #6366f1; font-size: 11px;")
            btn_imp.clicked.connect(self.open_settings)
            self.bookmarks_toolbar.addWidget(btn_imp)
            return

        # Renderiza os primeiros favoritos
        for bm in bms[:15]:
            title = bm.get("title", "Favorito")
            url = bm.get("url", "")
            display_title = title if len(title) <= 16 else title[:14] + ".."

            btn = QPushButton(f"🔖 {display_title}")
            btn.setToolTip(f"{title}\n{url}")
            btn.setStyleSheet("""
                QPushButton {
                    font-size: 11px;
                    color: #cbd5e1;
                    padding: 3px 8px;
                    border-radius: 4px;
                }
                QPushButton:hover {
                    background-color: #262933;
                    color: #ffffff;
                }
            """)
            btn.clicked.connect(lambda checked, target_url=url: self.open_bookmark_url(target_url))
            self.bookmarks_toolbar.addWidget(btn)

        if len(bms) > 15:
            btn_more = QPushButton(f"» ({len(bms) - 15} mais)")
            btn_more.setStyleSheet("color: #94a3b8; font-size: 11px;")
            btn_more.clicked.connect(self.show_all_bookmarks_menu)
            self.bookmarks_toolbar.addWidget(btn_more)

    def open_bookmark_url(self, target_url: str):
        tab = self.current_tab()
        if tab:
            tab.setUrl(QUrl(target_url))

    def show_all_bookmarks_menu(self):
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu { background-color: #17181d; color: #f1f5f9; border: 1px solid #23252c; padding: 4px; }
            QMenu::item { padding: 6px 16px; border-radius: 4px; font-size: 12px; }
            QMenu::item:selected { background-color: #4f46e5; }
        """)
        bms = bookmarks_manager.load_bookmarks()
        for bm in bms[15:]:
            title = bm.get("title", "Favorito")
            url = bm.get("url", "")
            action = menu.addAction(title[:30])
            action.triggered.connect(lambda checked, target_url=url: self.open_bookmark_url(target_url))
        menu.exec(self.bookmarks_toolbar.mapToGlobal(self.bookmarks_toolbar.rect().bottomRight()))

    def bookmark_current_page(self):
        tab = self.current_tab()
        if tab:
            url = tab.url().toString()
            title = tab.title() or url
            if url and not url.startswith("file://"):
                if bookmarks_manager.add_bookmark(title, url):
                    self.load_bookmarks_bar()
                    QMessageBox.information(self, "Favorito Adicionado", f"'{title[:25]}' foi adicionado aos favoritos!")
                else:
                    QMessageBox.information(self, "Aviso", "Esta página já está nos seus favoritos.")

    def toggle_bookmarks_bar(self):
        self.bookmarks_toolbar.setVisible(not self.bookmarks_toolbar.isVisible())

    def toggle_split_view(self):
        tab = self.current_tab()
        if tab:
            tab.toggle_split()

    def add_new_tab(self, qurl: QUrl = None, label: str = "Nova Aba"):
        if qurl is None:
            qurl = self.new_tab_url

        tab = BrowserTab(self.profile, self.new_tab_url, self)
        index = self.tabs.addTab(tab, label)
        self.tabs.setCurrentIndex(index)

        tab.loadProgress.connect(self.on_load_progress)
        tab.urlChanged.connect(self.on_url_changed)
        tab.titleChanged.connect(self.on_title_changed)
        tab.new_tab_requested.connect(self.add_new_tab)

        tab.setUrl(qurl)
        return tab

    def close_tab(self, index: int):
        if self.tabs.count() > 1:
            tab = self.tabs.widget(index)
            self.tabs.removeTab(index)
            tab.deleteLater()
        else:
            current = self.current_tab()
            if current:
                current.setUrl(self.new_tab_url)

    def current_tab(self) -> BrowserTab:
        return self.tabs.currentWidget()

    def on_tab_changed(self, index: int):
        # Economia de Memória: Congela abas em segundo plano para não consumir CPU/RAM
        for i in range(self.tabs.count()):
            t = self.tabs.widget(i)
            if i != index and t:
                t.freeze_inactive()

        tab = self.current_tab()
        if tab:
            self.update_url_bar(tab.url())

    def on_url_changed(self, qurl: QUrl):
        if self.sender() == self.current_tab():
            self.update_url_bar(qurl)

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
                self.tabs.setTabText(index, display_title or "Nova Aba")

    def on_load_progress(self, progress: int):
        if self.sender() == self.current_tab():
            if progress < 100:
                self.progress_bar.show()
                self.progress_bar.setValue(progress)
            else:
                self.progress_bar.hide()

    def on_ad_blocked(self, count: int):
        self.btn_shield.setText(f"🛡️ {count}")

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

    def navigate_home(self):
        tab = self.current_tab()
        if tab:
            tab.setUrl(self.new_tab_url)

    def purge_ram(self):
        """Limpa ativamente os caches de memória do motor para reduzir a RAM imediatamente."""
        self.profile.clearMemoryCaches()
        for i in range(self.tabs.count()):
            t = self.tabs.widget(i)
            if t:
                t.freeze_inactive()

    def open_settings(self):
        dialog = SettingsDialog(self, self.current_search_engine)
        dialog.bookmarks_changed.connect(self.load_bookmarks_bar)
        dialog.search_engine_changed.connect(lambda engine: setattr(self, 'current_search_engine', engine))
        dialog.clear_ram_requested.connect(self.purge_ram)
        dialog.exec()

    def show_shield_menu(self):
        QMessageBox.information(
            self,
            "NT-Shield Ativo",
            f"<b>Total Bloqueado:</b> {self.shield_interceptor.blocked_count} anúncios e rastreadores.<br><br>"
            "O NT-Shield bloqueia requisições invasivas antes mesmo delas serem baixadas, "
            "garantindo que sua navegação permaneça limpa, rápida e economizando memória RAM."
        )
