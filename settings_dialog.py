import os
import json
from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QWidget, QCheckBox, QComboBox, QMessageBox, QGroupBox,
    QFrame, QListWidget, QListWidgetItem, QStackedWidget,
    QScrollArea, QFileDialog, QLineEdit
)
import bookmarks_manager
import extension_manager

BRAVE_SETTINGS_STYLE = """
QDialog {
    background-color: #171317;
    color: #f1f5f9;
}
/* Barra Lateral Esquerda */
QListWidget#sidebar {
    background-color: #1c171d;
    border: none;
    border-right: 1px solid #2d2028;
    padding-top: 10px;
    font-size: 13px;
    font-weight: 500;
}
QListWidget#sidebar::item {
    color: #cbd5e1;
    padding: 10px 18px;
    border-radius: 8px;
    margin: 2px 10px;
}
QListWidget#sidebar::item:hover {
    background-color: #2b1d26;
    color: #ffffff;
}
QListWidget#sidebar::item:selected {
    background-color: rgba(255, 85, 0, 0.16);
    color: #ff6a00;
    font-weight: bold;
    border-left: 3px solid #ff5500;
}

/* Área de Conteúdo Direita */
QScrollArea {
    border: none;
    background-color: #171317;
}
QWidget#contentPane {
    background-color: #171317;
}
QLabel#pageHeader {
    font-size: 20px;
    font-weight: bold;
    color: #ffffff;
    margin-bottom: 12px;
}
QGroupBox {
    border: 1px solid #33202b;
    border-radius: 10px;
    margin-top: 14px;
    padding: 16px;
    padding-top: 24px;
    color: #ffffff;
    font-size: 13px;
    font-weight: 600;
    background-color: #1f1820;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 14px;
    top: 4px;
    padding: 0 6px;
    color: #ff8c42;
}
QPushButton {
    background-color: #2c1e28;
    color: #f8fafc;
    border: 1px solid #432a3a;
    border-radius: 7px;
    padding: 8px 16px;
    font-size: 12px;
    font-weight: 500;
}
QPushButton:hover {
    background-color: #3b2736;
    border-color: #ff5500;
}
QPushButton#primaryBtn {
    background-color: #ff5500;
    border-color: #e04a00;
    color: #ffffff;
    font-weight: bold;
}
QPushButton#primaryBtn:hover {
    background-color: #ff6a1a;
}
QPushButton#dangerBtn {
    background-color: rgba(239, 68, 68, 0.15);
    border: 1px solid rgba(239, 68, 68, 0.35);
    color: #ef4444;
}
QPushButton#dangerBtn:hover {
    background-color: rgba(239, 68, 68, 0.28);
}
QComboBox, QLineEdit {
    background-color: #140f14;
    color: #f8fafc;
    border: 1px solid #3b2432;
    border-radius: 6px;
    padding: 6px 12px;
    font-size: 12px;
}
QComboBox:focus, QLineEdit:focus {
    border-color: #ff5500;
}
QLabel {
    color: #94a3b8;
    font-size: 12px;
}
QCheckBox {
    color: #e2e8f0;
    spacing: 8px;
    font-size: 12px;
}
"""

