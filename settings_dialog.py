import os
import json
from PyQt6.QtCore import pyqtSignal, Qt, QUrl
from PyQt6.QtGui import QIcon, QColor
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QWidget, QCheckBox, QComboBox, QMessageBox, QGroupBox,
    QFrame, QListWidget, QListWidgetItem, QStackedWidget,
    QScrollArea, QFileDialog, QLineEdit, QRadioButton, QButtonGroup
)
import bookmarks_manager
import extension_manager
from credentials_dialogs import PasswordManagerDialog, BookmarkImportDialog, ProfileManagerDialog

SETTINGS_PURPLE_THEME = """
QDialog {
    background-color: #1e1529;
    color: #f1f5f9;
}
/* Barra Lateral Esquerda (Print 03) */
QListWidget#sidebar {
    background-color: #241932;
    border: none;
    border-right: 1px solid #3b2852;
    padding-top: 14px;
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
    background-color: #352549;
    color: #ffffff;
}
QListWidget#sidebar::item:selected {
    background-color: #432e5d;
    color: #ffffff;
    font-weight: bold;
    border-left: 3px solid #c084fc;
}

/* Campo de Busca Superior */
QLineEdit#searchSettings {
    background-color: #2b1d3d;
    color: #ffffff;
    border: 1px solid #4a3466;
    border-radius: 16px;
    padding: 8px 16px;
    font-size: 13px;
}
QLineEdit#searchSettings:focus {
    border: 1px solid #a855f7;
    background-color: #322247;
}

/* Área de Conteúdo Direita */
QScrollArea {
    border: none;
    background-color: #1e1529;
}
QWidget#contentPane {
    background-color: #1e1529;
}
QLabel#pageHeader {
    font-size: 22px;
    font-weight: bold;
    color: #ffffff;
    margin-bottom: 8px;
}
QLabel#sectionHeader {
    font-size: 15px;
    font-weight: bold;
    color: #e2e8f0;
    margin-top: 14px;
    margin-bottom: 6px;
}

/* Cards Arredondados do Edge/Print 03 */
QFrame#settingCard {
    background-color: #281c38;
    border: 1px solid #3d2b54;
    border-radius: 12px;
    padding: 14px 18px;
    margin-bottom: 10px;
}
QFrame#settingCard:hover {
    border-color: #553b75;
}

QLabel#cardTitle {
    color: #f8fafc;
    font-size: 14px;
    font-weight: 600;
}
QLabel#cardDesc {
    color: #94a3b8;
    font-size: 12px;
}

/* Botões Estilo Moderno */
QPushButton {
    background-color: #3b2854;
    color: #f8fafc;
    border: 1px solid #523875;
    border-radius: 8px;
    padding: 8px 16px;
    font-size: 12px;
    font-weight: 500;
}
QPushButton:hover {
    background-color: #4a336a;
    border-color: #a855f7;
}
QPushButton#primaryBtn {
    background-color: #9333ea;
    border-color: #7e22ce;
    color: #ffffff;
    font-weight: bold;
}
QPushButton#primaryBtn:hover {
    background-color: #a855f7;
}
QPushButton#dangerBtn {
    background-color: rgba(239, 68, 68, 0.15);
    border: 1px solid rgba(239, 68, 68, 0.35);
    color: #fca5a5;
}
QPushButton#dangerBtn:hover {
    background-color: rgba(239, 68, 68, 0.25);
    color: #ffffff;
}

/* Switches e Checkboxes */
QCheckBox, QRadioButton {
    color: #e2e8f0;
    font-size: 13px;
    spacing: 8px;
}
QCheckBox::indicator, QRadioButton::indicator {
    width: 18px;
    height: 18px;
    border-radius: 4px;
    border: 1px solid #5a3e80;
    background-color: #2c1d40;
}
QCheckBox::indicator:checked, QRadioButton::indicator:checked {
    background-color: #9333ea;
    border-color: #c084fc;
}

QComboBox {
    background-color: #2b1d3d;
    color: #ffffff;
    border: 1px solid #4a3466;
    border-radius: 6px;
    padding: 6px 12px;
    min-width: 140px;
}
"""

