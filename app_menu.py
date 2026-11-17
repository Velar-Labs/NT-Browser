import os
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QAction, QIcon, QKeySequence
from PyQt6.QtWidgets import (
    QMenu, QWidget, QHBoxLayout, QLabel, QPushButton,
    QWidgetAction, QFrame
)

MENU_STYLESHEET = """
QMenu {
    background-color: #1a1224;
    color: #f1f5f9;
    border: 1px solid #3d2b52;
    border-radius: 8px;
    padding: 6px 0px;
    font-size: 13px;
}
QMenu::item {
    padding: 6px 18px 6px 14px;
    margin: 1px 4px;
    border-radius: 5px;
}
QMenu::item:selected {
    background-color: #312340;
    color: #ffffff;
}
QMenu::separator {
    height: 1px;
    background-color: #38284c;
    margin: 4px 0px;
}
"""

class DefaultBrowserBanner(QWidget):
    clicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(10)
        self.setStyleSheet("""
            QWidget {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #7e22ce, stop:1 #9333ea);
                border-top-left-radius: 7px;
                border-top-right-radius: 7px;
            }
            QLabel {
                color: #ffffff;
                font-size: 12px;
                font-weight: bold;
                background: transparent;
            }
        """)
        lbl_icon = QLabel("🛡️")
        lbl_text = QLabel("Definir o NT-Browser como seu navegador padrão")
        layout.addWidget(lbl_icon)
        layout.addWidget(lbl_text, stretch=1)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()


class ZoomControlWidget(QWidget):
    zoom_in_requested = pyqtSignal()
    zoom_out_requested = pyqtSignal()
    fullscreen_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 4, 14, 4)
        layout.setSpacing(12)

        lbl_zoom = QLabel("🔍  Zoom")
        lbl_zoom.setStyleSheet("color: #e2e8f0; font-size: 13px;")
        layout.addWidget(lbl_zoom, stretch=1)

        btn_style = """
            QPushButton {
                background-color: transparent;
                color: #cbd5e1;
                border: 1px solid #48345e;
                border-radius: 4px;
                font-size: 13px;
                font-weight: bold;
                min-width: 26px;
                min-height: 24px;
            }
            QPushButton:hover {
                background-color: #38284c;
                color: #ffffff;
                border-color: #9333ea;
            }
        """

        self.btn_minus = QPushButton("—")
        self.btn_minus.setStyleSheet(btn_style)
        self.btn_minus.setToolTip("Diminuir Zoom (Ctrl -)")
        self.btn_minus.clicked.connect(self.zoom_out_requested.emit)

        self.lbl_percent = QLabel("100%")
        self.lbl_percent.setStyleSheet("color: #cbd5e1; font-size: 12px; min-width: 36px; text-align: center;")
        self.lbl_percent.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.btn_plus = QPushButton("+")
        self.btn_plus.setStyleSheet(btn_style)
        self.btn_plus.setToolTip("Aumentar Zoom (Ctrl +)")
        self.btn_plus.clicked.connect(self.zoom_in_requested.emit)

        self.btn_fs = QPushButton("⛶")
        self.btn_fs.setStyleSheet(btn_style)
        self.btn_fs.setToolTip("Tela Inteira (F11)")
        self.btn_fs.clicked.connect(self.fullscreen_requested.emit)

        layout.addWidget(self.btn_minus)
        layout.addWidget(self.lbl_percent)
        layout.addWidget(self.btn_plus)
        layout.addWidget(self.btn_fs)

    def set_zoom_level(self, percent: int):
        self.lbl_percent.setText(f"{percent}%")


def _add_action(menu, text, slot=None, shortcut=None):
    act = menu.addAction(text)
    if shortcut:
        act.setShortcut(QKeySequence(shortcut) if isinstance(shortcut, str) else shortcut)
    if slot:
        act.triggered.connect(slot)
    return act

