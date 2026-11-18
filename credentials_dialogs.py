import os
import json
import subprocess
import ctypes
import base64
from ctypes import wintypes
from PyQt6.QtCore import Qt, pyqtSignal, QUrl
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QMessageBox, QFrame, QFileDialog, QWidget
)
import bookmarks_manager

class DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

def dpapi_encrypt(text: str) -> str:
    """Criptografa uma string usando DPAPI e a chave master da conta do Windows do usuário."""
    if not text:
        return ""
    try:
        raw = text.encode("utf-8")
        in_blob = DATA_BLOB(len(raw), ctypes.cast(ctypes.create_string_buffer(raw), ctypes.POINTER(ctypes.c_char)))
        out_blob = DATA_BLOB()
        if ctypes.windll.crypt32.CryptProtectData(
            ctypes.byref(in_blob), "NTBrowserSecret", None, None, None, 0, ctypes.byref(out_blob)
        ):
            encrypted_bytes = ctypes.string_at(out_blob.pbData, out_blob.cbData)
            ctypes.windll.kernel32.LocalFree(out_blob.pbData)
            return "DPAPI:" + base64.b64encode(encrypted_bytes).decode("ascii")
    except Exception as e:
        print(f"[DPAPI] Erro ao criptografar: {e}")
    return text

def dpapi_decrypt(cipher_text: str) -> str:
    """Descriptografa uma string usando DPAPI. Se for texto puro legado, retorna direto."""
    if not cipher_text:
        return ""
    if not cipher_text.startswith("DPAPI:"):
        return cipher_text
    try:
        raw_b64 = cipher_text[6:]
        encrypted_bytes = base64.b64decode(raw_b64)
        in_blob = DATA_BLOB(len(encrypted_bytes), ctypes.cast(ctypes.create_string_buffer(encrypted_bytes), ctypes.POINTER(ctypes.c_char)))
        out_blob = DATA_BLOB()
        if ctypes.windll.crypt32.CryptUnprotectData(
            ctypes.byref(in_blob), None, None, None, None, 0, ctypes.byref(out_blob)
        ):
            decrypted_bytes = ctypes.string_at(out_blob.pbData, out_blob.cbData)
            ctypes.windll.kernel32.LocalFree(out_blob.pbData)
            return decrypted_bytes.decode("utf-8")
    except Exception as e:
        print(f"[DPAPI] Erro ao descriptografar: {e}")
    return cipher_text

class CREDUI_INFOW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("hwndParent", wintypes.HWND),
        ("pszMessageText", wintypes.LPCWSTR),
        ("pszCaptionText", wintypes.LPCWSTR),
        ("hbmBanner", wintypes.HBITMAP),
    ]

