import os
import ctypes
from typing import Optional
from urllib.parse import urlparse

from PyQt6.QtCore import pyqtSignal, QUrl, Qt, QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QSplitter,
    QPushButton, QLabel, QFrame
)

from wv2_setup import init_webview2
init_webview2()

import System.Windows.Forms as WinForms
from Microsoft.Web.WebView2.WinForms import WebView2, CoreWebView2CreationProperties
from Microsoft.Web.WebView2.Core import CoreWebView2WebResourceContext
from System import Uri, Action

from adblocker import is_ad_request, get_cosmetic_filtering_script, get_nt_shield
from favicon_service import get_favicon_service

user32 = ctypes.windll.user32

_shared_env = None
_env_callbacks = []
_env_timer = None

def get_shared_wv2_environment(callback):
    """Cria e compartilha o ambiente CoreWebView2 com AreBrowserExtensionsEnabled = True."""
    global _shared_env, _env_timer
    if _shared_env is not None:
        callback(_shared_env)
        return
    _env_callbacks.append(callback)
    if _env_timer is None:
        import Microsoft.Web.WebView2.Core as Core
        profile_dir = os.path.join(os.environ.get('LOCALAPPDATA', '.'), 'NTBrowser', 'User Data')
        os.makedirs(profile_dir, exist_ok=True)
        options = Core.CoreWebView2EnvironmentOptions()
        options.AreBrowserExtensionsEnabled = True
        options.AdditionalBrowserArguments = (
            "--autoplay-policy=no-user-gesture-required "
            "--enable-gpu-rasterization "
            "--enable-zero-copy "
            "--memory-model=low "
            "--process-per-site "
            "--renderer-process-limit=4 "
            "--enable-features=WebContentsDiscarding,TabDiscarding,HighEfficiencyModeAvailable "
            "--disable-features=IsolateOrigins,site-per-process "
            "--js-flags=--max-old-space-size=256"
        )
        task = Core.CoreWebView2Environment.CreateAsync(None, profile_dir, options)
        def _poll():
            global _shared_env, _env_timer
            if task.IsCompleted:
                if _env_timer:
                    _env_timer.stop()
                    _env_timer = None
                if not task.Exception:
                    _shared_env = task.Result
                cbs = list(_env_callbacks)
                _env_callbacks.clear()
                for cb in cbs:
                    try:
                        cb(_shared_env)
                    except Exception as e:
                        print(f"[WV2] Erro no callback de ambiente: {e}")
        _env_timer = QTimer()
        _env_timer.setInterval(40)
        _env_timer.timeout.connect(_poll)
        _env_timer.start()

GWL_STYLE = -16
WS_CHILD = 0x40000000
WS_VISIBLE = 0x10000000
WS_CLIPCHILDREN = 0x02000000
WS_CLIPSIBLINGS = 0x04000000

