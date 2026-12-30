"""Keeps the bot in step with the site: texts, prices, sales/contest status and finalists come from there."""
import asyncio
import html
import json
import logging
import re
import time
from datetime import date

import aiohttp

from . import config

log = logging.getLogger("site")
SNAPSHOT = config.ROOT / "bot" / "snapshot.json"
FORUM_DAY = date(2027, 5, 20)
TIER_IDS = {"FAN ZONE": "fan", "BUSINESS": "business", "VIP": "vip", "VIP BLACK": "black"}
TIER_DESC = {"fan": "t_fan", "business": "t_bus", "vip": "t_vip", "black": "t_blk"}
PAGES = ("index.html", "tickets.html", "awards-rules.html")


def _text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def _strings(pages, i18n):
    """Site key -> {ru, uk, en, pl}. Russian is the text in the HTML, the rest is in js/i18n.js."""
    out = {}
    for page in pages.values():
        for m in re.finditer(r'<(\w+)[^>]*?\sdata-i18n="([^"]+)"[^>]*>(.*?)</\1>', page, re.S):
            key, ru = m[2], _text(m[3])
            if ru and key not in out:
                out[key] = {"ru": ru, **{l: _text(v) for l, v in i18n.get(key, {}).items() if l in config.LANGS}}
    return out


def _tiers(tickets):
    """Whatever tiers the table has, in its order; an unknown name stops the sync so the last good copy stays."""
    out = []
    for name, price in re.findall(r'<th data-col="\d"[^>]*>([^<]+)<small>\s*([\d\s]+)', tickets):
        tid = TIER_IDS[html.unescape(name).strip()]
        out.append({"id": tid, "name": html.unescape(name).strip(), "price": int(re.sub(r"\s", "", price)), "desc": TIER_DESC[tid]})
    return out


def _features(tickets, n):
    """Rows of the table. A cell is yes, no, or a text of its own ("Dance floor"), kept in vals as a string key."""
    out = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", tickets, re.S):
        key = re.search(r'data-i18n="([^"]+)"', row)
        cells = re.findall(r'<td data-col="\d" class="(yes|no)[^"]*">(.*?)</td>', row, re.S)
        if key and n and len(cells) == n:
            vals = [(re.search(r'data-i18n="([^"]+)"', c) or [None, None])[1] for _, c in cells]
            out.append({"key": key[1], "cols": [y == "yes" for y, _ in cells], **({"vals": vals} if any(vals) else {})})
        elif key and "colspan" in row:
            out.append({"key": key[1], "group": True})
    return out


def _extras(tickets):
    """Party entry sold next to the tiers: on its own and as an add-on to FAN ZONE."""
    return [{"id": i, "price": int(p), "key": k} for i, p, k in re.findall(
        r'data-extra="(party|party_fan)" data-price="(\d+)"[^>]*>\s*<span data-i18n="([^"]+)"', tickets)]


def _flag(cfg, name):
    return bool(re.search(rf"^\s*{name}\s*:\s*true", cfg, re.M))


def parse(pages, i18n_js, config_js, finalists):
    i18n = json.loads(i18n_js[i18n_js.index("{"):i18n_js.rindex("}") + 1])
    tiers = _tiers(pages["tickets.html"])
    data = {
        "strings": _strings(pages, i18n),
        "tiers": tiers,
        "features": _features(pages["tickets.html"], len(tiers)),
        "extras": _extras(pages["tickets.html"]),
        # Sales are open once the site has a Stripe key; before that its checkout page cannot take money.
        "tickets_open": bool(re.search(r"STRIPE_PUBLISHABLE_KEY\s*:\s*['\"]pk_live_", config_js)),
        "entries_open": _flag(config_js, "ENTRIES_OPEN"),
        "voting_open": _flag(config_js, "VOTING_OPEN") and bool(finalists),
        "finalists": [{"id": str(f["id"]), "cat": f["cat"], "num": int(f["num"]), "name": f.get("name", ""),
                       "country": f.get("country", ""), "src": f["src"]} for f in finalists],
    }
    if len(data["strings"]) < 50 or not tiers or not data["features"]:
        raise ValueError("site markup changed, keeping the last good copy")
    return data


