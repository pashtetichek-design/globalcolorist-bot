import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.types import BotCommand, MenuButtonWebApp, WebAppInfo
from aiohttp import web

from . import config
from .ai import Assistant
from .db import DB
from .handlers import router
from .site import Site
from .texts import T
from .web import make_app


async def setup_profile(bot: Bot):
    """Menu button, commands and descriptions, so nothing has to be set by hand in BotFather."""
    await bot.set_chat_menu_button(menu_button=MenuButtonWebApp(text=T["ru"]["menu"], web_app=WebAppInfo(url=config.PUBLIC_URL + "/")))
    for lang, t in T.items():
        cmds = [BotCommand(command="start", description=t["c_start"]), BotCommand(command="lang", description=t["c_lang"])]
        for code in ([lang, None] if lang == "ru" else [lang]):
            await bot.set_my_commands(cmds, language_code=code)
            await bot.set_my_short_description(t["about"], language_code=code)
            await bot.set_my_description(t["about"], language_code=code)


async def main():
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    db = await DB().open()
    if len(sys.argv) == 3 and sys.argv[1] == "import-old":
        print("imported users:", await db.import_old(sys.argv[2]))
        await db.close()
        return
    bot = Bot(config.BOT_TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
    site = Site()
    ai = Assistant(db, site)
    runner = web.AppRunner(make_app(bot, db, site, ai), access_log=None)
    await runner.setup()
    await web.TCPSite(runner, "127.0.0.1", config.PORT).start()
    sync = asyncio.create_task(site.run())
    try:
        await setup_profile(bot)
    except Exception as e:  # cosmetic: the bot must still answer people
        logging.warning("profile: %s", e)
    dp = Dispatcher(db=db, ai=ai, site=site)
    dp.include_router(router)
    try:
        await dp.start_polling(bot)
    finally:
        sync.cancel()
        await runner.cleanup()
        await db.close()


logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
asyncio.run(main())
