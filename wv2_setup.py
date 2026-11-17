import os
import sys
import ctypes

# Garante modo STA (Single-Threaded Apartment) no COM do Windows
try:
    ctypes.windll.ole32.CoInitializeEx(None, 2)
except Exception:
    pass

_initialized = False

def init_webview2():
    global _initialized
    if _initialized:
        return
    
    import clr
    base_dir = os.path.dirname(os.path.abspath(__file__))
    wv2_lib = os.path.join(base_dir, "wv2_lib")
    
    core_dll = os.path.join(wv2_lib, "Microsoft.Web.WebView2.Core.dll")
    winforms_dll = os.path.join(wv2_lib, "Microsoft.Web.WebView2.WinForms.dll")
    runtime_x64 = os.path.join(wv2_lib, "runtimes", "win-x64")
    
    if not os.path.exists(core_dll):
        try:
            from webview.util import interop_dll_path
            core_dll = interop_dll_path('Microsoft.Web.WebView2.Core.dll')
            winforms_dll = interop_dll_path('Microsoft.Web.WebView2.WinForms.dll')
            runtime_x64 = interop_dll_path('win-x64')
        except Exception:
            pass

    clr.AddReference('System.Windows.Forms')
    clr.AddReference('System.Drawing')
    clr.AddReference(core_dll)
    clr.AddReference(winforms_dll)
    
    if os.path.exists(runtime_x64) and runtime_x64 not in os.environ.get('Path', ''):
        os.environ['Path'] += ';' + runtime_x64
        
    _initialized = True
