import asyncio
import hmac
import logging
from html import escape

from aiogram import Bot, F, Router
from aiogram.enums import ChatAction, ChatType
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError, TelegramRetryAfter
from aiogram.filters import Command, CommandObject, CommandStart, Filter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (BufferedInputFile, CallbackQuery, FSInputFile, InlineKeyboardButton as Btn,
                           InlineKeyboardMarkup as Kb, Message, ReplyKeyboardRemove, WebAppInfo)

from . import config
from .ai import Assistant, Limit
from .db import DB
from .texts import LANG_NAMES, T, guess_lang

log = logging.getLogger("bot")
router = Router()
router.message.filter(F.chat.type == ChatType.PRIVATE)
KIND = {"ticket": "🎫 Билет", "awards": "📸 Фотоконкурс", "message": "✍️ Сообщение", "call": "📞 Телефон"}
TIERS = {"fan": "FAN ZONE", "business": "BUSINESS", "vip": "VIP", "black": "VIP BLACK",
         "party": "BEAUTY IN BLACK (50 €)", "party_fan": "BEAUTY IN BLACK + FAN ZONE (30 €)"}


class Cast(StatesGroup):
    writing = State()
    confirm = State()


class Reply(StatesGroup):
    writing = State()


class IsAdmin(Filter):
    async def __call__(self, event, db: DB):
        return event.from_user.id in await db.admins()


def app_btn(text, screen=""):
    return Btn(text=text, web_app=WebAppInfo(url=f"{config.PUBLIC_URL}/" + (f"?s={screen}" if screen else "")))


def main_kb(lang):
    t = T[lang]
    return Kb(inline_keyboard=[[app_btn(t["open"])], [app_btn(t["tickets"], "tickets"), app_btn(t["dress"], "dress")],
                               [app_btn(t["venue"], "venue"), app_btn(t["awards"], "awards")],
                               [Btn(text=t["lang"], callback_data="lang")]])


def lang_kb():
    b = [Btn(text=n, callback_data=f"lang:{c}") for c, n in LANG_NAMES.items()]
    return Kb(inline_keyboard=[b[:2], b[2:]])


async def ensure(user, db: DB):
    await db.touch(user.id, guess_lang(user.language_code), user.username, user.first_name)
    return await db.lang(user.id)


async def notify_admins(bot: Bot, db: DB, text, reply_to=None):
    kb = Kb(inline_keyboard=[[Btn(text="Ответить", callback_data=f"re:{reply_to}")]]) if reply_to else None
    for a in await db.admins():
        try:
            await bot.send_message(a, text, reply_markup=kb)
        except (TelegramForbiddenError, TelegramBadRequest) as e:
            log.warning("admin %s: %s", a, e)


def who(u):
    return f'<a href="tg://user?id={u.id}">{escape(u.first_name or "—")}</a>' + (f" @{u.username}" if u.username else "")


async def send_start(bot: Bot, chat, lang):
    await bot.send_photo(chat, FSInputFile(config.WEBAPP_DIR / "img" / "start.jpg"), caption=T[lang]["start"], reply_markup=main_kb(lang))


async def begin(bot: Bot, chat, lang):
    """The first screen. The 2026 bot left a keyboard at the bottom of people's chats; this takes it away."""
    tmp = await bot.send_message(chat, "✨", reply_markup=ReplyKeyboardRemove())
    await send_start(bot, chat, lang)
    try:
        await bot.delete_message(chat, tmp.message_id)
    except TelegramBadRequest:
        pass


@router.message.middleware()
@router.callback_query.middleware()
async def from_the_beginning(handler, event, data):
    """People who have not seen the first screen of this bot get it, whatever they wrote or pressed."""
    db, u = data["db"], event.from_user
    text = (event.text or "") if isinstance(event, Message) else ""
    working = u.id in await db.admins() and (isinstance(event, CallbackQuery) or text.startswith("/admin"))
    if text.startswith("/start") or working or await data["state"].get_state():  # a state: an organizer is mid-reply
        return await handler(event, data)
    lang = await ensure(u, db)
    if not await db.first_start(u.id):
        return await handler(event, data)
    if isinstance(event, CallbackQuery):
        await event.answer()
    await begin(data["bot"], u.id, lang)
    if isinstance(event, Message) and event.contact:  # a phone number sent from the old keyboard is not lost
        return await handler(event, data)


