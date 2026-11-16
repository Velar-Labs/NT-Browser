import os
import sys
import json
import unittest
import tempfile
import shutil

# Garante que o diretório do projeto esteja no sys.path
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

class TestChromiumAudioFlags(unittest.TestCase):
    """Testa se as configurações de áudio e Chromium em main.py corrigem o som estourado do YouTube."""

    def test_audio_flags_in_main(self):
        import main
        flags = main.CHROMIUM_FLAGS

        # 1. AudioServiceOutOfProcess DEVE estar em --enable-features, JAMAIS em --disable-features
        enable_features = [f for f in flags if f.startswith("--enable-features=")]
        disable_features = [f for f in flags if f.startswith("--disable-features=")]

        self.assertTrue(len(enable_features) > 0, "Deveria haver --enable-features configurado")
        self.assertIn("AudioServiceOutOfProcess", enable_features[0],
                      "AudioServiceOutOfProcess deve estar ativado para evitar distorção de som no Windows")

        if disable_features:
            self.assertNotIn("AudioServiceOutOfProcess", disable_features[0],
                             "AudioServiceOutOfProcess NÃO PODE estar desativado pois causa estalos e som estourado")

        # 2. Modo low-end device NÃO deve estar presente (ele reduz drasticamente o buffer de som)
        self.assertNotIn("--enable-low-end-device-mode", flags,
                         "--enable-low-end-device-mode não deve ser usado pois quebra o mixer de áudio")

        # 3. Buffer de mídia deve ser de pelo menos 100MB (104857600 bytes) para evitar buffer underruns no YouTube
        media_cache = [f for f in flags if f.startswith("--media-cache-size=")]
        self.assertTrue(len(media_cache) > 0, "Deve haver --media-cache-size configurado")
        size = int(media_cache[0].split("=")[1])
        self.assertGreaterEqual(size, 104857600, "Buffer de mídia deve ter pelo menos 100MB")

        # 4. Deve conter buffer equilibrado e suporte nativo a canais de som do Windows
        self.assertIn("--audio-buffer-size=2048", flags)
        self.assertIn("--try-supported-channel-layouts", flags)

        # 5. Deve desativar WASAPIRawAudioCapture para evitar conflitos de mixing e clipping
        self.assertTrue(any("WASAPIRawAudioCapture" in f for f in disable_features))

        # 6. js-flags não deve conter espaços internos que quebrem o split de argumentos
        js_flags = [f for f in flags if f.startswith("--js-flags=")]
        self.assertTrue(len(js_flags) > 0)
        self.assertNotIn(" ", js_flags[0], "js-flags não deve conter espaços para não quebrar a parsing CLI")