class SingleWebView(QWidget):
    urlChanged = pyqtSignal(QUrl)
    titleChanged = pyqtSignal(str)
    loadProgress = pyqtSignal(int)
    iconChanged = pyqtSignal(QIcon)
    new_tab_requested = pyqtSignal(QUrl)
    fullscreen_mode_changed = pyqtSignal(bool)
    focused = pyqtSignal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_title = "Nova Guia"
        self._current_icon = QIcon()
        self._shield = get_nt_shield()
        self._favicon_svc = get_favicon_service()
        self._init_done = False
        self._pending_url = None

        # Cria controle WebView2
        self.wv = WebView2()
        props = CoreWebView2CreationProperties()
        
        # Pasta de dados compartilhada para cookies, cache e sessões
        profile_dir = os.path.join(os.environ.get('LOCALAPPDATA', '.'), 'NTBrowser', 'User Data')
        os.makedirs(profile_dir, exist_ok=True)
        props.UserDataFolder = profile_dir
        
        # Argumentos Chromium para velocidade extrema, fluidez 60fps e mínimo consumo de RAM
        props.AdditionalBrowserArguments = (
            "--autoplay-policy=no-user-gesture-required "
            "--enable-gpu-rasterization "
            "--enable-zero-copy "
            "--memory-model=low "
            "--process-per-site "
            "--renderer-process-limit=4 "
            "--enable-features=WebContentsDiscarding,TabDiscarding,HighEfficiencyModeAvailable "
            "--disable-features=IsolateOrigins,site-per-process "
            "--js-flags=--max-old-space-size=256"
        )
        self.wv.CreationProperties = props
        self.wv.CreateControl()

        # Vincula janela Win32 do WebView2 como filha do QWidget
        container_hwnd = int(self.winId())
        self.wv_hwnd = int(self.wv.Handle.ToInt64())
        user32.SetParent(self.wv_hwnd, container_hwnd)
        user32.SetWindowLongW(self.wv_hwnd, GWL_STYLE, WS_CHILD | WS_VISIBLE | WS_CLIPCHILDREN | WS_CLIPSIBLINGS)

        # Eventos do WebView2
        self.wv.CoreWebView2InitializationCompleted += self._on_core_init
        self.wv.NavigationStarting += self._on_nav_starting
        self.wv.NavigationCompleted += self._on_nav_completed
        self.wv.SourceChanged += self._on_source_changed

        # Inicializa o motor CoreWebView2 assincronamente com ambiente compartilhado (Extensões ativadas)
        get_shared_wv2_environment(lambda env: self.wv.EnsureCoreWebView2Async(env) if env else self.wv.EnsureCoreWebView2Async(None))

    def _on_core_init(self, sender, args):
        if not args.IsSuccess:
            print("[WV2] Falha na inicializacao do CoreWebView2:", args.InitializationException)
            return
        self._init_done = True
        core = self.wv.CoreWebView2
        
        # Configurações do navegador e User-Agent oficial para permitir login no Google/YouTube
        settings = core.Settings
        settings.IsScriptEnabled = True
        settings.AreDefaultScriptDialogsEnabled = True
        settings.IsWebMessageEnabled = True
        settings.AreDevToolsEnabled = True
        settings.IsStatusBarEnabled = False
        settings.AreHostObjectsAllowed = True
        try:
            settings.UserAgent = (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36 Edg/130.0.0.0"
            )
        except Exception:
            pass

        # Injeção do filtro cosmético NT-Shield antes do carregamento do DOM
        cosmetic_js = get_cosmetic_filtering_script()
        core.AddScriptToExecuteOnDocumentCreatedAsync(cosmetic_js)

        # Filtro de rede para bloqueio de anúncios e rastreadores (NT-Shield)
        core.AddWebResourceRequestedFilter("*", CoreWebView2WebResourceContext.All)
        core.WebResourceRequested += self._on_web_resource_requested

        # Título, Favicon e Janelas Novas
        try:
            core.DocumentTitleChanged += self._on_title_changed
        except Exception:
            pass

        try:
            core.FaviconChanged += self._on_favicon_changed
        except Exception:
            pass

        try:
            core.NewWindowRequested += self._on_new_window_requested
        except Exception:
            pass

        try:
            core.DownloadStarting += self._on_download_starting
        except Exception:
            pass

        # Evento nativo de tela cheia do YouTube / HTML5 video
        try:
            core.ContainsFullScreenElementChanged += self._on_contains_fullscreen_element_changed
        except Exception:
            pass

        # Menu de Contexto nativo com opção de traduzir (Print 05)
        try:
            core.ContextMenuRequested += self._on_context_menu_requested
        except Exception as e:
            print(f"[WV2] Erro ao registrar menu de contexto: {e}")

        try:
            from extension_manager import get_extension_manager
            get_extension_manager().register_profile(core.Profile)
        except Exception as e:
            print(f"[Ext] Erro ao registrar extensoes no perfil: {e}")

        # Mapeia a nova guia Material You (Prints 05, 06, 07, 08)
        import sys
        base_app_dir = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
        newtab_dir = os.path.join(base_app_dir, "material_you_newtab")
        if not os.path.isdir(newtab_dir):
            newtab_dir = os.path.join(os.path.dirname(sys.executable), "material_you_newtab")
        if os.path.isdir(newtab_dir):
            try:
                import Microsoft.Web.WebView2.Core as Core
                core.SetVirtualHostNameToFolderMapping(
                    "newtab", newtab_dir, Core.CoreWebView2HostResourceAccessKind.Allow
                )
            except Exception as e:
                print(f"[WV2] Erro ao mapear host newtab: {e}")

        # Se havia navegação pendente antes de terminar o init
        if self._pending_url:
            target = self._pending_url
            self._pending_url = None
            self.setUrl(target)

    def _on_contains_fullscreen_element_changed(self, sender, args):
        try:
            is_fs = bool(self.wv.CoreWebView2.ContainsFullScreenElement)
            self.fullscreen_mode_changed.emit(is_fs)
        except Exception:
            pass

    def set_low_memory(self, is_low: bool):
        try:
            if self._init_done and self.wv.CoreWebView2:
                import Microsoft.Web.WebView2.Core as Core
                level = Core.CoreWebView2MemoryUsageTargetLevel.Low if is_low else Core.CoreWebView2MemoryUsageTargetLevel.Normal
                self.wv.CoreWebView2.MemoryUsageTargetLevel = level
                if is_low:
                    self.wv.CoreWebView2.TrySuspendAsync()
                else:
                    if self.wv.CoreWebView2.IsSuspended:
                        self.wv.CoreWebView2.Resume()
        except Exception:
            pass

    def _on_web_resource_requested(self, sender, args):
        if not self._shield.is_enabled:
            return
        uri = str(args.Request.Uri)
        is_main_doc = False
        try:
            from Microsoft.Web.WebView2.Core import CoreWebView2WebResourceContext
            if args.ResourceContext == CoreWebView2WebResourceContext.Document:
                is_main_doc = True
        except Exception:
            pass

        if is_ad_request(uri, is_main_document=is_main_doc):
            # Bloqueia a requisição de anúncio imediatamente
            response = self.wv.CoreWebView2.Environment.CreateWebResourceResponse(None, 403, "Blocked by NT-Shield", "")
            args.Response = response
            self._shield.increment_blocked()

    def _on_new_window_requested(self, sender, args):
        # Bloqueia abertura de janelas pop-up soltas e abre como nova aba limpa
        args.Handled = True
        new_url = str(args.Uri)
        if new_url and not is_ad_request(new_url):
            self.new_tab_requested.emit(QUrl(new_url))

    def _on_download_starting(self, sender, args):
        try:
            file_path = str(args.ResultFilePath)
            op = args.DownloadOperation
            def on_state_changed(s, e):
                from Microsoft.Web.WebView2.Core import CoreWebView2DownloadState
                if s.State == CoreWebView2DownloadState.Completed:
                    # Aplica Mark-of-the-Web (Zone.Identifier = 3 para verificação pelo Windows Defender)
                    try:
                        zone_file = file_path + ":Zone.Identifier"
                        with open(zone_file, "w") as zf:
                            zf.write("[ZoneTransfer]\r\nZoneId=3\r\n")
                    except Exception:
                        pass
                    if file_path.lower().endswith(".crx") or file_path.lower().endswith(".zip"):
                        try:
                            from extension_manager import install_extension_from_archive
                            install_extension_from_archive(file_path, self.wv.CoreWebView2.Profile)
                        except Exception as err:
                            print(f"[Ext] Erro auto-instalar extensão baixada: {err}")
            op.StateChanged += on_state_changed
        except Exception:
            pass

    def _on_nav_starting(self, sender, args):
        self.loadProgress.emit(25)

    def _on_nav_completed(self, sender, args):
        self.loadProgress.emit(100)
        try:
            if args.IsSuccess:
                cur_url = str(self.wv.Source)
                if cur_url and not cur_url.startswith("file://"):
                    from history_manager import get_history_manager
                    get_history_manager().add_visit(cur_url, self._current_title or cur_url)
        except Exception:
            pass

    def _on_source_changed(self, sender, args):
        current_url = str(self.wv.Source)
        self.urlChanged.emit(QUrl(current_url))

    def _on_title_changed(self, sender, args):
        try:
            t = self.wv.CoreWebView2.DocumentTitle
            if t:
                self._current_title = str(t)
                self.titleChanged.emit(self._current_title)
                cur_url = str(self.wv.Source)
                if cur_url and not cur_url.startswith("file://"):
                    from history_manager import get_history_manager
                    get_history_manager().add_visit(cur_url, self._current_title)
        except Exception:
            pass

    def _on_favicon_changed(self, sender, args):
        try:
            fav_uri = str(self.wv.CoreWebView2.FaviconUri)
            if fav_uri and fav_uri != "None":
                icon = self._favicon_svc.get_favicon(fav_uri)
                if not icon.isNull():
                    self._current_icon = icon
                    self.iconChanged.emit(icon)
        except Exception:
            pass

    def setUrl(self, qurl_or_str):
        if isinstance(qurl_or_str, QUrl):
            target = qurl_or_str.toString()
        else:
            target = str(qurl_or_str)

        if not target.startswith("http://") and not target.startswith("https://") and not target.startswith("file:///"):
            target = "https://" + target

        if not self._init_done:
            self._pending_url = target
            return

        self.wv.Source = Uri(target)

    def url(self) -> QUrl:
        try:
            if self.wv.Source is not None:
                src = str(self.wv.Source)
                if src and src != "None":
                    return QUrl(src)
            if self._pending_url:
                return QUrl(self._pending_url)
        except Exception:
            pass
        return QUrl("")

    def title(self) -> str:
        return self._current_title

    def icon(self) -> QIcon:
        return self._current_icon

    def back(self):
        try:
            if self.wv.CanGoBack:
                self.wv.GoBack()
        except Exception:
            pass

    def forward(self):
        try:
            if self.wv.CanGoForward:
                self.wv.GoForward()
        except Exception:
            pass

    def reload(self):
        try:
            self.wv.Reload()
        except Exception:
            pass

    def stop(self):
        try:
            self.wv.Stop()
        except Exception:
            pass

    def zoom_in(self):
        try:
            self.wv.ZoomFactor = round(min(3.0, self.wv.ZoomFactor + 0.1), 2)
        except Exception:
            pass

    def zoom_out(self):
        try:
            self.wv.ZoomFactor = round(max(0.5, self.wv.ZoomFactor - 0.1), 2)
        except Exception:
            pass

    def reset_zoom(self):
        try:
            self.wv.ZoomFactor = 1.0
        except Exception:
            pass

    def get_zoom_level(self) -> int:
        try:
            return int(round(self.wv.ZoomFactor * 100))
        except Exception:
            return 100

    def open_devtools(self):
        try:
            if self._init_done and self.wv.CoreWebView2:
                self.wv.CoreWebView2.OpenDevToolsWindow()
        except Exception:
            pass

    def print_page(self):
        try:
            self.runJavaScript("window.print();")
        except Exception:
            pass

    def _on_context_menu_requested(self, sender, args):
        try:
            import Microsoft.Web.WebView2.Core as Core
            core = self.wv.CoreWebView2
            item = core.Environment.CreateContextMenuItem(
                "🌐 Traduzir para o português",
                None,
                Core.CoreWebView2ContextMenuItemKind.Command
            )
            def on_translate_clicked(s, e):
                self.translate_page("pt")
            item.CustomItemSelected += on_translate_clicked
            args.MenuItems.Insert(0, item)
        except Exception as e:
            print(f"[WV2] Erro menu de contexto de tradução: {e}")

    def translate_page(self, to_lang: str = "pt"):
        """Traduz a página aberta no navegador para o idioma indicado (padrão: português)."""
        try:
            if not self._init_done or not self.wv.CoreWebView2:
                return
            cur = str(self.wv.Source or "")
            if not cur or cur.startswith("file://") or "newtab" in cur:
                return

            js = f"""
            (function() {{
                var combo = document.querySelector('.goog-te-combo');
                if (combo) {{
                    combo.value = '{to_lang}';
                    combo.dispatchEvent(new Event('change'));
                    return;
                }}

                if (window.__nt_translating_active) return;
                window.__nt_translating_active = true;

                var s = document.createElement('script');
                s.src = 'https://translate.google.com/translate_a/element.js?cb=__ntTranslateInit';
                document.head.appendChild(s);

                window.__ntTranslateInit = function() {{
                    try {{
                        new google.translate.TranslateElement({{
                            pageLanguage: 'auto',
                            includedLanguages: 'pt,en,es,fr,de,it,zh-CN,ja',
                            autoDisplay: true
                        }}, '__nt_trans_container');

                        var tries = 0;
                        var timer = setInterval(function() {{
                            tries++;
                            var el = document.querySelector('.goog-te-combo');
                            if (el) {{
                                clearInterval(timer);
                                el.value = '{to_lang}';
                                el.dispatchEvent(new Event('change'));
                            }}
                            if (tries > 25) clearInterval(timer);
                        }}, 200);
                    }} catch(e) {{
                        console.error("Erro tradutor init:", e);
                    }}
                }};

                var banner = document.getElementById('__nt_trans_container');
                if (!banner) {{
                    banner = document.createElement('div');
                    banner.id = '__nt_trans_container';
                    banner.style.cssText = 'position:fixed;top:14px;right:16px;z-index:2147483647;background:#ffffff;color:#0f172a;padding:8px 14px;border-radius:10px;box-shadow:0 10px 25px rgba(0,0,0,0.35);font-family:Segoe UI,sans-serif;font-size:12px;display:flex;align-items:center;gap:8px;border:1px solid #cbd5e1;';
                    banner.innerHTML = '<span style="font-weight:bold;color:#2563eb;">🌐 NT-Tradutor:</span> ';
                    document.body.appendChild(banner);
                }}
            }})();
            """
            self.wv.CoreWebView2.ExecuteScriptAsync(js)
        except Exception as e:
            print(f"[Translate] Erro: {e}")

    def runJavaScript(self, script: str):
        try:
            if self._init_done and self.wv.CoreWebView2:
                self.wv.CoreWebView2.ExecuteScriptAsync(script)
        except Exception:
            pass

    def resizeEvent(self, event):
        super().resizeEvent(event)
        w = self.width()
        h = self.height()
        if w > 0 and h > 0:
            user32.MoveWindow(self.wv_hwnd, 0, 0, w, h, True)

    def showEvent(self, event):
        super().showEvent(event)
        user32.ShowWindow(self.wv_hwnd, 5) # SW_SHOW
        w = self.width()
        h = self.height()
        if w > 0 and h > 0:
            user32.MoveWindow(self.wv_hwnd, 0, 0, w, h, True)

    def hideEvent(self, event):
        super().hideEvent(event)
        user32.ShowWindow(self.wv_hwnd, 0) # SW_HIDE

    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        self.focused.emit(self)

    def destroy_view(self):
        """Encerra a instância WebView2, libera recursos COM e fecha processos subjacentes."""
        try:
            self._init_done = False
            if hasattr(self, 'wv_hwnd') and self.wv_hwnd:
                user32.ShowWindow(self.wv_hwnd, 0)
                user32.SetParent(self.wv_hwnd, 0)
            if hasattr(self, 'wv') and self.wv:
                try:
                    self.wv.Stop()
                except Exception:
                    pass
                try:
                    self.wv.Dispose()
                except Exception:
                    pass
                self.wv = None
        except Exception as e:
            print(f"[SingleWebView] Erro ao liberar WebView2: {e}")


