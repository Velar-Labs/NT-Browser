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
from PyQt6.QtCore import QObject, pyqtSignal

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

def download_and_install_crx(identifier_or_url: str, core_profile=None) -> Tuple[bool, str, Optional[Dict]]:
    """
    Baixa uma extensão do Chrome Web Store usando protocolo oficial CRX3,
    descompacta e registra automaticamente no NT-Browser.
    """
    cleaned = identifier_or_url.strip()
    m = re.search(r'([a-p]{32})', cleaned)
    if not m:
        return False, "ID de extensão inválido (deve conter 32 letras minúsculas ou link da Chrome Web Store).", None
    
    ext_id = m.group(1)
    # Mapeia para ID moderno se necessário
    if ext_id in KNOWN_EXT_MAPPINGS:
        ext_id = KNOWN_EXT_MAPPINGS[ext_id]

    query = urllib.parse.urlencode({
        "response": "redirect",
        "prodversion": "130.0.6723.70",
        "acceptformat": "crx2,crx3",
        "x": f"id={ext_id}&installsource=ondemand&uc"
    })
    crx_url = f"https://clients2.google.com/service/update2/crx?{query}"
    
    try:
        req = urllib.request.Request(
            crx_url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
                "Referer": "https://chromewebstore.google.com/"
            }
        )
        temp_dir = os.path.join(EXTENSIONS_DIR, "_temp")
        os.makedirs(temp_dir, exist_ok=True)
        temp_crx = os.path.join(temp_dir, f"{ext_id}.crx")
        
        with urllib.request.urlopen(req, timeout=30) as resp, open(temp_crx, "wb") as out_f:
            shutil.copyfileobj(resp, out_f)
            
        success, msg, info = install_extension_from_archive(temp_crx, core_profile)
        try:
            if os.path.exists(temp_crx):
                os.remove(temp_crx)
        except Exception:
            pass
        return success, msg, info
    except Exception as e:
        return False, f"Erro ao baixar extensão: {str(e)}", None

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
