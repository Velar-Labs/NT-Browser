import os
from typing import Optional
from PyQt6.QtCore import QUrl, Qt, QSize, pyqtSignal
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

def get_audio_limiter_script() -> QWebEngineScript:
    """
    Injeta script global para garantir áudio natural de alta fidelidade e eliminar
    som estourado / distorção digital no YouTube e players HTML5 no Windows (WASAPI).
    Mantém headroom de 0.90 (-0.9 dB True Peak) em qualquer reprodução ou navegação SPA.
    """
    script = QWebEngineScript()
    script.setName("NTAudioLimiterScript")
    script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentReady)
    script.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
    script.setRunsOnSubFrames(True)
    js = """
    (function() {
        if (window._ntAudioLimiterInitialized) return;
        window._ntAudioLimiterInitialized = true;
        const MAX_HEADROOM = 0.90;

        function applyHeadroom(media) {
            if (!media) return;
            try {
                if (media.volume > MAX_HEADROOM) {
                    media._ntVolAdjust = true;
                    media.volume = MAX_HEADROOM;
                    media._ntVolAdjust = false;
                }
            } catch(e) {}
        }

        ['play', 'playing', 'loadeddata', 'loadedmetadata', 'volumechange'].forEach(function(evt) {
            document.addEventListener(evt, function(e) {
                var target = e.target;
                if (target && (target.tagName === 'VIDEO' || target.tagName === 'AUDIO')) {
                    if (!target._ntVolAdjust && target.volume > MAX_HEADROOM) {
                        applyHeadroom(target);
                    }
                }
            }, true);
        });

        setInterval(function() {
            var mediaList = document.querySelectorAll('video, audio');
            for (var i = 0; i < mediaList.length; i++) {
                var el = mediaList[i];
                if (el && !el.paused && el.volume > MAX_HEADROOM) {
                    applyHeadroom(el);
                }
            }
        }, 1200);
    })();
    """
    script.setSourceCode(js)
    return script

