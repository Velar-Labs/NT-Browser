import sys
import os

# Gerenciamento de extensões do Chromium
try:
    import extension_manager
    ext_paths = extension_manager.get_chromium_extension_paths()
except Exception:
    ext_paths = ""

# Otimizações equilibradas de Chromium para alto desempenho e áudio natural de alta fidelidade
# O som "estourado" do YouTube ocorria devido à desativação do serviço de áudio out-of-process,
# a conflitos de captura WASAPIRawAudioCapture e ao uso forçado do modo low-end-device.
# Restauramos o pipeline nativo de áudio do Windows (WASAPI) com headroom limpo e estável.
CHROMIUM_FLAGS = [
    "--renderer-process-limit=2",                                    # Limita processos renderers para economizar RAM
    "--process-per-site",                                           # Agrupa abas do mesmo domínio no mesmo processo
    "--disable-features=IsolateOrigins,site-per-process,WASAPIRawAudioCapture", # Evita subprocessos redundantes e conflitos de áudio bruto WASAPI
    "--enable-features=AudioServiceOutOfProcess,WebContentsDiscarding,TabDiscarding", # Áudio isolado estável e descarte automático de abas inativas
    "--js-flags=--max-old-space-size=256,--optimize-for-size",       # Heap JS otimizado para economia de memória sem quebra de sintaxe
    "--disk-cache-size=52428800",                                   # 50MB de cache de disco
    "--media-cache-size=104857600",                                 # 100MB de buffer de mídia (elimina clipping e estalos no áudio do YouTube)
    "--audio-buffer-size=2048",                                     # Buffer de áudio equilibrado para evitar latência e distorção
    "--try-supported-channel-layouts",                              # Respeita a configuração nativa de canais de som do Windows
    "--autoplay-policy=no-user-gesture-required",                   # Reprodução natural e imediata de mídia
    "--disable-background-networking",
    "--disable-sync",
    "--disable-translate",
    "--no-pings",
    "--disable-speech-api",
    "--disable-speech-synthesis-api",
    "--disable-breakpad",
    "--disable-component-update",
]

# Adiciona suporte a carregar extensões no Chromium caso existam
if ext_paths:
    CHROMIUM_FLAGS.append("--enable-extensions")
    CHROMIUM_FLAGS.append(f"--load-extension={ext_paths}")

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
