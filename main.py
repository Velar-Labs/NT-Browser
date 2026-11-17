import sys
import os
import PyQt6.QtWebEngineWidgets  # Inicializa o contexto de OpenGL e WebEngine antes do QApplication

# Gerenciamento de extensões do Chromium
try:
    import extension_manager
    ext_paths = extension_manager.get_chromium_extension_paths()
except Exception:
    ext_paths = ""

# Otimizações de alta fluidez e áudio nativo cristalino
# Removemos flags que causavam travamento no YouTube e corte no som do Windows (WASAPI)
CHROMIUM_FLAGS = [
    "--renderer-process-limit=4",                                    # Limite equilibrado para fluidez sem travar
    "--process-per-site",                                           # Agrupa abas do mesmo site para economizar RAM
    "--disable-features=IsolateOrigins,site-per-process",           # Elimina subprocessos redundantes
    "--enable-features=WebContentsDiscarding,TabDiscarding",        # Economia de RAM automática
    "--enable-gpu-rasterization",                                   # Aceleração de hardware suave para vídeos e 60 FPS
    "--enable-zero-copy",                                           # Desempenho máximo de vídeo sem cópia de buffer
    "--autoplay-policy=no-user-gesture-required",                   # Permite reprodução imediata de vídeos
    "--disable-background-networking",
    "--disable-sync",
    "--disable-translate",
    "--no-pings",
    "--disable-speech-api",
    "--disable-speech-synthesis-api",
    "--disable-breakpad",
    "--disable-component-update",
]

# Carrega extensões ativas caso existam
if ext_paths:
    CHROMIUM_FLAGS.append("--enable-extensions")
    CHROMIUM_FLAGS.append(f"--load-extension={ext_paths}")

os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = " ".join(CHROMIUM_FLAGS)

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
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

    sys.exit(app.exec())

if __name__ == "__main__":
    main()
