"""Rebuild bot/snapshot.json from a local copy of the site: python deploy/make_snapshot.py <site folder>"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import bot.site as site  # noqa: E402

root = Path(sys.argv[1])
read = lambda p: (root / p).read_text(encoding="utf8")
data = site.parse({p: read(p) for p in site.PAGES}, read("js/i18n.js"), read("js/config.js"), [])
site.SNAPSHOT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf8")
print(len(data["strings"]), "strings,", len(data["features"]), "rows,", [(t["name"], t["price"]) for t in data["tiers"]])
