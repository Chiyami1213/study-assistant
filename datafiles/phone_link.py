"""Sync with the phone over Wi-Fi or a USB cable: while the Connect Phone window is open (Settings > Backup > Phone), the PC answers the phone app on the local network.
PURE (no Qt): the window starts a `PhoneLink` and shows its address and code.

The phone app (Sync with PC > Wi-Fi or USB) asks, each time with the code shown on the PC:
- GET  /hello    the PC's name and version (the phone checks the address and the code with it)
- GET  /export   a fresh Export for Phone zip, made with the courses and kinds last chosen in Export for Phone (`settings.get_phone_export_choice`)
- POST /results  the phone's results (the same JSON as the results file), merged by `mobile_results.merge`

Nothing is reachable without the six-digit code, which changes every time the window opens; after `MAX_WRONG` wrong codes the link stops answering. The server listens only
while the window is open. A USB cable works the same way through `adb reverse` (the phone then uses localhost), which `usb_reverse` sets up when Android's adb is installed; `usb_open_phone` then opens the
phone app with a sync request (studyassistant://usb?port=&code=), which the app asks the student to allow before it syncs."""
import json
import os
import secrets
import shutil
import socket
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

PORT = 8766
MAX_WRONG = 10
MAX_RESULTS = 20 * 2 ** 20                     # bytes of a results upload


