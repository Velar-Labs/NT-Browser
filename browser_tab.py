import os
from PyQt6.QtCore import pyqtSignal, QUrl, Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QSplitter,
    QPushButton, QLabel, QFrame
)
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineSettings

class NTWebPage(QWebEnginePage):
    new_tab_requested = pyqtSignal(QUrl)

    def __init__(self, profile, parent=None):
        super().__init__(profile, parent)

    def createWindow(self, window_type):
        """Redireciona pop-ups e links externos para novas abas limpas."""
        temp_page = NTWebPage(self.profile(), self)
        temp_page.urlChanged.connect(self._on_popup_url_captured)
        return temp_page

    def _on_popup_url_captured(self, url: QUrl):
        sender = self.sender()
        if sender:
            sender.deleteLater()
        if url.isValid() and not url.isEmpty():
            self.new_tab_requested.emit(url)


class SingleWebView(QWebEngineView):
    focused = pyqtSignal(object)
    new_tab_requested = pyqtSignal(QUrl)

    def __init__(self, profile: QWebEngineProfile, parent=None):
        super().__init__(parent)
        self.custom_page = NTWebPage(profile, self)
        self.setPage(self.custom_page)

        # Configurações de privacidade, áudio e velocidade
        s = self.settings()
        s.setAttribute(QWebEngineSettings.WebAttribute.JavascriptCanOpenWindows, False)
        s.setAttribute(QWebEngineSettings.WebAttribute.ScrollAnimatorEnabled, True)
        s.setAttribute(QWebEngineSettings.WebAttribute.FullScreenSupportEnabled, True)
        s.setAttribute(QWebEngineSettings.WebAttribute.LocalStorageEnabled, True)
        s.setAttribute(QWebEngineSettings.WebAttribute.DnsPrefetchEnabled, True)
        s.setAttribute(QWebEngineSettings.WebAttribute.PlaybackRequiresUserGesture, False)

        self.custom_page.new_tab_requested.connect(self.new_tab_requested.emit)
        self.loadFinished.connect(self._on_load_finished)

    def _on_load_finished(self, ok: bool):
        if ok:
            # Calibra o áudio de vídeos do YouTube e players HTML5 para manter headroom natural e eliminar distorção
            js = """
            (function() {
                const MAX_HEADROOM = 0.90;
                function checkAndCalibrate() {
                    document.querySelectorAll('video, audio').forEach(function(el) {
                        if (el.volume > MAX_HEADROOM) {
                            el._ntVolAdjust = true;
                            el.volume = MAX_HEADROOM;
                            el._ntVolAdjust = false;
                        }
                    });
                }
                checkAndCalibrate();
                ['play', 'playing', 'loadedmetadata', 'volumechange'].forEach(function(evt) {
                    document.addEventListener(evt, function(e) {
                        var target = e.target;
                        if (target && (target.tagName === 'VIDEO' || target.tagName === 'AUDIO')) {
                            if (!target._ntVolAdjust && target.volume > MAX_HEADROOM) {
                                target._ntVolAdjust = true;
                                target.volume = MAX_HEADROOM;
                                target._ntVolAdjust = false;
                            }
                        }
                    }, true);
                });
                setInterval(checkAndCalibrate, 1500);
            })();
            """
            self.page().runJavaScript(js)

    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        self.focused.emit(self)


