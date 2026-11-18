import json
import os
import glob
import tempfile

BOOKMARKS_DIR = os.path.join(
    os.environ.get("LOCALAPPDATA", os.path.dirname(os.path.abspath(__file__))),
    "NTBrowser"
)
BOOKMARKS_FILE = os.path.join(BOOKMARKS_DIR, "bookmarks.json")

def load_bookmarks():
    """Carrega os favoritos salvos localmente no perfil do usuário do NT-Browser."""
    if os.path.exists(BOOKMARKS_FILE):
        try:
            with open(BOOKMARKS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_bookmarks(bookmarks_list):
    """Salva a lista de favoritos no arquivo local do usuário de forma atômica."""
    try:
        os.makedirs(BOOKMARKS_DIR, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", dir=BOOKMARKS_DIR, delete=False, encoding="utf-8") as tf:
            json.dump(bookmarks_list, tf, indent=2, ensure_ascii=False)
            temp_path = tf.name
        os.replace(temp_path, BOOKMARKS_FILE)
        return True
    except Exception as e:
        print(f"[Bookmarks] Erro ao salvar favoritos: {e}")
        return False

def add_bookmark(title, url):
    """Adiciona um novo favorito se ainda não existir."""
    bookmarks = load_bookmarks()
    for b in bookmarks:
        if b.get("url") == url:
            return False # Já existe
    bookmarks.append({"title": title, "url": url})
    save_bookmarks(bookmarks)
    return True

def remove_bookmark(url):
    """Remove um favorito pelo URL."""
    bookmarks = load_bookmarks()
    bookmarks = [b for b in bookmarks if b.get("url") != url]
    save_bookmarks(bookmarks)

def _extract_from_chromium_node(node, result):
    """Função recursiva para extrair favoritos de pastas do Chromium/Brave/Edge."""
    if not isinstance(node, dict):
        return
    if node.get("type") == "url":
        title = node.get("name") or "Sem título"
        url = node.get("url")
        if url and url.startswith(("http://", "https://")):
            result.append({"title": title, "url": url})
    elif "children" in node:
        for child in node["children"]:
            _extract_from_chromium_node(child, result)

def import_from_brave():
    """Importa favoritos do Brave Browser instalado no Windows."""
    pattern = os.path.expandvars(r"%LOCALAPPDATA%\BraveSoftware\Brave-Browser\User Data\*\Bookmarks")
    found_files = glob.glob(pattern)
    if not found_files:
        return 0, "Nenhum perfil do Brave com favoritos foi encontrado."

    imported_items = []
    for file_path in found_files:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                roots = data.get("roots", {})
                for root_key in ["bookmark_bar", "other", "synced"]:
                    if root_key in roots:
                        _extract_from_chromium_node(roots[root_key], imported_items)
        except Exception as e:
            continue

    if not imported_items:
        return 0, "O Brave foi encontrado, mas não contém favoritos salvos."

    # Mescla com favoritos existentes sem duplicar
    current = load_bookmarks()
    current_urls = {b.get("url") for b in current}
    added_count = 0
    for item in imported_items:
        if item["url"] not in current_urls:
            current.append(item)
            current_urls.add(item["url"])
            added_count += 1

    save_bookmarks(current)
    return added_count, f"{added_count} favoritos importados com sucesso do Brave!"

def import_from_edge():
    """Importa favoritos do Microsoft Edge instalado no Windows."""
    pattern = os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\User Data\*\Bookmarks")
    found_files = glob.glob(pattern)
    if not found_files:
        return 0, "Nenhum perfil do Edge com favoritos foi encontrado."

    imported_items = []
    for file_path in found_files:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                roots = data.get("roots", {})
                for root_key in ["bookmark_bar", "other", "synced"]:
                    if root_key in roots:
                        _extract_from_chromium_node(roots[root_key], imported_items)
        except Exception as e:
            continue

    if not imported_items:
        return 0, "O Edge foi encontrado, mas não contém favoritos salvos."

    current = load_bookmarks()
    current_urls = {b.get("url") for b in current}
    added_count = 0
    for item in imported_items:
        if item["url"] not in current_urls:
            current.append(item)
            current_urls.add(item["url"])
            added_count += 1

    save_bookmarks(current)
    return added_count, f"{added_count} favoritos importados com sucesso do Edge!"

def import_from_chrome():
    """Importa favoritos do Google Chrome instalado no Windows."""
    pattern = os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\User Data\*\Bookmarks")
    found_files = glob.glob(pattern)
    if not found_files:
        return 0, "Nenhum perfil do Chrome com favoritos foi encontrado."

    imported_items = []
    for file_path in found_files:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                roots = data.get("roots", {})
                for root_key in ["bookmark_bar", "other", "synced"]:
                    if root_key in roots:
                        _extract_from_chromium_node(roots[root_key], imported_items)
        except Exception as e:
            continue

    current = load_bookmarks()
    current_urls = {b.get("url") for b in current}
    added_count = 0
    for item in imported_items:
        if item["url"] not in current_urls:
            current.append(item)
            current_urls.add(item["url"])
            added_count += 1

    save_bookmarks(current)
    return added_count, f"{added_count} favoritos importados com sucesso do Chrome!"
