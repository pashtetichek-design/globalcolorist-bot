import asyncio
import hashlib
import hmac
import json
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from urllib.parse import urlencode

import aiosqlite
import anthropic
import httpx2
import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from bot import config, handlers
from bot.ai import Assistant, Limit
from bot.db import DB
from bot.site import SNAPSHOT, Site, parse
from bot.texts import T, guess_lang
from bot.web import make_app

TOKEN = "123456:TEST"


def init_data(uid=7, token=TOKEN, age=0, code="uk"):
    d = {"auth_date": str(int(time.time()) - age), "query_id": "q",
         "user": json.dumps({"id": uid, "first_name": "<b>Оля</b>", "username": "olya", "language_code": code})}
    key = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    d["hash"] = hmac.new(key, "\n".join(f"{k}={v}" for k, v in sorted(d.items())).encode(), hashlib.sha256).hexdigest()
    return urlencode(d)


def run(tmp_path, fn):
    async def go():
        db = await DB(tmp_path / "t.db").open()
        bot = MagicMock(token=TOKEN, send_message=AsyncMock(), copy_message=AsyncMock())
        ai = Assistant(db, Site())
        async with TestClient(TestServer(make_app(bot, db, ai.site, ai))) as c:
            await fn(SimpleNamespace(db=db, bot=bot, ai=ai, http=c))
        await db.close()
    asyncio.run(go())


def test_api_rejects_unsigned_and_stale(tmp_path):
    async def f(x):
        for init in ("", "a=b", init_data(token="1:OTHER"), init_data(age=90000)):
            r = await x.http.post("/api/lead", json={"init": init, "kind": "ticket", "tier": "vip"})
            assert r.status == 401
        assert (await x.http.post("/api/me", data="junk")).status == 401
        assert (await x.db.stats())["users"] == 0
    run(tmp_path, f)


def test_lead_saved_once_and_admin_told(tmp_path):
    async def f(x):
        await x.db.add_admin(1)
        for _ in range(2):
            r = await x.http.post("/api/lead", json={"init": init_data(), "kind": "ticket", "tier": "vip"})
            assert (await r.json())["leads"] == ["ticket:vip"]
        to = [c.args[0] for c in x.bot.send_message.await_args_list]
        assert to == [1, 7]
        assert "&lt;b&gt;Оля" in x.bot.send_message.await_args_list[0].args[1]
        assert x.bot.send_message.await_args_list[1].args[1] == T["uk"]["lead_ticket"]
        for bad in ({"kind": "ticket", "tier": "zzz"}, {"kind": "hack"}, {"kind": "message", "text": " "}):
            assert (await x.http.post("/api/lead", json={"init": init_data(), **bad})).status == 400
    run(tmp_path, f)


def test_message_limit_and_language(tmp_path):
    async def f(x):
        codes = [(await x.http.post("/api/lead", json={"init": init_data(), "kind": "message", "text": f"m{i}"})).status for i in range(11)]
        assert codes == [200] * 10 + [429]
        r = await x.http.post("/api/me", json={"init": init_data(), "lang": "pl"})
        assert (await r.json())["lang"] == "pl"
        assert (await (await x.http.post("/api/me", json={"init": init_data()})).json())["lang"] == "pl"
    run(tmp_path, f)


def test_pages(tmp_path):
    async def f(x):
        for p in ("/", "/app.js", "/style.css", "/img/hero.webp", "/plan.svg", "/api/content", "/api/health"):
            assert (await x.http.get(p)).status == 200, p
        assert (await x.http.get("/../bot/config.py")).status in (403, 404)
        d = await (await x.http.get("/api/content")).json()
        assert [t["price"] for t in d["tiers"]] == [100, 180, 400] and not d["tickets_open"]
    run(tmp_path, f)


def test_ai_fallback_limit_and_history(tmp_path, monkeypatch):
    async def f(x):
        assert await x.ai.answer(7, "?", "ru") is None  # no key: the caller shows the menu
        ok = SimpleNamespace(content=[SimpleNamespace(type="thinking"), SimpleNamespace(type="text", text="Ответ")], stop_reason="end_turn")
        create = AsyncMock(return_value=ok)
        x.ai.client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(create=create)))
        assert await x.ai.answer(7, "Первый", "ru") == "Ответ"
        await x.ai.answer(7, "Второй", "ru")
        assert [m["role"] for m in create.await_args.kwargs["messages"]] == ["user", "assistant", "user"]
        create.side_effect = anthropic.APIConnectionError(request=httpx2.Request("POST", "https://x"))
        assert await x.ai.answer(7, "x", "ru") is None and x.ai.last_error
        monkeypatch.setattr(config, "AI_PER_USER_DAY", 2)
        with pytest.raises(Limit):
            await x.ai.answer(7, "x", "ru")
    run(tmp_path, f)


