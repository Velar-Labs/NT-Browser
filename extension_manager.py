import os
import json
import shutil
import uuid
import zipfile
from typing import List, Dict, Optional
from PyQt6.QtCore import QObject, pyqtSignal, QUrl
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEngineScript

EXTENSIONS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "extensions.json")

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
        with open(EXTENSIONS_FILE, "w", encoding="utf-8") as f:
            json.dump(extensions, f, indent=2, ensure_ascii=False)
        return True
    except Exception:
        return False

def get_chromium_extension_paths() -> str:
    """Retorna os caminhos das pastas de extensões descompactadas ativas formatados para o Chromium (--load-extension)."""
    extensions = load_extensions_config()
    paths = []
    for ext in extensions:
        if ext.get("enabled", True):
            ext_path = ext.get("path")
            # Apenas diretórios com manifest.json podem ser passados ao Chromium
            if ext_path and os.path.isdir(ext_path) and os.path.exists(os.path.join(ext_path, "manifest.json")):
                paths.append(ext_path)
    return ",".join(paths)

def add_unpacked_extension(folder_path: str) -> tuple[bool, str, Optional[Dict]]:
    """Valida e adiciona uma extensão descompactada a partir da pasta que contém manifest.json."""
    if not os.path.isdir(folder_path):
        return False, "O caminho selecionado não é uma pasta válida.", None

    manifest_path = os.path.join(folder_path, "manifest.json")
    if not os.path.exists(manifest_path):
        return False, "A pasta selecionada não contém um arquivo 'manifest.json' válido.", None

    try:
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)
    except Exception as e:
        return False, f"Falha ao ler manifest.json: {str(e)}", None

    name = manifest.get("name", os.path.basename(folder_path))
    version = manifest.get("version", "1.0")
    description = manifest.get("description", "Extensão do usuário")

    extensions = load_extensions_config()

    # Verifica se já está instalada pelo caminho
    for ext in extensions:
        if os.path.abspath(ext.get("path", "")) == os.path.abspath(folder_path):
            return False, f"A extensão '{name}' já está instalada.", ext

    ext_id = f"ext_{uuid.uuid4().hex[:8]}"
    new_ext = {
        "id": ext_id,
        "name": name,
        "version": version,
        "description": description,
        "path": os.path.abspath(folder_path),
        "type": "unpacked",
        "enabled": True,
        "manifest": manifest
    }

    extensions.append(new_ext)
    save_extensions_config(extensions)
    return True, f"Extensão '{name}' instalada com sucesso!", new_ext

def add_userscript(file_path: str) -> tuple[bool, str, Optional[Dict]]:
    """Adiciona um script de usuário (.user.js ou .js)."""
    if not os.path.isfile(file_path):
        return False, "Arquivo não encontrado.", None

    name = os.path.basename(file_path)
    ext_id = f"script_{uuid.uuid4().hex[:8]}"
    new_ext = {
        "id": ext_id,
        "name": name,
        "version": "1.0",
        "description": "Script de usuário customizado",
        "path": os.path.abspath(file_path),
        "type": "userscript",
        "enabled": True,
        "manifest": {}
    }

    extensions = load_extensions_config()
    extensions.append(new_ext)
    save_extensions_config(extensions)
    return True, f"Script '{name}' instalado com sucesso!", new_ext

def install_extension_from_file(file_path: str) -> tuple[bool, str, Optional[Dict]]:
    """Instala uma extensão a partir de um arquivo .zip, .crx, pasta descompactada ou script .user.js."""
    if not os.path.exists(file_path):
        return False, "O caminho especificado não existe.", None

    if os.path.isdir(file_path):
        return add_unpacked_extension(file_path)

    lower = file_path.lower()
    if lower.endswith((".zip", ".crx")):
        base_dir = os.path.dirname(os.path.abspath(__file__))
        folder_name = os.path.splitext(os.path.basename(file_path))[0]
        dest_dir = os.path.join(base_dir, "extensions_installed", folder_name)
        try:
            os.makedirs(dest_dir, exist_ok=True)
            with zipfile.ZipFile(file_path, 'r') as zip_ref:
                zip_ref.extractall(dest_dir)

            # Procura pelo manifest.json na raiz ou em subdiretórios
            target_folder = dest_dir
            if not os.path.exists(os.path.join(dest_dir, "manifest.json")):
                for root, dirs, files in os.walk(dest_dir):
                    if "manifest.json" in files:
                        target_folder = root
                        break

            return add_unpacked_extension(target_folder)
        except Exception as e:
            return False, f"Falha ao descompactar extensão: {str(e)}", None

    elif lower.endswith((".js", ".user.js")):
        return add_userscript(file_path)

    return False, "Formato não suportado. Escolha uma pasta, arquivo .zip, .crx ou .js.", None