def build_app_menu(main_window) -> QMenu:
    """Cria o menu no visual exato do Print 01 do usuário."""
    menu = QMenu(main_window)
    menu.setStyleSheet(MENU_STYLESHEET)

    # 1. Banner superior: Definir como padrão
    banner = DefaultBrowserBanner(menu)
    banner.clicked.connect(lambda: (menu.close(), main_window.open_settings()))
    banner_action = QWidgetAction(menu)
    banner_action.setDefaultWidget(banner)
    menu.addAction(banner_action)

    # 2. Ações de Guia e Janela
    _add_action(menu, "🗂️  Nova guia", main_window.add_new_tab, "Ctrl+T")
    _add_action(menu, "🗔  Nova janela", main_window.open_new_window, "Ctrl+N")
    _add_action(menu, "🕵️  Nova janela InPrivate", main_window.open_inprivate_window, "Ctrl+Shift+N")
    _add_action(menu, "📑  Alternar abas verticais (Print 05)", main_window.toggle_vertical_tabs, "Ctrl+Shift+V")

    menu.addSeparator()

    # 3. Controle de Zoom (Print 01)
    zoom_widget = ZoomControlWidget(menu)
    zoom_widget.zoom_in_requested.connect(main_window.zoom_in)
    zoom_widget.zoom_out_requested.connect(main_window.zoom_out)
    zoom_widget.fullscreen_requested.connect(main_window.toggle_fullscreen)
    zoom_action = QWidgetAction(menu)
    zoom_action.setDefaultWidget(zoom_widget)
    menu.addAction(zoom_action)

    menu.addSeparator()

    # 4. Ferramentas principais
    _add_action(menu, "⭐  Favoritos", main_window.toggle_bookmarks_bar, "Ctrl+Shift+O")
    _add_action(menu, "🕒  Histórico", main_window.open_history, "Ctrl+H")
    _add_action(menu, "📥  Downloads", main_window.open_downloads_menu, "Ctrl+J")

    # Submenu Extensões
    ext_menu = menu.addMenu("🧩  Extensões")
    ext_menu.setStyleSheet(MENU_STYLESHEET)
    _add_action(ext_menu, "🧩  Gerenciar Extensões...", main_window.open_settings)
    ext_menu.addSeparator()
    _add_action(ext_menu, "🌐  Loja Edge Add-ons (1 Clique)", lambda: main_window.add_new_tab(main_window.edge_store_url, "Edge Add-ons"))
    _add_action(ext_menu, "🌐  Chrome Web Store", lambda: main_window.add_new_tab(main_window.chrome_store_url, "Chrome Web Store"))
    _add_action(ext_menu, "📁  Instalar Extensão (.zip ou pasta)...", main_window.install_extension_dialog)

    _add_action(menu, "🔑  Senhas", main_window.open_settings)

    menu.addSeparator()

    # 5. Utilitários e Visualização
    _add_action(menu, "🗑️  Excluir dados de navegação", main_window.clear_browsing_data, "Ctrl+Shift+Del")
    _add_action(menu, "🖨️  Imprimir", main_window.print_current_page, "Ctrl+P")
    _add_action(menu, "🌐  Traduzir", main_window.translate_current_page)
    _add_action(menu, "◫  Tela dividida", main_window.toggle_split_view)
    _add_action(menu, "✂️  Captura de tela", main_window.capture_screenshot, "Ctrl+Shift+S")
    _add_action(menu, "🔍  Localizar na página", main_window.find_in_page, "Ctrl+F")

    # Submenu Mais ferramentas
    tools_menu = menu.addMenu("🛠️  Mais ferramentas")
    tools_menu.setStyleSheet(MENU_STYLESHEET)
    _add_action(tools_menu, "💻  Ferramentas de Desenvolvedor (F12)", main_window.open_devtools, "F12")
    _add_action(tools_menu, "⚡  Liberar Memória RAM", main_window.purge_ram)
    _add_action(tools_menu, "📊  Estatísticas do NT-Shield", main_window.show_shield_menu)

    menu.addSeparator()

    # 6. Rodapé: Configurações e Ajuda
    _add_action(menu, "⚙️  Configurações", main_window.open_settings)

    help_menu = menu.addMenu("❓  Ajuda e comentários")
    help_menu.setStyleSheet(MENU_STYLESHEET)
    _add_action(help_menu, "ℹ️  Sobre o NT-Browser", main_window.show_about_dialog)
    _add_action(help_menu, "🐙  GitHub do Projeto (NataNpg)", lambda: main_window.add_new_tab("https://github.com/NataNpg/NT-Browser", "GitHub"))

    return menu
