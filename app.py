# --- Python 3.10+ compatibility for rumps ---
import collections
import collections.abc

if not hasattr(collections, "Mapping"):
    collections.Mapping = collections.abc.Mapping
if not hasattr(collections, "Iterable"):
    collections.Iterable = collections.abc.Iterable
if not hasattr(collections, "MutableMapping"):
    collections.MutableMapping = collections.abc.MutableMapping

# --- now safe to import rumps and the rest ---
import rumps

import asyncio
import threading
import os, sys, json, tempfile, subprocess, signal, socket, time
from io import BytesIO
import aiofiles
import nest_asyncio
from quart import Quart, request, jsonify, send_file
from quart_cors import cors
from playwright.async_api import async_playwright
from hypercorn.asyncio import serve
from hypercorn.config import Config

# Force Playwright to use the system-wide browser cache
os.environ["PLAYWRIGHT_BROWSERS_PATH"] = os.path.expanduser(
    "~/Library/Caches/ms-playwright"
)

def chromium_exists() -> bool:
    """Check if Playwright Chromium is installed in cache"""
    chromium_path = os.path.expanduser(
        "~/Library/Caches/ms-playwright/chromium-1105/chrome-mac/Chromium.app/Contents/MacOS/Chromium"
    )
    return os.path.exists(chromium_path)


# ---------------- Resource helper ----------------
def resource_path(relative_path: str) -> str:
    """Get absolute path to resource, works in dev and in bundled app"""
    if hasattr(sys, "_MEIPASS"):
        # PyInstaller temporary folder
        return os.path.join(sys._MEIPASS, relative_path)

    # When bundled as .app, look inside Contents/Resources
    if getattr(sys, 'frozen', False):
        base_path = os.path.join(
            os.path.dirname(sys.executable), "..", "Resources"
        )
        return os.path.normpath(os.path.join(base_path, relative_path))

    # Dev mode (just from project folder)
    return os.path.join(os.path.abspath("."), relative_path)



# ---------------- PDF Generator ----------------
async def html_to_pdf(html: str) -> bytes:
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = await browser.new_page()
        await page.set_content(html, wait_until="networkidle")
        try:
            await page.wait_for_selector("img", timeout=1000)
        except Exception:
            pass
        await page.emulate_media(media="print")
        pdf_bytes = await page.pdf(
            format="Letter",
            print_background=True,
            margin={"top": "0.1in", "bottom": "0in", "left": "0.25in", "right": "0.25in"},
            prefer_css_page_size=True,
            scale=1.0,
        )
        await browser.close()
        return pdf_bytes

# ---------------- Quart Server ----------------
nest_asyncio.apply()
app = Quart(__name__)
app = cors(app, allow_origin=[
    "http://localhost:3000",
    "http://localhost:8000",
    "https://admin.heattransferwarehouse.com"
])

CONFIG_PATH = "config.json"

def load_config():
    if not os.path.exists(CONFIG_PATH):
        return {"default_printer": None, "printer_aliases": {}}
    with open(CONFIG_PATH, "r") as f:
        return json.load(f)

def save_config(config):
    with open(CONFIG_PATH, "w") as f:
        json.dump(config, f, indent=2)

@app.route("/generate-pdf", methods=["POST", "OPTIONS"])
async def generate_pdf():
    if request.method == "OPTIONS":
        return "", 204
    data = await request.get_json()
    html = data.get("html")
    if not html:
        return jsonify({"error": "Missing HTML"}), 400
    pdf_bytes = await html_to_pdf(html)
    return await send_file(BytesIO(pdf_bytes), mimetype="application/pdf")

@app.route("/printers", methods=["GET"])
async def list_printers():
    try:
        config = load_config()
        output = subprocess.check_output(["lpstat", "-p"], text=True)
        printers = [line.split()[1] for line in output.strip().split("\n") if line.startswith("printer")]
        response = [{"name": p, "alias": config["printer_aliases"].get(p, p), "is_default": p == config["default_printer"]} for p in printers]
        return jsonify({"printers": response})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/printers/default", methods=["POST"])
async def set_default_printer():
    data = await request.get_json()
    config = load_config()
    config["default_printer"] = data.get("printer")
    save_config(config)
    return jsonify({"success": True})

