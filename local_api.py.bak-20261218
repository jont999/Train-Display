"""
Local-only Oxted train dashboard preview.
Runs on 127.0.0.1:8765. Does NOT expose a LAN or internet endpoint.
Start: python local_api.py
Open:  http://127.0.0.1:8765/
"""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from urllib.error import URLError
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent
HOST, PORT = "127.0.0.1", 8765

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        route=urlsplit(self.path).path
        if route in ("/", "/index.html"):
            path=ROOT/"Oxted Live Trains.html"
            payload=path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type","text/html; charset=utf-8")
        elif route in ("/api/board/arrivals","/api/board/departures"):
            mode=route.rsplit("/",1)[-1]
            upstream=f"https://api.railinfo.uk/boards/OXT/{mode}?limit=8"
            try:
                req=Request(upstream,headers={"Accept":"application/json","User-Agent":"FrontDoorDisplay-local-test/1.0"})
                with urlopen(req, timeout=10) as response:
                    payload=response.read(150000)
                decoded=json.loads(payload)
                if decoded.get("kind")!=mode:
                    raise ValueError("Unexpected kind from rail provider")
            except (URLError, TimeoutError, ValueError, OSError) as exc:
                payload=json.dumps({"error":"upstream unavailable","detail":type(exc).__name__}).encode()
                self.send_response(502)
            else:
                self.send_response(200)
            self.send_header("Content-Type","application/json; charset=utf-8")
        else:
            self.send_error(404)
            return
        self.send_header("Cache-Control","no-store")
        self.send_header("Access-Control-Allow-Origin","http://127.0.0.1:8765")
        self.send_header("Content-Length",str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

if __name__=="__main__":
    server=ThreadingHTTPServer((HOST,PORT),Handler)
    print(f"Local Oxted display: http://{HOST}:{PORT}/ (Ctrl+C to stop)",flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    server.server_close()