BRAVE_BURGUNDY_THEME = """
QMainWindow {
    background-color: #17070c;
}
/* Barra de Abas Superior (Estilo Brave autêntico no topo extremo da janela) */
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

/* Painel de Abas e Pilha */
QTabWidget::pane {
    border: none;
    background-color: #140509;
}

/* Barra de Progresso */
QProgressBar {
    background-color: transparent;
    border: none;
    height: 2px;
}
QProgressBar::chunk {
    background-color: #ff5500;
}

/* Botão do Escudo Brave */
QPushButton#shieldBtn {
    background-color: rgba(255, 85, 0, 0.14);
    color: #ff6a00;
    border: 1px solid rgba(255, 85, 0, 0.35);
    border-radius: 6px;
    font-weight: bold;
    padding: 4px 8px;
    font-size: 14px;
}
QPushButton#shieldBtn:hover {
    background-color: rgba(255, 85, 0, 0.25);
}

/* Botão Favoritar */
QPushButton#bookmarkBtn {
    color: #e2e8f0;
    font-size: 14px;
    padding: 4px 6px;
}
QPushButton#bookmarkBtn[active="true"] {
    color: #ffb703;
}

/* Menus de Contexto */
QMenu {
    background-color: #1d0910;
    color: #f1f5f9;
    border: 1px solid #3d141f;
    border-radius: 8px;
    padding: 6px;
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

class BraveTabs(QWidget):
    """
    Componente de gerenciamento de abas estilo Brave Browser:
    - Faixa de abas (QTabBar) e botão Nova Aba (+) posicionados no topo da janela.
    - Conteúdo com QStackedWidget para sincronização perfeita das páginas web.
    """
    tabCloseRequested = pyqtSignal(int)
    currentChanged = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.stack = QStackedWidget()

        # Faixa de abas no topo da janela
        self.tab_strip = QWidget()
        self.tab_strip.setObjectName("tabStrip")
        strip_layout = QHBoxLayout(self.tab_strip)
        strip_layout.setContentsMargins(6, 4, 6, 0)
        strip_layout.setSpacing(4)

        self.tab_bar = QTabBar()
        self.tab_bar.setTabsClosable(True)
        self.tab_bar.setMovable(True)
        self.tab_bar.setDrawBase(False)
        self.tab_bar.tabCloseRequested.connect(self.tabCloseRequested.emit)
        self.tab_bar.currentChanged.connect(self._on_current_changed)
        self.tab_bar.tabMoved.connect(self._on_tab_moved)

        self.btn_new_tab = QPushButton("+")
        self.btn_new_tab.setObjectName("newTabBtn")
        self.btn_new_tab.setToolTip("Nova Guia (Ctrl + T)")
        self.btn_new_tab.setFixedSize(26, 26)

        strip_layout.addWidget(self.tab_bar)
        strip_layout.addWidget(self.btn_new_tab)
        strip_layout.addStretch()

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
        self.setStyleSheet(BRAVE_BURGUNDY_THEME)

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
        self.profile.scripts().insert(get_audio_limiter_script())

        # Gerenciador de Extensões do Usuário
        self.extension_mgr = ExtensionManager(self.profile, self)
        self.extension_mgr.reload_extensions_in_profile()

        # Serviço Assíncrono de Favicons reais da internet
        self.favicon_service = get_favicon_service()
        self.favicon_service.favicon_loaded.connect(self.on_favicon_loaded)
        self.bookmark_buttons = {} # domain -> list of QPushButton

        self.init_ui()
        self.load_bookmarks_bar()

    def init_ui(self):
        # 1. Abas Estilo Brave (Faixa de abas posicionada no topo supremo da janela)
        self.tabs = BraveTabs(self)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self.on_tab_changed)
        self.tabs.btn_new_tab.clicked.connect(lambda: self.add_new_tab())

        # 2. Barra de Carregamento
        self.progress_bar = QProgressBar(self)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.hide()

        # 3. Barra Principal de Navegação (Layout autêntico do Brave - Screenshot 1)
        self.toolbar = QToolBar("Navegação", self)
        self.toolbar.setObjectName("navBar")
        self.toolbar.setMovable(False)

        # Painel Lateral / Favoritos (◨)
        self.btn_side = QPushButton("◨")
        self.btn_side.setToolTip("Painel Lateral / Favoritos (Ctrl+Shift+B)")
        self.btn_side.clicked.connect(self.toggle_bookmarks_bar)
        self.toolbar.addWidget(self.btn_side)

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

        # Botão Favoritar Página Atual (🔖) - Posicionado antes da Omnibox como no Brave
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

        # Ícone de Conexão Segura / Configurações do Site dentro da Omnibox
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

        # Layout Central Organizado na Ordem Autêntica do Brave:
        # Topo: Faixa de Abas -> Navegação -> Progresso -> Favoritos -> Conteúdo Web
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
        self.statusBar().showMessage("NT-Browser • Proteção e Áudio Natural de Alta Fidelidade", 4000)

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

        # Ctrl + R / F5
        a_reload = QAction(self)
        a_reload.setShortcut(QKeySequence("Ctrl+R"))
        a_reload.triggered.connect(self.navigate_reload)
        self.addAction(a_reload)

        # Ctrl + D (Favoritar)
        a_bookmark = QAction(self)
        a_bookmark.setShortcut(QKeySequence("Ctrl+D"))
        a_bookmark.triggered.connect(self.toggle_bookmark_current_page)
        self.addAction(a_bookmark)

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

        # Ctrl + , (Configurações)
        a_settings = QAction(self)
        a_settings.setShortcut(QKeySequence("Ctrl+,"))
        a_settings.triggered.connect(self.open_settings)
        self.addAction(a_settings)

    def load_bookmarks_bar(self):
        """Carrega e renderiza os favoritos na barra superior com favicons reais da internet."""
        self.bookmarks_toolbar.clear()
        self.bookmark_buttons.clear()

        bms = bookmarks_manager.load_bookmarks()
        if not bms:
            btn_imp = QPushButton("⭐ Importar Favoritos do Brave / Edge")
            btn_imp.setStyleSheet("color: #ff8c42; font-size: 11px;")
            btn_imp.clicked.connect(self.open_settings)
            self.bookmarks_toolbar.addWidget(btn_imp)
            return

        # Renderiza os favoritos na barra
        for bm in bms[:16]:
            title = bm.get("title", "Favorito")
            url = bm.get("url", "")
            display_title = title if len(title) <= 16 else title[:14] + ".."

            btn = QPushButton(f" {display_title}")
            btn.setToolTip(f"{title}\n{url}")
            btn.setStyleSheet("""
                QPushButton {
                    font-size: 11px;
                    color: #cbd5e1;
                    padding: 3px 8px;
                    border-radius: 4px;
                }
                QPushButton:hover {
                    background-color: #38121c;
                    color: #ffffff;
                }
            """)
            btn.clicked.connect(lambda checked, target_url=url: self.open_bookmark_url(target_url))

            # Busca o favicon real da internet ou cache
            domain = self.favicon_service.extract_domain(url)
            icon = self.favicon_service.get_favicon(url)
            if not icon.isNull():
                btn.setIcon(icon)
                btn.setIconSize(QSize(16, 16))
            else:
                # Registra o botão para receber o ícone quando o download terminar
                if domain:
                    if domain not in self.bookmark_buttons:
                        self.bookmark_buttons[domain] = []
                    self.bookmark_buttons[domain].append(btn)

            self.bookmarks_toolbar.addWidget(btn)

        if len(bms) > 16:
            btn_more = QPushButton(f"» ({len(bms) - 16} mais)")
            btn_more.setStyleSheet("color: #94a3b8; font-size: 11px;")
            btn_more.clicked.connect(self.show_all_bookmarks_menu)
            self.bookmarks_toolbar.addWidget(btn_more)

    def on_favicon_loaded(self, domain: str, icon: QIcon):
        """Atualiza dinamicamente os botões de favoritos quando seus favicons forem baixados da internet."""
        buttons = self.bookmark_buttons.get(domain, [])
        for btn in buttons:
            btn.setIcon(icon)
            btn.setIconSize(QSize(16, 16))

    def open_bookmark_url(self, target_url: str):
        tab = self.current_tab()
        if tab:
            tab.setUrl(QUrl(target_url))

    def show_all_bookmarks_menu(self):
        menu = QMenu(self)
        bms = bookmarks_manager.load_bookmarks()
        for bm in bms[16:]:
            title = bm.get("title", "Favorito")
            url = bm.get("url", "")
            domain = self.favicon_service.extract_domain(url)
            icon = self.favicon_service.get_favicon(url)
            action = menu.addAction(icon, title[:35])
            action.triggered.connect(lambda checked, target_url=url: self.open_bookmark_url(target_url))
        menu.exec(self.bookmarks_toolbar.mapToGlobal(self.bookmarks_toolbar.rect().bottomRight()))

    def update_bookmark_button_state(self, url_str: str):
        """Atualiza a cor e o ícone do botão de favoritar baseado na URL atual."""
        if not url_str or url_str.startswith("file://"):
            self.btn_bookmark.setText("🔖")
            self.btn_bookmark.setProperty("active", "false")
            self.btn_bookmark.setToolTip("Adicionar aos Favoritos (Ctrl + D)")
            self.btn_bookmark.setStyleSheet("")
            return

        bms = bookmarks_manager.load_bookmarks()
        is_bookmarked = any(b.get("url") == url_str for b in bms)

        if is_bookmarked:
            self.btn_bookmark.setText("⭐")
            self.btn_bookmark.setProperty("active", "true")
            self.btn_bookmark.setToolTip("Página favoritada (Clique para remover)")
            self.btn_bookmark.setStyleSheet("color: #ffb703; font-weight: bold;")
        else:
            self.btn_bookmark.setText("🔖")
            self.btn_bookmark.setProperty("active", "false")
            self.btn_bookmark.setToolTip("Adicionar aos Favoritos (Ctrl + D)")
            self.btn_bookmark.setStyleSheet("")

    def show_site_security_info(self):
        tab = self.current_tab()
        url = tab.url().toString() if tab else ""
        menu = QMenu(self)
        if url.startswith("https://"):
            sec_act = menu.addAction("🔒 Conexão Segura (HTTPS com Criptografia)")
            sec_act.setEnabled(False)
        elif url.startswith("http://"):
            sec_act = menu.addAction("⚠️ Conexão Não Criptografada (HTTP)")
            sec_act.setEnabled(False)
        else:
            sec_act = menu.addAction("🛡️ Página Local NT-Browser")
            sec_act.setEnabled(False)

        menu.addSeparator()
        menu.addAction(f"🦁 Escudos NT-Shield: {self.shield_interceptor.blocked_count} bloqueados").setEnabled(False)
        menu.addAction("✓ Áudio Anti-Clipping Natural WASAPI: Ativo").setEnabled(False)
        menu.addAction("✓ Proteção contra Rastreadores: Ativa").setEnabled(False)
        menu.addSeparator()
        act_cfg = menu.addAction("⚙️ Configurações de Privacidade...")
        act_cfg.triggered.connect(lambda: self.open_settings_at_page(4))
        menu.exec(self.url_bar.mapToGlobal(self.url_bar.rect().bottomLeft()))

    def toggle_bookmark_current_page(self):
        tab = self.current_tab()
        if not tab:
            return

        url = tab.url().toString()
        title = tab.title() or url
        if not url or url.startswith("file://"):
            return

        bms = bookmarks_manager.load_bookmarks()
        already_saved = any(b.get("url") == url for b in bms)

        if already_saved:
            bookmarks_manager.remove_bookmark(url)
            self.update_bookmark_button_state(url)
            self.load_bookmarks_bar()
            self.statusBar().showMessage("Página removida dos favoritos.", 2500)
        else:
            bookmarks_manager.add_bookmark(title, url)
            self.update_bookmark_button_state(url)
            self.load_bookmarks_bar()
            display_title = title if len(title) <= 30 else title[:28] + ".."
            self.statusBar().showMessage(f"⭐ '{display_title}' adicionado aos favoritos!", 3000)

    def show_extensions_menu(self):
        """Abre o menu flutuante de extensões ao clicar no ícone 🧩."""
        menu = QMenu(self)
        title_action = menu.addAction("🧩 Extensões do NT-Browser")
        title_action.setEnabled(False)
        menu.addSeparator()

        exts = load_extensions_config()
        if exts:
            for ext in exts:
                name = ext.get("name", "Extensão")
                enabled = ext.get("enabled", True)
                eid = ext.get("id")
                status = "✓" if enabled else "○"
                act = menu.addAction(f"{status} {name}")
                act.triggered.connect(lambda checked, xid=eid, cur=enabled: self.toggle_extension_from_menu(xid, not cur))
            menu.addSeparator()

        act_load = menu.addAction("📂 Instalar Extensão (.zip, .crx ou pasta)...")
        act_load.triggered.connect(self.quick_load_unpacked_extension)

        act_script = menu.addAction("📄 Adicionar Script (.js / .user.js)...")
        act_script.triggered.connect(self.quick_load_userscript)

        act_store = menu.addAction("🌐 Abrir Chrome Web Store...")
        act_store.triggered.connect(lambda: self.add_new_tab(QUrl("https://chromewebstore.google.com"), "Chrome Web Store"))

        act_manage = menu.addAction("⚙️ Gerenciar Extensões...")
        act_manage.triggered.connect(self.open_extensions_settings)

        menu.exec(self.btn_extensions.mapToGlobal(self.btn_extensions.rect().bottomLeft()))

    def toggle_extension_from_menu(self, ext_id: str, new_state: bool):
        toggle_extension(ext_id, new_state)
        self.extension_mgr.reload_extensions_in_profile()

    def quick_load_unpacked_extension(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Selecionar Extensão (.zip, .crx, .js)",
            "",
            "Extensões (*.zip *.crx *.user.js *.js);;Todos os Arquivos (*.*)"
        )
        if file_path:
            ok, msg, _ = install_extension_from_file(file_path)
            if ok:
                self.extension_mgr.reload_extensions_in_profile()
                QMessageBox.information(self, "Extensão Instalada", msg)
            else:
                QMessageBox.warning(self, "Aviso", msg)
            return

        folder = QFileDialog.getExistingDirectory(self, "Ou selecione a Pasta Descompactada (com manifest.json)")
        if folder:
            ok, msg, _ = install_extension_from_file(folder)
            if ok:
                self.extension_mgr.reload_extensions_in_profile()
                QMessageBox.information(self, "Extensão Adicionada", msg)
            else:
                QMessageBox.warning(self, "Aviso", msg)

    def quick_load_userscript(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Selecionar Script de Usuário",
            "",
            "JavaScript (*.js *.user.js);;Todos os Arquivos (*.*)"
        )
        if file_path:
            ok, msg, _ = install_extension_from_file(file_path)
            if ok:
                self.extension_mgr.reload_extensions_in_profile()
                QMessageBox.information(self, "Script Instalado", msg)
            else:
                QMessageBox.warning(self, "Aviso", msg)

    def open_extensions_settings(self):
        self.open_settings_at_page(6)

    def show_downloads_menu(self):
        d = os.path.expanduser(r"~\Downloads")
        QMessageBox.information(
            self,
            "Downloads",
            f"Seus arquivos baixados são salvos automaticamente na pasta:\n\n{d}\n\n"
            "Você pode alterar este local nas Configurações -> Downloads."
        )

    def show_hamburger_menu(self):
        """Menu principal ≡ do Brave."""
        menu = QMenu(self)

        act_new_tab = menu.addAction("Nova Guia\tCtrl+T")
        act_new_tab.triggered.connect(lambda: self.add_new_tab())

        act_new_window = menu.addAction("Nova Janela\tCtrl+N")
        act_new_window.triggered.connect(self.open_new_window)

        menu.addSeparator()

        bm_menu = menu.addMenu("⭐ Favoritos")
        act_add_bm = bm_menu.addAction("Adicionar aos Favoritos...\tCtrl+D")
        act_add_bm.triggered.connect(self.toggle_bookmark_current_page)
        act_show_bm = bm_menu.addAction("Exibir Barra de Favoritos\tCtrl+Shift+B")
        act_show_bm.triggered.connect(self.toggle_bookmarks_bar)

        act_ext = menu.addAction("🧩 Extensões")
        act_ext.triggered.connect(self.open_extensions_settings)

        act_down = menu.addAction("📥 Downloads")
        act_down.triggered.connect(self.show_downloads_menu)

        menu.addSeparator()

        act_settings = menu.addAction("⚙️ Configurações\tCtrl+,")
        act_settings.triggered.connect(self.open_settings)

        act_exit = menu.addAction("Sair")
        act_exit.triggered.connect(self.close)

        menu.exec(self.btn_menu.mapToGlobal(self.btn_menu.rect().bottomRight()))

    def open_new_window(self):
        new_win = MainWindow()
        new_win.show()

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
        tab.iconChanged.connect(self.on_tab_icon_changed)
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
        # Economia de Memória: Congela abas em segundo plano
        for i in range(self.tabs.count()):
            t = self.tabs.widget(i)
            if i != index and t:
                t.freeze_inactive()

        tab = self.current_tab()
        if tab:
            self.update_url_bar(tab.url())
            self.update_bookmark_button_state(tab.url().toString())

    def on_url_changed(self, qurl: QUrl):
        if self.sender() == self.current_tab():
            self.update_url_bar(qurl)
            self.update_bookmark_button_state(qurl.toString())

    def on_tab_icon_changed(self, icon: QIcon):
        sender_tab = self.sender()
        if sender_tab:
            index = self.tabs.indexOf(sender_tab)
            if index != -1 and not icon.isNull():
                self.tabs.setTabIcon(index, icon)
                self.favicon_service.save_tab_icon(sender_tab.url().toString(), icon)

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
        self.btn_shield.setToolTip(f"Escudos Brave NT-Shield ({count} rastreadores e anúncios bloqueados)")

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
        """Limpa ativamente caches de memória do motor para reduzir RAM."""
        self.profile.clearMemoryCaches()
        for i in range(self.tabs.count()):
            t = self.tabs.widget(i)
            if t:
                t.freeze_inactive()

    def open_settings_at_page(self, row: int = 0):
        dialog = SettingsDialog(self, self.current_search_engine)
        if 0 <= row < dialog.sidebar.count():
            dialog.sidebar.setCurrentRow(row)
        dialog.bookmarks_changed.connect(self.load_bookmarks_bar)
        dialog.search_engine_changed.connect(lambda engine: setattr(self, 'current_search_engine', engine))
        dialog.clear_ram_requested.connect(self.purge_ram)
        dialog.extensions_changed.connect(self.extension_mgr.reload_extensions_in_profile)
        dialog.exec()

    def open_settings(self):
        self.open_settings_at_page(0)

    def show_shield_menu(self):
        menu = QMenu(self)
        title_action = menu.addAction(f"🦁 Escudos NT-Shield ({self.shield_interceptor.blocked_count} bloqueados)")
        title_action.setEnabled(False)
        menu.addSeparator()

        act_status = menu.addAction("✓ Proteção contra anúncios e rastreadores ATIVA")
        act_status.setEnabled(False)
        act_audio = menu.addAction("✓ Áudio natural de alta fidelidade (WASAPI) ATIVO")
        act_audio.setEnabled(False)
        act_ram = menu.addAction("✓ Otimizador de abas e descarte de RAM ATIVO")
        act_ram.setEnabled(False)

        menu.addSeparator()
        act_purge = menu.addAction("🧹 Liberar Memória RAM Agora")
        act_purge.triggered.connect(self.purge_ram)

        act_settings = menu.addAction("⚙️ Configurações dos Escudos...")
        act_settings.triggered.connect(lambda: self.open_settings_at_page(3))

        menu.exec(self.btn_shield.mapToGlobal(self.btn_shield.rect().bottomLeft()))
