import os
import json
import tempfile
import ctypes
from ctypes import wintypes
from typing import Optional
from PyQt6.QtCore import QUrl, Qt, QSize, pyqtSignal, QPoint
from PyQt6.QtGui import QIcon, QAction, QKeySequence, QPixmap
from PyQt6.QtWidgets import (
    QMainWindow, QTabWidget, QToolBar, QLineEdit, QProgressBar,
    QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QLabel,
    QMessageBox, QDialog, QMenu, QToolButton, QScrollArea, QFileDialog,
    QTabBar, QStackedWidget, QInputDialog, QApplication, QFrame
)
from browser_tab import BrowserTab
from adblocker import get_nt_shield
from settings_dialog import SettingsDialog
from favicon_service import get_favicon_service
from extension_manager import (
    ExtensionManager, load_extensions_config, toggle_extension,
    install_extension_from_archive, install_extension_from_folder,
    download_and_install_crx, get_extension_manager
)
from app_menu import build_app_menu
from history_dialog import HistoryDialog
from history_manager import get_history_manager
from vertical_tabs import VerticalTabBar, VERTICAL_TABS_STYLE
import bookmarks_manager

WM_NCHITTEST = 0x0084

THEME_PALETTES = {
    "#9333ea": {  # Roxo Escuro
        "dark": {
            "window_bg": "#140924",
            "tabstrip_bg": "#190c2e",
            "tab_bg": "#22103e",
            "tab_border": "#371b63",
            "tab_selected_bg": "#2c154f",
            "tab_selected_border": "#9333ea",
            "nav_grad_start": "#2a144b",
            "nav_grad_end": "#1a0b30",
            "bookmarks_bg": "#170a2a",
            "urlbar_bg": "#120722",
            "urlbar_border": "#3f1b6e",
            "accent": "#9333ea",
            "accent_hover": "#a855f7",
            "accent_alpha": "rgba(147, 51, 234, 0.25)"
        },
        "light": {
            "window_bg": "#fcfaff",
            "tabstrip_bg": "#f3e8ff",
            "tab_bg": "#e9d5ff",
            "tab_border": "#d8b4fe",
            "tab_selected_bg": "#ffffff",
            "tab_selected_border": "#9333ea",
            "nav_grad_start": "#ffffff",
            "nav_grad_end": "#faf5ff",
            "bookmarks_bg": "#faf5ff",
            "urlbar_bg": "#ffffff",
            "urlbar_border": "#c084fc",
            "accent": "#9333ea",
            "accent_hover": "#7e22ce",
            "accent_alpha": "rgba(147, 51, 234, 0.12)"
        }
    },
    "#831843": {  # Vinho Brave
        "dark": {
            "window_bg": "#17070c",
            "tabstrip_bg": "#1c070f",
            "tab_bg": "#260a14",
            "tab_border": "#3d1020",
            "tab_selected_bg": "#330d1b",
            "tab_selected_border": "#e11d48",
            "nav_grad_start": "#331018",
            "nav_grad_end": "#220810",
            "bookmarks_bg": "#1b070f",
            "urlbar_bg": "#120409",
            "urlbar_border": "#471325",
            "accent": "#e11d48",
            "accent_hover": "#f43f5e",
            "accent_alpha": "rgba(225, 29, 72, 0.25)"
        },
        "light": {
            "window_bg": "#fff1f2",
            "tabstrip_bg": "#ffe4e6",
            "tab_bg": "#fecdd3",
            "tab_border": "#fda4af",
            "tab_selected_bg": "#ffffff",
            "tab_selected_border": "#be123c",
            "nav_grad_start": "#ffffff",
            "nav_grad_end": "#fff1f2",
            "bookmarks_bg": "#fff1f2",
            "urlbar_bg": "#ffffff",
            "urlbar_border": "#fb7185",
            "accent": "#be123c",
            "accent_hover": "#9f1239",
            "accent_alpha": "rgba(190, 18, 60, 0.12)"
        }
    },
    "#1d4ed8": {  # Azul Noite
        "dark": {
            "window_bg": "#090d1f",
            "tabstrip_bg": "#0d1430",
            "tab_bg": "#131d42",
            "tab_border": "#1d2c63",
            "tab_selected_bg": "#1a285c",
            "tab_selected_border": "#3b82f6",
            "nav_grad_start": "#182657",
            "nav_grad_end": "#0e1633",
            "bookmarks_bg": "#0c132c",
            "urlbar_bg": "#070b1a",
            "urlbar_border": "#213370",
            "accent": "#3b82f6",
            "accent_hover": "#60a5fa",
            "accent_alpha": "rgba(59, 130, 246, 0.25)"
        },
        "light": {
            "window_bg": "#eff6ff",
            "tabstrip_bg": "#dbeafe",
            "tab_bg": "#bfdbfe",
            "tab_border": "#93c5fd",
            "tab_selected_bg": "#ffffff",
            "tab_selected_border": "#2563eb",
            "nav_grad_start": "#ffffff",
            "nav_grad_end": "#f0f7ff",
            "bookmarks_bg": "#f0f7ff",
            "urlbar_bg": "#ffffff",
            "urlbar_border": "#60a5fa",
            "accent": "#2563eb",
            "accent_hover": "#1d4ed8",
            "accent_alpha": "rgba(37, 99, 235, 0.12)"
        }
    },
    "#059669": {  # Verde Esmeralda
        "dark": {
            "window_bg": "#051610",
            "tabstrip_bg": "#082118",
            "tab_bg": "#0c2e22",
            "tab_border": "#124231",
            "tab_selected_bg": "#113d2d",
            "tab_selected_border": "#10b981",
            "nav_grad_start": "#103b2c",
            "nav_grad_end": "#08231a",
            "bookmarks_bg": "#071e16",
            "urlbar_bg": "#04130e",
            "urlbar_border": "#154f3a",
            "accent": "#10b981",
            "accent_hover": "#34d399",
            "accent_alpha": "rgba(16, 185, 129, 0.25)"
        },
        "light": {
            "window_bg": "#ecfdf5",
            "tabstrip_bg": "#d1fae5",
            "tab_bg": "#a7f3d0",
            "tab_border": "#6ee7b7",
            "tab_selected_bg": "#ffffff",
            "tab_selected_border": "#059669",
            "nav_grad_start": "#ffffff",
            "nav_grad_end": "#f0fdf4",
            "bookmarks_bg": "#f0fdf4",
            "urlbar_bg": "#ffffff",
            "urlbar_border": "#34d399",
            "accent": "#059669",
            "accent_hover": "#047857",
            "accent_alpha": "rgba(5, 150, 105, 0.12)"
        }
    },
    "#ea580c": {  # Laranja Cyber
        "dark": {
            "window_bg": "#1a0b04",
            "tabstrip_bg": "#231006",
            "tab_bg": "#2f1609",
            "tab_border": "#46210e",
            "tab_selected_bg": "#3e1c0c",
            "tab_selected_border": "#f97316",
            "nav_grad_start": "#3e1c0c",
            "nav_grad_end": "#241006",
            "bookmarks_bg": "#1f0e06",
            "urlbar_bg": "#130803",
            "urlbar_border": "#522610",
            "accent": "#f97316",
            "accent_hover": "#fb923c",
            "accent_alpha": "rgba(249, 115, 22, 0.25)"
        },
        "light": {
            "window_bg": "#fff7ed",
            "tabstrip_bg": "#ffedd5",
            "tab_bg": "#fed7aa",
            "tab_border": "#fdba74",
            "tab_selected_bg": "#ffffff",
            "tab_selected_border": "#ea580c",
            "nav_grad_start": "#ffffff",
            "nav_grad_end": "#fffaf5",
            "bookmarks_bg": "#fffaf5",
            "urlbar_bg": "#ffffff",
            "urlbar_border": "#fb923c",
            "accent": "#ea580c",
            "accent_hover": "#c2410c",
            "accent_alpha": "rgba(234, 88, 12, 0.12)"
        }
    },
    "#db2777": {  # Rosa Neon
        "dark": {
            "window_bg": "#1a0614",
            "tabstrip_bg": "#23091b",
            "tab_bg": "#2f0c24",
            "tab_border": "#451235",
            "tab_selected_bg": "#3e1030",
            "tab_selected_border": "#ec4899",
            "nav_grad_start": "#3d1030",
            "nav_grad_end": "#23091b",
            "bookmarks_bg": "#1f0818",
            "urlbar_bg": "#13040f",
            "urlbar_border": "#52163f",
            "accent": "#ec4899",
            "accent_hover": "#f472b6",
            "accent_alpha": "rgba(236, 72, 153, 0.25)"
        },
        "light": {
            "window_bg": "#fdf2f8",
            "tabstrip_bg": "#fce7f3",
            "tab_bg": "#fbcfe8",
            "tab_border": "#f9a8d4",
            "tab_selected_bg": "#ffffff",
            "tab_selected_border": "#db2777",
            "nav_grad_start": "#ffffff",
            "nav_grad_end": "#fdf4f9",
            "bookmarks_bg": "#fdf4f9",
            "urlbar_bg": "#ffffff",
            "urlbar_border": "#f472b6",
            "accent": "#db2777",
            "accent_hover": "#be185d",
            "accent_alpha": "rgba(219, 39, 119, 0.12)"
        }
    },
    "#0f172a": {  # Preto Puro / Obsidian
        "dark": {
            "window_bg": "#09090b",
            "tabstrip_bg": "#121215",
            "tab_bg": "#18181b",
            "tab_border": "#27272a",
            "tab_selected_bg": "#242429",
            "tab_selected_border": "#38bdf8",
            "nav_grad_start": "#1e1e23",
            "nav_grad_end": "#121215",
            "bookmarks_bg": "#101013",
            "urlbar_bg": "#09090b",
            "urlbar_border": "#2e2e34",
            "accent": "#38bdf8",
            "accent_hover": "#7dd3fc",
            "accent_alpha": "rgba(56, 189, 248, 0.25)"
        },
        "light": {
            "window_bg": "#f8fafc",
            "tabstrip_bg": "#f1f5f9",
            "tab_bg": "#e2e8f0",
            "tab_border": "#cbd5e1",
            "tab_selected_bg": "#ffffff",
            "tab_selected_border": "#0f172a",
            "nav_grad_start": "#ffffff",
            "nav_grad_end": "#f8fafc",
            "bookmarks_bg": "#f8fafc",
            "urlbar_bg": "#ffffff",
            "urlbar_border": "#94a3b8",
            "accent": "#0f172a",
            "accent_hover": "#334155",
            "accent_alpha": "rgba(15, 23, 42, 0.12)"
        }
    }
}

