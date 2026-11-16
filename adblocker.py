import os
import re
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWebEngineCore import QWebEngineUrlRequestInterceptor, QWebEngineUrlRequestInfo, QWebEngineScript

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

# Padrões comuns de URLs de anúncios
AD_URL_PATTERNS = [
    re.compile(r"/(ads|ad|banner|banners|popunder|popup)/", re.IGNORECASE),
    re.compile(r"[?&](utm_source|ad_id|ad_unit|ad_type)=", re.IGNORECASE),
    re.compile(r"/advert(ising|s|isement)?/", re.IGNORECASE),
    re.compile(r"/sponsored/", re.IGNORECASE),
    re.compile(r"google_ads_", re.IGNORECASE),
]

class NTShieldInterceptor(QWebEngineUrlRequestInterceptor):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.blocked_domains = set(DEFAULT_BLOCKED_DOMAINS)
        self.blocked_count = 0
        self.is_enabled = True
        self.block_popups = True
        self.stats_listener = None

    def set_stats_listener(self, callback):
        self.stats_listener = callback

    def set_enabled(self, enabled: bool):
        self.is_enabled = enabled

    def set_block_popups(self, enabled: bool):
        self.block_popups = enabled

    def interceptRequest(self, info: QWebEngineUrlRequestInfo):
        if not self.is_enabled:
            return

        url = info.requestUrl().toString()
        host = info.requestUrl().host().lower()

        # Verifica correspondência de domínio
        blocked = False

        # Verifica domínio exato ou subdomínio
        for domain in self.blocked_domains:
            if host == domain or host.endswith("." + domain):
                blocked = True
                break

        # Se não bateu no domínio, verifica padrões de URL para scripts/iframes
        if not blocked:
            res_type = info.resourceType()
            # Foco em scripts, subframes e imagens que sejam claramente anúncios
            if res_type in (
                QWebEngineUrlRequestInfo.ResourceType.ResourceTypeScript,
                QWebEngineUrlRequestInfo.ResourceType.ResourceTypeSubFrame,
                QWebEngineUrlRequestInfo.ResourceType.ResourceTypeImage,
                QWebEngineUrlRequestInfo.ResourceType.ResourceTypePing
            ):
                for pattern in AD_URL_PATTERNS:
                    if pattern.search(url):
                        blocked = True
                        break

        if blocked:
            info.block(True)
            self.blocked_count += 1
            if self.stats_listener:
                self.stats_listener(self.blocked_count)


def get_cosmetic_filtering_script() -> QWebEngineScript:
    """
    Script injetado em toda página web para:
    1. Ocultar blocos de anúncios que sobram visualmente.
    2. Suprimir pop-ups forçados e desarmar scripts de redirecionamento.
    """
    script = QWebEngineScript()
    script.setName("NTShieldCosmeticFilter")
    script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentReady)
    script.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
    script.setRunsOnSubFrames(True)

    js_code = """
    (function() {
        // 1. Injeção de CSS para ocultar anúncios visualmente
        const style = document.createElement('style');
        style.type = 'text/css';
        style.innerHTML = `
            .adsbygoogle, [id^="google_ads_"], [id*="-ad-"], [class*="-ad-"],
            .advertisement, .ad-banner, .ad-container, .ad-placement,
            .sponsored-post, [data-ad-client], .ad-wrapper, .ad-box,
            .top-ad, .bottom-ad, .sidebar-ad, #ad-leaderboard,
            .popup-overlay, .modal-ad, [class*="popunder"], [id*="popunder"] {
                display: none !important;
                visibility: hidden !important;
                height: 0 !important;
                min-height: 0 !important;
                pointer-events: none !important;
            }
        `;
        if (document.head) {
            document.head.appendChild(style);
        }

        // 2. Proteção contra Pop-ups abusivos e loops de window.open
        const originalOpen = window.open;
        window.open = function(url, target, features) {
            // Se chamado sem clique legítimo ou se parecer popup não solicitado
            if (!event || (!event.isTrusted && !event.type)) {
                console.warn('[NT-Shield] Pop-up bloqueado automaticamente:', url);
                return null;
            }
            return originalOpen.apply(this, arguments);
        };
    })();
    """
    script.setSourceCode(js_code)
    return script
