import os
import json
import shutil
import uuid
import zipfile
import io
import re
import urllib.request
import urllib.parse
from typing import List, Dict, Optional, Tuple
from PyQt6.QtCore import QObject, pyqtSignal, Qt

EXTENSIONS_DIR = os.path.join(
    os.environ.get("LOCALAPPDATA", os.path.dirname(os.path.abspath(__file__))),
    "NTBrowser", "extensions"
)
EXTENSIONS_FILE = os.path.join(EXTENSIONS_DIR, "extensions.json")

# Mapeamento de IDs conhecidos para garantir compatibilidade com MV3
KNOWN_EXT_MAPPINGS = {
    # uBlock Origin MV2 -> uBlock Origin Lite MV3
    "cjpalhdlnbpafiamejdnhcphjbkeiagm": "ddkjiahejlhfcafbddmgiahcphecmpfh",
}

def load_extensions_config() -> List[Dict]:
    """Carrega a lista de extensões salvas em extensions.json."""
    if os.path.exists(EXTENSIONS_FILE):
        try:
            with open(EXTENSIONS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_extensions_config(extensions: List[Dict]) -> bool:
    """Salva a lista de extensões no arquivo JSON."""
    try:
        os.makedirs(os.path.dirname(EXTENSIONS_FILE), exist_ok=True)
        with open(EXTENSIONS_FILE, "w", encoding="utf-8") as f:
            json.dump(extensions, f, indent=2, ensure_ascii=False)
        return True
    except Exception:
        return False

def _resolve_manifest_string(folder: str, key_or_msg: str) -> str:
    """Resolve strings localizadas do tipo __MSG_extName__ a partir de _locales."""
    if not key_or_msg or not key_or_msg.startswith("__MSG_") or not key_or_msg.endswith("__"):
        return key_or_msg

    token = key_or_msg[6:-2]
    locales_dir = os.path.join(folder, "_locales")
    if not os.path.isdir(locales_dir):
        return token

    # Procura em pt_BR, pt, en_US, en
    for loc in ["pt_BR", "pt", "en_US", "en"]:
        msg_file = os.path.join(locales_dir, loc, "messages.json")
        if os.path.isfile(msg_file):
            try:
                with open(msg_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                val = data.get(token, {}).get("message")
                if val:
                    return val
            except Exception:
                pass
    return token

def install_extension_from_archive(file_path: str, core_profile=None) -> Tuple[bool, str, Optional[Dict]]:
    """Descompacta e instala uma extensão (.crx ou .zip)."""
    if not os.path.isfile(file_path):
        return False, "Arquivo não encontrado.", None

    try:
        with open(file_path, "rb") as f:
            data = f.read()

        pk_idx = data.find(b"PK\x03\x04")
        if pk_idx == -1:
            return False, "Arquivo inválido ou não é um pacote ZIP/CRX válido.", None

        ext_id = str(uuid.uuid4())[:8]
        dest_folder = os.path.join(EXTENSIONS_DIR, ext_id)
        os.makedirs(dest_folder, exist_ok=True)

        zip_data = data[pk_idx:]
        with zipfile.ZipFile(io.BytesIO(zip_data)) as zf:
            zf.extractall(dest_folder)

        # Remove a pasta _metadata para evitar rejeição do Chromium em extensões descompactadas
        meta = os.path.join(dest_folder, "_metadata")
        if os.path.exists(meta):
            shutil.rmtree(meta, ignore_errors=True)

        manifest_path = os.path.join(dest_folder, "manifest.json")
        if not os.path.exists(manifest_path):
            shutil.rmtree(dest_folder, ignore_errors=True)
            return False, "A extensão não contém um 'manifest.json' válido.", None

        with open(manifest_path, "r", encoding="utf-8", errors="ignore") as f:
            manifest = json.load(f)

        raw_name = manifest.get("name", os.path.basename(file_path))
        raw_desc = manifest.get("description", "Extensão instalada no NT-Browser")
        version = manifest.get("version", "1.0")

        name = _resolve_manifest_string(dest_folder, raw_name)
        description = _resolve_manifest_string(dest_folder, raw_desc)

        ext_info = {
            "id": ext_id,
            "name": name,
            "version": version,
            "description": description,
            "path": dest_folder,
            "type": "unpacked",
            "enabled": True
        }

        # Registra nos perfis ativos
        get_extension_manager().load_extension_into_all_profiles(dest_folder)

        # Salva na configuração
        extensions = load_extensions_config()
        # Se já existia uma versão com mesmo nome, atualiza
        extensions = [e for e in extensions if e.get("name") != name]
        extensions.append(ext_info)
        save_extensions_config(extensions)

        return True, f"Extensão '{name}' instalada e ativada com sucesso!", ext_info
    except Exception as e:
        return False, f"Falha ao instalar extensão: {str(e)}", None

def download_and_install_crx(identifier_or_url: str, core_profile=None, profile=None, **kwargs) -> Tuple[bool, str, Optional[Dict]]:
    """
    Baixa uma extensão da Chrome Web Store ou Microsoft Edge Add-ons,
    descompacta e registra automaticamente no perfil do NT-Browser.
    """
    target_profile = core_profile or profile
    cleaned = identifier_or_url.strip()
    m = re.search(r'([a-p]{32})', cleaned)
    if not m:
        return False, "ID de extensão não encontrado no link (deve conter 32 caracteres da Chrome Web Store ou Edge Addons).", None
    
    ext_id = m.group(1)
    if ext_id in KNOWN_EXT_MAPPINGS:
        ext_id = KNOWN_EXT_MAPPINGS[ext_id]

    is_edge = ("microsoftedge.microsoft.com" in cleaned) or ("edge.microsoft.com" in cleaned)

    # Prepara lista de endpoints oficiais com fallback inteligente
    endpoints = []
    if is_edge:
        endpoints.append(("Edge", f"https://edge.microsoft.com/extensionwebstorebase/v1/crx?response=redirect&prod=edge&x=id%3D{ext_id}%26installsource%3Dondemand%26uc"))
        endpoints.append(("Chrome", f"https://clients2.google.com/service/update2/crx?response=redirect&prodversion=131.0.6778.86&acceptformat=crx2,crx3&x=id%3D{ext_id}%26installsource%3Dondemand%26uc"))
    else:
        endpoints.append(("Chrome", f"https://clients2.google.com/service/update2/crx?response=redirect&prodversion=131.0.6778.86&acceptformat=crx2,crx3&x=id%3D{ext_id}%26installsource%3Dondemand%26uc"))
        endpoints.append(("Edge", f"https://edge.microsoft.com/extensionwebstorebase/v1/crx?response=redirect&prod=edge&x=id%3D{ext_id}%26installsource%3Dondemand%26uc"))

    temp_dir = os.path.join(EXTENSIONS_DIR, "_temp")
    os.makedirs(temp_dir, exist_ok=True)
    temp_crx = os.path.join(temp_dir, f"{ext_id}.crx")

    downloaded = False
    last_err = ""
    import ssl
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    for source_name, crx_url in endpoints:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0",
            "Referer": "https://microsoftedge.microsoft.com/" if source_name == "Edge" else "https://chromewebstore.google.com/"
        }
        try:
            req = urllib.request.Request(crx_url, headers=headers)
            with urllib.request.urlopen(req, context=ctx, timeout=35) as resp:
                data = resp.read()
                if len(data) > 1024:
                    with open(temp_crx, "wb") as out_f:
                        out_f.write(data)
                    downloaded = True
                    break
                else:
                    last_err = f"Pacote vazio recebido de {source_name}"
        except Exception as e:
            last_err = str(e)
            continue

    if not downloaded:
        return False, f"Falha ao baixar extensão: {last_err}", None

    try:
        success, msg, info = install_extension_from_archive(temp_crx, core_profile)
    finally:
        try:
            if os.path.exists(temp_crx):
                os.remove(temp_crx)
        except Exception:
            pass

    return success, msg, info

def install_extension_from_folder(folder_path: str, core_profile=None) -> Tuple[bool, str, Optional[Dict]]:
    """Instala uma extensão a partir de uma pasta com manifest.json."""
    if not os.path.isdir(folder_path):
        return False, "Pasta inválida.", None

    manifest_path = os.path.join(folder_path, "manifest.json")
    if not os.path.exists(manifest_path):
        return False, "Pasta não contém 'manifest.json'.", None

    try:
        ext_id = str(uuid.uuid4())[:8]
        dest_folder = os.path.join(EXTENSIONS_DIR, ext_id)
        shutil.copytree(folder_path, dest_folder)

        meta = os.path.join(dest_folder, "_metadata")
        if os.path.exists(meta):
            shutil.rmtree(meta, ignore_errors=True)

        with open(os.path.join(dest_folder, "manifest.json"), "r", encoding="utf-8", errors="ignore") as f:
            manifest = json.load(f)

        raw_name = manifest.get("name", os.path.basename(folder_path))
        raw_desc = manifest.get("description", "Extensão do usuário")
        version = manifest.get("version", "1.0")

        name = _resolve_manifest_string(dest_folder, raw_name)
        description = _resolve_manifest_string(dest_folder, raw_desc)

        ext_info = {
            "id": ext_id,
            "name": name,
            "version": version,
            "description": description,
            "path": dest_folder,
            "type": "unpacked",
            "enabled": True
        }

        get_extension_manager().load_extension_into_all_profiles(dest_folder)

        extensions = load_extensions_config()
        extensions.append(ext_info)
        save_extensions_config(extensions)

        return True, f"Extensão '{name}' instalada com sucesso!", ext_info
    except Exception as e:
        return False, f"Falha ao instalar: {str(e)}", None

def remove_extension(ext_id: str) -> bool:
    """Remove uma extensão do disco e da configuração."""
    extensions = load_extensions_config()
    target = None
    for ext in extensions:
        if ext.get("id") == ext_id:
            target = ext
            break

    if target:
        folder = target.get("path")
        if folder and os.path.exists(folder):
            shutil.rmtree(folder, ignore_errors=True)
        extensions = [e for e in extensions if e.get("id") != ext_id]
        save_extensions_config(extensions)
        return True
    return False

def toggle_extension(ext_id: str, enabled: bool) -> bool:
    """Ativa ou desativa uma extensão."""
    extensions = load_extensions_config()
    target = None
    for ext in extensions:
        if ext.get("id") == ext_id:
            ext["enabled"] = enabled
            target = ext
            break
    if target:
        save_extensions_config(extensions)
        if enabled:
            ext_path = target.get("path")
            if ext_path and os.path.exists(ext_path):
                get_extension_manager().load_extension_into_all_profiles(ext_path)
        return True
    return False

class ExtensionManager(QObject):
    """Gerencia a lista e registro das extensões do usuário no WebView2."""
    extension_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.active_profiles = []

    def register_profile(self, core_profile):
        """Registra todas as extensões ativas no perfil do WebView2."""
        if not core_profile or core_profile in self.active_profiles:
            return
        self.active_profiles.append(core_profile)

        extensions = load_extensions_config()
        for ext in extensions:
            if ext.get("enabled", True):
                ext_path = ext.get("path")
                if ext_path and os.path.exists(ext_path) and os.path.exists(os.path.join(ext_path, "manifest.json")):
                    try:
                        meta = os.path.join(ext_path, "_metadata")
                        if os.path.exists(meta):
                            shutil.rmtree(meta, ignore_errors=True)
                        core_profile.AddBrowserExtensionAsync(ext_path)
                    except Exception as e:
                        print(f"[Ext] Erro ao carregar extensão {ext.get('name')}: {e}")

    def load_extension_into_all_profiles(self, ext_path: str):
        """Injeta a extensão imediatamente em todos os perfis ativos de abas abertas."""
        if not ext_path or not os.path.exists(ext_path):
            return
        meta = os.path.join(ext_path, "_metadata")
        if os.path.exists(meta):
            shutil.rmtree(meta, ignore_errors=True)

        for prof in self.active_profiles:
            try:
                prof.AddBrowserExtensionAsync(ext_path)
            except Exception as e:
                print(f"[Ext] Erro ao carregar em perfil ativo: {e}")
        self.extension_changed.emit()

    def reload_extensions_in_profile(self):
        self.extension_changed.emit()

_mgr_instance = None

def get_extension_manager() -> ExtensionManager:
    global _mgr_instance
    if _mgr_instance is None:
        _mgr_instance = ExtensionManager()
    return _mgr_instance

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QMenu, QWidget, QScrollArea, QMessageBox
)
from PyQt6.QtGui import QIcon, QPixmap