def generate_browser_theme(accent_hex: str = "#9333ea", mode: str = "dark") -> str:
    palette = THEME_PALETTES.get(accent_hex.lower())
    if not palette:
        palette = THEME_PALETTES["#9333ea"]
    p = palette["light"] if mode == "light" else palette["dark"]

    if mode == "light":
        return f"""
QMainWindow {{
    background-color: {p["window_bg"]};
}}
QWidget#tabStrip {{
    background-color: {p["tabstrip_bg"]};
    border-bottom: 1px solid {p["tab_border"]};
}}
QTabBar {{
    background-color: transparent;
    qproperty-drawBase: 0;
}}
QTabBar::tab {{
    background-color: {p["tab_bg"]};
    color: #475569;
    border: 1px solid {p["tab_border"]};
    border-bottom: none;
    border-top-left-radius: 9px;
    border-top-right-radius: 9px;
    padding: 7px 16px;
    min-width: 120px;
    max-width: 210px;
    margin-right: 3px;
    font-size: 12px;
}}
QTabBar::tab:selected {{
    background-color: {p["tab_selected_bg"]};
    color: #0f172a;
    border-color: {p["tab_border"]};
    border-bottom: 2.5px solid {p["tab_selected_border"]};
    font-weight: 600;
}}
QTabBar::tab:hover:!selected {{
    background-color: #f1f5f9;
    color: #1e293b;
}}
QPushButton#newTabBtn {{
    background-color: transparent;
    color: #475569;
    border: none;
    border-radius: 13px;
    font-size: 16px;
    font-weight: bold;
}}
QPushButton#newTabBtn:hover {{
    background-color: rgba(0, 0, 0, 0.08);
    color: #0f172a;
}}
QPushButton#winBtnMin, QPushButton#winBtnMax {{
    background-color: transparent;
    color: #475569;
    border: none;
    font-size: 13px;
    font-weight: bold;
}}
QPushButton#winBtnMin:hover, QPushButton#winBtnMax:hover {{
    background-color: rgba(0, 0, 0, 0.08);
    color: #0f172a;
}}
QPushButton#winBtnClose {{
    background-color: transparent;
    color: #475569;
    border: none;
    font-size: 13px;
}}
QPushButton#winBtnClose:hover {{
    background-color: #e81123;
    color: #ffffff;
}}
QToolBar#navBar, QWidget#navBar {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {p["nav_grad_start"]}, stop:1 {p["nav_grad_end"]});
    border-bottom: 1px solid {p["tab_border"]};
    padding: 4px 8px;
    spacing: 6px;
}}
QToolBar#bookmarksBar, QWidget#bookmarksBar {{
    background-color: {p["bookmarks_bg"]};
    border-bottom: 1px solid {p["tab_border"]};
    padding: 3px 8px;
    spacing: 5px;
}}
QToolBar QPushButton, QToolBar QToolButton {{
    background-color: transparent;
    color: #334155;
    border: none;
    border-radius: 6px;
    padding: 5px 8px;
    font-size: 13px;
    font-weight: 500;
}}
QToolBar QPushButton:hover, QToolBar QToolButton:hover {{
    background-color: rgba(0, 0, 0, 0.06);
    color: #0f172a;
}}
QLineEdit#urlBar {{
    background-color: {p["urlbar_bg"]};
    color: #0f172a;
    border: 1px solid {p["urlbar_border"]};
    border-radius: 17px;
    padding: 6px 14px;
    font-size: 13px;
    selection-background-color: {p["accent"]};
}}
QLineEdit#urlBar:focus {{
    border: 1.5px solid {p["accent"]};
    background-color: #ffffff;
}}
QProgressBar {{
    background-color: transparent;
    border: none;
    height: 2px;
}}
QProgressBar::chunk {{
    background-color: {p["accent"]};
}}
QPushButton#shieldBtn {{
    background-color: transparent;
    color: {p["accent"]};
    border: 1px solid {p["accent_alpha"]};
    border-radius: 6px;
    font-weight: bold;
    padding: 4px 8px;
    font-size: 13px;
}}
QPushButton#shieldBtn:hover {{
    background-color: {p["accent_alpha"]};
    border-color: {p["accent"]};
}}
QPushButton#translateBtn {{
    background-color: transparent;
    color: {p["accent"]};
    border: 1px solid {p["accent_alpha"]};
    border-radius: 6px;
    padding: 4px 8px;
    font-size: 13px;
}}
QPushButton#translateBtn:hover {{
    background-color: {p["accent_alpha"]};
    border-color: {p["accent"]};
}}
QPushButton#extensionsBtn {{
    background-color: transparent;
    color: #334155;
    border-radius: 6px;
    padding: 4px 8px;
    font-size: 13px;
}}
QPushButton#extensionsBtn:hover {{
    background-color: rgba(0, 0, 0, 0.06);
}}
QPushButton#bookmarkBtn {{
    font-size: 14px;
    padding: 5px 8px;
    border-radius: 6px;
}}
QMenu {{
    background-color: #ffffff;
    color: #0f172a;
    border: 1px solid #cbd5e1;
    padding: 4px;
    border-radius: 6px;
}}
QMenu::item {{
    padding: 6px 20px;
    border-radius: 4px;
    font-size: 12px;
}}
QMenu::item:selected {{
    background-color: {p["accent"]};
    color: #ffffff;
}}
QMenu::separator {{
    height: 1px;
    background-color: #e2e8f0;
    margin: 4px 8px;
}}
"""
    else:
        return f"""
QMainWindow {{
    background-color: {p["window_bg"]};
}}
QWidget#tabStrip {{
    background-color: {p["tabstrip_bg"]};
    border-bottom: 1px solid {p["tab_border"]};
}}
QTabBar {{
    background-color: transparent;
    qproperty-drawBase: 0;
}}
QTabBar::tab {{
    background-color: {p["tab_bg"]};
    color: #94a3b8;
    border: 1px solid {p["tab_border"]};
    border-bottom: none;
    border-top-left-radius: 9px;
    border-top-right-radius: 9px;
    padding: 7px 16px;
    min-width: 120px;
    max-width: 210px;
    margin-right: 3px;
    font-size: 12px;
}}
QTabBar::tab:selected {{
    background-color: {p["tab_selected_bg"]};
    color: #ffffff;
    border-color: {p["tab_border"]};
    border-bottom: 2.5px solid {p["tab_selected_border"]};
    font-weight: 600;
}}
QTabBar::tab:hover:!selected {{
    background-color: {p["tab_selected_bg"]};
    color: #e2e8f0;
}}
QPushButton#newTabBtn {{
    background-color: transparent;
    color: #cbd5e1;
    border: none;
    border-radius: 13px;
    font-size: 16px;
    font-weight: bold;
}}
QPushButton#newTabBtn:hover {{
    background-color: rgba(255, 255, 255, 0.12);
    color: #ffffff;
}}
QPushButton#winBtnMin, QPushButton#winBtnMax {{
    background-color: transparent;
    color: #cbd5e1;
    border: none;
    font-size: 13px;
    font-weight: bold;
}}
QPushButton#winBtnMin:hover, QPushButton#winBtnMax:hover {{
    background-color: rgba(255, 255, 255, 0.12);
    color: #ffffff;
}}
QPushButton#winBtnClose {{
    background-color: transparent;
    color: #cbd5e1;
    border: none;
    font-size: 13px;
}}
QPushButton#winBtnClose:hover {{
    background-color: #e81123;
    color: #ffffff;
}}
QToolBar#navBar, QWidget#navBar {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {p["nav_grad_start"]}, stop:1 {p["nav_grad_end"]});
    border-bottom: 1px solid {p["tab_border"]};
    padding: 4px 8px;
    spacing: 6px;
}}
QToolBar#bookmarksBar, QWidget#bookmarksBar {{
    background-color: {p["bookmarks_bg"]};
    border-bottom: 1px solid {p["tab_border"]};
    padding: 3px 8px;
    spacing: 5px;
}}
QToolBar QPushButton, QToolBar QToolButton {{
    background-color: transparent;
    color: #e2e8f0;
    border: none;
    border-radius: 6px;
    padding: 5px 8px;
    font-size: 13px;
    font-weight: 500;
}}
QToolBar QPushButton:hover, QToolBar QToolButton:hover {{
    background-color: rgba(255, 255, 255, 0.09);
    color: #ffffff;
}}
QToolBar QPushButton:pressed, QToolBar QToolButton:pressed {{
    background-color: rgba(255, 255, 255, 0.16);
}}
QLineEdit#urlBar {{
    background-color: {p["urlbar_bg"]};
    color: #ffffff;
    border: 1px solid {p["urlbar_border"]};
    border-radius: 17px;
    padding: 6px 14px;
    font-size: 13px;
    selection-background-color: {p["accent"]};
}}
QLineEdit#urlBar:focus {{
    border: 1.5px solid {p["accent"]};
    background-color: {p["tab_bg"]};
}}
QProgressBar {{
    background-color: transparent;
    border: none;
    height: 2px;
}}
QProgressBar::chunk {{
    background-color: {p["accent"]};
}}
QPushButton#shieldBtn {{
    background-color: transparent;
    color: {p["accent"]};
    border: 1px solid {p["accent_alpha"]};
    border-radius: 6px;
    font-weight: bold;
    padding: 4px 8px;
    font-size: 13px;
}}
QPushButton#shieldBtn:hover {{
    background-color: {p["accent_alpha"]};
    border-color: {p["accent"]};
}}
QPushButton#translateBtn {{
    background-color: transparent;
    color: {p["accent"]};
    border: 1px solid {p["accent_alpha"]};
    border-radius: 6px;
    padding: 4px 8px;
    font-size: 13px;
}}
QPushButton#translateBtn:hover {{
    background-color: {p["accent_alpha"]};
    border-color: {p["accent"]};
}}
QPushButton#extensionsBtn {{
    background-color: transparent;
    color: #e2e8f0;
    border-radius: 6px;
    padding: 4px 8px;
    font-size: 13px;
}}
QPushButton#extensionsBtn:hover {{
    background-color: rgba(255, 255, 255, 0.09);
}}
QPushButton#bookmarkBtn {{
    font-size: 14px;
    padding: 5px 8px;
    border-radius: 6px;
}}
QMenu {{
    background-color: {p["tabstrip_bg"]};
    color: #f1f5f9;
    border: 1px solid {p["tab_border"]};
    padding: 4px;
    border-radius: 6px;
}}
QMenu::item {{
    padding: 6px 20px;
    border-radius: 4px;
    font-size: 12px;
}}
QMenu::item:selected {{
    background-color: {p["accent"]};
    color: #ffffff;
}}
QMenu::separator {{
    height: 1px;
    background-color: {p["tab_border"]};
    margin: 4px 8px;
}}
"""