class BrowserTab(QWidget):
    """
    Representa uma aba do NT-Browser.
    Suporta:
    1. Aba normal (1 página ultrarrápida com WebView2 nativo).
    2. Aba dividida / Split View (duas páginas lado a lado na mesma aba).
    3. Sinal de ícone e título atualizados em tempo real.
    """
    urlChanged = pyqtSignal(QUrl)
    titleChanged = pyqtSignal(str)
    loadProgress = pyqtSignal(int)
    new_tab_requested = pyqtSignal(QUrl)
    iconChanged = pyqtSignal(QIcon)
    fullscreen_mode_changed = pyqtSignal(bool)

    def __init__(self, new_tab_url: QUrl, parent=None):
        super().__init__(parent)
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
        self.primary_view = SingleWebView(self)
        self.splitter.addWidget(self.primary_view)

        # Página Secundária (Lado Direito)
        self.secondary_view = None
        self.active_view = self.primary_view

        self._connect_view_signals(self.primary_view)

    def _connect_view_signals(self, view: SingleWebView):
        view.urlChanged.connect(self._on_sub_url_changed)
        view.titleChanged.connect(self._on_sub_title_changed)
        view.loadProgress.connect(self._on_sub_load_progress)
        view.iconChanged.connect(self._on_sub_icon_changed)
        view.new_tab_requested.connect(self.new_tab_requested.emit)
        view.fullscreen_mode_changed.connect(self.fullscreen_mode_changed.emit)
        view.focused.connect(self._on_view_focused)

    def _on_view_focused(self, view):
        self.active_view = view
        self.urlChanged.emit(view.url())
        self.iconChanged.emit(view.icon())

    def _on_sub_url_changed(self, url: QUrl):
        if self.sender() == self.active_view:
            self.urlChanged.emit(url)

    def _on_sub_title_changed(self, title: str):
        if self.sender() == self.primary_view or not self.is_split:
            self.titleChanged.emit(title)
        elif self.is_split:
            self.titleChanged.emit(f"◫ {title[:12]}...")

    def _on_sub_icon_changed(self, icon: QIcon):
        if self.sender() == self.active_view:
            self.iconChanged.emit(icon)

    def _on_sub_load_progress(self, progress: int):
        if self.sender() == self.active_view:
            self.loadProgress.emit(progress)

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

        self.secondary_view = SingleWebView(self)
        self._connect_view_signals(self.secondary_view)
        self.splitter.addWidget(self.secondary_view)
        self.secondary_view.setUrl(second_url)

        total_width = self.width() if self.width() > 100 else 1000
        self.splitter.setSizes([total_width // 2, total_width // 2])

        self.is_split = True
        self.split_bar.show()
        self.active_view = self.secondary_view
        self.urlChanged.emit(self.secondary_view.url())
        self.iconChanged.emit(self.secondary_view.icon())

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
        self.iconChanged.emit(self.primary_view.icon())
        self.titleChanged.emit(self.primary_view.title())

    def url(self) -> QUrl:
        return self.active_view.url()

    def title(self) -> str:
        return self.active_view.title()

    def icon(self) -> QIcon:
        return self.active_view.icon()

    def setUrl(self, qurl: QUrl):
        self.active_view.setUrl(qurl)

    def back(self):
        self.active_view.back()

    def forward(self):
        self.active_view.forward()

    def reload(self):
        self.active_view.reload()

    def zoom_in(self):
        if self.active_view:
            self.active_view.zoom_in()

    def zoom_out(self):
        if self.active_view:
            self.active_view.zoom_out()

    def reset_zoom(self):
        if self.active_view:
            self.active_view.reset_zoom()

    def get_zoom_level(self) -> int:
        if self.active_view:
            return self.active_view.get_zoom_level()
        return 100

    def open_devtools(self):
        if self.active_view:
            self.active_view.open_devtools()

    def print_page(self):
        if self.active_view:
            self.active_view.print_page()

    def translate_page(self, to_lang: str = "pt"):
        """Traduz a visualização ativa para o idioma selecionado."""
        if self.active_view:
            self.active_view.translate_page(to_lang)

    def freeze_inactive(self):
        """Pausa vídeos em segundo plano e reduz prioridade de memória para liberar RAM."""
        self.primary_view.set_low_memory(True)
        js = """
        (function() {
            document.querySelectorAll('video').forEach(v => {
                if (!v.paused && v.muted) {
                    v.pause();
                }
            });
        })();
        """
        self.primary_view.runJavaScript(js)
        if self.secondary_view:
            self.secondary_view.set_low_memory(True)
            self.secondary_view.runJavaScript(js)

    def activate(self):
        """Restaura prioridade normal e estado de exibição da aba quando selecionada."""
        self.primary_view.set_low_memory(False)
        if self.secondary_view:
            self.secondary_view.set_low_memory(False)

    def destroy(self):
        """Destrói todas as views associadas a esta aba para evitar vazamento de memória."""
        try:
            if hasattr(self, 'primary_view') and self.primary_view:
                self.primary_view.destroy_view()
            if hasattr(self, 'secondary_view') and self.secondary_view:
                self.secondary_view.destroy_view()
        except Exception as e:
            print(f"[BrowserTab] Erro ao destruir aba: {e}")