EXT_POPUP_STYLE_DARK = """
QDialog#extPopup {
    background-color: #1e1529;
    border: 1px solid #3d275e;
    border-radius: 12px;
}
QLabel#extTitle {
    color: #ffffff;
    font-size: 14px;
    font-weight: bold;
}
QLabel#extSubheader {
    color: #e2e8f0;
    font-size: 12px;
    font-weight: 600;
}
QLabel#extDesc {
    color: #94a3b8;
    font-size: 11px;
}
QWidget#extItemRow {
    background-color: transparent;
    border-radius: 8px;
}
QWidget#extItemRow:hover {
    background-color: rgba(255, 255, 255, 0.08);
}
QLabel#extItemName {
    color: #f1f5f9;
    font-size: 12px;
    font-weight: 500;
}
QPushButton#extPinBtn, QPushButton#extMoreBtn {
    background: transparent;
    color: #94a3b8;
    border: none;
    border-radius: 4px;
    font-size: 14px;
    min-width: 26px;
    max-width: 26px;
    min-height: 26px;
    max-height: 26px;
}
QPushButton#extPinBtn:hover, QPushButton#extMoreBtn:hover {
    background-color: rgba(255, 255, 255, 0.12);
    color: #ffffff;
}
QPushButton#extCloseBtn {
    background: transparent;
    color: #94a3b8;
    border: none;
    border-radius: 4px;
    font-size: 13px;
    min-width: 24px;
    max-width: 24px;
    min-height: 24px;
    max-height: 24px;
}
QPushButton#extCloseBtn:hover {
    background-color: #ef4444;
    color: #ffffff;
}
QPushButton#extManageBtn {
    background-color: #271940;
    color: #cbd5e1;
    border: 1px solid #3d275e;
    border-radius: 6px;
    padding: 8px;
    font-size: 12px;
    font-weight: 500;
    text-align: left;
}
QPushButton#extManageBtn:hover {
    background-color: #3b2854;
    color: #ffffff;
}
"""