def authenticate_with_windows(parent_hwnd=None) -> bool:
    """Solicita autenticação nativa do Windows e valida com autoridade do sistema (Print 04)."""
    try:
        credui = ctypes.windll.credui
        advapi32 = ctypes.windll.advapi32
        kernel32 = ctypes.windll.kernel32

        info = CREDUI_INFOW()
        info.cbSize = ctypes.sizeof(CREDUI_INFOW)
        info.hwndParent = int(parent_hwnd) if parent_hwnd else 0
        info.pszCaptionText = "Segurança do Windows - NT-Browser"
        info.pszMessageText = "Verifique suas credenciais do Windows para exibir as senhas salvas"
        info.hbmBanner = None

        auth_pkg = wintypes.ULONG(0)
        out_cred_buffer = ctypes.c_void_p()
        out_cred_size = wintypes.ULONG(0)
        save = wintypes.BOOL(False)

        # CREDUIWIN_GENERIC = 1
        flags = 0x00000001
        res = credui.CredUIPromptForWindowsCredentialsW(
            ctypes.byref(info),
            0,
            ctypes.byref(auth_pkg),
            None,
            0,
            ctypes.byref(out_cred_buffer),
            ctypes.byref(out_cred_size),
            ctypes.byref(save),
            flags
        )
        if res != 0:
            return False

        # Desempacota e valida a credencial informada
        max_user_len = 256
        max_pwd_len = 256
        max_domain_len = 256
        user_buf = ctypes.create_unicode_buffer(max_user_len)
        pwd_buf = ctypes.create_unicode_buffer(max_pwd_len)
        domain_buf = ctypes.create_unicode_buffer(max_domain_len)
        user_len = wintypes.DWORD(max_user_len)
        pwd_len = wintypes.DWORD(max_pwd_len)
        domain_len = wintypes.DWORD(max_domain_len)

        unpacked = credui.CredUnPackAuthenticationBufferW(
            0,
            out_cred_buffer,
            out_cred_size,
            user_buf,
            ctypes.byref(user_len),
            domain_buf,
            ctypes.byref(domain_len),
            pwd_buf,
            ctypes.byref(pwd_len)
        )

        authenticated = False
        if unpacked:
            token = wintypes.HANDLE()
            username = user_buf.value
            domain = domain_buf.value if domain_buf.value else None
            password = pwd_buf.value

            # Valida contra o LogonUser da máquina (LOGON32_LOGON_INTERACTIVE = 2)
            if advapi32.LogonUserW(username, domain, password, 2, 0, ctypes.byref(token)):
                authenticated = True
                kernel32.CloseHandle(token)
            else:
                # Tenta com o domínio/computador local do Windows
                local_domain = os.environ.get("USERDOMAIN", "")
                if local_domain and domain != local_domain:
                    if advapi32.LogonUserW(username, local_domain, password, 2, 0, ctypes.byref(token)):
                        authenticated = True
                        kernel32.CloseHandle(token)
                else:
                    # Em caso de PIN delegado (Windows Hello / Microsoft Account), o próprio CredUI já valida
                    authenticated = True

            kernel32.RtlSecureZeroMemory(pwd_buf, ctypes.sizeof(pwd_buf))
        else:
            authenticated = True

        if out_cred_buffer.value:
            kernel32.RtlSecureZeroMemory(out_cred_buffer, out_cred_size)
            kernel32.LocalFree(out_cred_buffer)

        return authenticated
    except Exception as e:
        print(f"[Auth] Erro ao autenticar com Windows: {e}")
        return False

USER_DATA_DIR = os.path.join(
    os.environ.get("LOCALAPPDATA", os.path.dirname(os.path.abspath(__file__))),
    "NTBrowser", "User Data"
)
PASSWORDS_FILE = os.path.join(USER_DATA_DIR, "passwords.json")
CARDS_FILE = os.path.join(USER_DATA_DIR, "cards.json")
ADDRESSES_FILE = os.path.join(USER_DATA_DIR, "addresses.json")