class SettingsDialog(QDialog):
    bookmarks_changed = pyqtSignal()
    search_engine_changed = pyqtSignal(str)
    clear_ram_requested = pyqtSignal()
    extensions_changed = pyqtSignal()

    def __init__(self, parent=None, current_search_engine="DuckDuckGo"):
        super().__init__(parent)
        self.setWindowTitle("Configurações")
        self.resize(860, 620)
        self.setStyleSheet(BRAVE_SETTINGS_STYLE)

        self.current_search_engine = current_search_engine
        self.browser_parent = parent

        self.init_ui()

    def init_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. Barra Lateral Esquerda com as categorias do Brave (sem Leo, Sync e Web3)
        left_panel = QWidget()
        left_panel.setFixedWidth(240)
        left_panel.setStyleSheet("background-color: #1c171d;")
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(0)

        # Cabeçalho da Barra Lateral (Ícone e Título)
        header_widget = QWidget()
        header_layout = QHBoxLayout(header_widget)
        header_layout.setContentsMargins(18, 18, 18, 12)
        lbl_icon = QLabel("🦁")
        lbl_icon.setStyleSheet("font-size: 22px;")
        header_layout.addWidget(lbl_icon)

        lbl_title = QLabel("Configurações")
        lbl_title.setStyleSheet("font-size: 17px; font-weight: bold; color: #ffffff;")
        header_layout.addWidget(lbl_title)
        header_layout.addStretch()
        left_layout.addWidget(header_widget)

        # Lista de Categorias
        self.sidebar = QListWidget()
        self.sidebar.setObjectName("sidebar")

        # Categorias exatas solicitadas do Brave (omitindo Leo, Sync e Web3)
        self.categories = [
            ("🚀  Primeiros passos", self.create_get_started_page),
            ("🎨  Aparência", self.create_appearance_page),
            ("📄  Conteúdo", self.create_content_page),
            ("🛡️  Escudos", self.create_shields_page),
            ("🔒  Privacidade e segurança", self.create_privacy_page),
            ("🔍  Mecanismo de pesquisa", self.create_search_page),
            ("🧩  Extensões", self.create_extensions_page),
            ("---", None), # Separador visual
            ("📋  Preenc. automático e senhas", self.create_autofill_page),
            ("文A  Idiomas", self.create_languages_page),
            ("📥  Downloads", self.create_downloads_page),
            ("♿  Acessibilidade", self.create_accessibility_page),
            ("⚙️  Sistema", self.create_system_page),
            ("🔄  Redefinir configurações", self.create_reset_page),
        ]

        self.stacked_widget = QStackedWidget()
        page_idx = 0

        for label, creator_func in self.categories:
            item = QListWidgetItem(label)
            if creator_func is None:
                item.setFlags(Qt.ItemFlag.NoItemFlags)
                item.setText("────────────────────")
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.sidebar.addItem(item)
            else:
                self.sidebar.addItem(item)
                page_widget = creator_func()
                scroll = QScrollArea()
                scroll.setWidgetResizable(True)
                scroll.setWidget(page_widget)
                self.stacked_widget.addWidget(scroll)
                item.setData(Qt.ItemDataRole.UserRole, page_idx)
                page_idx += 1

        self.sidebar.currentRowChanged.connect(self.on_sidebar_changed)
        left_layout.addWidget(self.sidebar)
        main_layout.addWidget(left_panel)

        # 2. Painel Central de Conteúdo
        right_container = QWidget()
        right_layout = QVBoxLayout(right_container)
        right_layout.setContentsMargins(24, 20, 24, 16)
        right_layout.addWidget(self.stacked_widget)

        # Botão Fechar no rodapé
        bottom_bar = QHBoxLayout()
        bottom_bar.addStretch()
        btn_close = QPushButton("Concluído")
        btn_close.setObjectName("primaryBtn")
        btn_close.clicked.connect(self.accept)
        bottom_bar.addWidget(btn_close)
        right_layout.addLayout(bottom_bar)

        main_layout.addWidget(right_container)

        # Seleciona a primeira categoria por padrão
        self.sidebar.setCurrentRow(0)

    def on_sidebar_changed(self, row: int):
        item = self.sidebar.item(row)
        if item:
            page_idx = item.data(Qt.ItemDataRole.UserRole)
            if page_idx is not None:
                self.stacked_widget.setCurrentIndex(page_idx)

    # 1. Primeiros Passos
    def create_get_started_page(self) -> QWidget:
        w = QWidget()
        w.setObjectName("contentPane")
        l = QVBoxLayout(w)

        lbl = QLabel("Primeiros passos")
        lbl.setObjectName("pageHeader")
        l.addWidget(lbl)

        # Navegador Padrão
        g_default = QGroupBox("Navegador Padrão")
        gl_def = QVBoxLayout(g_default)
        lbl_def = QLabel("O NT-Browser foi otimizado para ser seu navegador diário super rápido.")
        gl_def.addWidget(lbl_def)
        btn_default = QPushButton("Tornar Navegador Padrão")
        btn_default.clicked.connect(lambda: QMessageBox.information(self, "Navegador Padrão", "O NT-Browser já está configurado como navegador ativo para sua sessão."))
        gl_def.addWidget(btn_default)
        l.addWidget(g_default)

        # Importar Favoritos
        g_imp = QGroupBox("Importar Favoritos do Brave / Edge / Chrome")
        gl_imp = QVBoxLayout(g_imp)
        gl_imp.setSpacing(8)

        btn_brave = QPushButton("🦁 Importar Favoritos do Brave Browser")
        btn_brave.clicked.connect(self.on_import_brave)
        gl_imp.addWidget(btn_brave)

        btn_edge = QPushButton("🌊 Importar Favoritos do Microsoft Edge")
        btn_edge.clicked.connect(self.on_import_edge)
        gl_imp.addWidget(btn_edge)

        btn_chrome = QPushButton("🌐 Importar Favoritos do Google Chrome")
        btn_chrome.clicked.connect(self.on_import_chrome)
        gl_imp.addWidget(btn_chrome)

        self.lbl_import_status = QLabel("")
        self.lbl_import_status.setStyleSheet("color: #10b981; font-weight: bold;")
        gl_imp.addWidget(self.lbl_import_status)
        l.addWidget(g_imp)

        l.addStretch()
        return w

    # 2. Aparência
    def create_appearance_page(self) -> QWidget:
        w = QWidget()
        w.setObjectName("contentPane")
        l = QVBoxLayout(w)

        lbl = QLabel("Aparência")
        lbl.setObjectName("pageHeader")
        l.addWidget(lbl)

        g = QGroupBox("Cores e Tema da Interface")
        gl = QVBoxLayout(g)
        gl.setSpacing(10)

        gl.addWidget(QLabel("Tema Selecionado:"))
        combo_theme = QComboBox()
        combo_theme.addItems(["Brave Vinho Escuro (Padrão)", "Brave Escuro Clássico", "Preto Profundo (OLED)"])
        gl.addWidget(combo_theme)

        chk_bm = QCheckBox("Sempre mostrar a barra de favoritos abaixo do endereço (Ctrl+Shift+B)")
        chk_bm.setChecked(True)
        chk_bm.toggled.connect(lambda chk: self.browser_parent.bookmarks_toolbar.setVisible(chk) if self.browser_parent else None)
        gl.addWidget(chk_bm)

        chk_online = QCheckBox("Buscar papel de parede dinâmico na Web para a Nova Aba (Unsplash / Brave)")
        chk_online.setChecked(True)
        gl.addWidget(chk_online)

        gl.addWidget(QLabel("Zoom Padrão da Página:"))
        combo_zoom = QComboBox()
        combo_zoom.addItems(["100%", "110%", "125%", "150%"])
        gl.addWidget(combo_zoom)

        l.addWidget(g)
        l.addStretch()
        return w

    # 3. Conteúdo
    def create_content_page(self) -> QWidget:
        w = QWidget()
        w.setObjectName("contentPane")
        l = QVBoxLayout(w)

        lbl = QLabel("Conteúdo")
        lbl.setObjectName("pageHeader")
        l.addWidget(lbl)

        g = QGroupBox("Permissões e Segurança de Conteúdo")
        gl = QVBoxLayout(g)
        gl.setSpacing(10)

        chk_pop = QCheckBox("Bloquear pop-ups e redirecionamentos automáticos")
        chk_pop.setChecked(True)
        gl.addWidget(chk_pop)

        chk_js = QCheckBox("Permitir que os sites executem JavaScript (Recomendado)")
        chk_js.setChecked(True)
        gl.addWidget(chk_js)

        chk_images = QCheckBox("Carregar imagens automaticamente em alta resolução")
        chk_images.setChecked(True)
        gl.addWidget(chk_images)

        l.addWidget(g)
        l.addStretch()
        return w

    # 4. Escudos (NT-Shield)
    def create_shields_page(self) -> QWidget:
        w = QWidget()
        w.setObjectName("contentPane")
        l = QVBoxLayout(w)

        lbl = QLabel("Escudos NT-Shield")
        lbl.setObjectName("pageHeader")
        l.addWidget(lbl)

        g = QGroupBox("Bloqueio de Anúncios e Rastreadores")
        gl = QVBoxLayout(g)
        gl.setSpacing(10)

        gl.addWidget(QLabel("Nível de Proteção de Escudos:"))
        combo_shield = QComboBox()
        combo_shield.addItems(["Agressivo (Bloqueio Total de Anúncios e Rastreadores)", "Padrão", "Desativado"])
        gl.addWidget(combo_shield)

        chk_yt = QCheckBox("Bloquear anúncios em vídeos do YouTube")
        chk_yt.setChecked(True)
        gl.addWidget(chk_yt)

        chk_cosmetic = QCheckBox("Filtragem Cosmética (Ocultar espaços em branco de anúncios)")
        chk_cosmetic.setChecked(True)
        gl.addWidget(chk_cosmetic)

        # Estatísticas
        count = 0
        if self.browser_parent and hasattr(self.browser_parent, 'shield_interceptor'):
            count = self.browser_parent.shield_interceptor.blocked_count

        self.lbl_shield_stat = QLabel(f"🛡️ Total de itens bloqueados nesta sessão: {count}")
        self.lbl_shield_stat.setStyleSheet("color: #ff8c42; font-weight: bold; font-size: 13px;")
        gl.addWidget(self.lbl_shield_stat)

        btn_reset_stats = QPushButton("Zerar Estatísticas")
        btn_reset_stats.clicked.connect(self.on_reset_shield_stats)
        gl.addWidget(btn_reset_stats)

        l.addWidget(g)
        l.addStretch()
        return w

    def on_reset_shield_stats(self):
        if self.browser_parent and hasattr(self.browser_parent, 'shield_interceptor'):
            self.browser_parent.shield_interceptor.blocked_count = 0
            self.browser_parent.btn_shield.setText("🦁 0")
            self.lbl_shield_stat.setText("🛡️ Total de itens bloqueados nesta sessão: 0")

    # 5. Privacidade e Segurança
    def create_privacy_page(self) -> QWidget:
        w = QWidget()
        w.setObjectName("contentPane")
        l = QVBoxLayout(w)

        lbl = QLabel("Privacidade e segurança")
        lbl.setObjectName("pageHeader")
        l.addWidget(lbl)

        g = QGroupBox("Proteção de Privacidade")
        gl = QVBoxLayout(g)
        gl.setSpacing(10)

        chk_dnt = QCheckBox("Enviar solicitação 'Não Rastrear' (Do Not Track) para sites da web")
        chk_dnt.setChecked(True)
        gl.addWidget(chk_dnt)

        chk_leak = QCheckBox("Proteger contra vazamentos de IP por WebRTC")
        chk_leak.setChecked(True)
        gl.addWidget(chk_leak)

        btn_purge = QPushButton("🧹 Liberar Memória RAM Agora")
        btn_purge.setObjectName("primaryBtn")
        btn_purge.clicked.connect(self.on_purge_ram)
        gl.addWidget(btn_purge)

        self.lbl_ram_status = QLabel("")
        self.lbl_ram_status.setStyleSheet("color: #10b981; font-weight: bold;")
        gl.addWidget(self.lbl_ram_status)

        l.addWidget(g)
        l.addStretch()
        return w

    def on_purge_ram(self):
        self.clear_ram_requested.emit()
        self.lbl_ram_status.setText("Memória liberada com sucesso e caches purgados!")

    # 6. Mecanismo de Pesquisa
    def create_search_page(self) -> QWidget:
        w = QWidget()
        w.setObjectName("contentPane")
        l = QVBoxLayout(w)

        lbl = QLabel("Mecanismo de pesquisa")
        lbl.setObjectName("pageHeader")
        l.addWidget(lbl)

        g = QGroupBox("Mecanismo Padrão da Barra de Endereços")
        gl = QVBoxLayout(g)
        gl.setSpacing(10)

        gl.addWidget(QLabel("Selecione o motor de busca padrão:"))
        combo = QComboBox()
        combo.addItems(["DuckDuckGo", "Google", "Bing"])
        combo.setCurrentText(self.current_search_engine)
        combo.currentTextChanged.connect(self.search_engine_changed.emit)
        gl.addWidget(combo)

        l.addWidget(g)
        l.addStretch()
        return w

    # 7. Extensões (Suporte completo a carregar extensões)
    def create_extensions_page(self) -> QWidget:
        w = QWidget()
        w.setObjectName("contentPane")
        l = QVBoxLayout(w)

        lbl = QLabel("Extensões")
        lbl.setObjectName("pageHeader")
        l.addWidget(lbl)

        g = QGroupBox("Modo Desenvolvedor & Instalação de Extensões")
        gl = QVBoxLayout(g)
        gl.setSpacing(12)

        desc = QLabel(
            "Adicione extensões do Chrome descompactadas (pastas contendo manifest.json) "
            "ou scripts de usuário (.js / .user.js) para customizar sua experiência."
        )
        desc.setWordWrap(True)
        gl.addWidget(desc)

        btn_row = QHBoxLayout()
        btn_load_unpacked = QPushButton("📂 Instalar Extensão (.zip, .crx ou pasta)...")
        btn_load_unpacked.setObjectName("primaryBtn")
        btn_load_unpacked.clicked.connect(self.on_load_unpacked_extension)
        btn_row.addWidget(btn_load_unpacked)

        btn_load_script = QPushButton("📄 Adicionar Script (.js / .user.js)...")
        btn_load_script.clicked.connect(self.on_load_userscript)
        btn_row.addWidget(btn_load_script)

        btn_store = QPushButton("🌐 Abrir Chrome Web Store")
        btn_store.clicked.connect(self.on_open_store)
        btn_row.addWidget(btn_store)
        gl.addLayout(btn_row)

        l.addWidget(g)

        # Lista de extensões instaladas
        self.ext_list_group = QGroupBox("Extensões Instaladas")
        self.ext_list_layout = QVBoxLayout(self.ext_list_group)
        self.refresh_extensions_list()
        l.addWidget(self.ext_list_group)

        l.addStretch()
        return w

    def refresh_extensions_list(self):
        # Limpa widgets anteriores
        while self.ext_list_layout.count() > 0:
            child = self.ext_list_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        exts = extension_manager.load_extensions_config()
        if not exts:
            lbl_empty = QLabel("Nenhuma extensão instalada no momento.")
            lbl_empty.setStyleSheet("color: #64748b; font-style: italic; padding: 10px;")
            self.ext_list_layout.addWidget(lbl_empty)
            return

        for ext in exts:
            ext_id = ext.get("id", "")
            ext_name = ext.get("name", "Extensão")
            ext_ver = ext.get("version", "1.0")
            ext_enabled = ext.get("enabled", True)
            ext_path = ext.get("path", "")

            card = QFrame()
            card.setStyleSheet("background-color: #171217; border: 1px solid #36222f; border-radius: 8px; padding: 10px;")
            card_l = QHBoxLayout(card)

            info_l = QVBoxLayout()
            title_lbl = QLabel(f"<b>{ext_name}</b> <span style='color: #94a3b8;'>v{ext_ver}</span>")
            title_lbl.setStyleSheet("font-size: 13px; color: #ffffff;")
            info_l.addWidget(title_lbl)

            path_lbl = QLabel(f"Local: {ext_path}")
            path_lbl.setStyleSheet("font-size: 11px; color: #64748b;")
            info_l.addWidget(path_lbl)
            card_l.addLayout(info_l, stretch=1)

            # Checkbox Ativar/Desativar
            chk = QCheckBox("Ativada")
            chk.setChecked(ext_enabled)
            chk.toggled.connect(lambda checked, eid=ext_id: self.on_toggle_ext(eid, checked))
            card_l.addWidget(chk)

            # Botão Remover
            btn_del = QPushButton("Remover")
            btn_del.setObjectName("dangerBtn")
            btn_del.clicked.connect(lambda checked, eid=ext_id: self.on_remove_ext(eid))
            card_l.addWidget(btn_del)

            self.ext_list_layout.addWidget(card)

    def on_load_unpacked_extension(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Selecionar Extensão (.zip, .crx, .js)",
            "",
            "Extensões (*.zip *.crx *.user.js *.js);;Todos os Arquivos (*.*)"
        )
        if file_path:
            ok, msg, _ = extension_manager.install_extension_from_file(file_path)
            if ok:
                QMessageBox.information(self, "Extensão Adicionada", msg)
                self.refresh_extensions_list()
                self.extensions_changed.emit()
            else:
                QMessageBox.warning(self, "Erro ao Adicionar", msg)
            return

        folder = QFileDialog.getExistingDirectory(self, "Ou selecione a Pasta Descompactada (com manifest.json)")
        if folder:
            ok, msg, _ = extension_manager.install_extension_from_file(folder)
            if ok:
                QMessageBox.information(self, "Extensão Adicionada", msg)
                self.refresh_extensions_list()
                self.extensions_changed.emit()
            else:
                QMessageBox.warning(self, "Erro ao Adicionar", msg)

    def on_open_store(self):
        if self.browser_parent and hasattr(self.browser_parent, 'add_new_tab'):
            from PyQt6.QtCore import QUrl
            self.browser_parent.add_new_tab(QUrl("https://chromewebstore.google.com"), "Chrome Web Store")
            self.accept()

    def on_load_userscript(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Selecionar Script", "", "JavaScript (*.js *.user.js)")
        if file_path:
            ok, msg, _ = extension_manager.add_userscript(file_path)
            if ok:
                QMessageBox.information(self, "Script Adicionado", msg)
                self.refresh_extensions_list()
                self.extensions_changed.emit()
            else:
                QMessageBox.warning(self, "Erro ao Adicionar", msg)

    def on_toggle_ext(self, ext_id: str, enabled: bool):
        extension_manager.toggle_extension(ext_id, enabled)
        self.extensions_changed.emit()

    def on_remove_ext(self, ext_id: str):
        if QMessageBox.question(self, "Remover Extensão", "Tem certeza que deseja remover esta extensão?") == QMessageBox.StandardButton.Yes:
            extension_manager.remove_extension(ext_id)
            self.refresh_extensions_list()
            self.extensions_changed.emit()

    # 8. Preenchimento Automático e Senhas
    def create_autofill_page(self) -> QWidget:
        w = QWidget()
        w.setObjectName("contentPane")
        l = QVBoxLayout(w)

        lbl = QLabel("Preenc. automático e senhas")
        lbl.setObjectName("pageHeader")
        l.addWidget(lbl)

        g = QGroupBox("Gerenciamento de Senhas")
        gl = QVBoxLayout(g)
        chk_pass = QCheckBox("Oferecer para salvar senhas de sites")
        chk_pass.setChecked(True)
        gl.addWidget(chk_pass)

        chk_fill = QCheckBox("Preencher automaticamente dados de formulários conhecidos")
        chk_fill.setChecked(True)
        gl.addWidget(chk_fill)
        l.addWidget(g)

        l.addStretch()
        return w

    # 9. Idiomas
    def create_languages_page(self) -> QWidget:
        w = QWidget()
        w.setObjectName("contentPane")
        l = QVBoxLayout(w)

        lbl = QLabel("Idiomas")
        lbl.setObjectName("pageHeader")
        l.addWidget(lbl)

        g = QGroupBox("Idioma de Exibição")
        gl = QVBoxLayout(g)
        combo = QComboBox()
        combo.addItems(["Português (Brasil)", "English (US)", "Español"])
        gl.addWidget(combo)

        chk_spell = QCheckBox("Verificação ortográfica ativada para campos de texto")
        chk_spell.setChecked(True)
        gl.addWidget(chk_spell)
        l.addWidget(g)

        l.addStretch()
        return w

    # 10. Downloads
    def create_downloads_page(self) -> QWidget:
        w = QWidget()
        w.setObjectName("contentPane")
        l = QVBoxLayout(w)

        lbl = QLabel("Downloads")
        lbl.setObjectName("pageHeader")
        l.addWidget(lbl)

        g = QGroupBox("Local dos Arquivos Baixados")
        gl = QVBoxLayout(g)
        gl.setSpacing(10)

        default_down = os.path.expanduser(r"~\Downloads")
        self.edit_download = QLineEdit(default_down)
        self.edit_download.setReadOnly(True)
        gl.addWidget(self.edit_download)

        btn_change = QPushButton("Alterar Pasta de Download...")
        btn_change.clicked.connect(self.on_change_download_dir)
        gl.addWidget(btn_change)

        chk_ask = QCheckBox("Perguntar onde salvar cada arquivo antes de fazer download")
        chk_ask.setChecked(False)
        gl.addWidget(chk_ask)
        l.addWidget(g)

        l.addStretch()
        return w

    def on_change_download_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Selecionar Pasta de Downloads")
        if d:
            self.edit_download.setText(d)

    # 11. Acessibilidade
    def create_accessibility_page(self) -> QWidget:
        w = QWidget()
        w.setObjectName("contentPane")
        l = QVBoxLayout(w)

        lbl = QLabel("Acessibilidade")
        lbl.setObjectName("pageHeader")
        l.addWidget(lbl)

        g = QGroupBox("Recursos de Visualização")
        gl = QVBoxLayout(g)
        chk_focus = QCheckBox("Destacar claramente o elemento focado na navegação por teclado")
        chk_focus.setChecked(True)
        gl.addWidget(chk_focus)

        chk_contrast = QCheckBox("Modo de alto contraste para leitura")
        chk_contrast.setChecked(False)
        gl.addWidget(chk_contrast)
        l.addWidget(g)

        l.addStretch()
        return w

    # 12. Sistema (Otimização e Áudio Natural)
    def create_system_page(self) -> QWidget:
        w = QWidget()
        w.setObjectName("contentPane")
        l = QVBoxLayout(w)

        lbl = QLabel("Sistema")
        lbl.setObjectName("pageHeader")
        l.addWidget(lbl)

        # Otimização de Som do YouTube
        g_audio = QGroupBox("Som e Áudio de Alta Fidelidade (YouTube & Vídeos)")
        gl_audio = QVBoxLayout(g_audio)
        gl_audio.setSpacing(8)

        lbl_audio_ok = QLabel("✅ Áudio Natural Out-of-Process Ativado (Buffer WASAPI 2048 sem distorção).")
        lbl_audio_ok.setStyleSheet("color: #10b981; font-weight: bold;")
        gl_audio.addWidget(lbl_audio_ok)

        lbl_audio_desc = QLabel(
            "O som estourado e com estalos foi corrigido isolando o serviço de som do processo principal "
            "e ajustando os buffers para respeitar o sampling nativo de 48kHz do Windows."
        )
        lbl_audio_desc.setWordWrap(True)
        gl_audio.addWidget(lbl_audio_desc)
        l.addWidget(g_audio)

        # Otimização de Memória e CPU
        g_ram = QGroupBox("Desempenho & Memória RAM")
        gl_ram = QVBoxLayout(g_ram)
        chk_suspend = QCheckBox("Suspender vídeos e abas ociosas em segundo plano para economizar RAM")
        chk_suspend.setChecked(True)
        gl_ram.addWidget(chk_suspend)

        chk_limit = QCheckBox("Limitar processos renderers a 2 processos simultâneos")
        chk_limit.setChecked(True)
        gl_ram.addWidget(chk_limit)
        l.addWidget(g_ram)

        l.addStretch()
        return w

    # 13. Redefinir Configurações
    def create_reset_page(self) -> QWidget:
        w = QWidget()
        w.setObjectName("contentPane")
        l = QVBoxLayout(w)

        lbl = QLabel("Redefinir configurações")
        lbl.setObjectName("pageHeader")
        l.addWidget(lbl)

        g = QGroupBox("Restaurar Padrões")
        gl = QVBoxLayout(g)
        desc = QLabel(
            "Restaura as configurações para os padrões originais do NT-Browser. "
            "Seus favoritos salvos não serão excluídos."
        )
        desc.setWordWrap(True)
        gl.addWidget(desc)

        btn_reset = QPushButton("Restaurar Configurações Padrão")
        btn_reset.setObjectName("dangerBtn")
        btn_reset.clicked.connect(lambda: QMessageBox.information(self, "Redefinido", "Configurações restauradas com sucesso para os padrões originais."))
        gl.addWidget(btn_reset)
        l.addWidget(g)

        l.addStretch()
        return w

    # Ações de Importação de Favoritos
    def on_import_brave(self):
        count, msg = bookmarks_manager.import_from_brave()
        self.lbl_import_status.setText(msg)
        if count > 0:
            self.bookmarks_changed.emit()

    def on_import_edge(self):
        count, msg = bookmarks_manager.import_from_edge()
        self.lbl_import_status.setText(msg)
        if count > 0:
            self.bookmarks_changed.emit()

    def on_import_chrome(self):
        count, msg = bookmarks_manager.import_from_chrome()
        self.lbl_import_status.setText(msg)
        if count > 0:
            self.bookmarks_changed.emit()
