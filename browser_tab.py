from PyQt6.QtCore import pyqtSignal, QUrl
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineSettings

class NTWebPage(QWebEnginePage):
    # Sinal emitido quando a página solicita abrir uma nova aba/janela
    new_tab_requested = pyqtSignal(QUrl)

    def __init__(self, profile, parent=None):
        super().__init__(profile, parent)

    def createWindow(self, window_type):
        """
        Intercepta janelas pop-up e abas extras geradas por links (_blank) ou scripts.
        Em vez de criar uma janela solta, emite o sinal para abrir em uma aba organizada.
        """
        # Cria uma página temporária para capturar a URL solicitada
        temp_page = NTWebPage(self.profile(), self)
        temp_page.urlChanged.connect(self._on_popup_url_captured)
        return temp_page

    def _on_popup_url_captured(self, url: QUrl):
        sender = self.sender()
        if sender:
            sender.deleteLater()
        if url.isValid() and not url.isEmpty():
            self.new_tab_requested.emit(url)


class BrowserTab(QWebEngineView):
    def __init__(self, profile: QWebEngineProfile, parent=None):
        super().__init__(parent)
        self.custom_page = NTWebPage(profile, self)
        self.setPage(self.custom_page)

        # Otimizações de desempenho e privacidade
        settings = self.settings()
        settings.setAttribute(QWebEngineSettings.WebAttribute.JavascriptCanOpenWindows, False) # Evita spam de pop-ups
        settings.setAttribute(QWebEngineSettings.WebAttribute.ScrollAnimatorEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.FullScreenSupportEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalStorageEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.DnsPrefetchEnabled, True)

        # Repassa o sinal para a janela principal
        self.custom_page.new_tab_requested.connect(self.on_new_tab_requested)

    new_tab_requested = pyqtSignal(QUrl)

    def on_new_tab_requested(self, url: QUrl):
        self.new_tab_requested.emit(url)

    def freeze_tab(self):
        """
        Otimização de RAM: Congela execução pesada quando a aba fica inativa por muito tempo.
        """
        self.page().runJavaScript("if (window.stop) { window.stop(); }")