@router.message(CommandStart())
async def start(m: Message, command: CommandObject, db: DB, state: FSMContext, bot: Bot):
    await state.clear()
    lang = await ensure(m.from_user, db)
    arg = command.args or ""
    if arg.startswith("admin_") and config.ADMIN_CODE and hmac.compare_digest(arg[6:].encode(), config.ADMIN_CODE.encode()):
        await db.add_admin(m.from_user.id)
        await m.answer("Вы администратор. Заявки будут приходить сюда. Панель: /admin")
        return
    await db.first_start(m.from_user.id)
    await begin(bot, m.chat.id, lang)


@router.message(Command("lang"))
async def cmd_lang(m: Message, db: DB):
    await m.answer(T[await ensure(m.from_user, db)]["pick_lang"], reply_markup=lang_kb())


@router.callback_query(F.data == "lang")
async def cb_lang(c: CallbackQuery, db: DB, bot: Bot):
    await bot.send_message(c.from_user.id, T[await ensure(c.from_user, db)]["pick_lang"], reply_markup=lang_kb())
    await c.answer()


@router.callback_query(F.data.startswith("lang:"))
async def cb_set_lang(c: CallbackQuery, db: DB, bot: Bot):
    lang = c.data[5:]
    if lang in T:
        await ensure(c.from_user, db)
        await db.set_lang(c.from_user.id, lang)
        await c.answer(T[lang]["lang_ok"])
        await send_start(bot, c.from_user.id, lang)


@router.message(F.contact)
async def contact(m: Message, db: DB, bot: Bot):
    lang = await ensure(m.from_user, db)
    if m.contact.user_id != m.from_user.id:
        return
    await db.set_phone(m.from_user.id, m.contact.phone_number)
    await m.answer(T[lang]["phone_ok"], reply_markup=ReplyKeyboardRemove())
    await notify_admins(bot, db, f"📞 {who(m.from_user)}\n{escape(m.contact.phone_number)}")


# ---------- admin ----------
def admin_kb():
    return Kb(inline_keyboard=[
        [Btn(text="📊 Статистика", callback_data="a:stats"), Btn(text="📥 Заявки", callback_data="a:leads")],
        [Btn(text="❓ Что спрашивают", callback_data="a:q"), Btn(text="⬇️ Скачать заявки", callback_data="a:csv")],
        [Btn(text="✉️ Рассылка", callback_data="a:cast")]])


@router.message(Command("admin"), IsAdmin())
async def admin(m: Message, state: FSMContext):
    await state.clear()
    await m.answer("<b>Панель организатора</b>", reply_markup=admin_kb())


def lead_line(r):
    name = f'<a href="tg://user?id={r["user_id"]}">{escape(r["first_name"] or "—")}</a>' + (f' @{r["username"]}' if r["username"] else "")
    return " · ".join(filter(None, [KIND.get(r["kind"], r["kind"]) + (" " + TIERS.get(r["tier"], r["tier"]) if r["tier"] else ""),
                                    name, escape(r["phone"]), escape(r["text"][:200])]))


@router.callback_query(F.data == "a:stats", IsAdmin())
async def a_stats(c: CallbackQuery, db: DB, ai: Assistant, site):
    s = await db.stats()
    leads = "\n".join(f"{KIND.get(k, k)} {TIERS.get(t, t)}: {n}" for k, t, n in s["leads"]) or "пока нет"
    await c.message.answer(
        f"<b>Люди</b>\nВсего: {s['users']}\nСегодня заходили: {s['today']}\nНовых за неделю: {s['week']}\nЗаблокировали бота: {s['blocked']}\n\n"
        f"<b>Заявки</b>\n{leads}\n\n<b>Вопросов AI:</b> {s['questions']}\n\n"
        f"AI: {'⚠️ ' + escape(ai.last_error) if ai.last_error else 'работает'}\n"
        f"Связь с сайтом: {'⚠️ ' + escape(site.error) if site.error else 'работает'}")
    await c.answer()


@router.callback_query(F.data == "a:leads", IsAdmin())
async def a_leads(c: CallbackQuery, db: DB):
    await c.message.answer("<b>Последние заявки</b>\n\n" + ("\n\n".join(lead_line(r) for r in await db.leads()) or "Пока нет."))
    await c.answer()


@router.callback_query(F.data == "a:q", IsAdmin())
async def a_questions(c: CallbackQuery, db: DB):
    await c.message.answer("<b>Последние вопросы</b>\n\n" + ("\n".join("• " + escape(r["question"][:200]) for r in await db.questions()) or "Пока нет."))
    await c.answer()


@router.callback_query(F.data == "a:csv", IsAdmin())
async def a_csv(c: CallbackQuery, db: DB):
    await c.message.answer_document(BufferedInputFile(await db.leads_csv(), "leads.csv"))
    await c.answer()