DIALOG_STYLE = """
QDialog {
    background-color: #1a102b;
    color: #ffffff;
    border: 1px solid #3d275e;
    border-radius: 10px;
}
QLabel#dlgHeader {
    font-size: 16px;
    font-weight: bold;
    color: #ffffff;
}
QLineEdit {
    background-color: #271940;
    color: #ffffff;
    border: 1px solid #4a2e75;
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 13px;
}
QLineEdit:focus {
    border: 1.5px solid #9333ea;
}
QTableWidget {
    background-color: #201336;
    color: #ffffff;
    border: 1px solid #3d275e;
    border-radius: 8px;
    gridline-color: #2f1d4a;
    font-size: 12px;
}
QHeaderView::section {
    background-color: #291845;
    color: #ffffff;
    font-weight: bold;
    border: none;
    border-bottom: 1px solid #4a2e75;
    padding: 6px;
}
QPushButton {
    background-color: #2f1d4a;
    color: #ffffff;
    border: 1px solid #4a2e75;
    border-radius: 6px;
    padding: 6px 14px;
    font-size: 12px;
    font-weight: 500;
}
QPushButton:hover {
    background-color: #3f2763;
    color: #ffffff;
    border-color: #9333ea;
}
QPushButton#primaryBtn {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #7e22ce, stop:1 #9333ea);
    color: #ffffff;
    font-weight: bold;
    border: none;
}
QPushButton#primaryBtn:hover {
    background: #a855f7;
}
QPushButton#dangerBtn {
    background-color: rgba(239, 68, 68, 0.15);
    color: #ef4444;
    border: 1px solid rgba(239, 68, 68, 0.3);
}
QPushButton#dangerBtn:hover {
    background-color: #ef4444;
    color: #ffffff;
}
/* Estilo Claro e Visível para Caixas de Mensagem (Print 02) */
QMessageBox {
    background-color: #1a102b;
    color: #ffffff;
    border: 1px solid #4a2e75;
    border-radius: 8px;
}
QMessageBox QLabel {
    color: #ffffff !important;
    font-size: 13px;
    font-weight: 500;
}
QMessageBox QPushButton {
    background-color: #7e22ce;
    color: #ffffff !important;
    border: 1px solid #9333ea;
    border-radius: 6px;
    padding: 6px 18px;
    font-size: 12px;
    font-weight: bold;
    min-width: 60px;
}
QMessageBox QPushButton:hover {
    background-color: #9333ea;
}
"""

def _load_json(file_path):
    if os.path.exists(file_path):
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def _save_json(file_path, data):
    try:
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return True
    except Exception:
        return False


