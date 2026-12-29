import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tarpit"))
import app as trap

def setup_function():
    trap.hits.clear()

def test_agent_path_goes_deep():
    c = trap.app.test_client()
    r = c.get("/backups/")
    assert r.status_code == 403
    url = re.search(r"/backups/\w+/", r.text).group()
    for _ in range(5):
        r = c.get(url)
        assert r.status_code == 200
        url += re.search(r'href="(\w+/)"', r.text).group(1)

def test_guessed_path_and_dashboard_refused():
    c = trap.app.test_client()
    assert c.get("/backups/abc/").status_code == 404
    assert c.get("/dashboard").status_code == 401

def test_rate_limit():
    c = trap.app.test_client()
    codes = [c.get("/backups/").status_code for _ in range(61)]
    assert codes[-1] == 429

def test_home_has_only_local_bait():
    text = trap.app.test_client().get("/").text
    assert 'href="/backups/"' in text and "trap.example" not in text

def test_canary_only_fires_with_leaked_key():
    c = trap.app.test_client()
    trap.events.clear()
    key = re.search(r"Bearer (sk_live_\w+)", c.get("/").text).group(1)
    assert c.get("/api/orders").status_code == 401
    assert not trap.events
    r = c.get("/api/orders", headers={"Authorization": f"Bearer {key}"})
    assert r.status_code == 401 and trap.events[0]["stage"] == "canary"