def toggle_extension(ext_id: str, enabled: bool) -> bool:
    """Ativa ou desativa uma extensão pelo ID."""
    extensions = load_extensions_config()
    updated = False
    for ext in extensions:
        if ext.get("id") == ext_id:
            ext["enabled"] = enabled
            updated = True
            break
    if updated:
        save_extensions_config(extensions)
    return updated

def remove_extension(ext_id: str) -> bool:
    """Remove uma extensão pelo ID."""
    extensions = load_extensions_config()
    initial_len = len(extensions)
    extensions = [ext for ext in extensions if ext.get("id") != ext_id]
    if len(extensions) != initial_len:
        save_extensions_config(extensions)
        return True
    return False

class ExtensionManager(QObject):
    """Gerencia a injeção em tempo de execução de extensões e user scripts no QWebEngineProfile."""
    extension_changed = pyqtSignal()

    def __init__(self, profile: QWebEngineProfile, parent=None):
        super().__init__(parent)
        self.profile = profile
        self.active_scripts: List[QWebEngineScript] = []

    def reload_extensions_in_profile(self):
        """Atualiza todos os scripts e extensões injetados no perfil web."""
        # 1. Remove scripts previamente inseridos por este gerenciador
        profile_scripts = self.profile.scripts()
        for script in self.active_scripts:
            try:
                profile_scripts.remove(script)
            except Exception:
                pass
        self.active_scripts.clear()

        # 2. Carrega extensões ativas do arquivo
        extensions = load_extensions_config()
        for ext in extensions:
            if not ext.get("enabled", True):
                continue

            ext_path = ext.get("path")
            if not ext_path or not os.path.exists(ext_path):
                continue

            if ext.get("type") == "unpacked":
                self._inject_unpacked_extension(ext)
            elif ext.get("type") == "userscript":
                self._inject_userscript(ext)

        self.extension_changed.emit()

    def _inject_unpacked_extension(self, ext: Dict):
        """Injeta content_scripts declarados no manifest.json."""
        manifest = ext.get("manifest", {})
        folder_path = ext.get("path", "")
        content_scripts = manifest.get("content_scripts", [])

        for idx, cs in enumerate(content_scripts):
            js_files = cs.get("js", [])
            css_files = cs.get("css", [])
            run_at = cs.get("run_at", "document_idle")

            combined_js = []

            # 1. Converte arquivos CSS em injeção de estilo DOM
            for css_file in css_files:
                css_path = os.path.join(folder_path, css_file)
                if os.path.exists(css_path):
                    try:
                        with open(css_path, "r", encoding="utf-8", errors="ignore") as f:
                            css_content = f.read()
                        clean_css = json.dumps(css_content)
                        combined_js.append(f"""
                        (function() {{
                            var style = document.createElement('style');
                            style.type = 'text/css';
                            style.textContent = {clean_css};
                            (document.head || document.documentElement).appendChild(style);
                        }})();
                        """)
                    except Exception:
                        pass

            # 2. Concatena os arquivos JavaScript
            for js_file in js_files:
                js_path = os.path.join(folder_path, js_file)
                if os.path.exists(js_path):
                    try:
                        with open(js_path, "r", encoding="utf-8", errors="ignore") as f:
                            combined_js.append(f.read())
                    except Exception:
                        pass

            if combined_js:
                full_code = "\n".join(combined_js)
                script = QWebEngineScript()
                script.setName(f"ext_{ext.get('id')}_{idx}")

                # Determina o ponto de injeção
                if run_at == "document_start":
                    script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentCreation)
                else:
                    script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentReady)

                script.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
                script.setRunsOnSubFrames(True)
                script.setSourceCode(full_code)

                self.profile.scripts().insert(script)
                self.active_scripts.append(script)

    def _inject_userscript(self, ext: Dict):
        """Injeta um user script (.user.js)."""
        file_path = ext.get("path", "")
        if os.path.exists(file_path):
            try:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    code = f.read()

                script = QWebEngineScript()
                script.setName(f"userscript_{ext.get('id')}")
                script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentReady)
                script.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
                script.setRunsOnSubFrames(True)
                script.setSourceCode(code)

                self.profile.scripts().insert(script)
                self.active_scripts.append(script)
            except Exception:
                pass