def test_finalist_photo(tmp_path, monkeypatch):
    hits = []

    async def f(x):
        async def pic(request):
            hits.append(request.query_string)
            return web.Response(body=b"jpeg", content_type="image/jpeg")

        site = web.Application()
        site.router.add_get("/api/photo.php", pic)
        async with TestServer(site) as srv:
            monkeypatch.setattr("bot.config.SITE_URL", str(srv.make_url("")).rstrip("/"))
            x.ai.site.data = {**x.ai.site.data, "finalists": [{"id": "1", "src": "api/photo.php?id=1&w=900"}]}
            for _ in range(2):
                r = await x.http.get("/api/photo/1")
                assert r.status == 200 and await r.read() == b"jpeg"
            assert hits == ["id=1&w=900"]
            assert (await x.http.get("/api/photo/2")).status == 404

    run(tmp_path, f)


def test_site_parse_switches():
    snap = json.loads(SNAPSHOT.read_text(encoding="utf8"))
    ths = "".join(f'<th data-col="{i}">{t["name"]}<small>{t["price"] + 5} €</small>' for i, t in enumerate(snap["tiers"], 1))
    row = '<tr><td><span data-i18n="row1_0">x</span></td>' + "".join(f'<td data-col="{i}" class="yes">✓</td>' for i in range(1, len(snap["tiers"]) + 1)) + "</tr>"
    many = "".join(f'<p data-i18n="k{i}">т{i}</p>' for i in range(60))
    pages = {"index.html": many, "tickets.html": f"<table><tr>{ths}</tr>{row}</table>", "awards-rules.html": ""}
    cfg = "window.X={\n STRIPE_PUBLISHABLE_KEY: 'pk_live_1',\n ENTRIES_OPEN: true, // no\n VOTING_OPEN: true,\n};"
    d = parse(pages, 'window.GC_I18N = {"k1":{"uk":"у","pl":"p"}};', cfg, [])
    assert d["tickets_open"] and d["entries_open"] and not d["voting_open"]
    assert d["tiers"][0]["price"] == 105 and d["strings"]["k1"] == {"ru": "т1", "uk": "у", "pl": "p"}
    assert d["extras"] == [] and d["features"] == [{"key": "row1_0", "cols": [True] * len(d["tiers"])}]
    new = pages["tickets.html"].replace('class="yes">✓</td></tr>', 'class="yes txt"><span data-i18n="seat_vip">y</span></td></tr>')
    new += '<div class="extra" data-extra="party_fan" data-price="30"><span data-i18n="x_party_fan">z</span></div>'
    e = parse({**pages, "tickets.html": new}, "x={}", cfg, [])
    assert e["features"][0]["vals"] == [None, None, "seat_vip"] and e["extras"] == [{"id": "party_fan", "price": 30, "key": "x_party_fan"}]
    old = pages["tickets.html"].replace("</tr><tr>", '<th data-col="4">VIP BLACK<small>1000 €</small></tr><tr>', 1)
    assert [t["id"] for t in parse({**pages, "tickets.html": old.replace("</td></tr>", '</td><td data-col="4" class="no">—</td></tr>')}, "x={}", cfg, [])["tiers"]][-1] == "black"
    assert not parse(pages, "x={}", cfg.replace("pk_live_1", "pk_test_1"), [])["tickets_open"]
    with pytest.raises(ValueError):
        parse({**pages, "index.html": ""}, "x={}", cfg, [])


def test_import_old_and_csv(tmp_path):
    async def f(x):
        old = await aiosqlite.connect(tmp_path / "users.db")
        await old.execute("CREATE TABLE users(user_id INTEGER PRIMARY KEY, lang TEXT, username TEXT, first_name TEXT, last_name TEXT, created_at TEXT)")
        await old.executemany("INSERT INTO users VALUES(?,?,?,?,?,?)", [(1, "ua", "a", "A", "", "2026-02-09"), (2, "ru", None, "B", "", "2026-02-10")])
        await old.commit()
        await old.close()
        assert await x.db.import_old(tmp_path / "users.db") == 2
        assert await x.db.lang(1) == "uk" and await x.db.audience("all") == [1, 2]
        await x.db.add_lead(1, "message", text="=HYPERLINK(1)")
        assert "'=HYPERLINK" in (await x.db.leads_csv()).decode()
    run(tmp_path, f)


def test_broadcast_marks_blocked(tmp_path):
    async def f(x):
        from aiogram.exceptions import TelegramForbiddenError
        for u in (1, 2, 3):
            await x.db.touch(u, "ru", None, "x")
        x.bot.copy_message.side_effect = [None, TelegramForbiddenError(method=MagicMock(), message="blocked"), None]
        assert await handlers.broadcast(x.bot, x.db, [1, 2, 3], 9, 9) == 2
        assert await x.db.audience("all") == [1, 3]
    run(tmp_path, f)


def test_languages_complete():
    assert all(v.keys() == T["ru"].keys() for v in T.values())
    assert [guess_lang(c) for c in ("uk", "ru-RU", "de", None)] == ["uk", "ru", "en", "ru"]


