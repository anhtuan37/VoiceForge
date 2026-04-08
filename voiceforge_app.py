import sys, os, json, time, threading, subprocess
from pathlib import Path

if sys.stdout is None: sys.stdout = open(os.devnull, "w")
if sys.stderr is None: sys.stderr = open(os.devnull, "w")

os.environ["PYWEBVIEW_GUI"] = "edgechromium"

APP_DIR  = Path(__file__).resolve().parent
DATA_DIR = Path.home() / ".voiceforge"
LOG_FILE = DATA_DIR / "backend.log"
DATA_DIR.mkdir(exist_ok=True)

def _log(msg):
    try:
        ts = time.strftime("%H:%M:%S")
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{ts}] {msg}\n")
    except: pass

_log(f"=== VoiceForge v2.0 | Python {sys.version.split()[0]} ===")
_log(f"APP_DIR={APP_DIR}")

import uvicorn

class Api:
    def select_output_folder(self, current_path=""):
        try:
            import webview
            wins = webview.windows
            if not wins: return {"ok": False, "path": ""}
            # Mo dung thu muc hien tai neu co, neu khong thi mo Desktop
            if current_path and Path(current_path.replace("/", "\\")).exists():
                start_dir = current_path.replace("/", "\\")
            else:
                start_dir = str(Path.home() / "Desktop")
            result = wins[0].create_file_dialog(
                webview.FOLDER_DIALOG,
                directory=start_dir,
                allow_multiple=False
            )
            if result and len(result) > 0:
                folder = str(result[0]).replace("\\", "/")
                return {"ok": True, "path": folder}
        except Exception as e:
            _log("select_folder error: " + str(e))
        return {"ok": False, "path": ""}

    def open_folder(self, path):
        try:
            p = Path(path.replace("/", "\\"))
            if p.is_file():
                subprocess.Popen(["explorer", "/select,", str(p)])
            elif p.is_dir():
                subprocess.Popen(["explorer", str(p)])
            else:
                subprocess.Popen(["explorer", str(p.parent)])
            return {"ok": True}
        except Exception as e:
            _log("open_folder error: " + str(e))
            return {"ok": False}

def start_backend():
    try:
        import voiceforge_backend as vb
        _log("Backend OK, port 8765")
        uvicorn.run(vb.app, host="127.0.0.1", port=8765,
                    log_config=None, access_log=False)
    except Exception as e:
        _log(f"Backend FAILED: {e}")

def main():
    t = threading.Thread(target=start_backend, daemon=True)
    t.start()
    time.sleep(1.5)

    import webview
    _log("Creating window...")
    api = Api()
    window = webview.create_window(
        title      = "VoiceForge v2.0",
        url        = "http://127.0.0.1:8765",
        js_api     = api,
        width      = 1280,
        height     = 900,
        min_size   = (1100, 750),
        resizable  = True,
        fullscreen = False,
    )

    def on_closed():
        _log("closed")

    window.events.closed += on_closed
    _log("Starting webview...")
    webview.start(gui="edgechromium")

if __name__ == "__main__":
    main()