class TestExtensionManager(unittest.TestCase):
    """Testa o suporte a carregar extensões descompactadas e scripts do usuário."""

    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.manifest_path = os.path.join(self.test_dir, "manifest.json")
        self.js_path = os.path.join(self.test_dir, "content.js")

        with open(self.js_path, "w", encoding="utf-8") as f:
            f.write("console.log('Test Extension Running');")

        self.mock_manifest = {
            "name": "Extensao de Teste",
            "version": "1.2.3",
            "description": "Uma extensao de teste para o NT-Browser",
            "manifest_version": 3,
            "content_scripts": [
                {
                    "matches": ["*://*/*"],
                    "js": ["content.js"],
                    "run_at": "document_idle"
                }
            ]
        }
        with open(self.manifest_path, "w", encoding="utf-8") as f:
            json.dump(self.mock_manifest, f)

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_add_unpacked_extension(self):
        import extension_manager

        # Testa validação de pasta inexistente
        ok, msg, _ = extension_manager.add_unpacked_extension("C:/pasta_que_nao_existe_12345")
        self.assertFalse(ok)

        # Testa adição de extensão válida
        ok, msg, ext_dict = extension_manager.add_unpacked_extension(self.test_dir)
        self.assertTrue(ok)
        self.assertIsNotNone(ext_dict)
        self.assertEqual(ext_dict["name"], "Extensao de Teste")
        self.assertEqual(ext_dict["version"], "1.2.3")

        # Testa verificação de caminhos para flags do Chromium
        paths = extension_manager.get_chromium_extension_paths()
        self.assertIn(os.path.abspath(self.test_dir), paths)

        # Testa desativar extensão
        ext_id = ext_dict["id"]
        extension_manager.toggle_extension(ext_id, False)
        paths_after = extension_manager.get_chromium_extension_paths()
        self.assertNotIn(os.path.abspath(self.test_dir), paths_after)

        # Testa remover extensão
        removed = extension_manager.remove_extension(ext_id)
        self.assertTrue(removed)

    def test_userscript_excluded_from_chromium_flags(self):
        import extension_manager
        ok, msg, script_dict = extension_manager.add_userscript(self.js_path)
        self.assertTrue(ok)
        paths = extension_manager.get_chromium_extension_paths()
        # Arquivos de userscripts NÃO devem ser incluídos em --load-extension
        self.assertNotIn(os.path.abspath(self.js_path), paths)
        extension_manager.remove_extension(script_dict["id"])

    def test_install_extension_from_zip(self):
        import extension_manager
        import zipfile
        zip_path = os.path.join(self.test_dir, "test_ext.zip")
        with zipfile.ZipFile(zip_path, "w") as z:
            z.write(self.manifest_path, "manifest.json")
            z.write(self.js_path, "content.js")

        ok, msg, ext_dict = extension_manager.install_extension_from_file(zip_path)
        self.assertTrue(ok)
        self.assertIsNotNone(ext_dict)
        extension_manager.remove_extension(ext_dict["id"])


class TestBookmarksManager(unittest.TestCase):
    """Testa a manipulação de favoritos."""

    def test_add_and_remove_bookmark(self):
        import bookmarks_manager
        test_url = "https://teste-unitario-favorito-123.com"
        test_title = "Página de Teste"

        # Adiciona
        added = bookmarks_manager.add_bookmark(test_title, test_url)
        self.assertTrue(added)

        # Não deve permitir duplicação
        added_duplicate = bookmarks_manager.add_bookmark(test_title, test_url)
        self.assertFalse(added_duplicate)

        # Remove
        bookmarks_manager.remove_bookmark(test_url)
        bms = bookmarks_manager.load_bookmarks()
        self.assertNotIn(test_url, [b.get("url") for b in bms])


class TestFaviconService(unittest.TestCase):
    """Testa a extração de domínios para busca de favicons na Internet."""

    def test_extract_domain(self):
        from favicon_service import FaviconService
        self.assertEqual(FaviconService.extract_domain("https://www.youtube.com/watch?v=123"), "www.youtube.com")
        self.assertEqual(FaviconService.extract_domain("http://netfibratelecom.sz.chat:8080/user"), "netfibratelecom.sz.chat")
        self.assertEqual(FaviconService.extract_domain("docs.google.com/spreadsheets"), "docs.google.com")
        self.assertEqual(FaviconService.extract_domain("https://github.com"), "github.com")


