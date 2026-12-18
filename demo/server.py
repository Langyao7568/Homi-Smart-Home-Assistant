import base64
import json
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from demo.audio import pcm16
from demo.konsole import DEMO, LOKAL, Konsole, dienste, parameter


def handler(app, host):
    sperre = threading.Lock()

    class Seite(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def kopf(self, typ):
            self.send_response(200)
            self.send_header("Content-Type", typ)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy",
                             "default-src 'self'; media-src blob:; frame-ancestors 'none'; base-uri 'none'")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()

        def do_GET(self):
            if self.headers.get("Host") != host:
                return self.send_error(403)
            if self.path == "/":
                self.kopf("text/html; charset=utf-8")
                html = (DEMO / "web/index.html").read_text("utf-8")
                self.wfile.write(html.replace("MODUS", app.modus).encode())
            elif self.path in ("/app.js", "/stil.css"):
                self.kopf("text/javascript" if self.path.endswith(".js") else "text/css")
                self.wfile.write((DEMO / "web" / self.path[1:]).read_bytes())
            else:
                self.send_error(404)

        def zeile(self, **daten):
            self.wfile.write((json.dumps(daten) + "\n").encode())
            self.wfile.flush()

        def do_POST(self):
            if self.headers.get("Host") != host or self.headers.get("Origin") != "http://" + host:
                return self.send_error(403)
            if self.path not in ("/neu", "/text", "/audio"):
                return self.send_error(404)
            if not sperre.acquire(blocking=False):
                return self.send_error(409)
            try:
                self.kopf("application/x-ndjson")
                n = int(self.headers.get("Content-Length", 0))
                if self.path == "/neu":
                    app.agent.neu()
                    return self.zeile(ok=True)
                if not 0 < n <= 4_000_000:
                    raise ValueError()
                start = time.perf_counter()
                daten = self.rfile.read(n)
                if self.path == "/audio":
                    pcm = pcm16(daten)
                    if app.modus == "homi":
                        pcm += bytes(32000)
                    runden = app.runde(pcm=pcm, start=start)
                else:
                    text = daten.decode().strip()
                    if not text or len(text) > 500:
                        raise ValueError()
                    runden = app.runde(text, start=start)
                for r, audio in runden:
                    self.zeile(runde=r, audio=base64.b64encode(audio).decode())
            except (BrokenPipeError, ConnectionResetError):
                return
            except Exception:
                self.zeile(fehler="Keine Antwort erhalten. Bitte prüfen Sie die Sprachdienste und versuchen Sie es erneut.")
            finally:
                sperre.release()

    return Seite


def main():
    p = parameter()
    p.add_argument("--web-port", type=int, default=8765)
    p.add_argument("--ohne-browser", action="store_true")
    o = p.parse_args()
    host = f"{LOKAL}:{o.web_port}"
    with dienste(o):
        app = Konsole(o)
        with ThreadingHTTPServer((LOKAL, o.web_port), handler(app, host)) as server:
            print(f"{o.modus} bereit auf http://{host} (Strg+C zum Beenden)", flush=True)
            if not o.ohne_browser:
                webbrowser.open("http://" + host)
            server.serve_forever()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except Exception as e:
        sys.exit(f"Start fehlgeschlagen ({type(e).__name__}). Bitte Dienste, Modellpfade und Port prüfen.")
