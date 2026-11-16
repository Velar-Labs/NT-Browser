from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTabWidget, QWidget, QCheckBox, QComboBox, QMessageBox,
    QGroupBox, QFrame
)
import bookmarks_manager

class SettingsDialog(QDialog):
    bookmarks_changed = pyqtSignal()
    search_engine_changed = pyqtSignal(str)
    clear_ram_requested = pyqtSignal()

    def __init__(self, parent=None, current_search_engine="DuckDuckGo"):
        super().__init__(parent)
        self.setWindowTitle("Configurações do NT-Browser")
        self.setFixedSize(540, 480)
        self.setStyleSheet("""
            QDialog {
                background-color: #14161d;
                color: #f1f5f9;
            }
            QTabWidget::pane {
                border: 1px solid #232734;
                background-color: #181b24;
                border-radius: 8px;
                padding: 12px;
            }
            QTabBar::tab {
                background-color: #12141a;
                color: #94a3b8;
                padding: 8px 16px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                font-weight: 500;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background-color: #181b24;
                color: #ffffff;
                border-bottom: 2px solid #6366f1;
            }
            QGroupBox {
                border: 1px solid #2d3345;
                border-radius: 8px;
                margin-top: 12px;
                padding-top: 14px;
                color: #e2e8f0;
                font-weight: 600;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 4px;
            }
            QPushButton {
                background-color: #232734;
                color: #f8fafc;
                border: 1px solid #333a4d;
                border-radius: 6px;
                padding: 8px 14px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #2c3242;
                border-color: #6366f1;
            }
            QPushButton#primaryBtn {
                background-color: #6366f1;
                border-color: #4f46e5;
                font-weight: 600;
            }
            QPushButton#primaryBtn:hover {
                background-color: #4f46e5;
            }
            QComboBox {
                background-color: #12141a;
                color: #f8fafc;
                border: 1px solid #2d3345;
                border-radius: 6px;
                padding: 6px 12px;
            }
            QLabel {
                color: #cbd5e1;
            }
            QCheckBox {
                color: #e2e8f0;
                spacing: 8px;
            }
        """)

        layout = QVBoxLayout(self)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        # Aba 1: Favoritos
        self.init_bookmarks_tab()

        # Aba 2: Memória & Desempenho
        self.init_performance_tab()

        # Aba 3: Geral & Busca
        self.init_general_tab(current_search_engine)

        # Botão Fechar
        btn_box = QHBoxLayout()
        btn_box.addStretch()
        btn_close = QPushButton("Fechar", self)
        btn_close.clicked.connect(self.accept)
        btn_box.addWidget(btn_close)
        layout.addLayout(btn_box)

    def init_bookmarks_tab(self):
        tab = QWidget()
        l = QVBoxLayout(tab)

        desc = QLabel("Importe seus favoritos de outros navegadores para ter acesso instantâneo na barra superior.")
        desc.setWordWrap(True)
        l.addWidget(desc)

        group = QGroupBox("Importar de Navegadores Instalados")
        gl = QVBoxLayout(group)
        gl.setSpacing(10)

        # Brave
        btn_brave = QPushButton("🦁 Importar Favoritos do Brave Browser")
        btn_brave.clicked.connect(self.on_import_brave)
        gl.addWidget(btn_brave)

        # Edge
        btn_edge = QPushButton("🌊 Importar Favoritos do Microsoft Edge")
        btn_edge.clicked.connect(self.on_import_edge)
        gl.addWidget(btn_edge)

        # Chrome
        btn_chrome = QPushButton("🌐 Importar Favoritos do Google Chrome")
        btn_chrome.clicked.connect(self.on_import_chrome)
        gl.addWidget(btn_chrome)

        self.lbl_import_status = QLabel("")
        self.lbl_import_status.setStyleSheet("color: #10b981; font-weight: 500;")
        gl.addWidget(self.lbl_import_status)

        l.addWidget(group)
        l.addStretch()
        self.tabs.addTab(tab, "⭐ Favoritos")

    def init_performance_tab(self):
        tab = QWidget()
        l = QVBoxLayout(tab)

        desc = QLabel("O NT-Browser usa um limite dinâmico de processos para gastar menos RAM que o Chrome e o Brave.")
        desc.setWordWrap(True)
        l.addWidget(desc)

        group = QGroupBox("Controle de Memória RAM")
        gl = QVBoxLayout(group)
        gl.setSpacing(10)

        self.chk_discard = QCheckBox("Economizador Ativo (Suspender abas em segundo plano)")
        self.chk_discard.setChecked(True)
        gl.addWidget(self.chk_discard)

        self.chk_limit_proc = QCheckBox("Limitar processos de renderização (Máx 2 processos simultâneos)")
        self.chk_limit_proc.setChecked(True)
        gl.addWidget(self.chk_limit_proc)

        btn_purge_ram = QPushButton("🧹 Liberar Memória RAM Agora")
        btn_purge_ram.setObjectName("primaryBtn")
        btn_purge_ram.clicked.connect(self.on_purge_ram)
        gl.addWidget(btn_purge_ram)

        self.lbl_ram_status = QLabel("")
        self.lbl_ram_status.setStyleSheet("color: #10b981;")
        gl.addWidget(self.lbl_ram_status)

        l.addWidget(group)
        l.addStretch()
        self.tabs.addTab(tab, "⚡ Memória & Desempenho")

    def init_general_tab(self, current_search_engine):
        tab = QWidget()
        l = QVBoxLayout(tab)

        group = QGroupBox("Mecanismo de Pesquisa Padrão")
        gl = QVBoxLayout(group)
        self.combo_search = QComboBox()
        self.combo_search.addItems(["DuckDuckGo", "Google", "Bing"])
        self.combo_search.setCurrentText(current_search_engine)
        self.combo_search.currentTextChanged.connect(self.search_engine_changed.emit)
        gl.addWidget(self.combo_search)
        l.addWidget(group)

        group_shield = QGroupBox("NT-Shield")
        gsl = QVBoxLayout(group_shield)
        self.chk_adblock = QCheckBox("Bloquear anúncios em vídeos e páginas (EasyList)")
        self.chk_adblock.setChecked(True)
        gsl.addWidget(self.chk_adblock)

        self.chk_popups = QCheckBox("Bloquear pop-ups e redirecionamentos automáticos")
        self.chk_popups.setChecked(True)
        gsl.addWidget(self.chk_popups)
        l.addWidget(group_shield)

        l.addStretch()
        self.tabs.addTab(tab, "⚙️ Geral")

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

    def on_purge_ram(self):
        self.clear_ram_requested.emit()
        self.lbl_ram_status.setText("Caches de memória limpos e recursos liberados!")