EXT_POPUP_STYLE_LIGHT = """
QDialog#extPopup {
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 12px;
}
QLabel#extTitle {
    color: #0f172a;
    font-size: 14px;
    font-weight: bold;
}
QLabel#extSubheader {
    color: #1e293b;
    font-size: 12px;
    font-weight: 600;
}
QLabel#extDesc {
    color: #64748b;
    font-size: 11px;
}
QWidget#extItemRow {
    background-color: transparent;
    border-radius: 8px;
}
QWidget#extItemRow:hover {
    background-color: #f1f5f9;
}
QLabel#extItemName {
    color: #1e293b;
    font-size: 12px;
    font-weight: 500;
}
QPushButton#extPinBtn, QPushButton#extMoreBtn {
    background: transparent;
    color: #64748b;
    border: none;
    border-radius: 4px;
    font-size: 14px;
    min-width: 26px;
    max-width: 26px;
    min-height: 26px;
    max-height: 26px;
}
QPushButton#extPinBtn:hover, QPushButton#extMoreBtn:hover {
    background-color: #e2e8f0;
    color: #0f172a;
}
QPushButton#extCloseBtn {
    background: transparent;
    color: #64748b;
    border: none;
    border-radius: 4px;
    font-size: 13px;
    min-width: 24px;
    max-width: 24px;
    min-height: 24px;
    max-height: 24px;
}
QPushButton#extCloseBtn:hover {
    background-color: #ef4444;
    color: #ffffff;
}
QPushButton#extManageBtn {
    background-color: #f8fafc;
    color: #334155;
    border: 1px solid #e2e8f0;
    border-radius: 6px;
    padding: 8px;
    font-size: 12px;
    font-weight: 500;
    text-align: left;
}
QPushButton#extManageBtn:hover {
    background-color: #f1f5f9;
    color: #0f172a;
}
"""

