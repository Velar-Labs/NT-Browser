import sys
import os

# Otimizações profundas de processo e memória do Chromium
# Limita o número de processos renderers a 2 e desativa o isolamento excessivo por iframe/aba
CHROMIUM_FLAGS = [
    "--renderer-process-limit=2",                      # Limita rigorosamente os processos filhos
    "--process-per-site",                             # Agrupa abas do mesmo site no mesmo processo
    "--disable-features=AudioServiceOutOfProcess,IsolateOrigins,site-per-process", # Elimina subprocessos desnecessários
    '--js-flags="--max-old-space-size=256 --optimize-for-size"',                  # Limita heap JavaScript a 256MB e força coleta de lixo
    "--enable-features=WebContentsDiscarding,TabDiscarding",                      # Ativa descarte de abas ociosas da engine
    "--disk-cache-size=31457280",                     # Limite de 30MB para cache em disco
    "--media-cache-size=31457280",                    # Limite de 30MB para cache de mídia
    "--disable-background-networking",
    "--disable-sync",
    "--disable-translate",
    "--no-pings",
    "--disable-speech-api",
    "--disable-speech-synthesis-api",
    "--disable-breakpad",
    "--disable-component-update",
    "--enable-low-end-device-mode",                   # Modo econômico de hardware
]

os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = " ".join(CHROMIUM_FLAGS)

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from main_window import MainWindow

def main():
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
