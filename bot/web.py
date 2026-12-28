"""HTTP side: serves the mini app and its small API. Every write is tied to a Telegram-signed user."""
import json
import logging
import os
import time
from html import escape

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from aiogram.types import User
from aiogram.utils.web_app import safe_parse_webapp_init_data
from aiohttp import ClientError, web

from . import config
from .ai import Assistant, Limit
from .db import DB
from .handlers import KIND, TIERS, notify_admins, who
from .site import Site
from .texts import T, guess_lang

log = logging.getLogger("web")
DAY = 86400


class Api:
    def __init__(self, bot: Bot, db: DB, site: Site, ai: Assistant):
        self.bot, self.db, self.site, self.ai = bot, db, site, ai
        self.started = int(time.time())

    async def body(self, request):
        """Parsed JSON body and the verified user; 401 when Telegram's signature does not match."""
        try:
            data = await request.json()
            init = safe_parse_webapp_init_data(self.bot.token, data["init"])
        except (ValueError, KeyError, TypeError):
            raise web.HTTPUnauthorized()
        if init.user is None or time.time() - init.auth_date.timestamp() > DAY:
            raise web.HTTPUnauthorized()
        u = init.user
        await self.db.touch(u.id, guess_lang(u.language_code), u.username, u.first_name)
        return data, User(id=u.id, is_bot=False, first_name=u.first_name, username=u.username)

    async def content(self, request):
        return web.json_response(self.site.public(), headers={"Cache-Control": "no-cache"},
                                 dumps=lambda d: json.dumps(d, ensure_ascii=False))

    async def me(self, request):
        data, u = await self.body(request)
        if data.get("lang") in config.LANGS:
            await self.db.set_lang(u.id, data["lang"])
        return web.json_response({"lang": await self.db.lang(u.id), "leads": await self.db.my_leads(u.id)})

    async def lead(self, request):
        data, u = await self.body(request)
        kind, tier = data.get("kind"), data.get("tier") or ""
        text = str(data.get("text") or "").strip()[:1500]
        if kind not in ("ticket", "awards", "message") or (tier and tier not in TIERS) or (kind == "message" and not text):
            raise web.HTTPBadRequest()
        if kind == "message" and await self.db.messages_today(u.id) >= 10:
            raise web.HTTPTooManyRequests()
        if await self.db.add_lead(u.id, kind, tier, text):
            t = T[await self.db.lang(u.id)]
            await notify_admins(self.bot, self.db, f"<b>{KIND[kind]}</b> {TIERS.get(tier, '')}\n{who(u)}" + (f"\n\n{escape(text)}" if text else ""),
                                reply_to=u.id if kind == "message" else None)
            try:
                await self.bot.send_message(u.id, t["lead_msg" if kind == "message" else "lead_" + kind])
            except TelegramAPIError as e:  # the person has not pressed Start; the lead itself is saved
                log.info("confirm %s: %s", u.id, e)
        return web.json_response({"leads": await self.db.my_leads(u.id)})

    async def ask(self, request):
        data, u = await self.body(request)
        q = str(data.get("q") or "").strip()
        if not q:
            raise web.HTTPBadRequest()
        lang = await self.db.lang(u.id)
        try:
            text = await self.ai.answer(u.id, q, lang)
        except Limit:
            text = T[lang]["limit"]
        return web.json_response({"a": text or T[lang]["ai_off"]})

    async def photo(self, request):
        try:
            jpeg = await self.site.photo(request.match_info["id"])
        except (ClientError, TimeoutError, ValueError) as e:
            log.warning("photo: %s", e)
            raise web.HTTPBadGateway()
        if jpeg is None:
            raise web.HTTPNotFound()
        return web.Response(body=jpeg, content_type="image/jpeg", headers={"Cache-Control": "public, max-age=3600"})

    async def health(self, request):
        return web.json_response({"ok": True, "version": os.getenv("APP_VERSION", "dev"), "started": self.started,
                                  "site": self.site.error or self.site.synced_at or "pending", "ai": self.ai.last_error or "ok"})


@web.middleware
async def headers(request, handler):
    try:
        r = await handler(request)
    except web.HTTPException as e:
        e.headers["X-Content-Type-Options"] = "nosniff"
        raise
    r.headers["X-Content-Type-Options"] = "nosniff"
    if request.path.startswith(("/img/", "/fonts/")):
        r.headers["Cache-Control"] = "public, max-age=604800"
    elif not request.path.startswith("/api/"):
        r.headers["Cache-Control"] = "no-cache"
    return r


def make_app(bot, db, site, ai):
    api = Api(bot, db, site, ai)
    app = web.Application(middlewares=[headers], client_max_size=64 * 1024)

    async def index(request):
        return web.FileResponse(config.WEBAPP_DIR / "index.html")

    app.router.add_get("/", index)
    app.router.add_get("/api/content", api.content)
    app.router.add_get("/api/health", api.health)
    app.router.add_get(r"/api/photo/{id:\d+}", api.photo)
    app.router.add_post("/api/me", api.me)
    app.router.add_post("/api/lead", api.lead)
    app.router.add_post("/api/ask", api.ask)
    app.router.add_static("/", config.WEBAPP_DIR)
    return app
