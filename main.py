import sys
import os
import ctypes

# Garante modo STA (Single-Threaded Apartment) no COM do Windows
# Obrigatório para a correta inicialização do WebView2 no Windows
try:
    ctypes.windll.ole32.CoInitializeEx(None, 2)
except Exception:
    pass

# Inicializa o subsistema WebView2 e bibliotecas interop
from wv2_setup import init_webview2
init_webview2()

import System.Windows.Forms as WinForms
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QIcon
from main_window import MainWindow

def main():
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("NT-Browser")
    app.setOrganizationName("NataNpg")

    # Aplica o logotipo oficial do NT-Browser
    base_dir = os.path.dirname(os.path.abspath(__file__))
    logo_path = os.path.join(base_dir, "logo.png")
    if os.path.exists(logo_path):
        app_icon = QIcon(logo_path)
        app.setWindowIcon(app_icon)

    window = MainWindow()
    window.show()

    # Loop de despacho de mensagens WinForms e eventos assíncronos do WebView2
    wv2_pump = QTimer()
    wv2_pump.timeout.connect(WinForms.Application.DoEvents)
    wv2_pump.start(10)

    # Mantém referência para o timer não ser coletado pelo GC
    window._wv2_pump = wv2_pump

    sys.exit(app.exec())

if __name__ == "__main__":
    main()