class TestSettingsCategories(unittest.TestCase):
    """Testa se as categorias de configurações batem com o Brave (sem Leo, Sync, Web3)."""

    def test_categories_omissions_and_presences(self):
        import settings_dialog
        # Cria instância rápida do diálogo (sem exibir na tela)
        from PyQt6.QtWidgets import QApplication
        app = QApplication.instance()
        if app is None:
            app = QApplication(sys.argv)

        dialog = settings_dialog.SettingsDialog(None)
        labels = [cat[0] for cat in dialog.categories]

        # Categorias obrigatórias
        self.assertTrue(any("Primeiros passos" in l for l in labels))
        self.assertTrue(any("Aparência" in l for l in labels))
        self.assertTrue(any("Conteúdo" in l for l in labels))
        self.assertTrue(any("Escudos" in l for l in labels))
        self.assertTrue(any("Privacidade e segurança" in l for l in labels))
        self.assertTrue(any("Mecanismo de pesquisa" in l for l in labels))
        self.assertTrue(any("Extensões" in l for l in labels))
        self.assertTrue(any("Preenc. automático e senhas" in l for l in labels))
        self.assertTrue(any("Idiomas" in l for l in labels))
        self.assertTrue(any("Downloads" in l for l in labels))
        self.assertTrue(any("Acessibilidade" in l for l in labels))
        self.assertTrue(any("Sistema" in l for l in labels))
        self.assertTrue(any("Redefinir configurações" in l for l in labels))

        # Categorias que DEVEM ser omitidas (conforme solicitado pelo usuário)
        self.assertFalse(any("Leo" in l for l in labels), "Leo NÃO deve estar nas configurações")
        self.assertFalse(any("Sync" in l for l in labels), "Sync NÃO deve estar nas configurações")
        self.assertFalse(any("Web3" in l for l in labels), "Web3 NÃO deve estar nas configurações")


class TestThemeAndUIElements(unittest.TestCase):
    """Testa elementos visuais do tema Brave Burgundy e da barra de navegação."""

    def test_theme_colors(self):
        import main_window
        theme = main_window.BRAVE_BURGUNDY_THEME

        # Deve conter o tom vinho/burgundy do Brave (#331018, #240b11, #110609, etc)
        self.assertIn("#331018", theme)
        self.assertIn("#240b11", theme)
        self.assertIn("#110609", theme)

        # Barra de endereços deve ser arredondada (border-radius: 16px) como na captura
        self.assertIn("border-radius: 16px;", theme)

        # Cor de destaque Brave Orange (#ff5500)
        self.assertIn("#ff5500", theme)

    def test_newtab_content(self):
        newtab_path = os.path.join(PROJECT_DIR, "newtab.html")
        self.assertTrue(os.path.exists(newtab_path))
        with open(newtab_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Deve conter imagens online da Web (unsplash) e favicons reais
        self.assertIn("images.unsplash.com", content)
        self.assertIn("google.com/s2/favicons", content)
        self.assertIn("stats-bar", content)
        self.assertIn("Rastreadores e anúncios bloqueados", content)


class TestBraveTabsComponent(unittest.TestCase):
    """Testa o componente BraveTabs para garantir que as abas fiquem no topo da janela."""

    def test_tabs_structure(self):
        from PyQt6.QtWidgets import QApplication, QLabel
        from main_window import BraveTabs
        app = QApplication.instance()
        if app is None:
            app = QApplication(sys.argv)

        tabs = BraveTabs()
        lbl1 = QLabel("Aba 1")
        lbl2 = QLabel("Aba 2")
        idx0 = tabs.addTab(lbl1, "Tab 1")
        idx1 = tabs.addTab(lbl2, "Tab 2")

        self.assertEqual(tabs.count(), 2)
        self.assertEqual(tabs.widget(0), lbl1)
        self.assertEqual(tabs.widget(1), lbl2)
        self.assertIsNotNone(tabs.tab_strip)
        self.assertIsNotNone(tabs.stack)

    def test_tabs_reorder_synchronization(self):
        from PyQt6.QtWidgets import QApplication, QLabel
        from main_window import BraveTabs
        app = QApplication.instance()
        if app is None:
            app = QApplication(sys.argv)

        tabs = BraveTabs()
        lbl1 = QLabel("Aba 1")
        lbl2 = QLabel("Aba 2")
        tabs.addTab(lbl1, "Tab 1")
        tabs.addTab(lbl2, "Tab 2")

        # Simula o movimento de abas (drag and drop)
        tabs._on_tab_moved(0, 1)
        self.assertEqual(tabs.widget(0), lbl2)
        self.assertEqual(tabs.widget(1), lbl1)


if __name__ == "__main__":
    unittest.main()