class Site:
    def __init__(self):
        self.data = json.loads(SNAPSHOT.read_text(encoding="utf8"))
        self.synced_at = None
        self.error = ""
        self.photos = {}  # finalist id -> (time, jpeg)

    async def photo(self, fid):
        """A finalist's photo (the site only shows it on its own pages), None if they are not a finalist."""
        src = next((f["src"] for f in self.data["finalists"] if f["id"] == fid), None)
        if not src:
            return None
        at, jpeg = self.photos.get(fid, (0, b""))
        if time.time() - at > 3600:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as s, s.get(f"{config.SITE_URL}/{src}") as r:
                r.raise_for_status()
                if not r.content_type.startswith("image/"):
                    raise ValueError(f"photo {fid}: {r.content_type}")
                jpeg = await r.read()
            self.photos[fid] = (time.time(), jpeg)
        return jpeg

    async def refresh(self):
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as s:
            async def get(path):
                async with s.get(f"{config.SITE_URL}/{path}") as r:
                    r.raise_for_status()
                    return await r.text(encoding="utf8")

            pages = dict(zip(PAGES, await asyncio.gather(*map(get, PAGES))))
            i18n, cfg = await asyncio.gather(get("js/i18n.js"), get("js/config.js"))
            try:
                finalists = json.loads(await get("api/finalists.php?names=1"))
            except (aiohttp.ClientError, ValueError) as e:  # contest DB down must not stop prices from syncing
                log.warning("finalists: %s", e)
                finalists = []
        self.data = parse(pages, i18n, cfg, finalists)

    async def run(self, every=300):
        from datetime import datetime, timezone
        while True:
            try:
                await self.refresh()
                self.synced_at, self.error = datetime.now(timezone.utc).isoformat(timespec="seconds"), ""
            except Exception as e:
                self.error = f"{type(e).__name__}: {e}"[:200]
                log.warning("sync failed: %s", self.error)
            await asyncio.sleep(every)

    def t(self, key, lang):
        s = self.data["strings"].get(key, {})
        return s.get(lang) or s.get("ru", "")

    def public(self):
        return {**self.data, "site": config.SITE_URL, "day": FORUM_DAY.isoformat()}

    def knowledge(self):
        """Facts for the AI, in Russian, built from the same data the mini app shows."""
        d, t = self.data, lambda k: self.t(k, "ru")
        skip = re.compile(r"^(nav_|back_|f_|h_cta|p\d_a|row|g\d|t_|tp_|buy|s_(name|reg|topic)|r_|x_|pl_|seat_|gift_|v_map|d_pal|ru_form|a_(rules|entry|vote))")
        lines = ["БИЛЕТЫ (EUR):"]
        for i, tier in enumerate(d["tiers"]):
            has = [t(f["key"]) + (f": {t(f['vals'][i])}" if f.get("vals") and f["vals"][i] else "")
                   for f in d["features"] if not f.get("group") and f["cols"][i]]
            lines.append(f"- {tier['name']}: {tier['price']} EUR. {t(tier['desc'])}. Входит: {'; '.join(has)}.")
        lines += [f"- {t(x['key'])}: {x['price']} EUR." for x in d["extras"]]
        lines += [f"- {t(k)}" for k in ("x_dress", "x_incl", "x_alc", "x_sp_d", "x_inst_d") if t(k)]
        lines += [
            "Продажа билетов: " + ("ОТКРЫТА, покупка в приложении бота, раздел «Билеты»." if d["tickets_open"]
                                   else "ЕЩЁ НЕ ОТКРЫТА. В приложении бота можно одним нажатием попросить сообщить о старте."),
            "Приём работ на фотоконкурс: " + ("открыт" if d["entries_open"] else "ещё закрыт") + ".",
            "Голосование зрителей: " + ("открыто" if d["voting_open"] else "закрыто") + ".",
            "Дата: четверг, 20 мая 2027 года, Варшава. Ожидается 300+ участников из 17+ стран.",
            "Площадка: KAIF Events, Kolejowa 39, 01-210 Warszawa (планируемая).",
            "", "ТЕКСТЫ САЙТА:"]
        lines += [f"- {v['ru']}" for k, v in d["strings"].items() if not skip.match(k)]
        return "\n".join(lines)