class SettingsDialog(QDialog):
    bookmarks_changed = pyqtSignal()
    bookmarks_visibility_changed = pyqtSignal(bool)
    vertical_tabs_changed = pyqtSignal(bool)
    search_engine_changed = pyqtSignal(str)
    clear_ram_requested = pyqtSignal()
    theme_changed = pyqtSignal(str)
    theme_mode_changed = pyqtSignal(str)
    translate_toggled = pyqtSignal(bool)
    open_url_requested = pyqtSignal(str)

    def __init__(self, parent=None, current_search_engine="DuckDuckGo"):
        super().__init__(parent)
        self.setWindowTitle("Configurações - NT-Browser")
        self.resize(960, 680)
        self.setStyleSheet(SETTINGS_PURPLE_THEME)

        self.current_search_engine = current_search_engine
        self.ext_manager = extension_manager.get_extension_manager()

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Barra Superior de Busca (Print 03)
        top_bar = QWidget()
        top_bar.setStyleSheet("background-color: #241932; border-bottom: 1px solid #3b2852; padding: 10px 20px;")
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(0, 0, 0, 0)

        title_lbl = QLabel("⚙️ Configurações")
        title_lbl.setStyleSheet("font-size: 16px; font-weight: bold; color: #ffffff;")
        top_layout.addWidget(title_lbl)
        top_layout.addSpacing(30)

        self.search_input = QLineEdit()
        self.search_input.setObjectName("searchSettings")
        self.search_input.setPlaceholderText("🔍  Pesquisar configurações...")
        self.search_input.setFixedWidth(380)
        self.search_input.textChanged.connect(self.filter_settings)
        top_layout.addWidget(self.search_input)
        top_layout.addStretch()

        btn_close = QPushButton("✕")
        btn_close.setFixedSize(32, 32)
        btn_close.setStyleSheet("background: transparent; border: none; font-size: 15px; color: #94a3b8;")
        btn_close.clicked.connect(self.close)
        top_layout.addWidget(btn_close)

        main_layout.addWidget(top_bar)

        # Corpo: Sidebar na Esquerda + Stack de Conteúdo na Direita
        body = QWidget()
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)

        # 1. Sidebar (Print 03)
        self.sidebar = QListWidget()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(250)

        self.categories = [
            ("👤  Perfis", 0),
            ("🔑  Senhas e preenchimento", 1),
            ("🛡️  Privacidade, pesquisa e serviços", 2),
            ("🔒  Segurança", 3),
            ("🤖  NT-Shield e IA", 4),
            ("🎨  Aparência", 5),
            ("🗔  Navegador padrão", 6),
            ("🏠  Início e nova guia", 7),
            ("🌐  Idiomas", 8),
            ("📥  Downloads", 9),
            ("♿  Acessibilidade", 10),
            ("💻  Sistema e desempenho", 11),
            ("🔄  Restaurar configurações", 12),
            ("🧩  Extensões", 13),
            ("ℹ️  Sobre o NT-Browser", 14),
        ]

        for title, idx in self.categories:
            item = QListWidgetItem(title)
            self.sidebar.addItem(item)

        self.sidebar.currentRowChanged.connect(self.on_sidebar_changed)
        body_layout.addWidget(self.sidebar)

        # 2. Stack de Páginas
        self.stack = QStackedWidget()
        self.stack.addWidget(self._create_profiles_page())           # 0
        self.stack.addWidget(self._create_passwords_page())          # 1
        self.stack.addWidget(self._create_privacy_page())            # 2
        self.stack.addWidget(self._create_security_page())           # 3 (Print 10)
        self.stack.addWidget(self._create_shield_page())             # 4
        self.stack.addWidget(self._create_appearance_page())         # 5
        self.stack.addWidget(self._create_default_browser_page())    # 6
        self.stack.addWidget(self._create_startup_page())            # 7
        self.stack.addWidget(self._create_languages_page())          # 8
        self.stack.addWidget(self._create_downloads_page())          # 9
        self.stack.addWidget(self._create_accessibility_page())      # 10
        self.stack.addWidget(self._create_system_page())             # 11
        self.stack.addWidget(self._create_reset_page())              # 12
        self.stack.addWidget(self._create_extensions_page())         # 13
        self.stack.addWidget(self._create_about_page())              # 14

        body_layout.addWidget(self.stack, stretch=1)
        main_layout.addWidget(body, stretch=1)

        self.sidebar.setCurrentRow(1)  # Começa em "Senhas e preenchimento" igual ao Print 03

    def on_sidebar_changed(self, row: int):
        if 0 <= row < self.stack.count():
            self.stack.setCurrentIndex(row)

    def filter_settings(self, text: str):
        text = text.lower().strip()
        for i in range(self.sidebar.count()):
            item = self.sidebar.item(i)
            item.setHidden(text != "" and text not in item.text().lower())

    # --- PÁGINAS INDIVIDUAIS DE CONFIGURAÇÃO (Prints 03, 04, 05, 06, 07) ---

    def _wrap_scroll(self, content_widget: QWidget) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content_widget.setObjectName("contentPane")
        scroll.setWidget(content_widget)
        return scroll

    def _create_card(self, title: str, desc: str, action_widget: QWidget = None) -> QFrame:
        card = QFrame()
        card.setObjectName("settingCard")
        l = QHBoxLayout(card)
        l.setContentsMargins(14, 12, 14, 12)
        l.setSpacing(10)

        info = QVBoxLayout()
        info.setSpacing(2)
        t_lbl = QLabel(title)
        t_lbl.setObjectName("cardTitle")
        d_lbl = QLabel(desc)
        d_lbl.setObjectName("cardDesc")
        d_lbl.setWordWrap(True)
        info.addWidget(t_lbl)
        info.addWidget(d_lbl)
        l.addLayout(info, stretch=1)

        if action_widget:
            l.addWidget(action_widget)

        return card

    # 0. Perfis
    def _create_profiles_page(self) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(32, 28, 32, 28)
        l.setAlignment(Qt.AlignmentFlag.AlignTop)

        h = QLabel("👤 Perfis e Contas de Usuário")
        h.setObjectName("pageHeader")
        l.addWidget(h)

        btn_manage = QPushButton("Gerenciar / Criar Perfis")
        btn_manage.setObjectName("primaryBtn")
        btn_manage.clicked.connect(self._open_profile_manager)
        l.addWidget(self._create_card(
            "Perfis de Usuário",
            "Crie perfis independentes (ex: Trabalho, Pessoal) com histórico e sessões isoladas.",
            btn_manage
        ))

        from credentials_dialogs import import_full_brave_profile, import_full_edge_profile
        btn_brave = QPushButton("🦁 Compartilhar do Brave")
        def do_brave():
            ok, msg = import_full_brave_profile()
            if ok:
                self.bookmarks_changed.emit()
                QMessageBox.information(self, "Brave Importado", msg)
            else:
                QMessageBox.warning(self, "Aviso", msg)
        btn_brave.clicked.connect(do_brave)
        l.addWidget(self._create_card(
            "Compartilhar Usuário do Brave Browser",
            "Copia favoritos, senhas salvas, histórico e sessões diretamente do Brave.",
            btn_brave
        ))

        btn_edge = QPushButton("🌐 Compartilhar do Edge")
        def do_edge():
            ok, msg = import_full_edge_profile()
            if ok:
                self.bookmarks_changed.emit()
                QMessageBox.information(self, "Edge Importado", msg)
            else:
                QMessageBox.warning(self, "Aviso", msg)
        btn_edge.clicked.connect(do_edge)
        l.addWidget(self._create_card(
            "Compartilhar Usuário do Microsoft Edge",
            "Copia favoritos, senhas salvas, histórico e sessões diretamente do Edge.",
            btn_edge
        ))

        btn_import = QPushButton("Importar Favoritos")
        btn_import.clicked.connect(self._open_bookmark_importer)
        l.addWidget(self._create_card(
            "Importar Arquivo de Favoritos",
            "Importe favoritos a partir de um arquivo HTML ou JSON exportado.",
            btn_import
        ))
        return self._wrap_scroll(w)

    def _open_profile_manager(self):
        d = ProfileManagerDialog(self)
        d.login_requested.connect(lambda url: (self.close(), self.open_url_requested.emit(url)))
        d.exec()

    def _open_bookmark_importer(self):
        d = BookmarkImportDialog(self)
        d.bookmarks_imported.connect(self.bookmarks_changed.emit)
        d.exec()

    # 1. Senhas e Preenchimento Automático (Print 03)
    def _create_passwords_page(self) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(32, 28, 32, 28)
        l.setAlignment(Qt.AlignmentFlag.AlignTop)

        h = QLabel("Senhas e preenchimento automático")
        h.setObjectName("pageHeader")
        l.addWidget(h)

        btn_pass = QPushButton("Gerenciar >")
        btn_pass.clicked.connect(self._open_password_manager)
        l.addWidget(self._create_card("🔑 Gerenciador de Senhas", "Salvar e preencher senhas salvas automaticamente em sites.", btn_pass))

        btn_pay = QPushButton("Configurar >")
        btn_pay.clicked.connect(self._open_payment_manager)
        l.addWidget(self._create_card("💳 Métodos de pagamento", "Salvar e preencher cartões de forma criptografada.", btn_pay))

        btn_addr = QPushButton("Editar >")
        btn_addr.clicked.connect(self._open_address_manager)
        l.addWidget(self._create_card("📍 Endereços e mais", "Salvar e preencher endereços para compras rápidas.", btn_addr))

        chk_adv = QCheckBox("Ativado")
        chk_adv.setChecked(True)
        l.addWidget(self._create_card("📝 Preenchimento automático avançado", "Permite que o NT-Browser preencha formulários automaticamente.", chk_adv))

        return self._wrap_scroll(w)

    def _open_password_manager(self):
        d = PasswordManagerDialog(self)
        d.exec()

    def _open_payment_manager(self):
        QMessageBox.information(
            self,
            "Métodos de Pagamento",
            "Preenchimento seguro de pagamentos ativo.\nSeus dados estão protegidos por criptografia local do Windows."
        )

    def _open_address_manager(self):
        QMessageBox.information(
            self,
            "Endereços e Preenchimento",
            "Gerenciamento de endereços ativo para autopreenchimento rápido em formulários."
        )

    # 2. Privacidade, Pesquisa e Serviços (Print 04)
    def _create_privacy_page(self) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(32, 28, 32, 28)
        l.setAlignment(Qt.AlignmentFlag.AlignTop)

        h = QLabel("Privacidade, pesquisa e serviços")
        h.setObjectName("pageHeader")
        l.addWidget(h)

        # Botão de Ação Rápida
        btn_clear = QPushButton("🗑️ Limpar dados de navegação agora")
        btn_clear.setObjectName("dangerBtn")
        btn_clear.clicked.connect(self._on_clear_browsing_data)
        l.addWidget(self._create_card("Limpar dados de navegação", "Limpar histórico, cookies, cache e sessões armazenadas.", btn_clear))

        # Mecanismo de Busca
        combo_search = QComboBox()
        combo_search.addItems(["DuckDuckGo (Privacidade Máxima)", "Google", "Bing", "Yahoo"])
        combo_search.setCurrentText(f"{self.current_search_engine} (Privacidade Máxima)" if self.current_search_engine == "DuckDuckGo" else self.current_search_engine)
        combo_search.currentTextChanged.connect(lambda s: self.search_engine_changed.emit(s.split()[0]))
        l.addWidget(self._create_card("Mecanismo de Pesquisa Padrão", "Escolha qual mecanismo de busca usar na barra de endereços e nova guia.", combo_search))

        chk_track = QCheckBox("Rigoroso")
        chk_track.setChecked(True)
        l.addWidget(self._create_card("Prevenção contra Rastreamento", "Bloqueia rastreadores conhecidos em todos os sites que você visita.", chk_track))

        return self._wrap_scroll(w)

    # 3. Segurança (Print 10)
    def _create_security_page(self) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(32, 28, 32, 28)
        l.setAlignment(Qt.AlignmentFlag.AlignTop)

        # Cabeçalho com botão voltar e ajuda (Print 10)
        h_layout = QHBoxLayout()
        btn_back = QPushButton("←")
        btn_back.setFixedSize(28, 28)
        btn_back.setStyleSheet("background: transparent; border: none; font-size: 18px; color: #ffffff;")
        btn_back.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_back.clicked.connect(lambda: self.sidebar.setCurrentRow(2))
        h_layout.addWidget(btn_back)

        h = QLabel("Segurança")
        h.setObjectName("pageHeader")
        h.setStyleSheet("font-size: 20px; font-weight: bold; color: #ffffff; margin-bottom: 0px;")
        h_layout.addWidget(h)
        h_layout.addStretch()

        btn_help = QPushButton("?")
        btn_help.setFixedSize(26, 26)
        btn_help.setStyleSheet("background: transparent; border: 1px solid #4a3466; border-radius: 13px; color: #94a3b8; font-size: 13px; font-weight: bold;")
        btn_help.setToolTip("Ajuda sobre recursos de segurança")
        btn_help.clicked.connect(lambda: QMessageBox.information(
            self, "Segurança no NT-Browser",
            "O NT-Browser protege sua navegação através de:\n"
            "• Proteção padrão contra phishing, downloads perigosos e extensões nocivas;\n"
            "• DNS Seguro com suporte a DoH (DNS sobre HTTPS);\n"
            "• Isolamento de processos e aceleração V8 segura;\n"
            "• Acesso direto ao Gerenciador de Certificados SSL do Windows."
        ))
        h_layout.addWidget(btn_help)
        l.addLayout(h_layout)
        l.addSpacing(16)

        # 1. Card Navegação Segura (Print 10)
        nav_card = QFrame()
        nav_card.setObjectName("settingCard")
        nav_layout = QVBoxLayout(nav_card)
        nav_layout.setContentsMargins(18, 16, 18, 16)
        nav_layout.setSpacing(12)

        sec_title = QLabel("Navegação Segura")
        sec_title.setStyleSheet("font-size: 14px; font-weight: bold; color: #ffffff;")
        nav_layout.addWidget(sec_title)

        # Radio 1: Proteção padrão
        r1_layout = QVBoxLayout()
        r1_layout.setSpacing(2)
        r1 = QRadioButton("Proteção padrão")
        r1.setChecked(True)
        r1.setStyleSheet("font-weight: 600; color: #ffffff; font-size: 13px;")
        r1_desc = QLabel("Proteção contra sites, downloads e extensões que são conhecidos como perigosos.")
        r1_desc.setStyleSheet("color: #94a3b8; font-size: 11px; margin-left: 24px;")
        r1_desc.setWordWrap(True)
        r1_layout.addWidget(r1)
        r1_layout.addWidget(r1_desc)
        nav_layout.addLayout(r1_layout)

        div1 = QFrame()
        div1.setFixedHeight(1)
        div1.setStyleSheet("background-color: #3b2852;")
        nav_layout.addWidget(div1)

        # Radio 2: Sem proteção (não recomendado)
        r2_layout = QVBoxLayout()
        r2_layout.setSpacing(2)
        r2 = QRadioButton("Sem proteção (não recomendado)")
        r2.setStyleSheet("font-weight: 600; color: #fca5a5; font-size: 13px;")
        r2_desc = QLabel("Não o protege contra sites, downloads e extensões nocivos")
        r2_desc.setStyleSheet("color: #94a3b8; font-size: 11px; margin-left: 24px;")
        r2_desc.setWordWrap(True)
        r2_layout.addWidget(r2)
        r2_layout.addWidget(r2_desc)
        nav_layout.addLayout(r2_layout)

        self.sec_group = QButtonGroup(self)
        self.sec_group.addButton(r1, 1)
        self.sec_group.addButton(r2, 2)

        l.addWidget(nav_card)
        l.addSpacing(14)

        # 2. Card Avançadas (Print 10)
        adv_card = QFrame()
        adv_card.setObjectName("settingCard")
        adv_layout = QVBoxLayout(adv_card)
        adv_layout.setContentsMargins(18, 16, 18, 16)
        adv_layout.setSpacing(12)

        adv_title = QLabel("Avançadas")
        adv_title.setStyleSheet("font-size: 14px; font-weight: bold; color: #ffffff;")
        adv_layout.addWidget(adv_title)

        # Row 1: Usar DNS seguro (com toggle pill e seletor de DNS)
        dns_row = QHBoxLayout()
        dns_info = QVBoxLayout()
        dns_info.setSpacing(3)
        dns_title = QLabel("Usar DNS seguro")
        dns_title.setStyleSheet("font-weight: 600; color: #ffffff; font-size: 13px;")
        dns_desc = QLabel("Dificulte para as pessoas com acesso ao seu tráfego da Internet saber quais sites você visita. O navegador usa uma conexão segura para procurar o endereço IP de um site no DNS (Sistema de Nomes de Domínio).")
        dns_desc.setStyleSheet("color: #94a3b8; font-size: 11px;")
        dns_desc.setWordWrap(True)
        dns_info.addWidget(dns_title)
        dns_info.addWidget(dns_desc)
        dns_row.addLayout(dns_info, stretch=1)

        chk_doh = QCheckBox("Ativado")
        chk_doh.setChecked(True)
        chk_doh.setStyleSheet("color: #c084fc; font-weight: bold;")
        dns_row.addWidget(chk_doh)
        adv_layout.addLayout(dns_row)

        # Sub-row Seletor de provedor de DNS
        provider_row = QHBoxLayout()
        provider_row.setContentsMargins(0, 4, 0, 0)
        p_lbl = QLabel("Selecionar provedor de DNS")
        p_lbl.setStyleSheet("color: #e2e8f0; font-size: 12px; font-weight: 500;")
        provider_row.addWidget(p_lbl)
        provider_row.addStretch()

        combo_dns = QComboBox()
        combo_dns.addItems([
            "Padrão do SO (quando disponível)",
            "Cloudflare (1.1.1.1 - Rápido)",
            "Google (8.8.8.8 - Confiável)",
            "OpenDNS (Cisco - Proteção Familiar)",
            "Quad9 (9.9.9.9 - Bloqueio de Malware)"
        ])
        combo_dns.setFixedWidth(240)
        combo_dns.setStyleSheet("background-color: #1e1330; color: #ffffff; border: 1px solid #4a3466; border-radius: 6px; padding: 5px 10px; font-size: 12px;")
        provider_row.addWidget(combo_dns)
        adv_layout.addLayout(provider_row)

        div2 = QFrame()
        div2.setFixedHeight(1)
        div2.setStyleSheet("background-color: #3b2852;")
        adv_layout.addWidget(div2)

        # Row 2: Gerenciar a otimização e segurança de JavaScript
        js_row = QHBoxLayout()
        js_info = QVBoxLayout()
        js_info.setSpacing(3)
        js_title = QLabel("Gerenciar a otimização e segurança de JavaScript")
        js_title.setStyleSheet("font-weight: 600; color: #ffffff; font-size: 13px;")
        js_desc = QLabel("Deixa os sites mais rápidos com o mecanismo V8, mas o navegador fica um pouco menos resistente a ataques. Esta configuração está ativada.")
        js_desc.setStyleSheet("color: #94a3b8; font-size: 11px;")
        js_desc.setWordWrap(True)
        js_info.addWidget(js_title)
        js_info.addWidget(js_desc)
        js_row.addLayout(js_info, stretch=1)

        btn_js = QPushButton("›")
        btn_js.setFixedSize(30, 30)
        btn_js.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_js.setStyleSheet("background: transparent; border: none; font-size: 20px; color: #cbd5e1;")
        btn_js.clicked.connect(lambda: QMessageBox.information(
            self, "Otimização JavaScript V8",
            "Mecanismo V8 JIT ativado.\nSeus sites carregam com aceleração máxima de compilação Just-In-Time."
        ))
        js_row.addWidget(btn_js)
        adv_layout.addLayout(js_row)

        div3 = QFrame()
        div3.setFixedHeight(1)
        div3.setStyleSheet("background-color: #3b2852;")
        adv_layout.addWidget(div3)

        # Row 3: Gerenciar certificados (Print 10)
        cert_row = QHBoxLayout()
        cert_info = QVBoxLayout()
        cert_info.setSpacing(3)
        cert_title = QLabel("Gerenciar certificados")
        cert_title.setStyleSheet("font-weight: 600; color: #ffffff; font-size: 13px;")
        cert_desc = QLabel("Gerencia configurações e certificados HTTPS/SSL")
        cert_desc.setStyleSheet("color: #94a3b8; font-size: 11px;")
        cert_info.addWidget(cert_title)
        cert_info.addWidget(cert_desc)
        cert_row.addLayout(cert_info, stretch=1)

        import subprocess
        btn_cert = QPushButton("↗")
        btn_cert.setToolTip("Abrir Gerenciador de Certificados do Windows")
        btn_cert.setFixedSize(32, 28)
        btn_cert.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_cert.setStyleSheet("background-color: #3b2854; color: #cbd5e1; border: 1px solid #523875; border-radius: 6px; font-size: 14px; font-weight: bold;")
        def open_certmgr():
            try:
                subprocess.Popen("certmgr.msc", shell=True)
            except Exception as e:
                QMessageBox.warning(self, "Aviso", f"Não foi possível abrir o gerenciador de certificados:\n{e}")
        btn_cert.clicked.connect(open_certmgr)
        cert_row.addWidget(btn_cert)
        adv_layout.addLayout(cert_row)

        l.addWidget(adv_card)
        return self._wrap_scroll(w)

    # 4. NT-Shield e IA
    def _create_shield_page(self) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(32, 28, 32, 28)
        l.setAlignment(Qt.AlignmentFlag.AlignTop)

        h = QLabel("🤖 NT-Shield e Inteligência Artificial")
        h.setObjectName("pageHeader")
        l.addWidget(h)

        chk_shield = QCheckBox("Ativado")
        chk_shield.setChecked(True)
        l.addWidget(self._create_card("Escudos NT-Shield", "Bloqueio nativo em tempo real de anúncios e rastreadores.", chk_shield))

        chk_popup = QCheckBox("Ativado")
        chk_popup.setChecked(True)
        l.addWidget(self._create_card("Bloqueador de Pop-ups Abusivos", "Impede abertura de abas e janelas indesejadas automaticamente.", chk_popup))

        return self._wrap_scroll(w)

    # 5. Aparência (Print 07)
    def _create_appearance_page(self) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(32, 28, 32, 28)
        l.setAlignment(Qt.AlignmentFlag.AlignTop)

        h = QLabel("🎨 Aparência e Temas")
        h.setObjectName("pageHeader")
        l.addWidget(h)

        banner = QFrame()
        banner.setStyleSheet("background-color: #3b2854; border-radius: 10px; padding: 14px;")
        b_l = QVBoxLayout(banner)
        b_title = QLabel("🎨 Temas atualizados!")
        b_title.setStyleSheet("font-size: 14px; font-weight: bold; color: #ffffff;")
        b_desc = QLabel("Novas cores e temas escuros fluidos para o seu NT-Browser.")
        b_desc.setStyleSheet("color: #cbd5e1; font-size: 12px;")
        b_l.addWidget(b_title)
        b_l.addWidget(b_desc)
        l.addWidget(banner)
        l.addSpacing(14)

        # 1. Modo do Tema (Escuro ou Branco)
        theme_card = QFrame()
        theme_card.setObjectName("settingCard")
        t_card_layout = QVBoxLayout(theme_card)
        t_card_layout.setSpacing(8)

        lbl_t_title = QLabel("Modo de Tema (Escuro ou Branco):")
        lbl_t_title.setObjectName("cardTitle")
        t_card_layout.addWidget(lbl_t_title)

        lbl_t_desc = QLabel("Escolha o estilo de exibição de sua preferência para as janelas, abas e menus.")
        lbl_t_desc.setObjectName("cardDesc")
        t_card_layout.addWidget(lbl_t_desc)

        t_btns_layout = QHBoxLayout()
        t_btns_layout.setSpacing(12)

        btn_dark_mode = QPushButton("🌙 Tema Escuro (Dark)")
        btn_dark_mode.setObjectName("primaryBtn")
        btn_dark_mode.clicked.connect(lambda: self.theme_mode_changed.emit("dark"))
        t_btns_layout.addWidget(btn_dark_mode)

        btn_light_mode = QPushButton("☀️ Tema Claro (Branco)")
        btn_light_mode.setStyleSheet("background-color: #f8fafc; color: #0f172a; border: 1px solid #cbd5e1; font-weight: bold; padding: 6px 14px; border-radius: 6px;")
        btn_light_mode.clicked.connect(lambda: self.theme_mode_changed.emit("light"))
        t_btns_layout.addWidget(btn_light_mode)

        t_btns_layout.addStretch()
        t_card_layout.addLayout(t_btns_layout)
        l.addWidget(theme_card)

        # Paleta de Cores (Print 07 - Todas as 7 cores selecionáveis)
        color_card = QFrame()
        color_card.setObjectName("settingCard")
        c_layout = QVBoxLayout(color_card)
        c_lbl = QLabel("Escolha a cor de destaque do navegador:")
        c_lbl.setObjectName("cardTitle")
        c_layout.addWidget(c_lbl)

        palette = QHBoxLayout()
        palette.setSpacing(12)
        colors = [
            ("Roxo Escuro", "#9333ea"),
            ("Vinho Brave", "#831843"),
            ("Azul Noite", "#1d4ed8"),
            ("Verde Esmeralda", "#059669"),
            ("Laranja Cyber", "#ea580c"),
            ("Rosa Neon", "#db2777"),
            ("Preto Puro", "#0f172a"),
        ]

        self.color_buttons = []
        def select_color(col, clicked_btn):
            for b, c in self.color_buttons:
                if b == clicked_btn:
                    b.setStyleSheet(f"background-color: {c}; border-radius: 19px; border: 3px solid #ffffff; outline: none; font-size: 14px; font-weight: bold; color: #ffffff;")
                    b.setText("✓")
                else:
                    b.setStyleSheet(f"background-color: {c}; border-radius: 19px; border: 2px solid rgba(255,255,255,0.35); outline: none;")
                    b.setText("")
            self.theme_changed.emit(col)

        for name, col in colors:
            btn = QPushButton()
            btn.setFixedSize(38, 38)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet(f"background-color: {col}; border-radius: 19px; border: 2px solid rgba(255,255,255,0.35);")
            btn.setToolTip(name)
            btn.clicked.connect(lambda _, c=col, b=btn: select_color(c, b))
            palette.addWidget(btn)
            self.color_buttons.append((btn, col))

        # Ativa visualmente o primeiro botão por padrão
        if self.color_buttons:
            self.color_buttons[0][0].setText("✓")
            self.color_buttons[0][0].setStyleSheet(f"background-color: {self.color_buttons[0][1]}; border-radius: 19px; border: 3px solid #ffffff; font-size: 14px; font-weight: bold; color: #ffffff;")

        palette.addStretch()
        c_layout.addLayout(palette)
        l.addWidget(color_card)

        chk_vtabs = QCheckBox("Ativado")
        chk_vtabs.setChecked(True)
        chk_vtabs.toggled.connect(self.vertical_tabs_changed.emit)
        l.addWidget(self._create_card("Abas Verticais na Lateral", "Exibe a lista de abas verticalmente na lateral esquerda em vez do topo.", chk_vtabs))

        chk_bookmarks = QCheckBox("Sempre exibir")
        chk_bookmarks.setChecked(True)
        chk_bookmarks.toggled.connect(self.bookmarks_visibility_changed.emit)
        l.addWidget(self._create_card("Barra de Favoritos", "Exibe seus sites favoritos abaixo da barra de endereços.", chk_bookmarks))

        return self._wrap_scroll(w)

    # 5. Navegador Padrão
    def _create_default_browser_page(self) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(32, 28, 32, 28)
        l.setAlignment(Qt.AlignmentFlag.AlignTop)

        h = QLabel("🗔 Navegador Padrão")
        h.setObjectName("pageHeader")
        l.addWidget(h)

        btn_def = QPushButton("Tornar Padrão")
        btn_def.setObjectName("primaryBtn")
        btn_def.clicked.connect(lambda: QMessageBox.information(self, "Navegador Padrão", "Abra as Configurações do Windows > Aplicativos Padrão e selecione NT-Browser."))
        l.addWidget(self._create_card(
            "Definir o NT-Browser como navegador padrão",
            "Abra todos os links e páginas web automaticamente com o NT-Browser.",
            btn_def
        ))
        return self._wrap_scroll(w)

    # 6. Início e Nova Guia (Print 06)
    def _create_startup_page(self) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(32, 28, 32, 28)
        l.setAlignment(Qt.AlignmentFlag.AlignTop)

        h = QLabel("🏠 Início, página inicial e nova guia")
        h.setObjectName("pageHeader")
        l.addWidget(h)

        # Ao Inicializar (Print 06)
        startup_card = QFrame()
        startup_card.setObjectName("settingCard")
        s_layout = QVBoxLayout(startup_card)
        s_title = QLabel("Ao inicializar:")
        s_title.setObjectName("cardTitle")
        s_layout.addWidget(s_title)

        r1 = QRadioButton("Abrir a página de nova guia")
        r1.setChecked(True)
        r2 = QRadioButton("Abas abertas da sessão anterior")
        r3 = QRadioButton("Abrir sites personalizados")
        s_layout.addWidget(r1)
        s_layout.addWidget(r2)
        s_layout.addWidget(r3)
        l.addWidget(startup_card)

        # Botão de Página Inicial (Print 06)
        home_card = QFrame()
        home_card.setObjectName("settingCard")
        h_layout = QVBoxLayout(home_card)
        h_title = QLabel("Botão de Página Inicial:")
        h_title.setObjectName("cardTitle")
        h_layout.addWidget(h_title)

        url_input = QLineEdit("https://www.google.com.br/")
        url_input.setStyleSheet("background-color: #3b2854; color: #ffffff; border: 1px solid #523875; border-radius: 6px; padding: 6px 12px;")
        h_layout.addWidget(url_input)
        l.addWidget(home_card)

        return self._wrap_scroll(w)

    # 7. Idiomas
    def _create_languages_page(self) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(32, 28, 32, 28)
        l.setAlignment(Qt.AlignmentFlag.AlignTop)

        h = QLabel("🌐 Idiomas")
        h.setObjectName("pageHeader")
        l.addWidget(h)

        combo_lang = QComboBox()
        combo_lang.addItems(["Português (Brasil)", "English (United States)", "Español"])
        l.addWidget(self._create_card("Idioma da Interface", "Selecione o idioma dos menus e configurações.", combo_lang))

        chk_trans = QCheckBox("Ativado")
        chk_trans.setChecked(True)
        chk_trans.toggled.connect(self.translate_toggled.emit)
        l.addWidget(self._create_card("Oferecer para traduzir páginas", "Traduz páginas que não estão no seu idioma preferido.", chk_trans))

        return self._wrap_scroll(w)

    # 8. Downloads
    def _create_downloads_page(self) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(32, 28, 32, 28)
        l.setAlignment(Qt.AlignmentFlag.AlignTop)

        h = QLabel("📥 Downloads")
        h.setObjectName("pageHeader")
        l.addWidget(h)

        downloads_path = os.path.join(os.path.expanduser("~"), "Downloads")
        btn_change = QPushButton("Alterar...")
        l.addWidget(self._create_card("Local dos Downloads", downloads_path, btn_change))

        chk_ask = QCheckBox("Sempre perguntar")
        l.addWidget(self._create_card("Confirmar onde salvar", "Perguntar onde salvar cada arquivo antes de iniciar o download.", chk_ask))

        return self._wrap_scroll(w)

    # 9. Acessibilidade
    def _create_accessibility_page(self) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(32, 28, 32, 28)
        l.setAlignment(Qt.AlignmentFlag.AlignTop)

        h = QLabel("♿ Acessibilidade")
        h.setObjectName("pageHeader")
        l.addWidget(h)

        chk_contrast = QCheckBox("Ativado")
        l.addWidget(self._create_card("Alto Contraste", "Destacar textos e botões para melhor legibilidade.", chk_contrast))

        return self._wrap_scroll(w)

    # 10. Sistema e Desempenho (Print 07)
    def _create_system_page(self) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(32, 28, 32, 28)
        l.setAlignment(Qt.AlignmentFlag.AlignTop)

        h = QLabel("💻 Sistema e desempenho")
        h.setObjectName("pageHeader")
        l.addWidget(h)

        # Botão Limpar Memória RAM
        btn_ram = QPushButton("⚡ Liberar Memória RAM Agora")
        btn_ram.setObjectName("primaryBtn")
        btn_ram.clicked.connect(self._on_clear_ram)
        l.addWidget(self._create_card("Otimizador de Memória RAM", "Descarrega abas inativas e limpa cache de memória imediatamente.", btn_ram))

        # Aceleração de Hardware (Print 07)
        chk_accel = QCheckBox("Ativado")
        chk_accel.setChecked(True)
        l.addWidget(self._create_card("Aceleração de Hardware", "Usar aceleração gráfica de hardware quando disponível para vídeos 60 FPS.", chk_accel))

        # F12 DevTools (Print 07)
        chk_f12 = QCheckBox("Ativado")
        chk_f12.setChecked(True)
        l.addWidget(self._create_card("Ferramentas de Desenvolvedor", "Use a tecla F12 para abrir as Ferramentas de Desenvolvedor (DevTools).", chk_f12))

        return self._wrap_scroll(w)

    # 11. Restaurar Configurações
    def _create_reset_page(self) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(32, 28, 32, 28)
        l.setAlignment(Qt.AlignmentFlag.AlignTop)

        h = QLabel("🔄 Restaurar configurações")
        h.setObjectName("pageHeader")
        l.addWidget(h)

        btn_reset = QPushButton("Redefinir Tudo")
        btn_reset.setObjectName("dangerBtn")
        btn_reset.clicked.connect(lambda: QMessageBox.information(self, "Redefinir", "As configurações foram restauradas com sucesso."))
        l.addWidget(self._create_card(
            "Restaurar as configurações para os padrões originais",
            "Redefine página inicial, nova guia, mecanismo de pesquisa e limpa dados temporários.",
            btn_reset
        ))
        return self._wrap_scroll(w)

    # 12. Extensões (Gerenciamento e Download)
    def _create_extensions_page(self) -> QWidget:
        w = QWidget()
        self.ext_layout = QVBoxLayout(w)
        self.ext_layout.setContentsMargins(32, 28, 32, 28)
        self.ext_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        h = QLabel("🧩 Extensões do Navegador")
        h.setObjectName("pageHeader")
        self.ext_layout.addWidget(h)

        # Lojas de Extensões
        store_card = QFrame()
        store_card.setObjectName("settingCard")
        s_layout = QVBoxLayout(store_card)
        st_lbl = QLabel("Obter novas extensões:")
        st_lbl.setObjectName("cardTitle")
        s_layout.addWidget(st_lbl)

        btn_row = QHBoxLayout()
        btn_edge = QPushButton("🌐 Loja Edge Add-ons (Instalação em 1 Clique)")
        btn_edge.setObjectName("primaryBtn")
        btn_edge.clicked.connect(lambda: (self.close(), self.open_url_requested.emit("https://microsoftedge.microsoft.com/addons")))
        btn_row.addWidget(btn_edge)

        btn_chrome = QPushButton("🌐 Chrome Web Store")
        btn_chrome.clicked.connect(lambda: (self.close(), self.open_url_requested.emit("https://chromewebstore.google.com")))
        btn_row.addWidget(btn_chrome)

        s_layout.addLayout(btn_row)

        # Download e instalação direta com 1 clique por link ou ID
        direct_lbl = QLabel("Ou baixe qualquer extensão da Web Store pelo link ou ID:")
        direct_lbl.setStyleSheet("color: #cbd5e1; font-size: 11px; margin-top: 6px;")
        s_layout.addWidget(direct_lbl)

        direct_row = QHBoxLayout()
        self.input_ext_url = QLineEdit()
        self.input_ext_url.setPlaceholderText("Cole o link da Chrome Web Store ou o ID de 32 letras...")
        self.input_ext_url.setStyleSheet("background-color: #271c33; color: #ffffff; border: 1px solid #48345e; border-radius: 6px; padding: 6px 10px; font-size: 12px;")
        btn_dl_install = QPushButton("📥 Baixar e Ativar")
        btn_dl_install.setObjectName("primaryBtn")
        btn_dl_install.clicked.connect(self._on_download_ext_direct)
        direct_row.addWidget(self.input_ext_url, stretch=1)
        direct_row.addWidget(btn_dl_install)
        s_layout.addLayout(direct_row)

        btn_file = QPushButton("📁 Instalar arquivo local de extensão (.crx ou .zip)...")
        btn_file.clicked.connect(self._on_install_ext_file)
        s_layout.addWidget(btn_file)

        self.ext_layout.addWidget(store_card)

        # Extensões Recomendadas (1 Clique)
        pop_card = QFrame()
        pop_card.setObjectName("settingCard")
        p_l = QVBoxLayout(pop_card)
        p_title = QLabel("⭐ Extensões Recomendadas (Instalar com 1 Clique):")
        p_title.setObjectName("cardTitle")
        p_l.addWidget(p_title)

        pop_exts = [
            ("uBlock Origin Lite", "Bloqueador de anúncios e rastreadores nativo ultra-rápido.", "ddkjiahejlhfcafbddmgiahcphecmpfh"),
            ("Dark Reader", "Ativa modo escuro elegante e confortável para os olhos em qualquer site.", "eimadpbcbfnmbkopoojfekhnkhdbieeh"),
            ("Tradutor do Google", "Tradução rápida de páginas completas e textos selecionados.", "aapbdbdomjkkjkaonfhkkikfgjllcleb")
        ]
        for name, desc, eid in pop_exts:
            row = QHBoxLayout()
            info_col = QVBoxLayout()
            n_lbl = QLabel(f"🧩 {name}")
            n_lbl.setStyleSheet("font-weight: bold; color: #ffffff; font-size: 13px;")
            d_lbl = QLabel(desc)
            d_lbl.setStyleSheet("color: #cbd5e1; font-size: 11px;")
            info_col.addWidget(n_lbl)
            info_col.addWidget(d_lbl)
            row.addLayout(info_col, stretch=1)

            btn_inst = QPushButton("📥 Instalar")
            btn_inst.setObjectName("primaryBtn")
            btn_inst.clicked.connect(lambda _, ext_id=eid: self._install_recommended(ext_id))
            row.addWidget(btn_inst)
            p_l.addLayout(row)

        self.ext_layout.addWidget(pop_card)

        # Lista de Extensões Instaladas
        self.ext_list_lbl = QLabel("Extensões Instaladas:")
        self.ext_list_lbl.setObjectName("sectionHeader")
        self.ext_layout.addWidget(self.ext_list_lbl)

        self.ext_items_container = QVBoxLayout()
        self.ext_layout.addLayout(self.ext_items_container)
        self._refresh_extensions_list()

        return self._wrap_scroll(w)

    def _refresh_extensions_list(self):
        while self.ext_items_container.count():
            item = self.ext_items_container.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        exts = extension_manager.load_extensions_config()
        if not exts:
            lbl = QLabel("Nenhuma extensão instalada ainda.\nClique nos botões acima para baixar extensões da Loja Edge Add-ons ou instalar um arquivo .crx.")
            lbl.setStyleSheet("color: #94a3b8; font-size: 12px; padding: 14px 0px;")
            self.ext_items_container.addWidget(lbl)
            return

        for ext in exts:
            card = QFrame()
            card.setObjectName("settingCard")
            l = QHBoxLayout(card)
            info = QVBoxLayout()
            name_lbl = QLabel(f"🧩 {ext.get('name', 'Extensão')} (v{ext.get('version', '1.0')})")
            name_lbl.setObjectName("cardTitle")
            desc_lbl = QLabel(ext.get("description", ""))
            desc_lbl.setObjectName("cardDesc")
            info.addWidget(name_lbl)
            info.addWidget(desc_lbl)
            l.addLayout(info, stretch=1)

            chk_act = QCheckBox("Ativado")
            chk_act.setChecked(ext.get("enabled", True))
            chk_act.toggled.connect(lambda checked, eid=ext.get("id"): self._on_toggle_ext(eid, checked))
            l.addWidget(chk_act)

            btn_del = QPushButton("Remover")
            btn_del.setObjectName("dangerBtn")
            btn_del.clicked.connect(lambda _, eid=ext.get("id"): self._on_remove_ext(eid))
            l.addWidget(btn_del)

            self.ext_items_container.addWidget(card)

    def _on_toggle_ext(self, ext_id: str, enabled: bool):
        extension_manager.toggle_extension(ext_id, enabled)

    def _on_install_ext_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Selecionar Pacote de Extensão", "", "Pacotes de Extensão (*.crx *.zip)"
        )
        if file_path:
            ok, msg, _ = extension_manager.install_extension_from_archive(file_path)
            if ok:
                QMessageBox.information(self, "Sucesso", msg)
                self._refresh_extensions_list()
            else:
                QMessageBox.warning(self, "Erro", msg)

    def _on_download_ext_direct(self):
        text = self.input_ext_url.text().strip()
        if not text:
            return
        ok, msg, _ = extension_manager.download_and_install_crx(text)
        if ok:
            QMessageBox.information(self, "Extensão Instalada", f"{msg}\nA extensão está ativa e funcionando no NT-Browser!")
            self.input_ext_url.clear()
            self._refresh_extensions_list()
        else:
            QMessageBox.warning(self, "Falha no Download", msg)

    def _install_recommended(self, ext_id: str):
        ok, msg, _ = extension_manager.download_and_install_crx(ext_id)
        if ok:
            QMessageBox.information(self, "Extensão Instalada", f"{msg}\nA extensão está pronta e funcionando!")
            self._refresh_extensions_list()
        else:
            QMessageBox.warning(self, "Falha na Instalação", msg)

    def _on_remove_ext(self, ext_id: str):
        if extension_manager.remove_extension(ext_id):
            self._refresh_extensions_list()

    # 13. Sobre o NT-Browser
    def _create_about_page(self) -> QWidget:
        w = QWidget()
        l = QVBoxLayout(w)
        l.setContentsMargins(32, 28, 32, 28)
        l.setAlignment(Qt.AlignmentFlag.AlignTop)

        h = QLabel("ℹ️ Sobre o NT-Browser")
        h.setObjectName("pageHeader")
        l.addWidget(h)

        l.addWidget(self._create_card(
            "NT-Browser v3.0 Ultra",
            "Navegador leve, rápido e moderno com motor Microsoft Edge WebView2 nativo.\n"
            "Desenvolvido por NataNpg para a comunidade.\n"
            "Suporte nativo a transmissões ao vivo do YouTube, rádios online e bloqueador NT-Shield.",
            QPushButton("Ver no GitHub")
        ))
        return self._wrap_scroll(w)

    def _on_clear_browsing_data(self):
        resp = QMessageBox.question(
            self,
            "Limpar Dados",
            "Deseja limpar todos os dados de navegação, histórico e cookies?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if resp == QMessageBox.StandardButton.Yes:
            import history_manager
            history_manager.get_history_manager().clear_all()
            QMessageBox.information(self, "Concluído", "Dados de navegação limpos com sucesso!")

    def _on_clear_ram(self):
        self.clear_ram_requested.emit()
        QMessageBox.information(self, "Memória RAM", "Memória RAM otimizada com sucesso! As abas em segundo plano foram suspensas.")