@router.callback_query(F.data == "a:cast", IsAdmin())
async def a_cast(c: CallbackQuery, db: DB):
    rows = [("Всем", "all"), ("Ждут билеты", "tickets"), ("Ждут фотоконкурс", "awards")]
    await c.message.answer("Кому отправить?", reply_markup=Kb(inline_keyboard=[
        [Btn(text=f"{n} ({len(await db.audience(k))})", callback_data=f"cast:{k}")] for n, k in rows]))
    await c.answer()


@router.callback_query(F.data.in_({"cast:all", "cast:tickets", "cast:awards"}), IsAdmin())
async def cast_who(c: CallbackQuery, state: FSMContext):
    await state.set_state(Cast.writing)
    await state.update_data(who=c.data[5:])
    await c.message.answer("Пришлите сообщение: текст, фото или видео. Отмена: /admin")
    await c.answer()


@router.message(Cast.writing, IsAdmin())
async def cast_preview(m: Message, state: FSMContext, db: DB, bot: Bot):
    n = len(await db.audience((await state.get_data())["who"]))
    await state.update_data(msg=m.message_id)
    await state.set_state(Cast.confirm)
    await m.answer("Так увидят люди:")
    await bot.copy_message(m.chat.id, m.chat.id, m.message_id)
    await m.answer(f"Отправить? Получателей: {n}.", reply_markup=Kb(inline_keyboard=[
        [Btn(text=f"Отправить ({n})", callback_data="cast!go"), Btn(text="Отмена", callback_data="cast!no")]]))


@router.callback_query(F.data == "cast!no", IsAdmin())
async def cast_no(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await c.message.edit_text("Рассылка отменена.")


@router.callback_query(F.data == "cast!go", Cast.confirm, IsAdmin())
async def cast_go(c: CallbackQuery, state: FSMContext, db: DB, bot: Bot):
    d = await state.get_data()
    await state.clear()  # a second tap finds no state, so nothing is sent twice
    await c.answer()
    await c.message.edit_text("Отправляю…")
    ok = await broadcast(bot, db, await db.audience(d["who"]), c.message.chat.id, d["msg"])
    await c.message.answer(f"Готово. Доставлено: {ok}.")


async def broadcast(bot, db, users, chat, msg):
    ok = 0
    for u in users:
        for _ in range(2):
            try:
                await bot.copy_message(u, chat, msg)
                ok += 1
            except TelegramRetryAfter as e:
                await asyncio.sleep(e.retry_after + 1)
                continue
            except TelegramForbiddenError:
                await db.mark_blocked(u)
            except Exception as e:
                log.warning("broadcast %s: %s", u, e)
            break
        await asyncio.sleep(0.05)
    return ok


@router.callback_query(F.data.startswith("re:"), IsAdmin())
async def reply_start(c: CallbackQuery, state: FSMContext):
    await state.set_state(Reply.writing)
    await state.update_data(to=int(c.data[3:]))
    await c.message.reply("Напишите ответ, я передам его человеку. Отмена: /admin")
    await c.answer()


@router.message(Reply.writing, IsAdmin())
async def reply_send(m: Message, state: FSMContext, db: DB, bot: Bot):
    to = (await state.get_data())["to"]
    await state.clear()
    try:
        await bot.send_message(to, "<b>" + T[await db.lang(to) or "ru"]["from_org"] + "</b>")
        await bot.copy_message(to, m.chat.id, m.message_id)
        await m.answer("Ответ отправлен.")
    except (TelegramForbiddenError, TelegramBadRequest):
        await m.answer("Не доставлено: человек не запускал бота или заблокировал его.")


# ---------- questions ----------
@router.message(F.text)
async def ask(m: Message, db: DB, ai: Assistant, bot: Bot):
    lang = await ensure(m.from_user, db)
    t = T[lang]

    async def typing():
        while True:
            await bot.send_chat_action(m.chat.id, ChatAction.TYPING)
            await asyncio.sleep(4)

    task = asyncio.create_task(typing())
    try:
        text = await ai.answer(m.from_user.id, m.text, lang)
    except Limit:
        text = t["limit"]
    finally:
        task.cancel()
    await m.answer(escape(text or t["ai_off"]), reply_markup=Kb(inline_keyboard=[[app_btn(t["open"])]]))


@router.message()
async def other(m: Message, db: DB):
    lang = await ensure(m.from_user, db)
    await m.answer(T[lang]["text_only"], reply_markup=main_kb(lang))


@router.callback_query()
async def old_button(c: CallbackQuery, db: DB, bot: Bot):
    """Buttons under the 2026 bot's messages mean nothing here, so they lead to the first screen."""
    await c.answer()
    await begin(bot, c.from_user.id, await ensure(c.from_user, db))