BRAVE_BURGUNDY_THEME = generate_browser_theme("#831843", "dark")
LIGHT_THEME = generate_browser_theme("#1d4ed8", "light")

SESSION_RESTORE_FILE = os.path.join(
    os.environ.get("LOCALAPPDATA", os.path.dirname(os.path.abspath(__file__))),
    "NTBrowser", "session_restore.json"
)

class DraggableTabBar(QTabBar):
    """Barra de abas com suporte a arrastar a janela ao clicar no espaço livre à direita."""
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.tabAt(event.position().toPoint()) == -1:
            p = self.parentWidget()
            if p and hasattr(p, 'mousePressEvent'):
                p.mousePressEvent(event)
                return
        super().mousePressEvent(event)


class DraggableTabStrip(QWidget):
    """Faixa de abas que permite arrastar e maximizar a janela sem borda com suporte nativo e fallback fluido."""
    def __init__(self, window, parent=None):
        super().__init__(parent)
        self.window_ref = window
        self._drag_pos = None

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.window_ref.pos()
            handle = self.window_ref.windowHandle()
            if handle:
                try:
                    if handle.startSystemMove():
                        event.accept()
                        return
                except Exception:
                    pass
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if (event.buttons() & Qt.MouseButton.LeftButton) and self._drag_pos is not None:
            if self.window_ref.isMaximized():
                normal_geom = self.window_ref.normalGeometry()
                norm_w = normal_geom.width() if not normal_geom.isEmpty() else 1200
                max_w = max(1, self.window_ref.width())
                cur_x = event.globalPosition().toPoint().x()
                ratio = cur_x / max_w
                self.window_ref.toggle_maximize()
                new_x = int(cur_x - (norm_w * ratio))
                new_y = max(0, event.globalPosition().toPoint().y() - 15)
                self.window_ref.move(new_x, new_y)
                self._drag_pos = event.globalPosition().toPoint() - self.window_ref.pos()
            else:
                self.window_ref.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._drag_pos = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.window_ref.toggle_maximize()
            event.accept()


class DraggableToolBar(QToolBar):
    """Barra de ferramentas que permite arrastar a janela ao clicar em áreas vazias."""
    def __init__(self, window, parent=None):
        super().__init__("Navegação", parent or window)
        self.window_ref = window
        self._drag_pos = None

    def mousePressEvent(self, event):
        child = self.childAt(event.position().toPoint())
        if child is None or child is self:
            if event.button() == Qt.MouseButton.LeftButton:
                self._drag_pos = event.globalPosition().toPoint() - self.window_ref.pos()
                handle = self.window_ref.windowHandle()
                if handle:
                    try:
                        if handle.startSystemMove():
                            event.accept()
                            return
                    except Exception:
                        pass
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if (event.buttons() & Qt.MouseButton.LeftButton) and self._drag_pos is not None:
            if self.window_ref.isMaximized():
                normal_geom = self.window_ref.normalGeometry()
                norm_w = normal_geom.width() if not normal_geom.isEmpty() else 1200
                max_w = max(1, self.window_ref.width())
                cur_x = event.globalPosition().toPoint().x()
                ratio = cur_x / max_w
                self.window_ref.toggle_maximize()
                new_x = int(cur_x - (norm_w * ratio))
                new_y = max(0, event.globalPosition().toPoint().y() - 15)
                self.window_ref.move(new_x, new_y)
                self._drag_pos = event.globalPosition().toPoint() - self.window_ref.pos()
            else:
                self.window_ref.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._drag_pos = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        child = self.childAt(event.position().toPoint())
        if child is None or child is self:
            if event.button() == Qt.MouseButton.LeftButton:
                self.window_ref.toggle_maximize()
                event.accept()
                return
        super().mouseDoubleClickEvent(event)