def lan_addresses():
    """The PC's IPv4 addresses on the local network, the likely one first (never 127.0.0.1)."""
    found = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))            # no packet is sent: this only picks the interface of the default route
        found.append(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    try:
        for a in socket.gethostbyname_ex(socket.gethostname())[2]:
            if a not in found:
                found.append(a)
    except OSError:
        pass
    return [a for a in found if not a.startswith("127.")]


def find_adb():
    """Android's adb (Android Studio's platform-tools, or on the PATH), or None."""
    names = ["adb.exe", "adb"] if os.name == "nt" else ["adb"]
    homes = [os.environ.get("ANDROID_HOME"), os.environ.get("ANDROID_SDK_ROOT"),
             os.path.join(os.environ.get("LOCALAPPDATA", ""), "Android", "Sdk"), os.path.expanduser("~/Library/Android/sdk"), os.path.expanduser("~/Android/Sdk")]
    for home in filter(None, homes):
        for n in names:
            p = Path(home) / "platform-tools" / n
            if p.is_file():
                return str(p)
    return shutil.which("adb")


def usb_reverse(port=PORT, adb=None, run=subprocess.run):
    """Lets a phone on a USB cable reach the PC as localhost:<port> (`adb reverse`). Returns (ok, sentence for the student)."""
    adb = adb or find_adb()
    if not adb:
        return False, "Android's adb was not found. Install Android Studio (it brings adb), or use Wi-Fi."
    flags = {"creationflags": 0x08000000} if os.name == "nt" else {}          # no console window flashing on Windows
    try:
        devices = run([adb, "devices"], capture_output=True, text=True, timeout=15, **flags).stdout
        phones = [l.split("\t")[0] for l in devices.splitlines()[1:] if l.strip().endswith("\tdevice")]
        if not phones:
            unauthorized = "unauthorized" in devices
            return False, ("Allow USB debugging on the phone (tap Allow on its screen), then try again." if unauthorized
                           else "No phone found on USB. Plug it in and turn on USB debugging (Developer options).")
        r = run([adb, "reverse", f"tcp:{port}", f"tcp:{port}"], capture_output=True, text=True, timeout=15, **flags)
        if r.returncode != 0:
            return False, f"adb could not set up the cable: {(r.stderr or r.stdout).strip()}"
    except (OSError, subprocess.SubprocessError) as e:
        return False, f"adb could not run: {e}"
    return True, f"USB is ready. On the phone use the address localhost:{port}."


APP_ID = "com.chiyami.studyassistant"


def usb_open_phone(code, port=PORT, adb=None, run=subprocess.run):
    """Opens the phone app on the cable with a sync request (after `usb_reverse`): the app asks the student to allow it, then syncs from localhost.
    Returns (ok, sentence for the student)."""
    adb = adb or find_adb()
    if not adb:
        return False, "Android's adb was not found."
    flags = {"creationflags": 0x08000000} if os.name == "nt" else {}
    url = f"studyassistant://usb?port={int(port)}&code={code}"
    try:
        r = run([adb, "shell", "am", "start", "-a", "android.intent.action.VIEW", "-n", f"{APP_ID}/.MainActivity", "-d", f"'{url}'"],
                capture_output=True, text=True, timeout=20, **flags)
    except (OSError, subprocess.SubprocessError) as e:
        return False, f"adb could not open the phone app: {e}"
    out = (r.stdout or "") + (r.stderr or "")
    if r.returncode != 0 or "Error" in out:
        return False, "The phone app could not be opened. Is Study Assistant installed on the phone? Type localhost and the code in the app instead."
    return True, "The phone app is asking to allow the connection: tap Allow on the phone."


class PhoneLink:
    """The server of one Connect Phone window. `log(sentence)` is called (from the server's threads) after each request the phone makes."""

    def __init__(self, port=PORT, log=None, make_export=None, merge=None):
        self.port, self.code, self.wrong, self.log = port, f"{secrets.randbelow(10 ** 6):06d}", 0, log or (lambda text: None)
        self.make_export, self.merge = make_export or _make_export, merge or _merge
        self.server = None
        self._lock = threading.Lock()                # one export or merge at a time

    def start(self):
        link = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):            # the window shows what happened instead
                pass

            def _send(self, status, body, kind="application/json", extra=None):
                data = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Access-Control-Allow-Origin", "*")
                for k, v in (extra or {}).items():
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(data)

            def do_OPTIONS(self):                    # the phone's web view asks first before a POST
                self.send_response(204)
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Code")
                self.end_headers()

            def _allowed(self):
                if link.wrong >= MAX_WRONG:
                    self._send(403, {"error": "Too many wrong codes. Close the Connect Phone window on the PC and open it again."})
                    return False
                code = self.headers.get("X-Code") or (parse_qs(urlparse(self.path).query).get("code") or [""])[0]
                if not secrets.compare_digest(str(code), link.code):
                    link.wrong += 1
                    link.log("A phone tried a wrong code.")
                    self._send(403, {"error": "That code is not the one on the PC."})
                    return False
                return True

            def do_GET(self):
                path = urlparse(self.path).path
                if path not in ("/hello", "/export"):
                    return self._send(404, {"error": "unknown"})
                if not self._allowed():
                    return
                if path == "/hello":
                    from version import VERSION
                    link.log("The phone is connected.")
                    return self._send(200, {"app": "Study Assistant", "version": VERSION, "name": socket.gethostname()})
                with link._lock:
                    link.log("Making the export for the phone...")
                    try:
                        zip_path = link.make_export()
                    except Exception as e:
                        link.log(f"The export failed: {e}")
                        return self._send(500, {"error": f"The PC could not make the export: {e}"})
                try:
                    size = zip_path.stat().st_size
                    self.send_response(200)
                    self.send_header("Content-Type", "application/zip")
                    self.send_header("Content-Length", str(size))
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.end_headers()
                    with open(zip_path, "rb") as f:
                        shutil.copyfileobj(f, self.wfile, 1024 * 1024)
                    link.log(f"Sent the export to the phone ({size / 2 ** 20:.0f} MB).")
                except (OSError, ConnectionError):
                    link.log("The phone stopped the download.")
                finally:
                    try:                                  # its own temporary folder: the zip, then the empty folder (never a recursive delete)
                        zip_path.unlink(missing_ok=True)
                        zip_path.parent.rmdir()
                    except OSError:
                        pass

            def do_POST(self):
                if urlparse(self.path).path != "/results":
                    return self._send(404, {"error": "unknown"})
                if not self._allowed():
                    return
                size = int(self.headers.get("Content-Length") or 0)
                if size <= 0 or size > MAX_RESULTS:
                    return self._send(400, {"error": "No results, or far too many."})
                try:
                    data = json.loads(self.rfile.read(size).decode("utf-8"))
                except ValueError:
                    return self._send(400, {"error": "Those results cannot be read."})
                with link._lock:
                    try:
                        sentence = link.merge(data)
                    except Exception as e:
                        link.log(f"The results could not be added: {e}")
                        return self._send(400, {"error": str(e)})
                link.log(f"Results from the phone: {sentence}")
                self._send(200, {"summary": sentence})

        self.server = ThreadingHTTPServer(("0.0.0.0", self.port), Handler)
        self.server.daemon_threads = True
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        return self

    def stop(self):
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.server = None


def _make_export():
    """A fresh phone zip in a temporary folder of its own (the link deletes the folder once it is sent)."""
    from core import settings
    from datafiles import mobile_export
    choice = settings.get_phone_export_choice()
    folder = Path(tempfile.mkdtemp(prefix="sa-phone-"))
    return mobile_export.export(folder / "export.zip", choice.get("courses"), choice.get("kinds"))


def _merge(data):
    from datafiles import mobile_results
    if not isinstance(data, dict) or data.get("format") != mobile_results.FORMAT:
        raise RuntimeError("Those are not results from the phone app.")
    return mobile_results.summary(mobile_results.merge(data))