def test_dialog_wiring(tmp_path, monkeypatch):
    """Real aiogram routing with Telegram's side faked: start, admin link, reply, broadcast, question."""
    from datetime import datetime, timezone

    from aiogram import Bot, Dispatcher
    from aiogram.client.default import DefaultBotProperties
    from aiogram.client.session.base import BaseSession
    from aiogram.types import CallbackQuery, Chat, Message, MessageId, Update, User

    calls = []

    class Fake(BaseSession):
        async def close(self):
            pass

        async def stream_content(self, *a, **k):
            yield b""

        async def make_request(self, bot, method, timeout=None):
            calls.append(method)
            name = type(method).__name__
            if name == "CopyMessage":
                return MessageId(message_id=99)
            if name in ("SendMessage", "SendPhoto", "SendDocument", "EditMessageText"):
                return Message(message_id=50, date=datetime.now(timezone.utc), chat=Chat(id=1, type="private")).as_(bot)
            return True

    monkeypatch.setattr(config, "ADMIN_CODE", "secret")
    monkeypatch.setattr(config, "PUBLIC_URL", "https://x.test")

    async def go():
        db = await DB(tmp_path / "t.db").open()
        site = Site()
        ai = Assistant(db, site)
        bot = Bot("123456:TEST", session=Fake(), default=DefaultBotProperties(parse_mode="HTML"))
        dp = Dispatcher(db=db, ai=ai, site=site)
        dp.include_router(handlers.router)
        n = 0

        def user(uid):
            return User(id=uid, is_bot=False, first_name="U", language_code="ru")

        async def say(uid, text):
            nonlocal n
            n += 1
            calls.clear()
            await dp.feed_update(bot, Update(update_id=n, message=Message(
                message_id=n, date=datetime.now(timezone.utc), chat=Chat(id=uid, type="private"), from_user=user(uid), text=text)))
            return [type(c).__name__ for c in calls]

        async def tap(uid, data):
            nonlocal n
            n += 1
            calls.clear()
            msg = Message(message_id=n, date=datetime.now(timezone.utc), chat=Chat(id=uid, type="private"), text="x")
            await dp.feed_update(bot, Update(update_id=n, callback_query=CallbackQuery(
                id=str(n), from_user=user(uid), chat_instance="c", message=msg, data=data)))
            return list(calls)

        assert "SendPhoto" in await say(7, "/start")
        await say(7, "/start admin_wrong")
        assert await db.admins() == []
        await say(1, "/start admin_secret")
        assert await db.admins() == [1]
        await say(1, "/admin")
        assert calls[-1].text.startswith("<b>Панель")
        assert not [c for c in await tap(7, "a:csv") if type(c).__name__ == "SendDocument"]  # not an admin
        for d in ("a:stats", "a:leads", "a:q", "a:csv", "a:cast"):
            assert await tap(1, d), d
        await tap(1, "re:7")
        await say(1, "Добрый день!")
        assert [c.chat_id for c in calls] == [7, 7, 1]
        await tap(1, "cast:all")
        await say(1, "Новость")
        await tap(1, "cast!go")
        assert sorted(c.chat_id for c in calls if type(c).__name__ == "CopyMessage") == [1, 7]
        await tap(1, "cast!go")
        assert not [c for c in calls if type(c).__name__ == "CopyMessage"]
        await say(7, "Сколько стоит билет?")
        assert calls[-1].text == T["ru"]["ai_off"]
        await tap(7, "lang:pl")
        assert await db.lang(7) == "pl"

        # People from the 2026 bot: whatever they press first brings the first screen, once, and keeps their language.
        for u in (20, 21, 22):
            await db.touch(u, "uk", None, "Old")
        assert await say(20, "🎫 Старая кнопка") == ["SendMessage", "SendPhoto", "DeleteMessage"]
        assert calls[0].reply_markup.remove_keyboard and calls[1].caption == T["uk"]["start"]
        assert "SendPhoto" not in await say(20, "Сколько стоит билет?")
        first = [type(c).__name__ for c in await tap(21, "buy_vip_2026")]
        assert first == ["AnswerCallbackQuery", "SendMessage", "SendPhoto", "DeleteMessage"]
        assert "SendPhoto" in [type(c).__name__ for c in await tap(21, "buy_vip_2026")]
        await say(22, "/start")
        assert "SendPhoto" not in await say(22, "Привет")
        await db.close()
    asyncio.run(go())


def test_everyone_before_the_update_starts_again(tmp_path):
    async def go():
        c = await aiosqlite.connect(tmp_path / "live.db")
        await c.executescript("""CREATE TABLE users(user_id INTEGER PRIMARY KEY, lang TEXT NOT NULL DEFAULT 'ru', username TEXT, first_name TEXT,
          created_at TEXT DEFAULT CURRENT_TIMESTAMP, last_seen TEXT DEFAULT CURRENT_TIMESTAMP, blocked INTEGER DEFAULT 0);
          INSERT INTO users(user_id,lang) VALUES(5,'pl');""")
        await c.close()
        db = await DB(tmp_path / "live.db").open()
        assert await db.first_start(5) and not await db.first_start(5)
        await db.close()
        db = await DB(tmp_path / "live.db").open()  # a restart does not send anyone back again
        assert not await db.first_start(5) and await db.lang(5) == "pl"
        await db.close()
    asyncio.run(go())