class BrowserTab(QWidget):
    """
    Representa uma aba do navegador.
    Suporta:
    1. Aba normal (1 página).
    2. Aba dividida / Split View (duas páginas lado a lado na mesma aba).
    3. Sinal de ícone da página para exibir favicon autêntico.
    """
    urlChanged = pyqtSignal(QUrl)
    titleChanged = pyqtSignal(str)
    loadProgress = pyqtSignal(int)
    new_tab_requested = pyqtSignal(QUrl)
    iconChanged = pyqtSignal(QIcon)

    def __init__(self, profile: QWebEngineProfile, new_tab_url: QUrl, parent=None):
        super().__init__(parent)
        self.profile = profile
        self.new_tab_url = new_tab_url
        self.is_split = False

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(0)

        # Barra superior do Split View (aparece apenas quando a aba está dividida)
        self.split_bar = QFrame(self)
        self.split_bar.setFixedHeight(28)
        self.split_bar.setStyleSheet("background-color: #2b0e16; border-bottom: 1px solid #3d141e;")
        split_layout = QHBoxLayout(self.split_bar)
        split_layout.setContentsMargins(8, 2, 8, 2)
        
        self.split_label = QLabel("◫ Visualização Dividida (2 páginas nesta mesma aba)")
        self.split_label.setStyleSheet("color: #cbd5e1; font-size: 11px; font-weight: 500;")
        split_layout.addWidget(self.split_label)
        split_layout.addStretch()

        self.btn_close_split = QPushButton("✕ Fechar Divisão")
        self.btn_close_split.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #ef4444;
                border: none;
                font-size: 11px;
                padding: 2px 6px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: rgba(239, 68, 68, 0.15);
            }
        """)
        self.btn_close_split.clicked.connect(self.close_split)
        split_layout.addWidget(self.btn_close_split)
        self.split_bar.hide()
        self.layout.addWidget(self.split_bar)

        # Divisor horizontal para suportar duas páginas lado a lado
        self.splitter = QSplitter(Qt.Orientation.Horizontal, self)
        self.splitter.setHandleWidth(3)
        self.splitter.setStyleSheet("QSplitter::handle { background-color: #38121b; }")
        self.layout.addWidget(self.splitter)

        # Página Principal (Lado Esquerdo)
        self.primary_view = SingleWebView(self.profile, self)
        self.splitter.addWidget(self.primary_view)

        # Página Secundária (Lado Direito - criada quando split for acionado)
        self.secondary_view = None
        self.active_view = self.primary_view

        # Conecta sinais da página principal
        self._connect_view_signals(self.primary_view)

    def _connect_view_signals(self, view: SingleWebView):
        view.urlChanged.connect(self._on_sub_url_changed)
        view.titleChanged.connect(self._on_sub_title_changed)
        view.loadProgress.connect(self._on_sub_load_progress)
        view.iconChanged.connect(self._on_sub_icon_changed)
        view.new_tab_requested.connect(self.new_tab_requested.emit)
        view.focused.connect(self._on_view_focused)

    def _on_view_focused(self, view):
        self.active_view = view
        self.urlChanged.emit(view.url())
        self.iconChanged.emit(view.icon())

    def _on_sub_url_changed(self, url: QUrl):
        if self.sender() == self.active_view:
            self.urlChanged.emit(url)

    def _on_sub_icon_changed(self, icon: QIcon):
        if self.sender() == self.active_view:
            self.iconChanged.emit(icon)

    def _on_sub_title_changed(self, title: str):
        if self.sender() == self.primary_view or not self.is_split:
            self.titleChanged.emit(title)
        elif self.is_split:
            self.titleChanged.emit(f"◫ {title[:12]}...")

    def _on_sub_load_progress(self, progress: int):
        if self.sender() == self.active_view:
            self.loadProgress.emit(progress)

    def icon(self) -> QIcon:
        return self.active_view.icon()

    def toggle_split(self):
        """Ativa ou desativa a divisão da mesma aba em duas telas lado a lado."""
        if not self.is_split:
            self.open_split()
        else:
            self.close_split()

    def open_split(self, second_url: QUrl = None):
        """Divide a aba atual ao meio, permitindo navegar em dois sites ao mesmo tempo."""
        if self.is_split:
            return

        if second_url is None:
            second_url = self.new_tab_url

        self.secondary_view = SingleWebView(self.profile, self)
        self._connect_view_signals(self.secondary_view)
        self.splitter.addWidget(self.secondary_view)
        self.secondary_view.setUrl(second_url)

        total_width = self.width() if self.width() > 100 else 1000
        self.splitter.setSizes([total_width // 2, total_width // 2])

        self.is_split = True
        self.split_bar.show()
        self.active_view = self.secondary_view
        self.urlChanged.emit(self.secondary_view.url())

    def close_split(self):
        """Fecha a tela secundária e retorna para a tela cheia da aba."""
        if not self.is_split or not self.secondary_view:
            return

        self.secondary_view.hide()
        self.splitter.widget(1).deleteLater()
        self.secondary_view = None
        self.is_split = False
        self.split_bar.hide()
        self.active_view = self.primary_view
        self.urlChanged.emit(self.primary_view.url())
        self.titleChanged.emit(self.primary_view.title())

    # Métodos delegados para o active_view
    def url(self) -> QUrl:
        return self.active_view.url()

    def title(self) -> str:
        return self.active_view.title()

    def setUrl(self, qurl: QUrl):
        self.active_view.setUrl(qurl)

    def back(self):
        self.active_view.back()

    def forward(self):
        self.active_view.forward()

    def reload(self):
        self.active_view.reload()

    def page(self):
        return self.active_view.page()

    def freeze_inactive(self):
        """Otimização de RAM: Congela vídeos mudos e descarrega scripts em segundo plano."""
        js = """
        (function() {
            document.querySelectorAll('video').forEach(v => {
                if (!v.paused && v.muted) {
                    v.pause();
                }
            });
        })();
        """
        self.primary_view.page().runJavaScript(js)
        if self.secondary_view:
            self.secondary_view.page().runJavaScript(js)
