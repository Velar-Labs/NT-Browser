import sys
import os

# Otimizações de flags do Chromium para consumo ultra-baixo de RAM
CHROMIUM_FLAGS = [
    "--disable-background-networking",
    "--disable-sync",
    "--disable-translate",
    "--no-pings",
    "--disable-speech-api",
    "--disable-speech-synthesis-api",
    "--disable-breakpad",
    "--disable-component-update",
    "--enable-features=NetworkService,NetworkServiceInProcess",
    "--disk-cache-size=104857600", # Limite razoável de cache em disco (100MB) para não inchar o disco
]

os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = " ".join(CHROMIUM_FLAGS)

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from main_window import MainWindow

def main():
    # Habilita suporte a telas High DPI modernas
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("NT-Browser")
    app.setOrganizationName("NataNpg")

    window = MainWindow()
    window.show()

    sys.exit(app.exec())

if __name__ == "__main__":
    main()
