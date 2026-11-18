import os
import re
from urllib.parse import urlparse
from PyQt6.QtCore import QObject, pyqtSignal

# Lista robusta inicial de domínios conhecidos de anúncios, rastreadores e pop-ups
DEFAULT_BLOCKED_DOMAINS = {
    # Redes de Anúncios e Pop-ups
    "doubleclick.net", "googlesyndication.com", "adservice.google.com",
    "googleadservices.com", "pagead2.googlesyndication.com",
    "popads.net", "popcash.net", "propellerads.com", "adsterra.com",
    "exoclick.com", "trafficjunky.com", "adnxs.com", "criteo.com",
    "criteo.net", "taboola.com", "outbrain.com", "mgid.com",
    "zergnet.com", "revcontent.com", "adroll.com", "rubiconproject.com",
    "pubmatic.com", "openx.net", "casalemedia.com", "bidswitch.net",
    "smartadserver.com", "amazon-adsystem.com", "serving-sys.com",
    "adblade.com", "zedo.com", "yieldmo.com", "sovrn.com",
    "infolinks.com", "chitika.net", "clicksor.com", "media.net",
    "adcolony.com", "unityads.unity3d.com", "vungle.com", "applovin.com",
    "ironsrc.com", "chartboost.com", "admob.com",

    # Rastreadores e Telemetria
    "google-analytics.com", "ssl.google-analytics.com", "hotjar.com",
    "mouseflow.com", "crazyegg.com", "scorecardresearch.com",
    "quantserve.com", "quantcount.com", "segment.io", "segment.com",
    "mixpanel.com", "amplitude.com", "branch.io", "appsflyer.com",
    "adjust.com", "newrelic.com", "datadoghq.com", "optimizely.com",
    "statcounter.com", "histats.com", "gemius.pl", "chartbeat.com",

    # Popunders e Redirecionamentos Maliciosos
    "yllix.com", "adbuffs.com", "hilltopads.net", "adcash.com",
    "clickadu.com", "ad-maven.com", "evadav.com", "rollerads.com",
    "clickaine.com", "trafficstars.com", "plugrush.com"
}

# Padrões específicos de URLs de anúncios e rastreadores (sem falsos positivos em links legítimos)
AD_URL_PATTERNS = [
    re.compile(r"/(pagead|popunder|adserver|addelivery|adservice|ad_placement)/", re.IGNORECASE),
    re.compile(r"/advert(ising|isement)/", re.IGNORECASE),
    re.compile(r"google_ads_", re.IGNORECASE),
    re.compile(r"[?&](ad_unit|ad_type|ad_client)=", re.IGNORECASE),
]

def is_ad_request(url: str, is_main_document: bool = False) -> bool:
    """Verifica se uma URL pertence a uma rede de anúncios, rastreadores ou pop-ups."""
    if not url:
        return False
    try:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()

        # NUNCA bloquear requisições vitais de streaming de vídeo e áudio (YouTube Live, Google Video, rádios)
        if (
            "googlevideo.com" in host or
            "ytimg.com" in host or
            "youtube.com" in host and ("/videoplayback" in url or "/live_chat" in url or "manifest" in url) or
            "zeno.fm" in host or "icecast" in host or "shoutcast" in host or "stream" in host
        ):
            return False

        # Verifica domínios explicitamente bloqueados
        for domain in DEFAULT_BLOCKED_DOMAINS:
            if host == domain or host.endswith("." + domain):
                return True

        # Se for a navegação da página principal (document), NUNCA bloquear por heurística de regex,
        # para evitar falsos positivos que impeçam o usuário de abrir sites normais com parâmetros.
        if is_main_document:
            return False

        # Para sub-recursos (imagens, scripts, trackers), avalia os padrões
        for pattern in AD_URL_PATTERNS:
            if pattern.search(url):
                return True
    except Exception:
        pass
    return False

def get_cosmetic_filtering_script() -> str:
    """
    Script CSS e JS injetado em toda página web para:
    1. Ocultar blocos de anúncios que sobram visualmente.
    2. Suprimir pop-ups forçados e desarmar scripts de redirecionamento.
    """
    return """
    (function() {
        if (window.__nt_shield_injected) return;
        window.__nt_shield_injected = true;

        // 1. Injeção de CSS para ocultar anúncios visualmente
        const style = document.createElement('style');
        style.type = 'text/css';
        style.innerHTML = `
            .adsbygoogle, [id^="google_ads_"], [id*="-ad-"], [class*="-ad-"],
            .advertisement, .ad-banner, .ad-container, .ad-placement,
            .sponsored-post, [data-ad-client], .ad-wrapper, .ad-box,
            .top-ad, .bottom-ad, .sidebar-ad, #ad-leaderboard,
            .popup-overlay, .modal-ad, [class*="popunder"], [id*="popunder"],
            ytd-ad-slot-renderer, #player-ads, .ytp-ad-module, .ytp-ad-overlay-container {
                display: none !important;
                visibility: hidden !important;
                height: 0 !important;
                min-height: 0 !important;
                pointer-events: none !important;
            }
        `;
        if (document.head) {
            document.head.appendChild(style);
        } else {
            document.addEventListener('DOMContentLoaded', () => {
                if (document.head) document.head.appendChild(style);
            });
        }

        // 2. Proteção contra Pop-ups abusivos e loops de window.open
        const originalOpen = window.open;
        window.open = function(url, target, features) {
            if (!event || (!event.isTrusted && !event.type)) {
                console.warn('[NT-Shield] Pop-up não autorizado bloqueado:', url);
                return null;
            }
            return originalOpen.apply(this, arguments);
        };
    })();
    """

class NTShield(QObject):
    """Gerenciador central de estatísticas e controle do NT-Shield."""
    blocked_count_changed = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.blocked_domains = set(DEFAULT_BLOCKED_DOMAINS)
        self.blocked_count = 0
        self.is_enabled = True
        self.block_popups = True

    def set_enabled(self, enabled: bool):
        self.is_enabled = enabled

    def set_block_popups(self, enabled: bool):
        self.block_popups = enabled

    def increment_blocked(self):
        self.blocked_count += 1
        self.blocked_count_changed.emit(self.blocked_count)

# Instância Singleton global para o NT-Shield
_shield_instance = None

def get_nt_shield() -> NTShield:
    global _shield_instance
    if _shield_instance is None:
        _shield_instance = NTShield()
    return _shield_instance