class ExtensionsPopupDialog(QDialog):
    """
    Popup nativo de Extensões idêntico ao Print 11:
    - Cabeçalho: 'Extensões' com botão fechar [✕]
    - Subtítulo: 'Nenhum acesso necessário' / 'Estas extensões não precisam ver...'
    - Lista de extensões com ícone, nome, fixar [📌] e mais opções [⋮]
    - Rodapé: '⚙️ Gerenciar extensões'
    """
    manage_requested = pyqtSignal()
    web_store_requested = pyqtSignal()

    def __init__(self, theme_mode="dark", parent=None):
        super().__init__(parent)
        self.setObjectName("extPopup")
        self.setWindowFlags(Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
        self.setStyleSheet(EXT_POPUP_STYLE_LIGHT if theme_mode == "light" else EXT_POPUP_STYLE_DARK)
        self.setFixedWidth(340)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(14, 14, 14, 14)
        main_layout.setSpacing(10)

        # 1. Cabeçalho com Título e Fechar [✕]
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        lbl_title = QLabel("Extensões")
        lbl_title.setObjectName("extTitle")
        header.addWidget(lbl_title)
        header.addStretch()

        btn_close = QPushButton("✕")
        btn_close.setObjectName("extCloseBtn")
        btn_close.setToolTip("Fechar")
        btn_close.clicked.connect(self.close)
        header.addWidget(btn_close)
        main_layout.addLayout(header)

        # 2. Subtítulo (Print 11)
        sub_layout = QVBoxLayout()
        sub_layout.setSpacing(2)
        lbl_sub = QLabel("Nenhum acesso necessário")
        lbl_sub.setObjectName("extSubheader")
        sub_layout.addWidget(lbl_sub)

        lbl_desc = QLabel("Estas extensões não precisam ver nem alterar informações neste site.")
        lbl_desc.setObjectName("extDesc")
        lbl_desc.setWordWrap(True)
        sub_layout.addWidget(lbl_desc)
        main_layout.addLayout(sub_layout)

        sep1 = QFrame()
        sep1.setStyleSheet("background-color: rgba(255, 255, 255, 0.1); max-height: 1px; min-height: 1px;")
        main_layout.addWidget(sep1)

        # 3. Lista Rolável de Extensões
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background: transparent; border: none;")
        scroll_content = QWidget()
        scroll_content.setStyleSheet("background: transparent;")
        list_layout = QVBoxLayout(scroll_content)
        list_layout.setContentsMargins(0, 0, 0, 0)
        list_layout.setSpacing(4)

        extensions = load_extensions_config()
        if not extensions:
            lbl_empty = QLabel("Nenhuma extensão instalada.")
            lbl_empty.setStyleSheet("color: #94a3b8; font-size: 12px; padding: 10px 0;")
            list_layout.addWidget(lbl_empty)
            btn_store = QPushButton("🌐 Obter na Chrome Web Store")
            btn_store.setStyleSheet("color: #38bdf8; font-size: 12px; text-align: left; background: none; border: none;")
            btn_store.clicked.connect(lambda: (self.close(), self.web_store_requested.emit()))
            list_layout.addWidget(btn_store)
        else:
            for ext in extensions:
                row = self._create_extension_row(ext)
                list_layout.addWidget(row)

        list_layout.addStretch()
        scroll.setWidget(scroll_content)
        main_layout.addWidget(scroll, 1)

        sep2 = QFrame()
        sep2.setStyleSheet("background-color: rgba(255, 255, 255, 0.1); max-height: 1px; min-height: 1px;")
        main_layout.addWidget(sep2)

        # 4. Rodapé: Gerenciar Extensões (Print 11)
        btn_manage = QPushButton("⚙️  Gerenciar extensões")
        btn_manage.setObjectName("extManageBtn")
        btn_manage.clicked.connect(lambda: (self.close(), self.manage_requested.emit()))
        main_layout.addWidget(btn_manage)

    def _create_extension_row(self, ext: dict) -> QWidget:
        row = QWidget()
        row.setObjectName("extItemRow")
        l = QHBoxLayout(row)
        l.setContentsMargins(6, 6, 6, 6)
        l.setSpacing(8)

        # Ícone da Extensão
        icon_lbl = QLabel()
        icon_lbl.setFixedSize(22, 22)
        ext_path = ext.get("path", "")
        pix = None
        if ext_path and os.path.exists(ext_path):
            for candidate in ["icon.png", "icons/icon-32.png", "icons/icon-48.png", "icons/icon-128.png", "icon_128.png"]:
                p = os.path.join(ext_path, candidate)
                if os.path.exists(p):
                    pix = QPixmap(p).scaled(22, 22, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                    break
        if pix and not pix.isNull():
            icon_lbl.setPixmap(pix)
        else:
            icon_lbl.setText("🧩")
            icon_lbl.setStyleSheet("font-size: 15px;")
        l.addWidget(icon_lbl)

        # Nome da Extensão
        name = ext.get("name", "Extensão")
        name_lbl = QLabel(name)
        name_lbl.setObjectName("extItemName")
        l.addWidget(name_lbl, 1)

        # Botão Fixar [📌]
        btn_pin = QPushButton("📌")
        btn_pin.setObjectName("extPinBtn")
        btn_pin.setToolTip("Fixar na barra de ferramentas")
        btn_pin.clicked.connect(lambda: self._toggle_pin(ext.get("id")))
        l.addWidget(btn_pin)

        # Botão Mais Opções [⋮]
        btn_more = QPushButton("⋮")
        btn_more.setObjectName("extMoreBtn")
        btn_more.setToolTip("Mais opções")
        btn_more.clicked.connect(lambda: self._show_ext_options(ext, btn_more))
        l.addWidget(btn_more)

        return row

    def _toggle_pin(self, ext_id):
        # Apenas feedback visual instantâneo
        QMessageBox.information(self, "Extensão Fixada", "A extensão foi fixada na barra de ferramentas.")

    def _show_ext_options(self, ext: dict, parent_btn: QWidget):
        menu = QMenu(self)
        menu.setStyleSheet("background-color: #271940; color: #f1f5f9; border: 1px solid #4a2e75; border-radius: 6px;")
        
        is_enabled = ext.get("enabled", True)
        act_toggle = menu.addAction("Desativar extensão" if is_enabled else "Ativar extensão")
        def do_toggle():
            toggle_extension(ext.get("id"), not is_enabled)
            self.close()
        act_toggle.triggered.connect(do_toggle)

        act_remove = menu.addAction("Remover do NT-Browser")
        def do_remove():
            remove_extension(ext.get("id"))
            self.close()
        act_remove.triggered.connect(do_remove)

        menu.exec(parent_btn.mapToGlobal(parent_btn.rect().bottomRight()))