@app.route("/printers/alias", methods=["POST"])
async def set_printer_alias():
    data = await request.get_json()
    config = load_config()
    config["printer_aliases"][data.get("printer")] = data.get("alias")
    save_config(config)
    return jsonify({"success": True})

@app.route("/print-pdf", methods=["POST"])
async def print_pdf():
    file = (await request.files).get("pdf")
    printer = (await request.form).get("printerName")
    if not file:
        return jsonify({"error": "Missing PDF file"}), 400

    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp_path = tmp.name
    pdf_bytes = file.read()
    async with aiofiles.open(tmp_path, "wb") as out_file:
        await out_file.write(pdf_bytes)

    try:
        cmd = ["lp", tmp_path]
        if printer:
            cmd += ["-d", printer]
        subprocess.check_output(cmd)
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        os.unlink(tmp_path)

# ---------------- Hypercorn Server Thread ----------------
server_thread = None
shutdown_event = None

def port_in_use(port=4577):
    """Check if port is already bound"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(("127.0.0.1", port)) == 0

def start_quart_server():
    global shutdown_event
    shutdown_event = asyncio.Event()

    async def _serve():
        config = Config()
        config.bind = ["127.0.0.1:4577"]
        config.use_reloader = False
        try:
            await serve(app, config, shutdown_trigger=shutdown_event.wait)
        except OSError as e:
            if e.errno == 48:
                print("⚠️ Port 4577 already in use")

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(_serve())

def stop_quart_server():
    global shutdown_event
    if shutdown_event and not shutdown_event.is_set():
        shutdown_event.set()

# ---------------- Rumps Menubar ----------------
class PrintServerApp(rumps.App):
    def __init__(self):
        super(PrintServerApp, self).__init__("HTW Print Server")
        self.icon_stopped = resource_path("icons/menubar_icon_inactive.png")
        self.icon_running = resource_path("icons/menubar_icon_active.png")
        self.icon = self.icon_stopped

        self.status_item = rumps.MenuItem("Status: Stopped")
        self.start_item = rumps.MenuItem("Start Server", callback=self.start_server)
        self.stop_item = rumps.MenuItem("Stop Server", callback=self.stop_server)

        self.menu = [self.status_item, self.start_item, self.stop_item, None]
        self.stop_item.set_callback(None)

        # 🔹 Check for Chromium
        if not chromium_exists():
            rumps.notification(
                "HTW Print Server",
                "",
                "Chromium is missing.\nPlease install it before using PDF generation."
            )
        else:
            # 🔹 Auto-start server when app launches
            self.start_server(None)



    def update_status(self, running: bool):
        if running:
            self.icon = self.icon_running
            self.status_item.title = "Status: Running"
            self.start_item.set_callback(None)
            self.stop_item.set_callback(self.stop_server)
        else:
            self.icon = self.icon_stopped
            self.status_item.title = "Status: Stopped"
            self.start_item.set_callback(self.start_server)
            self.stop_item.set_callback(None)

    def start_server(self, _):
        global server_thread
        if port_in_use(4577):
            rumps.notification("HTW Print Server", "", "Server already running")
            self.update_status(True)
            return

        if server_thread is None or not server_thread.is_alive():
            server_thread = threading.Thread(target=start_quart_server, daemon=True)
            server_thread.start()
            time.sleep(0.5)  # give it a moment to bind
            if port_in_use(4577):
                self.update_status(True)
                rumps.notification("HTW Print Server", "", "Print server started")
            else:
                self.update_status(False)
                rumps.notification("HTW Print Server", "", "Failed to start server")

    def stop_server(self, _):
        global server_thread
        if server_thread and server_thread.is_alive():
            stop_quart_server()
            server_thread.join(timeout=2)
            server_thread = None

        if not port_in_use(4577):
            self.update_status(False)
            rumps.notification("HTW Print Server", "", "Server stopped")
        else:
            rumps.notification("HTW Print Server", "", "Failed to stop server (port still in use)")

    def quit_app(self, _):
        self.stop_server(None)
        rumps.quit_application()

# ---------------- Entry ----------------
if __name__ == "__main__":
    PrintServerApp().run()
