import json
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer

ROOT = Path(__file__).resolve().parent

def knowledge():
    data = json.loads((ROOT / "kb.json").read_text(encoding="utf8"))
    if not isinstance(data, dict) or not data.get("human") or not all(
        isinstance(v, str) and 0 < len(v.strip()) <= 900 for v in data.values()
    ):
        raise ValueError("Invalid knowledge")
    return data

def lookup(topic,stats=None):
    try:
        kb=knowledge()
        answer=kb.get(topic,kb["human"])
    except (ValueError,OSError,RecursionError):
        return "请联系前台管家。"
    if stats is not None:
        try:
            stats.record(topic)
        except OSError:
            pass
    return answer

class Handler(BaseHTTPRequestHandler):
    stats = None
    def log_message(self, *args):
        pass

    def setup(self):
        self.request.settimeout(2)
        super().setup()

    def do_POST(self):
        if self.path != "/lookup":
            return self.send_error(404)
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n <= 512 or self.headers.get("Transfer-Encoding"):
                raise ValueError
            req = json.loads(self.rfile.read(n).decode())
            if not isinstance(req, dict) or set(req) != {"topic"} or not isinstance(req["topic"], str):
                raise ValueError
        except (ValueError, RecursionError):
            return self.send_error(400)
        body=lookup(req["topic"],self.stats).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

if __name__ == "__main__":
    knowledge()
    with HTTPServer(("127.0.0.1", 8000), Handler) as server:
        server.serve_forever()