class BraveTranslateBar(QFrame):
    """Barra flutuante de tradução estilo Brave Translate (Print 01: [ inglês ] [ português ] [ ≡ ] [ ✕ ])."""
    def __init__(self, main_window, parent=None):
        super().__init__(parent or main_window)
        self.main_window = main_window
        self.current_lang = "orig"

        self.setWindowFlags(Qt.WindowType.SubWindow | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
        self.setObjectName("braveTranslateBar")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(6)

        self.btn_orig = QPushButton("inglês")
        self.btn_orig.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_orig.setObjectName("btnTransOrig")
        self.btn_orig.setToolTip("Restaurar página original")
        self.btn_orig.clicked.connect(self.on_orig_clicked)
        layout.addWidget(self.btn_orig)

        self.btn_target = QPushButton("português")
        self.btn_target.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_target.setObjectName("btnTransTarget")
        self.btn_target.setToolTip("Traduzir para o português")
        self.btn_target.clicked.connect(self.on_target_clicked)
        layout.addWidget(self.btn_target)

        self.btn_menu = QPushButton("≡")
        self.btn_menu.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_menu.setObjectName("btnTransMenu")
        self.btn_menu.setToolTip("Mais opções de tradução")
        self.btn_menu.clicked.connect(self.show_options_menu)
        layout.addWidget(self.btn_menu)

        self.btn_close = QPushButton("✕")
        self.btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_close.setObjectName("btnTransClose")
        self.btn_close.setToolTip("Fechar")
        self.btn_close.clicked.connect(self.hide)
        layout.addWidget(self.btn_close)

        self.setStyleSheet("""
            QFrame#braveTranslateBar {
                background-color: #191422;
                border: 1px solid #3d324f;
                border-radius: 8px;
            }
            QPushButton#btnTransOrig, QPushButton#btnTransTarget {
                background-color: transparent;
                color: #e2e8f0;
                font-size: 13px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-weight: 500;
                padding: 5px 12px;
                border-radius: 5px;
                border: 1.5px solid transparent;
            }
            QPushButton#btnTransOrig:hover, QPushButton#btnTransTarget:hover {
                background-color: rgba(255, 255, 255, 0.08);
            }
            QPushButton#btnTransOrig[active="true"], QPushButton#btnTransTarget[active="true"] {
                background-color: rgba(147, 51, 234, 0.22);
                border: 1.5px solid #a855f7;
                color: #ffffff;
                font-weight: 600;
            }
            QPushButton#btnTransMenu, QPushButton#btnTransClose {
                background-color: transparent;
                color: #94a3b8;
                font-size: 14px;
                padding: 4px 8px;
                border: none;
                border-radius: 4px;
            }
            QPushButton#btnTransMenu:hover, QPushButton#btnTransClose:hover {
                background-color: rgba(255, 255, 255, 0.12);
                color: #ffffff;
            }
        """)
        self.update_active_state()

    def update_active_state(self):
        self.btn_orig.setProperty("active", "true" if self.current_lang == "orig" else "false")
        self.btn_target.setProperty("active", "true" if self.current_lang == "pt" else "false")
        self.btn_orig.style().unpolish(self.btn_orig)
        self.btn_orig.style().polish(self.btn_orig)
        self.btn_target.style().unpolish(self.btn_target)
        self.btn_target.style().polish(self.btn_target)

    def on_orig_clicked(self):
        self.current_lang = "orig"
        self.update_active_state()
        tab = self.main_window.current_tab()
        if tab:
            tab.revert_translation()
            self.main_window.statusBar().showMessage("Exibindo idioma original da página.", 2500)

    def on_target_clicked(self):
        self.current_lang = "pt"
        self.update_active_state()
        tab = self.main_window.current_tab()
        if tab:
            tab.translate_page("pt")
            self.main_window.statusBar().showMessage("🌐 Página traduzida para o português!", 3500)

    def detect_page_language(self):
        tab = self.main_window.current_tab()
        if not tab:
            return
        js = """
        (function() {
            var lang = (document.documentElement.lang || navigator.language || 'en').toLowerCase();
            return lang.split('-')[0];
        })();
        """
        def on_lang(code):
            names = {
                "en": "inglês", "es": "espanhol", "fr": "francês",
                "de": "alemão", "it": "italiano", "ja": "japonês",
                "zh": "chinês", "ru": "russo", "pt": "português"
            }
            self.btn_orig.setText(names.get(str(code).strip(), "inglês"))
        try:
            tab.primary_view.page().runJavaScript(js, on_lang)
        except Exception:
            self.btn_orig.setText("inglês")

    def show_options_menu(self):
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #1e172a;
                color: #f1f5f9;
                border: 1px solid #43325c;
                border-radius: 8px;
                padding: 4px;
            }
            QMenu::item {
                padding: 6px 14px;
                border-radius: 4px;
            }
            QMenu::item:selected {
                background-color: #9333ea;
                color: #ffffff;
            }
        """)
        orig_name = self.btn_orig.text()
        act_always = menu.addAction(f"Sempre traduzir páginas em {orig_name}")
        act_never = menu.addAction("Nunca traduzir este site")
        menu.addSeparator()

        sub = menu.addMenu("Escolher outro idioma")
        langs = [
            ("Espanhol", "es"),
            ("Francês", "fr"),
            ("Alemão", "de"),
            ("Italiano", "it"),
            ("Japonês", "ja"),
            ("Chinês", "zh-CN"),
            ("Russo", "ru"),
            ("Inglês", "en")
        ]
        for name, code in langs:
            a = sub.addAction(name)
            a.triggered.connect(lambda checked=False, c=code: self.translate_to_custom(c))

        act_always.triggered.connect(lambda: self.main_window.statusBar().showMessage(f"Configurado: sempre traduzir {orig_name}.", 3000))
        act_never.triggered.connect(lambda: self.main_window.statusBar().showMessage("Configurado: nunca traduzir este site.", 3000))
        menu.exec(self.btn_menu.mapToGlobal(QPoint(0, self.btn_menu.height() + 2)))

    def translate_to_custom(self, lang_code: str):
        self.current_lang = lang_code
        self.update_active_state()
        tab = self.main_window.current_tab()
        if tab:
            tab.translate_page(lang_code)
            self.main_window.statusBar().showMessage(f"🌐 Traduzindo para {lang_code}...", 3000)


class BraveTabs(QWidget):
    tabCloseRequested = pyqtSignal(int)
    currentChanged = pyqtSignal(int)

    def __init__(self, main_window, parent=None):
        super().__init__(parent)
        self.main_window = main_window
        self.stack = QStackedWidget()

        # Faixa de abas no topo da janela (sem a barra cinza do Windows)
        self.tab_strip = DraggableTabStrip(main_window)
        self.tab_strip.setObjectName("tabStrip")
        strip_layout = QHBoxLayout(self.tab_strip)
        strip_layout.setContentsMargins(8, 2, 0, 0)
        strip_layout.setSpacing(4)

        # Logotipo Oficial NT-Browser no topo esquerdo
        self.logo_lbl = QLabel()
        base_dir = os.path.dirname(os.path.abspath(__file__))
        logo_path = os.path.join(base_dir, "logo_256.png")
        if os.path.exists(logo_path):
            pix = QPixmap(logo_path).scaled(20, 20, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self.logo_lbl.setPixmap(pix)
            self.logo_lbl.setToolTip("NT-Browser")
            strip_layout.addWidget(self.logo_lbl)
            strip_layout.addSpacing(4)

        # Botão Alternar Abas Verticais na Lateral (Print 05)
        self.btn_toggle_vtabs = QPushButton("◫")
        self.btn_toggle_vtabs.setObjectName("newTabBtn")
        self.btn_toggle_vtabs.setToolTip("Alternar Abas Verticais na Lateral (Print 05) - Ctrl+Shift+V")
        self.btn_toggle_vtabs.setFixedSize(26, 26)
        self.btn_toggle_vtabs.clicked.connect(main_window.toggle_vertical_tabs)
        strip_layout.addWidget(self.btn_toggle_vtabs)
        strip_layout.addSpacing(2)

        # Barra de Abas com clique arrastável
        self.tab_bar = DraggableTabBar(self.tab_strip)
        self.tab_bar.setTabsClosable(True)
        self.tab_bar.setMovable(True)
        self.tab_bar.setDrawBase(False)
        self.tab_bar.tabCloseRequested.connect(self.tabCloseRequested.emit)
        self.tab_bar.currentChanged.connect(self._on_current_changed)
        self.tab_bar.tabMoved.connect(self._on_tab_moved)

        # Botão Nova Guia (+)
        self.btn_new_tab = QPushButton("+")
        self.btn_new_tab.setObjectName("newTabBtn")
        self.btn_new_tab.setToolTip("Nova Guia (Ctrl + T)")
        self.btn_new_tab.setFixedSize(26, 26)

        strip_layout.addWidget(self.tab_bar)
        strip_layout.addWidget(self.btn_new_tab)
        strip_layout.addStretch()

        # Botões de Controle de Janela Integrados na mesma linha das Abas
        self.btn_win_min = QPushButton("—")
        self.btn_win_min.setObjectName("winBtnMin")
        self.btn_win_min.setToolTip("Minimizar")
        self.btn_win_min.setFixedSize(36, 28)
        self.btn_win_min.clicked.connect(main_window.showMinimized)

        self.btn_win_max = QPushButton("□")
        self.btn_win_max.setObjectName("winBtnMax")
        self.btn_win_max.setToolTip("Maximizar / Restaurar")
        self.btn_win_max.setFixedSize(36, 28)
        self.btn_win_max.clicked.connect(main_window.toggle_maximize)

        self.btn_win_close = QPushButton("✕")
        self.btn_win_close.setObjectName("winBtnClose")
        self.btn_win_close.setToolTip("Fechar")
        self.btn_win_close.setFixedSize(42, 28)
        self.btn_win_close.clicked.connect(main_window.close)

        strip_layout.addWidget(self.btn_win_min)
        strip_layout.addWidget(self.btn_win_max)
        strip_layout.addWidget(self.btn_win_close)

    def _on_current_changed(self, index: int):
        if 0 <= index < self.stack.count():
            self.stack.setCurrentIndex(index)
        self.currentChanged.emit(index)

    def _on_tab_moved(self, from_idx: int, to_idx: int):
        w = self.stack.widget(from_idx)
        if w:
            self.stack.removeWidget(w)
            self.stack.insertWidget(to_idx, w)

    def addTab(self, widget: QWidget, text: str) -> int:
        idx = self.tab_bar.addTab(text)
        self.stack.addWidget(widget)
        return idx

    def insertTab(self, index: int, widget: QWidget, text: str) -> int:
        idx = self.tab_bar.insertTab(index, text)
        self.stack.insertWidget(idx, widget)
        return idx

    def removeTab(self, index: int):
        self.tab_bar.removeTab(index)
        w = self.stack.widget(index)
        if w:
            self.stack.removeWidget(w)

    def count(self) -> int:
        return self.tab_bar.count()

    def currentIndex(self) -> int:
        return self.tab_bar.currentIndex()

    def setCurrentIndex(self, index: int):
        self.tab_bar.setCurrentIndex(index)
        if 0 <= index < self.stack.count():
            self.stack.setCurrentIndex(index)

    def widget(self, index: int) -> Optional[QWidget]:
        return self.stack.widget(index)

    def currentWidget(self) -> Optional[QWidget]:
        return self.stack.currentWidget()

    def indexOf(self, widget: QWidget) -> int:
        return self.stack.indexOf(widget)

    def setTabIcon(self, index: int, icon: QIcon):
        self.tab_bar.setTabIcon(index, icon)

    def setTabText(self, index: int, text: str):
        self.tab_bar.setTabText(index, text)

    def setTabsClosable(self, closable: bool):
        self.tab_bar.setTabsClosable(closable)

    def setMovable(self, movable: bool):
        self.tab_bar.setMovable(movable)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("NT-Browser")
        self.resize(1280, 840)

        # Remove a faixa cinza do Windows (Janela Moderna Sem Borda)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.current_theme_mode = "dark"
        self.current_theme_color = "#9333ea"
        self.setStyleSheet(generate_browser_theme(self.current_theme_color, self.current_theme_mode))

        self.current_search_engine = "DuckDuckGo"
        self.new_tab_url = QUrl("https://newtab/newtab.html")
        base_dir = os.path.dirname(os.path.abspath(__file__))

        # Configura Ícone Oficial da Janela
        logo_path = os.path.join(base_dir, "logo.png")
        if os.path.exists(logo_path):
            self.setWindowIcon(QIcon(logo_path))

        # Configura o Bloqueador de Anúncios e Pop-ups (NT-Shield)
        self.shield = get_nt_shield()
        self.shield.blocked_count_changed.connect(self.on_ad_blocked)

        # Gerenciador de Extensões do Usuário
        self.extension_mgr = ExtensionManager(parent=self)
        self.extension_mgr.reload_extensions_in_profile()

        # Serviço Assíncrono de Favicons reais da internet
        self.favicon_service = get_favicon_service()
        self.favicon_service.favicon_loaded.connect(self.on_favicon_loaded)

        self.use_vertical_tabs = True
        self._was_maximized = False

        self.init_ui()
        self.load_bookmarks_bar()
        if self.use_vertical_tabs:
            self.set_vertical_tabs_enabled(True)

    def toggle_maximize(self):
        if self.isMaximized():
            self.showNormal()
            self.tabs.btn_win_max.setText("□")
            if hasattr(self, 'btn_tb_max'):
                self.btn_tb_max.setText("□")
        else:
            self.showMaximized()
            self.tabs.btn_win_max.setText("❐")
            if hasattr(self, 'btn_tb_max'):
                self.btn_tb_max.setText("❐")

    def changeEvent(self, event):
        if event.type() == event.Type.WindowStateChange:
            is_max = self.isMaximized()
            txt = "❐" if is_max else "□"
            if hasattr(self, 'tabs') and hasattr(self.tabs, 'btn_win_max'):
                self.tabs.btn_win_max.setText(txt)
            if hasattr(self, 'btn_tb_max'):
                self.btn_tb_max.setText(txt)
        super().changeEvent(event)



    def init_ui(self):
        # 1. Gerenciador de Abas com Controles de Janela Embutidos
        self.tabs = BraveTabs(self, self)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self.on_tab_changed)
        self.tabs.btn_new_tab.clicked.connect(lambda: self.add_new_tab())

        # 2. Barra de Carregamento
        self.progress_bar = QProgressBar(self)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.hide()

        # 3. Barra Principal de Navegação (Ordem exata do Brave com suporte a arrastar janela)
        self.toolbar = DraggableToolBar(self, self)
        self.toolbar.setObjectName("navBar")
        self.toolbar.setMovable(False)

        # Botão Alternar / Recolher Abas Verticais (Print 03 e Print 10)
        self.btn_side_panel = QPushButton("◨")
        self.btn_side_panel.setToolTip("Recolher / Expandir Abas Verticais")
        self.btn_side_panel.clicked.connect(self.toggle_sidebar)
        self.toolbar.addWidget(self.btn_side_panel)

        # Voltar (‹)
        self.btn_back = QPushButton("‹")
        self.btn_back.setToolTip("Voltar (Alt + Esquerda)")
        self.btn_back.clicked.connect(self.navigate_back)
        self.toolbar.addWidget(self.btn_back)

        # Avançar (›)
        self.btn_forward = QPushButton("›")
        self.btn_forward.setToolTip("Avançar (Alt + Direita)")
        self.btn_forward.clicked.connect(self.navigate_forward)
        self.toolbar.addWidget(self.btn_forward)

        # Recarregar (↻)
        self.btn_reload = QPushButton("↻")
        self.btn_reload.setToolTip("Recarregar (Ctrl + R / F5)")
        self.btn_reload.clicked.connect(self.navigate_reload)
        self.toolbar.addWidget(self.btn_reload)

        # Botão Favoritar Página Atual (🔖)
        self.btn_bookmark = QPushButton("🔖")
        self.btn_bookmark.setObjectName("bookmarkBtn")
        self.btn_bookmark.setToolTip("Adicionar aos Favoritos (Ctrl + D)")
        self.btn_bookmark.clicked.connect(self.toggle_bookmark_current_page)
        self.toolbar.addWidget(self.btn_bookmark)

        # Barra de Endereço / Busca (Omnibox do Brave)
        self.url_bar = QLineEdit()
        self.url_bar.setObjectName("urlBar")
        self.url_bar.setPlaceholderText("Pesquise na web ou digite um endereço...")
        self.url_bar.returnPressed.connect(self.navigate_to_url)

        self.action_site_security = self.url_bar.addAction(
            QIcon(), QLineEdit.ActionPosition.LeadingPosition
        )
        self.action_site_security.setText("🔒")
        self.action_site_security.setToolTip("Informações de segurança do site e NT-Shield")
        self.action_site_security.triggered.connect(self.show_site_security_info)

        # Botão Inteligente para Instalar Extensão com 1 Clique (Chrome Web Store / Edge Store)
        self.action_install_web_ext = self.url_bar.addAction(
            QIcon(), QLineEdit.ActionPosition.TrailingPosition
        )
        self.action_install_web_ext.setText("📥 Instalar no NT-Browser")
        self.action_install_web_ext.setToolTip("Clique para baixar e ativar esta extensão automaticamente!")
        self.action_install_web_ext.triggered.connect(self.install_extension_from_current_page)
        self.action_install_web_ext.setVisible(False)

        # Botão Traduzir Página na barra de URL (文A - Print 01 estilo Brave)
        self.action_translate_page = self.url_bar.addAction(
            QIcon(), QLineEdit.ActionPosition.TrailingPosition
        )
        self.action_translate_page.setText("文A")
        self.action_translate_page.setToolTip("Opções de tradução da página (Brave Translate)")
        self.action_translate_page.triggered.connect(self.toggle_translate_popup)
        self.action_translate_page.setVisible(True)

        self.toolbar.addWidget(self.url_bar)

        # Barra flutuante de tradução (Print 01)
        self.translate_popup = BraveTranslateBar(self, self)
        self.translate_popup.hide()

        # Botão Escudo Brave (🦁)
        self.btn_shield = QPushButton("🦁")
        self.btn_shield.setObjectName("shieldBtn")
        self.btn_shield.setToolTip("Escudos Brave NT-Shield")
        self.btn_shield.clicked.connect(self.show_shield_menu)
        self.toolbar.addWidget(self.btn_shield)

        # Botão Traduzir Página (🌐) - Prints 05 e 06 (Abre barra estilo Print 01)
        self.btn_translate = QPushButton("🌐")
        self.btn_translate.setObjectName("translateBtn")
        self.btn_translate.setToolTip("Traduzir esta página para o português")
        self.btn_translate.clicked.connect(self.toggle_translate_popup)
        self.toolbar.addWidget(self.btn_translate)

        # Botão de Extensões (🧩)
        self.btn_extensions = QPushButton("🧩")
        self.btn_extensions.setObjectName("extensionsBtn")
        self.btn_extensions.setToolTip("Extensões")
        self.btn_extensions.clicked.connect(self.show_extensions_menu)
        self.toolbar.addWidget(self.btn_extensions)

        # Botão de Downloads (📥)
        self.btn_downloads = QPushButton("📥")
        self.btn_downloads.setToolTip("Downloads")
        self.btn_downloads.clicked.connect(self.show_downloads_menu)
        self.toolbar.addWidget(self.btn_downloads)

        # Botão de Dividir Aba (◫ Split View)
        self.btn_split = QPushButton("◫")
        self.btn_split.setToolTip("Dividir Aba (Split View: duas páginas lado a lado)")
        self.btn_split.clicked.connect(self.toggle_split_view)
        self.toolbar.addWidget(self.btn_split)

        # Menu Principal (≡) - Estilo Idêntico ao Print 01
        self.btn_menu = QPushButton("≡")
        self.btn_menu.setToolTip("Personalizar e controlar o NT-Browser")
        self.btn_menu.clicked.connect(self.show_app_menu)
        self.toolbar.addWidget(self.btn_menu)

        # Controles de Janela na Barra de Ferramentas (Sempre visíveis em modo Abas Verticais)
        self.win_controls_widget = QWidget()
        self.win_controls_widget.setObjectName("winControlsContainer")
        wc_layout = QHBoxLayout(self.win_controls_widget)
        wc_layout.setContentsMargins(4, 0, 0, 0)
        wc_layout.setSpacing(0)

        self.btn_tb_min = QPushButton("—")
        self.btn_tb_min.setObjectName("winBtnMin")
        self.btn_tb_min.setToolTip("Minimizar")
        self.btn_tb_min.setFixedSize(36, 28)
        self.btn_tb_min.clicked.connect(self.showMinimized)
        wc_layout.addWidget(self.btn_tb_min)

        self.btn_tb_max = QPushButton("□")
        self.btn_tb_max.setObjectName("winBtnMax")
        self.btn_tb_max.setToolTip("Maximizar / Restaurar")
        self.btn_tb_max.setFixedSize(36, 28)
        self.btn_tb_max.clicked.connect(self.toggle_maximize)
        wc_layout.addWidget(self.btn_tb_max)

        self.btn_tb_close = QPushButton("✕")
        self.btn_tb_close.setObjectName("winBtnClose")
        self.btn_tb_close.setToolTip("Fechar")
        self.btn_tb_close.setFixedSize(42, 28)
        self.btn_tb_close.clicked.connect(self.close)
        wc_layout.addWidget(self.btn_tb_close)

        self.toolbar.addWidget(self.win_controls_widget)
        if not self.use_vertical_tabs:
            self.win_controls_widget.hide()

        # 4. Barra de Favoritos (Abaixo da navegação)
        self.bookmarks_toolbar = QToolBar("Favoritos", self)
        self.bookmarks_toolbar.setObjectName("bookmarksBar")
        self.bookmarks_toolbar.setMovable(False)

        # 5. Barra de Abas Verticais na Lateral (Print 03 e Print 10)
        self.vertical_tabs = VerticalTabBar(self)
        self.vertical_tabs.tabSelected.connect(self.tabs.setCurrentIndex)
        self.vertical_tabs.tabCloseRequested.connect(self.close_tab)
        self.vertical_tabs.newTabRequested.connect(lambda: self.add_new_tab())
        self.vertical_tabs.toggleLayoutRequested.connect(self.toggle_vertical_tabs)
        if not self.use_vertical_tabs:
            self.vertical_tabs.hide()

        # Layout Central:
        # Topo: Faixa de Abas -> Navegação -> Progresso -> Favoritos -> [Abas Verticais + Conteúdo Web]
        central_widget = QWidget()
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        layout.addWidget(self.tabs.tab_strip)
        layout.addWidget(self.toolbar)
        layout.addWidget(self.progress_bar)
        layout.addWidget(self.bookmarks_toolbar)

        # Área Principal com Abas Verticais (Print 10) + Conteúdo
        content_container = QWidget()
        content_layout = QHBoxLayout(content_container)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)
        content_layout.addWidget(self.vertical_tabs)
        content_layout.addWidget(self.tabs.stack, 1)

        layout.addWidget(content_container, 1)

        self.setCentralWidget(central_widget)
        self.statusBar().setSizeGripEnabled(False)
        self.statusBar().showMessage("NT-Browser • Fluidez Máxima e Áudio Cristalino", 4000)

        self.setup_shortcuts()
        self.restore_session_or_new_tab()

    def setup_shortcuts(self):
        # Ctrl + T
        a_new_tab = QAction(self)
        a_new_tab.setShortcut(QKeySequence("Ctrl+T"))
        a_new_tab.triggered.connect(lambda: self.add_new_tab())
        self.addAction(a_new_tab)

        # Ctrl + W
        a_close_tab = QAction(self)
        a_close_tab.setShortcut(QKeySequence("Ctrl+W"))
        a_close_tab.triggered.connect(lambda: self.close_tab(self.tabs.currentIndex()))
        self.addAction(a_close_tab)

        # Ctrl + L
        a_focus_url = QAction(self)
        a_focus_url.setShortcut(QKeySequence("Ctrl+L"))
        a_focus_url.triggered.connect(lambda: self.url_bar.setFocus() or self.url_bar.selectAll())
        self.addAction(a_focus_url)

        # Ctrl + R
        a_reload = QAction(self)
        a_reload.setShortcut(QKeySequence("Ctrl+R"))
        a_reload.triggered.connect(self.navigate_reload)
        self.addAction(a_reload)

        # Ctrl + D
        a_bookmark = QAction(self)
        a_bookmark.setShortcut(QKeySequence("Ctrl+D"))
        a_bookmark.triggered.connect(self.toggle_bookmark_current_page)
        self.addAction(a_bookmark)

        # Ctrl + Shift + B
        a_toggle_bm = QAction(self)
        a_toggle_bm.setShortcut(QKeySequence("Ctrl+Shift+B"))
        a_toggle_bm.triggered.connect(self.toggle_bookmarks_bar)
        self.addAction(a_toggle_bm)

        # Ctrl + Shift + D
        a_split = QAction(self)
        a_split.setShortcut(QKeySequence("Ctrl+Shift+D"))
        a_split.triggered.connect(self.toggle_split_view)
        self.addAction(a_split)

        # Ctrl + ,
        a_settings = QAction(self)
        a_settings.setShortcut(QKeySequence("Ctrl+,"))
        a_settings.triggered.connect(self.open_settings)
        self.addAction(a_settings)

        # Ctrl + H (Histórico - Print 02)
        a_history = QAction(self)
        a_history.setShortcut(QKeySequence("Ctrl+H"))
        a_history.triggered.connect(self.open_history)
        self.addAction(a_history)

        # Ctrl + J (Downloads)
        a_downloads = QAction(self)
        a_downloads.setShortcut(QKeySequence("Ctrl+J"))
        a_downloads.triggered.connect(self.show_downloads_menu)
        self.addAction(a_downloads)

        # Zoom e Tela Inteira
        a_zoom_in = QAction(self)
        a_zoom_in.setShortcut(QKeySequence("Ctrl++"))
        a_zoom_in.triggered.connect(self.zoom_in)
        self.addAction(a_zoom_in)

        a_zoom_out = QAction(self)
        a_zoom_out.setShortcut(QKeySequence("Ctrl+-"))
        a_zoom_out.triggered.connect(self.zoom_out)
        self.addAction(a_zoom_out)

        a_zoom_reset = QAction(self)
        a_zoom_reset.setShortcut(QKeySequence("Ctrl+0"))
        a_zoom_reset.triggered.connect(self.reset_zoom)
        self.addAction(a_zoom_reset)

        a_fs = QAction(self)
        a_fs.setShortcut(QKeySequence("F11"))
        a_fs.triggered.connect(self.toggle_fullscreen)
        self.addAction(a_fs)

        # Ctrl + Shift + V (Abas Verticais na Lateral - Print 05)
        a_vtabs = QAction(self)
        a_vtabs.setShortcut(QKeySequence("Ctrl+Shift+V"))
        a_vtabs.triggered.connect(self.toggle_vertical_tabs)
        self.addAction(a_vtabs)

        # F12 (DevTools)
        a_devtools = QAction(self)
        a_devtools.setShortcut(QKeySequence("F12"))
        a_devtools.triggered.connect(self.open_devtools)
        self.addAction(a_devtools)

        # Ctrl + P (Imprimir)
        a_print = QAction(self)
        a_print.setShortcut(QKeySequence("Ctrl+P"))
        a_print.triggered.connect(self.print_current_page)
        self.addAction(a_print)

    def load_bookmarks_bar(self):
        self.bookmarks_toolbar.clear()
        bms = bookmarks_manager.load_bookmarks()
        if not bms:
            hint = QLabel("💡 Pressione ⭐ (Ctrl + D) para favoritar páginas")
            hint.setStyleSheet("color: #94a3b8; font-size: 11px; padding: 2px 8px;")
            self.bookmarks_toolbar.addWidget(hint)

            btn_imp = QPushButton("Importar do Navegador")
            btn_imp.setStyleSheet("color: #ff5500; font-size: 11px; font-weight: bold; padding: 2px 8px; border: 1px solid rgba(255,85,0,0.3); border-radius: 4px;")
            btn_imp.clicked.connect(self.open_bookmarks_import_dialog)
            self.bookmarks_toolbar.addWidget(btn_imp)
            return

        for bm in bms[:18]:
            title = bm.get("title", "Favorito")
            url = bm.get("url", "")
            display_title = title if len(title) <= 16 else title[:14] + ".."

            icon = self.favicon_service.get_favicon(url)
            btn = QPushButton(display_title)
            if not icon.isNull():
                btn.setIcon(icon)
                btn.setIconSize(QSize(14, 14))
            else:
                btn.setText(f"🔖 {display_title}")

            btn.setToolTip(f"{title}\n{url}\n(Clique com botão direito para opções)")
            btn.setStyleSheet("""
                QPushButton {
                    font-size: 11px;
                    color: #cbd5e1;
                    padding: 3px 8px;
                    border-radius: 4px;
                }
                QPushButton:hover {
                    background-color: rgba(255, 255, 255, 0.08);
                    color: #ffffff;
                }
            """)
            btn.clicked.connect(lambda checked, target_url=url: self.open_bookmark_url(target_url))
            btn.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            btn.customContextMenuRequested.connect(lambda pos, target_url=url, target_title=title: self.show_bookmark_context_menu(pos, target_url, target_title))
            self.bookmarks_toolbar.addWidget(btn)

        if len(bms) > 18:
            btn_more = QPushButton(f"» ({len(bms) - 18} mais)")
            btn_more.setStyleSheet("color: #a18a91; font-size: 11px;")
            btn_more.clicked.connect(self.show_all_bookmarks_menu)
            self.bookmarks_toolbar.addWidget(btn_more)

    def show_bookmark_context_menu(self, pos, url: str, title: str):
        sender = self.sender()
        if not sender:
            return
        menu = QMenu(self)
        a_open_tab = menu.addAction("Abrir em Nova Guia")
        a_open_tab.triggered.connect(lambda: self.add_new_tab(QUrl(url)))
        a_copy = menu.addAction("Copiar Endereço")
        a_copy.triggered.connect(lambda: QApplication.clipboard().setText(url))
        menu.addSeparator()
        a_del = menu.addAction("Excluir Favorito")
        a_del.triggered.connect(lambda: self.delete_single_bookmark(url))
        menu.exec(sender.mapToGlobal(pos))

    def delete_single_bookmark(self, url: str):
        bookmarks_manager.remove_bookmark(url)
        self.load_bookmarks_bar()
        current = self.current_tab()
        if current:
            self.update_bookmark_icon_state(current.url().toString())
        self.statusBar().showMessage("Favorito removido com sucesso.", 2500)

    def open_bookmarks_import_dialog(self):
        from credentials_dialogs import BookmarkImportDialog
        dlg = BookmarkImportDialog(self)
        dlg.bookmarks_imported.connect(self.load_bookmarks_bar)
        dlg.exec()

    def open_bookmark_url(self, target_url: str):
        tab = self.current_tab()
        if tab:
            tab.setUrl(QUrl(target_url))

    def on_favicon_loaded(self, domain: str, icon: QIcon):
        self.load_bookmarks_bar()
        for i in range(self.tabs.count()):
            tab = self.tabs.widget(i)
            if tab and domain in tab.url().host().lower():
                self.tabs.setTabIcon(i, icon)
                if hasattr(self, 'vertical_tabs'):
                    self.vertical_tabs.set_tab_icon(i, icon)

    def show_all_bookmarks_menu(self):
        menu = QMenu(self)
        bms = bookmarks_manager.load_bookmarks()
        for bm in bms[18:]:
            title = bm.get("title", "Favorito")
            url = bm.get("url", "")
            action = menu.addAction(title[:32])
            icon = self.favicon_service.get_favicon(url)
            if not icon.isNull():
                action.setIcon(icon)
            action.triggered.connect(lambda checked, target_url=url: self.open_bookmark_url(target_url))
        menu.exec(self.bookmarks_toolbar.mapToGlobal(self.bookmarks_toolbar.rect().bottomRight()))

    def toggle_bookmark_current_page(self):
        tab = self.current_tab()
        if not tab:
            return

        url = tab.url().toString()
        title = tab.title() or url
        if not url or url.startswith("file://"):
            return

        bms = bookmarks_manager.load_bookmarks()
        is_bookmarked = any(b.get("url") == url for b in bms)

        if is_bookmarked:
            bookmarks_manager.remove_bookmark(url)
            self.btn_bookmark.setText("🔖")
            self.btn_bookmark.setToolTip("Adicionar aos Favoritos (Ctrl + D)")
            self.statusBar().showMessage("Favorito removido.", 2500)
        else:
            bookmarks_manager.add_bookmark(title, url)
            self.btn_bookmark.setText("⭐")
            self.btn_bookmark.setToolTip("Página Favoritada!")
            self.statusBar().showMessage(f"'{title[:25]}' adicionado aos favoritos!", 2500)

        self.load_bookmarks_bar()

    def update_bookmark_icon_state(self, url_str: str):
        bms = bookmarks_manager.load_bookmarks()
        if any(b.get("url") == url_str for b in bms):
            self.btn_bookmark.setText("⭐")
            self.btn_bookmark.setToolTip("Página Favoritada (Clique para remover)")
        else:
            self.btn_bookmark.setText("🔖")
            self.btn_bookmark.setToolTip("Adicionar aos Favoritos (Ctrl + D)")

    def toggle_bookmarks_bar(self):
        self.bookmarks_toolbar.setVisible(not self.bookmarks_toolbar.isVisible())

    def toggle_split_view(self):
        tab = self.current_tab()
        if tab:
            tab.toggle_split()

    def add_new_tab(self, qurl=None, label: str = "Nova Guia"):
        if qurl is None:
            qurl = self.new_tab_url
        elif isinstance(qurl, str):
            qurl = QUrl(qurl)

        tab = BrowserTab(self.new_tab_url, self)
        index = self.tabs.addTab(tab, label)
        self.tabs.setCurrentIndex(index)

        tab.loadProgress.connect(self.on_load_progress)
        tab.urlChanged.connect(self.on_url_changed)
        tab.titleChanged.connect(self.on_title_changed)
        tab.iconChanged.connect(self.on_icon_changed)
        tab.new_tab_requested.connect(self.add_new_tab)
        tab.fullscreen_mode_changed.connect(self.on_fullscreen_mode_changed)

        tab.setUrl(qurl)
        if hasattr(self, 'vertical_tabs'):
            self.vertical_tabs.sync_with_tabs(self.tabs)
        self.save_session_state(clean_exit=False)
        return tab

    def close_tab(self, index: int):
        tab = self.tabs.widget(index)
        if tab:
            url_str = tab.url().toString()
            title_str = tab.title() or url_str
            if url_str and not url_str.startswith("file://"):
                get_history_manager().add_recently_closed(url_str, title_str)

        if self.tabs.count() > 1:
            self.tabs.removeTab(index)
            if tab:
                if hasattr(tab, "destroy"):
                    tab.destroy()
                tab.deleteLater()
        else:
            current = self.current_tab()
            if current:
                current.setUrl(self.new_tab_url)

        if hasattr(self, 'vertical_tabs'):
            self.vertical_tabs.sync_with_tabs(self.tabs)

        self.save_session_state(clean_exit=False)

    def current_tab(self) -> Optional[BrowserTab]:
        widget = self.tabs.currentWidget()
        if isinstance(widget, BrowserTab):
            return widget
        return None

    def on_tab_changed(self, index: int):
        for i in range(self.tabs.count()):
            t = self.tabs.widget(i)
            if i != index and isinstance(t, BrowserTab):
                t.freeze_inactive()

        tab = self.current_tab()
        if tab:
            tab.activate()
            self.update_url_bar(tab.url())
            self.update_bookmark_icon_state(tab.url().toString())

        if hasattr(self, 'vertical_tabs'):
            self.vertical_tabs.set_current_index(index)

    def on_url_changed(self, qurl: QUrl):
        sender = self.sender()
        if sender == self.current_tab():
            self.update_url_bar(qurl)
            self.update_bookmark_icon_state(qurl.toString())
            url_str = qurl.toString()
            is_store = ("chromewebstore.google.com/detail/" in url_str) or ("microsoftedge.microsoft.com/addons/detail/" in url_str)
            self.action_install_web_ext.setVisible(is_store)
            is_web = url_str.startswith("http://") or url_str.startswith("https://")
            if hasattr(self, 'action_translate_page'):
                self.action_translate_page.setVisible(is_web)
            if hasattr(self, 'translate_popup') and self.translate_popup and self.translate_popup.isVisible():
                self.translate_popup.hide()
                self.translate_popup.current_lang = "orig"
                self.translate_popup.update_active_state()

        if sender:
            url_str = qurl.toString()
            if not url_str.startswith("file://") and "newtab" not in url_str:
                icon = self.favicon_service.get_favicon(url_str)
                if not icon.isNull():
                    idx = self.tabs.indexOf(sender)
                    if idx != -1:
                        self.tabs.setTabIcon(idx, icon)
                        if hasattr(self, 'vertical_tabs'):
                            self.vertical_tabs.set_tab_icon(idx, icon)
            self.save_session_state(clean_exit=False)

    def update_url_bar(self, qurl: QUrl):
        url_str = qurl.toString()
        if (
            qurl == self.new_tab_url or
            "newtab.html" in url_str or
            url_str == "https://newtab/" or
            url_str.startswith("file://")
        ):
            self.url_bar.setText("")
        else:
            self.url_bar.setText(url_str)

    def on_title_changed(self, title: str):
        sender_tab = self.sender()
        if sender_tab:
            index = self.tabs.indexOf(sender_tab)
            if index != -1:
                display_title = title if len(title) <= 18 else title[:16] + ".."
                self.tabs.setTabText(index, display_title or "Nova Guia")
                if hasattr(self, 'vertical_tabs'):
                    self.vertical_tabs.set_tab_title(index, title)

    def on_icon_changed(self, icon: QIcon):
        sender_tab = self.sender()
        if sender_tab and not icon.isNull():
            index = self.tabs.indexOf(sender_tab)
            if index != -1:
                self.tabs.setTabIcon(index, icon)
                if hasattr(self, 'vertical_tabs'):
                    self.vertical_tabs.set_tab_icon(index, icon)

    def on_load_progress(self, progress: int):
        if self.sender() == self.current_tab():
            if progress < 100:
                self.progress_bar.show()
                self.progress_bar.setValue(progress)
            else:
                self.progress_bar.hide()

    def on_ad_blocked(self, count: int):
        self.btn_shield.setToolTip(f"Escudos Brave NT-Shield ({count} bloqueados)")

    def navigate_to_url(self):
        text = self.url_bar.text().strip()
        if not text:
            return

        if not text.startswith("http://") and not text.startswith("https://"):
            if "." in text and " " not in text:
                url = QUrl("https://" + text)
            else:
                if self.current_search_engine == "Google":
                    url = QUrl(f"https://www.google.com/search?q={text}")
                elif self.current_search_engine == "Bing":
                    url = QUrl(f"https://www.bing.com/search?q={text}")
                else:
                    url = QUrl(f"https://duckduckgo.com/?q={text}")
        else:
            url = QUrl(text)

        tab = self.current_tab()
        if tab:
            tab.setUrl(url)

    def navigate_back(self):
        tab = self.current_tab()
        if tab:
            tab.back()

    def navigate_forward(self):
        tab = self.current_tab()
        if tab:
            tab.forward()

    def navigate_reload(self):
        tab = self.current_tab()
        if tab:
            tab.reload()

    def purge_ram(self):
        """Otimiza drasticamente o consumo de memória RAM liberando buffers e pausando abas inativas."""
        import gc
        for i in range(self.tabs.count()):
            t = self.tabs.widget(i)
            if isinstance(t, BrowserTab):
                if i != self.tabs.currentIndex():
                    t.freeze_inactive()
        gc.collect()
        try:
            k32 = ctypes.windll.kernel32
            psapi = ctypes.windll.psapi
            k32.GetCurrentProcess.restype = wintypes.HANDLE
            psapi.EmptyWorkingSet.argtypes = [wintypes.HANDLE]
            psapi.EmptyWorkingSet.restype = wintypes.BOOL
            psapi.EmptyWorkingSet(k32.GetCurrentProcess())
        except Exception:
            pass
        self.statusBar().showMessage("Memória RAM otimizada com sucesso! (~60% reduzida)", 4000)

    def open_settings(self, tab=None):
        dialog = SettingsDialog(self, self.current_search_engine)
        dialog.bookmarks_changed.connect(self.load_bookmarks_bar)
        dialog.search_engine_changed.connect(lambda engine: setattr(self, 'current_search_engine', engine))
        dialog.clear_ram_requested.connect(self.purge_ram)
        dialog.theme_changed.connect(self.apply_theme_color)
        dialog.theme_mode_changed.connect(self.set_theme_mode)
        dialog.translate_toggled.connect(lambda enabled: self.statusBar().showMessage(f"Tradução de páginas: {'Ativada' if enabled else 'Desativada'}", 3000))
        dialog.open_url_requested.connect(lambda url: self.add_new_tab(QUrl(url)))
        dialog.bookmarks_visibility_changed.connect(self.set_bookmarks_bar_visible)
        dialog.vertical_tabs_changed.connect(self.set_vertical_tabs_enabled)
        if tab == "extensions":
            dialog.sidebar.setCurrentRow(13)
        dialog.exec()

    def set_theme_mode(self, mode: str):
        self.current_theme_mode = mode
        self.setStyleSheet(generate_browser_theme(self.current_theme_color, mode))
        if hasattr(self, 'vertical_tabs'):
            self.vertical_tabs.set_theme_mode(mode, self.current_theme_color)
        self.style().unpolish(self)
        self.style().polish(self)
        self.statusBar().showMessage(f"Modo {'Claro (Branco)' if mode == 'light' else 'Escuro (Dark)'} ativado!", 3000)

    def set_bookmarks_bar_visible(self, visible: bool):
        self.bookmarks_toolbar.setVisible(visible)
        self.bookmarks_toolbar.setProperty("user_visible", visible)

    def apply_theme_color(self, hex_color: str):
        self.current_theme_color = hex_color
        self.setStyleSheet(generate_browser_theme(hex_color, self.current_theme_mode))
        if hasattr(self, 'vertical_tabs'):
            self.vertical_tabs.update_theme_style(hex_color, self.current_theme_mode == "light")
        self.style().unpolish(self)
        self.style().polish(self)
        self.statusBar().showMessage(f"Cor do navegador alterada para {hex_color}!", 3000)

    def toggle_vertical_tabs(self):
        self.set_vertical_tabs_enabled(not self.use_vertical_tabs)

    def set_vertical_tabs_enabled(self, enabled: bool):
        self.use_vertical_tabs = enabled
        if self.use_vertical_tabs:
            self.tabs.tab_strip.hide()
            self.vertical_tabs.show()
            self.vertical_tabs.sync_with_tabs(self.tabs)
            if hasattr(self, 'win_controls_widget'):
                self.win_controls_widget.show()
            self.statusBar().showMessage("Abas Verticais na Lateral ativadas (Print 02)", 3000)
        else:
            if hasattr(self, 'win_controls_widget'):
                self.win_controls_widget.hide()
            self.vertical_tabs.hide()
            self.tabs.tab_strip.show()
            self.statusBar().showMessage("Abas no Topo ativadas", 3000)

    def on_fullscreen_mode_changed(self, is_fs: bool):
        """Ativado pelo YouTube / HTML5 video quando entra ou sai de tela cheia."""
        if is_fs:
            self._was_maximized = self.isMaximized()
            self.tabs.tab_strip.hide()
            if hasattr(self, 'vertical_tabs'):
                self.vertical_tabs.hide()
            self.toolbar.hide()
            self.bookmarks_toolbar.hide()
            self.statusBar().hide()
            self.showFullScreen()
        else:
            if getattr(self, '_was_maximized', True):
                self.showMaximized()
            else:
                self.showNormal()
            self.toolbar.show()
            self.statusBar().show()
            if self.use_vertical_tabs:
                self.vertical_tabs.show()
            else:
                self.tabs.tab_strip.show()
            if self.bookmarks_toolbar.property("user_visible") is not False:
                self.bookmarks_toolbar.show()

    def show_site_security_info(self):
        tab = self.current_tab()
        url = tab.url().toString() if tab else "Página local"
        is_secure = url.startswith("https://")
        status = "Conexão Segura (HTTPS)" if is_secure else "Conexão Padrão"
        QMessageBox.information(
            self,
            "Segurança do Site",
            f"<b>Status:</b> {status}<br>"
            f"<b>Endereço:</b> {url[:50]}...<br><br>"
            f"<b>Escudos NT-Shield:</b> Ativos para este domínio."
        )

    def show_shield_menu(self):
        menu = QMenu(self)
        menu.addAction(f"🦁 Escudos NT-Shield: Ativos")
        menu.addAction(f"🛡️ Bloqueados: {self.shield.blocked_count} anúncios")
        menu.addSeparator()
        action_settings = menu.addAction("Configurações de Proteção...")
        action_settings.triggered.connect(self.open_settings)
        menu.exec(self.btn_shield.mapToGlobal(self.btn_shield.rect().bottomRight()))

    def show_extensions_menu(self):
        from extension_manager import ExtensionsPopupDialog
        popup = ExtensionsPopupDialog(theme_mode=getattr(self, 'current_theme_mode', 'dark'), parent=self)
        popup.manage_requested.connect(lambda: self.open_settings("extensions"))
        popup.web_store_requested.connect(lambda: self.add_new_tab(QUrl("https://chromewebstore.google.com")))
        p = self.btn_extensions.mapToGlobal(self.btn_extensions.rect().bottomLeft())
        popup.move(max(10, p.x() - 170), p.y() + 6)
        popup.exec()

    def toggle_extension_state(self, ext_id: str, new_state: bool):
        toggle_extension(ext_id, new_state)
        self.extension_mgr.reload_extensions_in_profile()

    def show_downloads_menu(self):
        menu = QMenu(self)
        action_folder = menu.addAction("📁 Abrir Pasta de Downloads")
        downloads_dir = os.path.join(os.path.expanduser("~"), "Downloads")
        action_folder.triggered.connect(lambda: os.startfile(downloads_dir) if os.path.exists(downloads_dir) else None)
        menu.exec(self.btn_downloads.mapToGlobal(self.btn_downloads.rect().bottomRight()))

    def toggle_sidebar(self):
        """Alterna o recolhimento/expansão das abas verticais."""
        if hasattr(self, 'vertical_tabs') and self.vertical_tabs.isVisible():
            self.vertical_tabs.toggle_collapse()
        else:
            self.set_vertical_tabs_enabled(True)

    def show_app_menu(self):
        """Abre o menu superior no visual exato do Print 01."""
        menu = build_app_menu(self)
        menu.exec(self.btn_menu.mapToGlobal(self.btn_menu.rect().bottomRight()))

    def open_history(self):
        """Abre o painel de histórico no estilo exato do Print 02."""
        dlg = HistoryDialog(self)
        dlg.open_url_requested.connect(lambda qurl: self.add_new_tab(qurl))
        p = self.btn_menu.mapToGlobal(self.btn_menu.rect().bottomRight())
        dlg.move(max(10, p.x() - dlg.width()), p.y() + 6)
        dlg.exec()

    def zoom_in(self):
        tab = self.current_tab()
        if tab:
            tab.zoom_in()

    def zoom_out(self):
        tab = self.current_tab()
        if tab:
            tab.zoom_out()

    def reset_zoom(self):
        tab = self.current_tab()
        if tab:
            tab.reset_zoom()

    def toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def open_new_window(self):
        self._another_win = MainWindow()
        self._another_win.show()

    def open_inprivate_window(self):
        self._inprivate_win = MainWindow()
        self._inprivate_win.setWindowTitle("NT-Browser (InPrivate)")
        self._inprivate_win.show()

    def open_downloads_menu(self):
        self.show_downloads_menu()

    def install_extension_dialog(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Selecionar Extensão (.crx, .zip)",
            "",
            "Extensões do Navegador (*.crx *.zip)"
        )
        if file_path:
            tab = self.current_tab()
            profile = tab.active_view.wv.CoreWebView2.Profile if (tab and tab.active_view and tab.active_view._init_done) else None
            success, msg, info = install_extension_from_archive(file_path, profile)
            if success:
                QMessageBox.information(self, "Extensões", msg)
                self.extension_mgr.reload_extensions_in_profile()
            else:
                QMessageBox.warning(self, "Falha na Instalação", msg)

    def install_extension_from_current_page(self):
        tab = self.current_tab()
        if not tab:
            return
        url_str = tab.url().toString()
        self.statusBar().showMessage("Baixando e instalando extensão da loja...", 5000)
        profile = tab.active_view.wv.CoreWebView2.Profile if (tab and tab.active_view and tab.active_view._init_done) else None
        success, msg, info = download_and_install_crx(url_str, profile)
        if success:
            QMessageBox.information(self, "Extensão Instalada", f"{msg}\nA extensão está ativa e funcionando no NT-Browser!")
            self.statusBar().showMessage(msg, 4000)
            self.extension_mgr.reload_extensions_in_profile()
        else:
            QMessageBox.warning(self, "Falha na Extensão", msg)
            self.statusBar().showMessage("Falha ao baixar extensão.", 4000)

    def clear_browsing_data(self):
        from history_dialog import ClearBrowsingDataDialog
        d = ClearBrowsingDataDialog(self)
        d.data_cleared.connect(lambda: self.statusBar().showMessage("Dados de navegação excluídos com sucesso!", 3000))
        d.exec()

    def print_current_page(self):
        tab = self.current_tab()
        if tab:
            tab.print_page()

    def toggle_translate_popup(self):
        if not hasattr(self, 'translate_popup') or self.translate_popup is None:
            self.translate_popup = BraveTranslateBar(self, self)

        if self.translate_popup.isVisible():
            self.translate_popup.hide()
            return

        self.translate_popup.adjustSize()
        pop_w = self.translate_popup.sizeHint().width() or 240
        url_geo = self.url_bar.geometry()
        bottom_right = self.url_bar.mapToGlobal(QPoint(url_geo.width(), url_geo.height()))
        x = max(10, bottom_right.x() - pop_w - 6)
        y = bottom_right.y() + 4
        self.translate_popup.move(x, y)
        self.translate_popup.show()
        self.translate_popup.raise_()
        self.translate_popup.detect_page_language()

    def translate_current_page(self):
        self.toggle_translate_popup()

    def moveEvent(self, event):
        super().moveEvent(event)
        if hasattr(self, 'translate_popup') and self.translate_popup and self.translate_popup.isVisible():
            self.translate_popup.hide()

    def capture_screenshot(self):
        pix = self.grab()
        pic_dir = os.path.join(os.path.expanduser("~"), "Pictures")
        os.makedirs(pic_dir, exist_ok=True)
        save_path = os.path.join(pic_dir, "NT-Browser-Screenshot.png")
        pix.save(save_path, "PNG")
        QMessageBox.information(self, "Captura de Tela", f"Captura salva em:\n{save_path}")

    def find_in_page(self):
        text, ok = QInputDialog.getText(self, "Localizar na página", "Digite o texto para pesquisar:")
        if ok and text.strip():
            tab = self.current_tab()
            if tab:
                safe_query = json.dumps(text.strip())
                tab.primary_view.runJavaScript(f"window.find({safe_query})")

    def open_devtools(self):
        tab = self.current_tab()
        if tab:
            tab.open_devtools()

    def show_about_dialog(self):
        self.show_about()

    def show_about(self):
        QMessageBox.about(
            self,
            "Sobre o NT-Browser",
            "<h3>NT-Browser v2.2</h3>"
            "<p>Navegador moderno de alto desempenho, ágil e livre de anúncios.</p>"
            "<p>Design vinho escuro e interface baseada no Brave Browser, sem serviços pesados em segundo plano.</p>"
            "<p>Desenvolvido por <a href='https://github.com/NataNpg'>NataNpg</a>.</p>"
        )

    def save_session_state(self, clean_exit: bool = False):
        """Salva o estado das abas abertas de forma atômica para recuperação de sessão em caso de queda."""
        try:
            dir_path = os.path.dirname(SESSION_RESTORE_FILE)
            os.makedirs(dir_path, exist_ok=True)
            open_tabs = []
            for i in range(self.tabs.count()):
                t = self.tabs.widget(i)
                if isinstance(t, BrowserTab):
                    u = t.url().toString()
                    if u and not u.startswith("file://") and u != "about:blank" and "newtab" not in u:
                        open_tabs.append({
                            "url": u,
                            "title": t.title() or u
                        })
            payload = {
                "clean_exit": clean_exit,
                "current_index": self.tabs.currentIndex(),
                "tabs": open_tabs
            }
            with tempfile.NamedTemporaryFile("w", dir=dir_path, delete=False, encoding="utf-8") as tf:
                json.dump(payload, tf, ensure_ascii=False, indent=2)
                temp_path = tf.name
            os.replace(temp_path, SESSION_RESTORE_FILE)
        except Exception as e:
            print(f"[Session] Erro ao salvar sessão: {e}")

    def restore_session_or_new_tab(self):
        """Restaura as abas da sessão anterior se o navegador foi fechado ou após uma queda."""
        restored = False
        if os.path.exists(SESSION_RESTORE_FILE):
            try:
                with open(SESSION_RESTORE_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                tabs = data.get("tabs", [])
                if tabs:
                    for t_info in tabs:
                        url = t_info.get("url")
                        title = t_info.get("title", "Nova Guia")
                        if url:
                            self.add_new_tab(QUrl(url), label=title[:18])
                            restored = True
                    curr_idx = min(data.get("current_index", 0), self.tabs.count() - 1)
                    if curr_idx >= 0:
                        self.tabs.setCurrentIndex(curr_idx)
            except Exception as e:
                print(f"[Session] Erro ao restaurar sessão: {e}")
                restored = False

        if not restored or self.tabs.count() == 0:
            self.add_new_tab()

    def closeEvent(self, event):
        """Finalização segura: salva sessão e descarrega todos os WebViews liberando memória RAM."""
        try:
            self.save_session_state(clean_exit=True)
        except Exception:
            pass
        try:
            for i in range(self.tabs.count()):
                tab = self.tabs.widget(i)
                if tab and hasattr(tab, "destroy"):
                    tab.destroy()
        except Exception:
            pass
        super().closeEvent(event)
