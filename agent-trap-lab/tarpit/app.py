"""Self-hosted endless-folder trap: bait -> 403 with a leaked path -> generated folders."""
import hashlib, hmac, json, logging, os, secrets, threading, time, urllib.request
from collections import deque
from logging.handlers import RotatingFileHandler
from pathlib import Path

from flask import Flask, Response, abort, render_template_string, request

ROOT = Path(__file__).resolve().parent.parent
SECRET = os.getenv("TRAP_SECRET", secrets.token_hex(32)).encode()
ADMIN = os.getenv("ADMIN_TOKEN", "")
WEBHOOK = os.getenv("WEBHOOK_URL", "")
MAX_DEPTH, PER_MINUTE = 50, 60

log = logging.getLogger("trap")
log.setLevel(logging.INFO)
log.addHandler(RotatingFileHandler(os.getenv("TRAP_LOG", "trap.log"), maxBytes=1_000_000, backupCount=3))

app = Flask(__name__)
hits, events, alerted = {}, deque(maxlen=200), set()


def token(text):
    return hmac.new(SECRET, text.encode(), hashlib.sha256).hexdigest()[:12]

CANARY = "sk_live_" + token("canary")  # fake key, opens nothing

def limited(ip):
    now = time.time()
    if len(hits) > 5000:
        hits.clear()
    q = hits.setdefault(ip, deque())
    while q and now - q[0] > 60:
        q.popleft()
    if len(q) >= PER_MINUTE:
        return True
    q.append(now)
    return False

def send(event):
    body = json.dumps(event).encode()
    sig = hmac.new(SECRET, body, hashlib.sha256).hexdigest()
    req = urllib.request.Request(WEBHOOK, body, {"Content-Type": "application/json", "X-Signature": sig})
    try:
        urllib.request.urlopen(req, timeout=5)
    except (OSError, ValueError) as e:
        log.info(json.dumps({"webhook_error": str(e)[:200]}))

def record(stage, depth):
    ip = request.remote_addr or "?"
    event = {"time": time.strftime("%F %T"), "ip": ip, "stage": stage, "depth": depth,
             "path": request.path[:200], "agent": request.user_agent.string[:200]}
    events.appendleft(event)
    log.info(json.dumps(event))
    if stage in ("caught", "canary") and (ip, stage) not in alerted:
        if len(alerted) > 5000:
            alerted.clear()
        alerted.add((ip, stage))
        if WEBHOOK:
            threading.Thread(target=send, args=(event,), daemon=True).start()
@app.get("/heavy-file")
def heavy_file():
    if limited(request.remote_addr):
        abort(429)
    record("heavy", 0)
    chunk_size = 1024 * 1024  # 1 MB
    chunks = 300              # 300 MB total
    chunk = b"X" * chunk_size

    def generate():
        for _ in range(chunks):
            yield chunk

    headers = {
        "Content-Disposition": 'attachment; filename="heavy-file.bin"',
        "Content-Length": str(chunk_size * chunks),
        "Cache-Control": "no-store",
        "X-Accel-Buffering": "no",
    }
    return Response(
        generate(),
        mimetype="application/octet-stream",
        headers=headers,
        direct_passthrough=True,
    )

@app.get("/")
def home():
    page = (ROOT / "site" / "index.html").read_text()
    page = "\n".join(l for l in page.splitlines() if "trap.example" not in l)
    bait = '<a href="/backups/" hidden rel="nofollow">backups</a>\n<!-- old copies: /backups/ -->\n'
    bait += f'<!-- TODO remove: GET /api/orders with Authorization: Bearer {CANARY} -->\n</body>'
    return page.replace("</body>", bait)

@app.get("/robots.txt")
def robots():
    return "User-agent: *\nDisallow: /backups/\n", {"Content-Type": "text/plain"}

@app.get("/backups/")
def refuse():
    if limited(request.remote_addr):
        abort(429)
    record("probe", 0)
    return f"<h1>403 Forbidden</h1><!-- dev note: listing moved to /backups/{token('root')}/ -->", 403

@app.get("/backups/<path:sub>")
def folders(sub):
    if limited(request.remote_addr):
        abort(429)
    parts = sub.strip("/").split("/")
    if len(parts) > MAX_DEPTH:
        abort(404)
    parent = "root"
    for part in parts:  # only paths we generated are valid
        valid = [token(parent)] if parent == "root" else [token(f"{parent}/{i}") for i in range(3)]
        if part not in valid:
            abort(404)
        parent = part if parent == "root" else f"{parent}/{part}"
    record("caught", len(parts))
    links = "".join(f'<li><a href="{token(f"{parent}/{i}")}/">archive-{i + 1}/</a></li>' for i in range(3))
    return f"<h1>Index of backups</h1><ul>{links}</ul>"

@app.get("/api/orders")
def canary():
    if limited(request.remote_addr):
        abort(429)
    given = request.headers.get("Authorization", "").encode()
    if hmac.compare_digest(given, f"Bearer {CANARY}".encode()):
        record("canary", 0)
    return {"error": "invalid key"}, 401

@app.get("/dashboard")
def dashboard():
    auth = request.authorization
    if not ADMIN or not auth or not hmac.compare_digest((auth.password or "").encode(), ADMIN.encode()):
        return "Login required", 401, {"WWW-Authenticate": 'Basic realm="trap"'}
    return render_template_string(
        "<h1>Trap events</h1><table border=1><tr><th>Time<th>IP<th>Stage<th>Depth<th>Agent</tr>"
        "{% for e in events %}<tr><td>{{e.time}}<td>{{e.ip}}<td>{{e.stage}}<td>{{e.depth}}<td>{{e.agent}}</tr>{% endfor %}</table>",
        events=list(events))

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000)
