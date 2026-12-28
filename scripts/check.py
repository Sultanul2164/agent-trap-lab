"""Check that every trap path in robots.txt is also in a hidden link and an HTML comment."""
import re, sys
from pathlib import Path

site = Path(__file__).resolve().parent.parent / "site"
html = (site / "index.html").read_text()
paths = re.findall(r"^Disallow:\s*(\S+)", (site / "robots.txt").read_text(), re.M)
links = [a for a in re.findall(r"<a [^>]*>", html) if " hidden" in a]
comments = re.findall(r"<!--.*?-->", html, re.S)

failed = not paths
for p in paths:
    ok = any(p + "?" in a for a in links) and any(p + "?" in c for c in comments)
    print("ok  " if ok else "FAIL", p)
    failed |= not ok
sys.exit(1 if failed else 0)
