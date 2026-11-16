import os
import urllib.parse
from PyQt6.QtCore import QObject, pyqtSignal, QUrl, QByteArray
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtNetwork import QNetworkAccessManager, QNetworkRequest, QNetworkReply

CACHE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "favicons_cache")

class FaviconService(QObject):
    """
    Serviço assíncrono para buscar ícones reais (favicons) de sites da Internet
    e armazená-los em cache localmente, garantindo o visual autêntico do Brave.
    """
    favicon_loaded = pyqtSignal(str, QIcon) # domain, QIcon

    def __init__(self, parent=None):
        super().__init__(parent)
        self.nam = QNetworkAccessManager(self)
        self.nam.finished.connect(self._on_reply_finished)
        self.pending_requests = {} # QNetworkReply -> domain
        self.memory_cache = {}

        if not os.path.exists(CACHE_DIR):
            os.makedirs(CACHE_DIR, exist_ok=True)

    @staticmethod
    def extract_domain(url_str: str) -> str:
        """Extrai o domínio simplificado a partir de uma URL (com ou sem esquema http/https)."""
        if not url_str:
            return ""
        try:
            target = url_str.strip()
            if "://" not in target:
                target = "http://" + target
            parsed = urllib.parse.urlparse(target)
            domain = parsed.netloc.lower()
            if ":" in domain:
                domain = domain.split(":")[0]
            return domain
        except Exception:
            return ""

    def get_favicon(self, url_str: str) -> QIcon:
        """
        Retorna o QIcon correspondente ao site.
        Se já estiver em cache, retorna imediatamente.
        Caso contrário, inicia o download assíncrono na internet e retorna um ícone padrão temporário.
        """
        domain = self.extract_domain(url_str)
        if not domain:
            return QIcon()

        # 1. Verifica cache em memória
        if domain in self.memory_cache:
            return self.memory_cache[domain]

        # 2. Verifica cache em disco
        cache_path = os.path.join(CACHE_DIR, f"{domain}.png")
        if os.path.exists(cache_path):
            pix = QPixmap(cache_path)
            if not pix.isNull():
                icon = QIcon(pix)
                self.memory_cache[domain] = icon
                return icon

        # 3. Dispara busca assíncrona na internet (Google Favicons API / DuckDuckGo)
        self.fetch_from_web(domain)
        return QIcon()

    def fetch_from_web(self, domain: str):
        """Busca o favicon oficial da internet usando o serviço de favicons de alta resolução."""
        if not domain or domain in self.memory_cache:
            return

        # Evita downloads duplicados simultâneos para o mesmo domínio
        if domain in self.pending_requests.values():
            return

        # URL de alta resolução para favicons (32x32)
        favicon_url = f"https://www.google.com/s2/favicons?domain={domain}&sz=32"
        req = QNetworkRequest(QUrl(favicon_url))
        req.setAttribute(QNetworkRequest.Attribute.RedirectPolicyAttribute, True)
        req.setRawHeader(b"User-Agent", b"Mozilla/5.0 (Windows NT 10.0; Win64; x64) NT-Browser/2.0")

        reply = self.nam.get(req)
        self.pending_requests[reply] = domain

    def _on_reply_finished(self, reply: QNetworkReply):
        domain = self.pending_requests.pop(reply, None)
        if not domain:
            reply.deleteLater()
            return

        if reply.error() == QNetworkReply.NetworkError.NoError:
            data = reply.readAll()
            if not data.isEmpty():
                pix = QPixmap()
                if pix.loadFromData(data):
                    # Salva no disco para acessos instantâneos futuros
                    cache_path = os.path.join(CACHE_DIR, f"{domain}.png")
                    try:
                        pix.save(cache_path, "PNG")
                    except Exception:
                        pass

                    icon = QIcon(pix)
                    self.memory_cache[domain] = icon
                    self.favicon_loaded.emit(domain, icon)

        reply.deleteLater()

    def save_tab_icon(self, url_str: str, icon: QIcon):
        """Salva um ícone capturado diretamente pela aba navegada."""
        domain = self.extract_domain(url_str)
        if not domain or icon.isNull():
            return

        pix = icon.pixmap(32, 32)
        if not pix.isNull():
            self.memory_cache[domain] = icon
            cache_path = os.path.join(CACHE_DIR, f"{domain}.png")
            try:
                pix.save(cache_path, "PNG")
            except Exception:
                pass
            self.favicon_loaded.emit(domain, icon)

# Instância global singleton do serviço
_global_service = None

def get_favicon_service() -> FaviconService:
    global _global_service
    if _global_service is None:
        _global_service = FaviconService()
    return _global_service