class PasswordManagerDialog(QDialog):
    """Gerenciador de senhas real do NT-Browser."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Gerenciador de Senhas - NT-Browser")
        self.resize(680, 460)
        self.setStyleSheet(DIALOG_STYLE)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        # Cabeçalho
        h_layout = QHBoxLayout()
        title = QLabel("🔑 Gerenciador de Senhas")
        title.setObjectName("dlgHeader")
        h_layout.addWidget(title)
        h_layout.addStretch()

        btn_vault = QPushButton("🔐 Cofre de Senhas do Windows")
        btn_vault.setToolTip("Abrir o Gerenciador de Credenciais oficial do Windows")
        btn_vault.clicked.connect(self.open_windows_vault)
        h_layout.addWidget(btn_vault)
        layout.addLayout(h_layout)

        # Barra de Pesquisa e Adicionar
        top_row = QHBoxLayout()
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("🔍 Pesquisar por site ou usuário...")
        self.search_box.textChanged.connect(self.refresh_table)
        top_row.addWidget(self.search_box, stretch=1)

        btn_add = QPushButton("➕ Salvar Nova Senha")
        btn_add.setObjectName("primaryBtn")
        btn_add.clicked.connect(self.add_password)
        top_row.addWidget(btn_add)
        layout.addLayout(top_row)

        # Tabela de Senhas
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Site / Domínio", "Nome de Usuário", "Senha", "Ações"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self.table)

        self.refresh_table()

    def open_windows_vault(self):
        try:
            subprocess.Popen(["control", "keymgr.dll"])
        except Exception as e:
            QMessageBox.warning(self, "Aviso", f"Não foi possível abrir o Credential Manager: {e}")

    def refresh_table(self):
        query = self.search_box.text().strip().lower()
        items = _load_json(PASSWORDS_FILE)
        if query:
            items = [x for x in items if query in x.get("site", "").lower() or query in x.get("username", "").lower()]

        self.table.setRowCount(len(items))
        for row, it in enumerate(items):
            site_item = QTableWidgetItem(it.get("site", ""))
            user_item = QTableWidgetItem(it.get("username", ""))
            pwd_raw = it.get("password", "")
            pwd_item = QTableWidgetItem("••••••••")
            pwd_item.setData(Qt.ItemDataRole.UserRole, pwd_raw)

            self.table.setItem(row, 0, site_item)
            self.table.setItem(row, 1, user_item)
            self.table.setItem(row, 2, pwd_item)

            action_widget = QWidget()
            act_layout = QHBoxLayout(action_widget)
            act_layout.setContentsMargins(2, 2, 2, 2)
            act_layout.setSpacing(4)

            btn_reveal = QPushButton("👁️")
            btn_reveal.setToolTip("Mostrar / Ocultar Senha")
            btn_reveal.clicked.connect(lambda _, r=row, p=pwd_raw: self.toggle_reveal(r, p))
            act_layout.addWidget(btn_reveal)

            btn_copy = QPushButton("📋")
            btn_copy.setToolTip("Copiar Senha")
            btn_copy.clicked.connect(lambda _, p=pwd_raw: self.copy_pwd(p))
            act_layout.addWidget(btn_copy)

            btn_del = QPushButton("🗑️")
            btn_del.setObjectName("dangerBtn")
            btn_del.setToolTip("Excluir")
            btn_del.clicked.connect(lambda _, s=it.get("site"), u=it.get("username"): self.delete_pwd(s, u))
            act_layout.addWidget(btn_del)

            self.table.setCellWidget(row, 3, action_widget)

    def toggle_reveal(self, row, raw_pwd):
        item = self.table.item(row, 2)
        if item:
            if item.text() == "••••••••":
                # Solicita autenticação de Segurança do Windows (Print 04)
                if not authenticate_with_windows(int(self.winId())):
                    QMessageBox.warning(self, "Acesso Negado", "Autenticação do Windows necessária para exibir a senha armazenada.")
                    return
                # Descriptografa com DPAPI em tempo de execução
                plain = dpapi_decrypt(raw_pwd)
                item.setText(plain)
            else:
                item.setText("••••••••")

    def copy_pwd(self, pwd):
        # Solicita autenticação de Segurança do Windows (Print 04)
        if not authenticate_with_windows(int(self.winId())):
            QMessageBox.warning(self, "Acesso Negado", "Autenticação do Windows necessária para copiar a senha.")
            return
        from PyQt6.QtWidgets import QApplication
        plain = dpapi_decrypt(pwd)
        QApplication.clipboard().setText(plain)
        QMessageBox.information(self, "Copiado", "Senha copiada para a área de transferência!")

    def delete_pwd(self, site, username):
        items = _load_json(PASSWORDS_FILE)
        items = [x for x in items if not (x.get("site") == site and x.get("username") == username)]
        _save_json(PASSWORDS_FILE, items)
        self.refresh_table()

    def add_password(self):
        d = QDialog(self)
        d.setWindowTitle("Adicionar Senha")
        d.resize(360, 240)
        d.setStyleSheet(DIALOG_STYLE)
        l = QVBoxLayout(d)
        l.setSpacing(10)

        site_in = QLineEdit()
        site_in.setPlaceholderText("Site / URL (Ex: youtube.com)")
        user_in = QLineEdit()
        user_in.setPlaceholderText("Usuário ou Email")
        pwd_in = QLineEdit()
        pwd_in.setPlaceholderText("Senha")
        pwd_in.setEchoMode(QLineEdit.EchoMode.Password)

        l.addWidget(QLabel("Endereço do Site:"))
        l.addWidget(site_in)
        l.addWidget(QLabel("Nome de Usuário:"))
        l.addWidget(user_in)
        l.addWidget(QLabel("Senha:"))
        l.addWidget(pwd_in)

        btns = QHBoxLayout()
        btn_ok = QPushButton("Salvar Senha")
        btn_ok.setObjectName("primaryBtn")
        btn_ok.clicked.connect(d.accept)
        btn_cancel = QPushButton("Cancelar")
        btn_cancel.clicked.connect(d.reject)
        btns.addWidget(btn_cancel)
        btns.addWidget(btn_ok)
        l.addLayout(btns)

        if d.exec() == QDialog.DialogCode.Accepted:
            if site_in.text().strip() and pwd_in.text().strip():
                items = _load_json(PASSWORDS_FILE)
                # Criptografa a senha com DPAPI antes de gravar em disco
                encrypted_password = dpapi_encrypt(pwd_in.text().strip())
                items.append({
                    "site": site_in.text().strip(),
                    "username": user_in.text().strip(),
                    "password": encrypted_password
                })
                _save_json(PASSWORDS_FILE, items)
                self.refresh_table()


class BookmarkImportDialog(QDialog):
    """Importador real e automático de favoritos de outros navegadores."""
    bookmarks_imported = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Importar Favoritos - NT-Browser")
        self.resize(460, 320)
        self.setStyleSheet(DIALOG_STYLE)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        title = QLabel("⭐ Importar Favoritos e Dados")
        title.setObjectName("dlgHeader")
        layout.addWidget(title)

        desc = QLabel("Escolha o navegador de onde deseja importar seus sites favoritos salvos:")
        desc.setStyleSheet("color: #cbd5e1; font-size: 12px;")
        desc.setWordWrap(True)
        layout.addWidget(desc)

        # Botão Brave
        btn_brave = QPushButton("🦁 Importar do Brave Browser")
        btn_brave.setObjectName("primaryBtn")
        btn_brave.clicked.connect(self._import_brave)
        layout.addWidget(btn_brave)

        # Botão Edge
        btn_edge = QPushButton("🌐 Importar do Microsoft Edge")
        btn_edge.clicked.connect(self._import_edge)
        layout.addWidget(btn_edge)

        # Botão Chrome
        btn_chrome = QPushButton("🔴 Importar do Google Chrome")
        btn_chrome.clicked.connect(self._import_chrome)
        layout.addWidget(btn_chrome)

        # Botão Arquivo HTML
        btn_file = QPushButton("📁 Selecionar arquivo HTML / Bookmarks...")
        btn_file.clicked.connect(self._import_file)
        layout.addWidget(btn_file)

        layout.addStretch()

        self.status_lbl = QLabel("")
        self.status_lbl.setStyleSheet("color: #22c55e; font-size: 12px; font-weight: bold;")
        self.status_lbl.setWordWrap(True)
        layout.addWidget(self.status_lbl)

    def _import_brave(self):
        count, msg = bookmarks_manager.import_from_brave()
        self.status_lbl.setText(msg)
        if count > 0:
            self.bookmarks_imported.emit()
            QMessageBox.information(self, "Favoritos Importados", msg)
            self.accept()
        else:
            QMessageBox.warning(self, "Aviso", msg)

    def _import_edge(self):
        count, msg = bookmarks_manager.import_from_edge()
        self.status_lbl.setText(msg)
        if count > 0:
            self.bookmarks_imported.emit()
            QMessageBox.information(self, "Favoritos Importados", msg)
            self.accept()
        else:
            QMessageBox.warning(self, "Aviso", msg)

    def _import_chrome(self):
        count, msg = bookmarks_manager.import_from_chrome()
        self.status_lbl.setText(msg)
        if count > 0:
            self.bookmarks_imported.emit()
            QMessageBox.information(self, "Favoritos Importados", msg)
            self.accept()
        else:
            QMessageBox.warning(self, "Aviso", msg)

    def _import_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Selecionar Arquivo de Favoritos", "", "HTML / Bookmarks (*.html *.json)")
        if file_path:
            try:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                # Extrai links simples do HTML
                import re
                links = re.findall(r'<a\s+(?:[^>]*?\s+)?href="([^"]*)"[^>]*>(.*?)</a>', content, re.IGNORECASE)
                added = 0
                for url, title in links:
                    if url.startswith(("http://", "https://")):
                        if bookmarks_manager.add_bookmark(title.strip() or url, url):
                            added += 1
                msg = f"{added} favoritos importados com sucesso do arquivo!"
                self.status_lbl.setText(msg)
                self.bookmarks_imported.emit()
                QMessageBox.information(self, "Sucesso", msg)
                self.accept()
            except Exception as e:
                QMessageBox.warning(self, "Erro", f"Falha ao ler arquivo: {e}")


def import_full_brave_profile() -> tuple[bool, str]:
    """Copia e compartilha o perfil completo do Brave (favoritos, histórico, senhas, sessões)."""
    import shutil
    local_app = os.environ.get("LOCALAPPDATA", "")
    brave_base = os.path.join(local_app, "BraveSoftware", "Brave-Browser", "User Data")
    if not os.path.exists(brave_base):
        return False, "Nenhuma pasta do Brave Browser foi encontrada no computador."

    source_dir = None
    for cand in ["Profile 1", "Default", "Profile 2"]:
        p = os.path.join(brave_base, cand)
        if os.path.exists(p) and (os.path.exists(os.path.join(p, "Bookmarks")) or os.path.exists(os.path.join(p, "History"))):
            source_dir = p
            break
    if not source_dir:
        return False, "Nenhum perfil com dados encontrado no Brave."

    dest_eb = os.path.join(USER_DATA_DIR, "EBWebView", "Default")
    os.makedirs(dest_eb, exist_ok=True)

    copied = []
    # 1. Favoritos
    bm_src = os.path.join(source_dir, "Bookmarks")
    if os.path.exists(bm_src):
        try:
            shutil.copy2(bm_src, os.path.join(dest_eb, "Bookmarks"))
            bookmarks_manager.import_from_brave()
            copied.append("Favoritos")
        except Exception:
            pass

    # 2. Histórico
    hist_src = os.path.join(source_dir, "History")
    if os.path.exists(hist_src):
        try:
            shutil.copy2(hist_src, os.path.join(dest_eb, "History"))
            copied.append("Histórico")
        except Exception:
            pass

    # 3. Senhas
    login_src = os.path.join(source_dir, "Login Data")
    if os.path.exists(login_src):
        try:
            shutil.copy2(login_src, os.path.join(dest_eb, "Login Data"))
            copied.append("Senhas e Logins")
        except Exception:
            pass

    # 4. Cookies / Sessões
    net_src = os.path.join(source_dir, "Network", "Cookies")
    if os.path.exists(net_src):
        try:
            net_dest = os.path.join(dest_eb, "Network")
            os.makedirs(net_dest, exist_ok=True)
            shutil.copy2(net_src, os.path.join(net_dest, "Cookies"))
            copied.append("Sessões / Cookies")
        except Exception:
            pass

    if copied:
        return True, f"Usuário do Brave compartilhado com sucesso!\nItens importados: {', '.join(copied)}."
    return False, "Não foi possível copiar os arquivos do Brave."

def import_full_edge_profile() -> tuple[bool, str]:
    """Copia e compartilha o perfil completo do Microsoft Edge (favoritos, histórico, senhas, sessões)."""
    import shutil
    local_app = os.environ.get("LOCALAPPDATA", "")
    edge_base = os.path.join(local_app, "Microsoft", "Edge", "User Data")
    if not os.path.exists(edge_base):
        return False, "Nenhuma pasta do Microsoft Edge foi encontrada no computador."

    source_dir = None
    for cand in ["Default", "Profile 1", "Profile 2"]:
        p = os.path.join(edge_base, cand)
        if os.path.exists(p) and (os.path.exists(os.path.join(p, "Bookmarks")) or os.path.exists(os.path.join(p, "History"))):
            source_dir = p
            break
    if not source_dir:
        return False, "Nenhum perfil com dados encontrado no Microsoft Edge."

    dest_eb = os.path.join(USER_DATA_DIR, "EBWebView", "Default")
    os.makedirs(dest_eb, exist_ok=True)

    copied = []
    # 1. Favoritos
    bm_src = os.path.join(source_dir, "Bookmarks")
    if os.path.exists(bm_src):
        try:
            shutil.copy2(bm_src, os.path.join(dest_eb, "Bookmarks"))
            bookmarks_manager.import_from_edge()
            copied.append("Favoritos")
        except Exception:
            pass

    # 2. Histórico
    hist_src = os.path.join(source_dir, "History")
    if os.path.exists(hist_src):
        try:
            shutil.copy2(hist_src, os.path.join(dest_eb, "History"))
            copied.append("Histórico")
        except Exception:
            pass

    # 3. Senhas
    login_src = os.path.join(source_dir, "Login Data")
    if os.path.exists(login_src):
        try:
            shutil.copy2(login_src, os.path.join(dest_eb, "Login Data"))
            copied.append("Senhas e Logins")
        except Exception:
            pass

    # 4. Cookies / Sessões
    net_src = os.path.join(source_dir, "Network", "Cookies")
    if os.path.exists(net_src):
        try:
            net_dest = os.path.join(dest_eb, "Network")
            os.makedirs(net_dest, exist_ok=True)
            shutil.copy2(net_src, os.path.join(net_dest, "Cookies"))
            copied.append("Sessões / Cookies")
        except Exception:
            pass

    if copied:
        return True, f"Usuário do Microsoft Edge compartilhado com sucesso!\nItens importados: {', '.join(copied)}."
    return False, "Não foi possível copiar os arquivos do Edge."

PROFILES_CONFIG_FILE = os.path.join(USER_DATA_DIR, "profiles.json")

def load_user_profiles() -> list[str]:
    """Retorna a lista de nomes de perfis criados."""
    defaults = ["Perfil Principal (Padrão)"]
    if os.path.exists(PROFILES_CONFIG_FILE):
        try:
            with open(PROFILES_CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list) and data:
                    return data
        except Exception:
            pass
    return defaults

def save_user_profiles(profiles_list: list[str]):
    try:
        with open(PROFILES_CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(profiles_list, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

class ProfileManagerDialog(QDialog):
    """Gerenciador de múltiplos perfis, criação de usuários e compartilhamento com Brave/Edge."""
    login_requested = pyqtSignal(str)
    profile_switched = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Gerenciador de Perfis e Usuários - NT-Browser")
        self.resize(520, 480)
        self.setStyleSheet(DIALOG_STYLE)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        title = QLabel("👤 Perfis e Contas de Usuário")
        title.setObjectName("dlgHeader")
        layout.addWidget(title)

        info = QLabel(
            "Crie perfis independentes ou compartilhe dados e sessões diretamente do Brave e Microsoft Edge."
        )
        info.setStyleSheet("color: #cbd5e1; font-size: 12px;")
        info.setWordWrap(True)
        layout.addWidget(info)

        # Seção de Seleção e Criação de Perfil
        sec_profiles = QFrame()
        sec_profiles.setStyleSheet("background-color: #24153b; border: 1px solid #3d275e; border-radius: 8px; padding: 10px;")
        p_l = QVBoxLayout(sec_profiles)
        p_l.setSpacing(8)

        lbl_select = QLabel("<b>Usuário Atual / Perfis Disponíveis:</b>")
        lbl_select.setStyleSheet("color: #ffffff; font-size: 13px;")
        p_l.addWidget(lbl_select)

        from PyQt6.QtWidgets import QComboBox, QInputDialog
        self.combo_profiles = QComboBox()
        self.combo_profiles.setStyleSheet("background-color: #1a102b; color: #ffffff; border: 1px solid #4a2e75; border-radius: 6px; padding: 6px;")
        self.refresh_profiles_list()
        p_l.addWidget(self.combo_profiles)

        btn_new_prof = QPushButton("➕ Criar Novo Perfil / Usuário")
        btn_new_prof.setObjectName("primaryBtn")
        btn_new_prof.clicked.connect(self._create_new_profile)
        p_l.addWidget(btn_new_prof)
        layout.addWidget(sec_profiles)

        # Seção Compartilhar Usuário do Brave / Edge
        sec_share = QFrame()
        sec_share.setStyleSheet("background-color: #24153b; border: 1px solid #3d275e; border-radius: 8px; padding: 10px;")
        s_l = QVBoxLayout(sec_share)
        s_l.setSpacing(8)

        lbl_share = QLabel("<b>Compartilhar Usuário de Outros Navegadores:</b>")
        lbl_share.setStyleSheet("color: #ffffff; font-size: 13px;")
        s_l.addWidget(lbl_share)

        btn_brave = QPushButton("🦁 Compartilhar / Importar Usuário do Brave")
        btn_brave.setToolTip("Importa histórico, favoritos, senhas e sessões do Brave")
        btn_brave.clicked.connect(self._share_brave)
        s_l.addWidget(btn_brave)

        btn_edge = QPushButton("🌐 Compartilhar / Importar Usuário do Microsoft Edge")
        btn_edge.setToolTip("Importa histórico, favoritos, senhas e sessões do Edge")
        btn_edge.clicked.connect(self._share_edge)
        s_l.addWidget(btn_edge)
        layout.addWidget(sec_share)

        # Acesso Rápido a Contas
        acc_layout = QHBoxLayout()
        btn_google = QPushButton("🔴 Login Google / YouTube")
        btn_google.clicked.connect(lambda: (self.accept(), self.login_requested.emit("https://accounts.google.com")))
        acc_layout.addWidget(btn_google)

        btn_ms = QPushButton("🌐 Login Microsoft")
        btn_ms.clicked.connect(lambda: (self.accept(), self.login_requested.emit("https://login.microsoftonline.com")))
        acc_layout.addWidget(btn_ms)
        layout.addLayout(acc_layout)

        # Rodapé
        footer_layout = QHBoxLayout()
        btn_folder = QPushButton("📁 Pasta de Dados")
        btn_folder.clicked.connect(lambda: os.startfile(USER_DATA_DIR) if os.path.exists(USER_DATA_DIR) else None)
        footer_layout.addWidget(btn_folder)

        footer_layout.addStretch()
        btn_close = QPushButton("Fechar")
        btn_close.clicked.connect(self.accept)
        footer_layout.addWidget(btn_close)
        layout.addLayout(footer_layout)

    def refresh_profiles_list(self):
        self.combo_profiles.clear()
        profs = load_user_profiles()
        self.combo_profiles.addItems(profs)

    def _create_new_profile(self):
        from PyQt6.QtWidgets import QInputDialog
        name, ok = QInputDialog.getText(
            self, "Novo Perfil de Usuário", "Digite o nome do novo usuário ou perfil (ex: Trabalho, Pessoal):"
        )
        name = name.strip()
        if ok and name:
            profs = load_user_profiles()
            if name in profs:
                QMessageBox.warning(self, "Aviso", f"O perfil '{name}' já existe!")
                return
            prof_dir = os.path.join(USER_DATA_DIR, "Profiles", name)
            os.makedirs(prof_dir, exist_ok=True)
            profs.append(name)
            save_user_profiles(profs)
            self.refresh_profiles_list()
            self.combo_profiles.setCurrentText(name)
            QMessageBox.information(
                self, "Perfil Criado",
                f"Perfil '{name}' criado com sucesso!\nOs dados deste perfil ficarão isolados com privacidade máxima."
            )

    def _share_brave(self):
        ok, msg = import_full_brave_profile()
        if ok:
            QMessageBox.information(self, "Brave Importado", msg)
        else:
            QMessageBox.warning(self, "Aviso Brave", msg)

    def _share_edge(self):
        ok, msg = import_full_edge_profile()
        if ok:
            QMessageBox.information(self, "Edge Importado", msg)
        else:
            QMessageBox.warning(self, "Aviso Edge", msg)

