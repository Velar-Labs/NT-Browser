import os
from PyQt6.QtCore import QUrl, Qt, QSize
from PyQt6.QtGui import QIcon, QAction, QKeySequence
from PyQt6.QtWidgets import (
    QMainWindow, QTabWidget, QToolBar, QLineEdit, QProgressBar,
    QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QLabel,
    QMessageBox, QDialog, QMenu
)
from PyQt6.QtWebEngineCore import QWebEngineProfile
from browser_tab import BrowserTab
from adblocker import NTShieldInterceptor, get_cosmetic_filtering_script

# Estilo QSS Dark Moderno (estilo Brave/Arc)
MODERN_DARK_THEME = """
QMainWindow {
    background-color: #12141a;
}
QToolBar {
    background-color: #1a1d26;
    border-bottom: 1px solid #282c39;
    padding: 4px 8px;
    spacing: 6px;
}
QToolBar QPushButton, QToolBar QToolButton {
    background-color: transparent;
    color: #e2e8f0;
    border: none;
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 14px;
    font-weight: 500;
}
QToolBar QPushButton:hover, QToolBar QToolButton:hover {
    background-color: #282c39;
}
QToolBar QPushButton:pressed {
    background-color: #3b4254;
}
QLineEdit#urlBar {
    background-color: #0f1117;
    color: #f8fafc;
    border: 1px solid #2d3345;
    border-radius: 8px;
    padding: 6px 12px;
    font-size: 13px;
    selection-background-color: #6366f1;
}
QLineEdit#urlBar:focus {
    border: 1px solid #6366f1;
    background-color: #151822;
}
QTabWidget::pane {
    border: none;
    background-color: #12141a;
}
QTabBar::tab {
    background-color: #161820;
    color: #94a3b8;
    border: 1px solid #232734;
    border-bottom: none;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    padding: 8px 16px;
    min-width: 120px;
    max-width: 220px;
    margin-right: 2px;
    font-size: 12px;
}
QTabBar::tab:selected {
    background-color: #1a1d26;
    color: #ffffff;
    border-color: #333a4d;
    border-bottom: 2px solid #6366f1;
}
QTabBar::tab:hover:!selected {
    background-color: #202430;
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
    background-color: rgba(16, 185, 129, 0.15);
    color: #10b981;
    border: 1px solid rgba(16, 185, 129, 0.3);
    border-radius: 6px;
    font-weight: bold;
    padding: 4px 10px;
}
QPushButton#shieldBtn:hover {
    background-color: rgba(16, 185, 129, 0.25);
}
"""

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("NT-Browser")
        self.resize(1200, 800)
        self.setStyleSheet(MODERN_DARK_THEME)

        # Caminho da página inicial (Nova Aba)
        base_dir = os.path.dirname(os.path.abspath(__file__))
        self.new_tab_url = QUrl.fromLocalFile(os.path.join(base_dir, "newtab.html"))

        # Configura Perfil de Navegação Otimizado
        self.profile = QWebEngineProfile.defaultProfile()
        self.profile.setHttpUserAgent(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 NT-Browser/1.0"
        )

        # Configura o Bloqueador de Anúncios e Pop-ups (NT-Shield)
        self.shield_interceptor = NTShieldInterceptor(self)
        self.shield_interceptor.set_stats_listener(self.on_ad_blocked)
        self.profile.setUrlRequestInterceptor(self.shield_interceptor)

        # Injeta Script Cosmético (Remove elementos vazios de anúncios)
        self.profile.scripts().insert(get_cosmetic_filtering_script())

        self.init_ui()

    def init_ui(self):
        # 1. Barra de Carregamento Fina
        self.progress_bar = QProgressBar(self)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.hide()

        # 2. Barra de Navegação (Toolbar)
        self.toolbar = QToolBar("Navegação", self)
        self.toolbar.setMovable(False)
        self.addToolBar(self.toolbar)

        # Botão Voltar
        self.btn_back = QPushButton("◀")
        self.btn_back.setToolTip("Voltar (Alt + Esquerda)")
        self.btn_back.clicked.connect(self.navigate_back)
        self.toolbar.addWidget(self.btn_back)

        # Botão Avançar
        self.btn_forward = QPushButton("▶")
        self.btn_forward.setToolTip("Avançar (Alt + Direita)")
        self.btn_forward.clicked.connect(self.navigate_forward)
        self.toolbar.addWidget(self.btn_forward)

        # Botão Recarregar
        self.btn_reload = QPushButton("↻")
        self.btn_reload.setToolTip("Recarregar (Ctrl + R / F5)")
        self.btn_reload.clicked.connect(self.navigate_reload)
        self.toolbar.addWidget(self.btn_reload)

        # Botão Home (Página Inicial)
        self.btn_home = QPushButton("🏠")
        self.btn_home.setToolTip("Página Inicial")
        self.btn_home.clicked.connect(self.navigate_home)
        self.toolbar.addWidget(self.btn_home)

        # Barra de Endereço (URL / Busca)
        self.url_bar = QLineEdit()
        self.url_bar.setObjectName("urlBar")
        self.url_bar.setPlaceholderText("Pesquise no DuckDuckGo ou digite um endereço (ex: youtube.com)...")
        self.url_bar.returnPressed.connect(self.navigate_to_url)
        self.toolbar.addWidget(self.url_bar)

        # Botão do Escudo NT-Shield (Mostra anúncios bloqueados)
        self.btn_shield = QPushButton("🛡️ 0")
        self.btn_shield.setObjectName("shieldBtn")
        self.btn_shield.setToolTip("NT-Shield: Bloqueador de Anúncios e Pop-ups")
        self.btn_shield.clicked.connect(self.show_shield_menu)
        self.toolbar.addWidget(self.btn_shield)

        # Botão de Nova Aba (+)
        self.btn_new_tab = QPushButton("➕")
        self.btn_new_tab.setToolTip("Nova Aba (Ctrl + T)")
        self.btn_new_tab.clicked.connect(lambda: self.add_new_tab())
        self.toolbar.addWidget(self.btn_new_tab)

        # Botão de Menu (⋮)
        self.btn_menu = QPushButton("⋮")
        self.btn_menu.setToolTip("Menu")
        self.btn_menu.clicked.connect(self.show_browser_menu)
        self.toolbar.addWidget(self.btn_menu)

        # 3. Widget de Abas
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

        # Atalhos de Teclado
        self.setup_shortcuts()

        # Abre a primeira aba inicial
        self.add_new_tab()

    def setup_shortcuts(self):
        # Ctrl + T (Nova Aba)
        action_new_tab = QAction(self)
        action_new_tab.setShortcut(QKeySequence("Ctrl+T"))
        action_new_tab.triggered.connect(lambda: self.add_new_tab())
        self.addAction(action_new_tab)

        # Ctrl + W (Fechar Aba)
        action_close_tab = QAction(self)
        action_close_tab.setShortcut(QKeySequence("Ctrl+W"))
        action_close_tab.triggered.connect(lambda: self.close_tab(self.tabs.currentIndex()))
        self.addAction(action_close_tab)

        # Ctrl + L (Focar barra de endereço)
        action_focus_url = QAction(self)
        action_focus_url.setShortcut(QKeySequence("Ctrl+L"))
        action_focus_url.triggered.connect(lambda: self.url_bar.setFocus() or self.url_bar.selectAll())
        self.addAction(action_focus_url)

        # Ctrl + R / F5 (Recarregar)
        action_reload = QAction(self)
        action_reload.setShortcut(QKeySequence("Ctrl+R"))
        action_reload.triggered.connect(self.navigate_reload)
        self.addAction(action_reload)

    def add_new_tab(self, qurl: QUrl = None, label: str = "Nova Aba"):
        if qurl is None:
            qurl = self.new_tab_url

        tab = BrowserTab(self.profile, self)
        index = self.tabs.addTab(tab, label)
        self.tabs.setCurrentIndex(index)

        # Conexões da aba
        tab.loadProgress.connect(self.on_load_progress)
        tab.urlChanged.connect(self.on_url_changed)
        tab.titleChanged.connect(self.on_title_changed)
        tab.new_tab_requested.connect(self.on_new_tab_requested)

        tab.setUrl(qurl)
        return tab

    def close_tab(self, index: int):
        if self.tabs.count() > 1:
            tab = self.tabs.widget(index)
            self.tabs.removeTab(index)
            tab.deleteLater()
        else:
            # Se for a última aba, apenas volta para a página inicial
            current = self.current_tab()
            if current:
                current.setUrl(self.new_tab_url)

    def current_tab(self) -> BrowserTab:
        return self.tabs.currentWidget()

    def on_tab_changed(self, index: int):
        tab = self.current_tab()
        if tab:
            url = tab.url()
            self.update_url_bar(url)

    def on_url_changed(self, qurl: QUrl):
        if self.sender() == self.current_tab():
            self.update_url_bar(qurl)

    def update_url_bar(self, qurl: QUrl):
        if qurl == self.new_tab_url:
            self.url_bar.setText("")
        else:
            self.url_bar.setText(qurl.toString())

    def on_title_changed(self, title: str):
        sender_tab = self.sender()
        if sender_tab:
            index = self.tabs.indexOf(sender_tab)
            if index != -1:
                display_title = title if len(title) <= 20 else title[:18] + "..."
                self.tabs.setTabText(index, display_title or "Nova Aba")

    def on_load_progress(self, progress: int):
        if self.sender() == self.current_tab():
            if progress < 100:
                self.progress_bar.show()
                self.progress_bar.setValue(progress)
            else:
                self.progress_bar.hide()

    def on_new_tab_requested(self, qurl: QUrl):
        self.add_new_tab(qurl)

    def on_ad_blocked(self, count: int):
        self.btn_shield.setText(f"🛡️ {count}")

    def navigate_to_url(self):
        text = self.url_bar.text().strip()
        if not text:
            return

        if not text.startswith("http://") and not text.startswith("https://"):
            # Se tiver formato de domínio (ex: youtube.com ou site.org)
            if "." in text and " " not in text:
                url = QUrl("https://" + text)
            else:
                # Caso contrário, realiza pesquisa segura no DuckDuckGo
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

    def show_shield_menu(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Painel de Proteção NT-Shield")
        dialog.setFixedWidth(320)
        dialog.setStyleSheet("""
            QDialog {
                background-color: #1a1d26;
                color: #ffffff;
            }
            QLabel {
                color: #e2e8f0;
                font-size: 13px;
            }
            QPushButton {
                background-color: #6366f1;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #4f46e5;
            }
        """)

        layout = QVBoxLayout(dialog)
        title = QLabel(f"<h2>🛡️ NT-Shield Ativo</h2>")
        stats = QLabel(f"<b>Total Bloqueado:</b> {self.shield_interceptor.blocked_count} anúncios e rastreadores")
        popups = QLabel("<b>Bloqueador de Pop-ups:</b> 100% Ativo")
        ram = QLabel("<b>Consumo de RAM:</b> Otimizado (Sem Crypto)")

        btn_close = QPushButton("Entendido")
        btn_close.clicked.connect(dialog.accept)

        layout.addWidget(title)
        layout.addWidget(stats)
        layout.addWidget(popups)
        layout.addWidget(ram)
        layout.addSpacing(10)
        layout.addWidget(btn_close)

        dialog.exec()

    def show_browser_menu(self):
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #1a1d26;
                color: #f1f5f9;
                border: 1px solid #2d3345;
                padding: 6px;
            }
            QMenu::item {
                padding: 6px 20px;
                border-radius: 4px;
            }
            QMenu::item:selected {
                background-color: #6366f1;
            }
        """)

        action_new = menu.addAction("➕ Nova Aba (Ctrl+T)")
        action_new.triggered.connect(lambda: self.add_new_tab())

        action_clear = menu.addAction("🧹 Limpar Cache de Memória")
        action_clear.triggered.connect(self.clear_cache)

        menu.addSeparator()

        action_about = menu.addAction("ℹ️ Sobre o NT-Browser")
        action_about.triggered.connect(self.show_about)

        menu.exec(self.btn_menu.mapToGlobal(self.btn_menu.rect().bottomRight()))

    def clear_cache(self):
        self.profile.clearHttpCache()
        QMessageBox.information(self, "Cache Limpo", "O cache de navegação e memória foi limpo com sucesso!")

    def show_about(self):
        QMessageBox.about(
            self,
            "Sobre o NT-Browser",
            "<h3>NT-Browser v1.0.0</h3>"
            "<p>Navegador moderno, ultra-leve e focado em privacidade.</p>"
            "<p><b>Recursos:</b></p>"
            "<ul>"
            "<li>Bloqueio nativo de anúncios e pop-ups integrado</li>"
            "<li>Consumo de RAM reduzido (zero bloat, zero crypto)</li>"
            "<li>Motor de renderização veloz</li>"
            "</ul>"
            "<p>Projeto desenvolvido por <a href='https://github.com/NataNpg'>NataNpg</a>.</p>"
        )
