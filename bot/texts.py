T = {
    "ru": {
        "start": "<b>GLOBAL COLORIST 2027</b>\n20 мая 2027, Варшава\n\nБилеты, дресс-код, место и фотоконкурс собраны в приложении. Или просто напишите мне вопрос.",
        "open": "✨ Открыть", "tickets": "🎫 Билеты", "dress": "👗 Что надеть", "venue": "📍 Где и когда", "awards": "📸 Фотоконкурс",
        "lang": "🌐 Язык", "menu": "Форум", "pick_lang": "Выберите язык", "lang_ok": "Готово, говорим по-русски.",
        "ai_off": "Сейчас не могу ответить сама, но всё главное есть в приложении.", "limit": "На сегодня вопросов достаточно. Продолжим завтра, а ответы на частые вопросы есть в приложении.",
        "text_only": "Я понимаю только текст. Напишите вопрос словами.", "phone_ok": "Спасибо! Передала номер организаторам.",
        "lead_ticket": "Записала вас. Напишу сюда, как только откроются продажи.", "lead_awards": "Записала вас. Напишу сюда, как только откроется приём работ.",
        "lead_msg": "Передала организаторам. Они ответят вам в Telegram.", "error": "Что-то пошло не так. Попробуйте ещё раз.",
        "from_org": "Ответ организаторов", "c_start": "Начать сначала", "c_lang": "Сменить язык", "about": "Билеты, дресс-код, место и фотоконкурс GLOBAL COLORIST 2027. Варшава, 20 мая 2027.",
    },
    "uk": {
        "start": "<b>GLOBAL COLORIST 2027</b>\n20 травня 2027, Варшава\n\nКвитки, дрес-код, місце й фотоконкурс зібрано в застосунку. Або просто напишіть мені запитання.",
        "open": "✨ Відкрити", "tickets": "🎫 Квитки", "dress": "👗 Що вдягти", "venue": "📍 Де й коли", "awards": "📸 Фотоконкурс",
        "lang": "🌐 Мова", "menu": "Форум", "pick_lang": "Оберіть мову", "lang_ok": "Готово, говоримо українською.",
        "ai_off": "Зараз не можу відповісти сама, але все головне є в застосунку.", "limit": "На сьогодні запитань достатньо. Продовжимо завтра, а відповіді на часті запитання є в застосунку.",
        "text_only": "Я розумію лише текст. Напишіть запитання словами.", "phone_ok": "Дякую! Передала номер організаторам.",
        "lead_ticket": "Записала вас. Напишу сюди, щойно відкриються продажі.", "lead_awards": "Записала вас. Напишу сюди, щойно відкриється прийом робіт.",
        "lead_msg": "Передала організаторам. Вони відповідять вам у Telegram.", "error": "Щось пішло не так. Спробуйте ще раз.",
        "from_org": "Відповідь організаторів", "c_start": "Почати спочатку", "c_lang": "Змінити мову", "about": "Квитки, дрес-код, місце й фотоконкурс GLOBAL COLORIST 2027. Варшава, 20 травня 2027.",
    },
    "en": {
        "start": "<b>GLOBAL COLORIST 2027</b>\n20 May 2027, Warsaw\n\nTickets, dress code, venue and the photo contest are all in the app. Or just send me a question.",
        "open": "✨ Open", "tickets": "🎫 Tickets", "dress": "👗 What to wear", "venue": "📍 Where and when", "awards": "📸 Photo contest",
        "lang": "🌐 Language", "menu": "Forum", "pick_lang": "Choose a language", "lang_ok": "Done, we’ll speak English.",
        "ai_off": "I can’t answer right now, but the essentials are in the app.", "limit": "That’s enough questions for today. Let’s continue tomorrow; common answers are in the app.",
        "text_only": "I only understand text. Please type your question.", "phone_ok": "Thank you! I passed your number to the organizers.",
        "lead_ticket": "You’re on the list. I’ll message you here when sales open.", "lead_awards": "You’re on the list. I’ll message you here when entries open.",
        "lead_msg": "Passed on to the organizers. They’ll reply to you in Telegram.", "error": "Something went wrong. Please try again.",
        "from_org": "Reply from the organizers", "c_start": "Start over", "c_lang": "Change language", "about": "Tickets, dress code, venue and photo contest of GLOBAL COLORIST 2027. Warsaw, 20 May 2027.",
    },
    "pl": {
        "start": "<b>GLOBAL COLORIST 2027</b>\n20 maja 2027, Warszawa\n\nBilety, dress code, miejsce i konkurs foto znajdziesz w aplikacji. Możesz też po prostu napisać pytanie.",
        "open": "✨ Otwórz", "tickets": "🎫 Bilety", "dress": "👗 W co się ubrać", "venue": "📍 Gdzie i kiedy", "awards": "📸 Konkurs foto",
        "lang": "🌐 Język", "menu": "Forum", "pick_lang": "Wybierz język", "lang_ok": "Gotowe, rozmawiamy po polsku.",
        "ai_off": "Teraz nie mogę odpowiedzieć, ale najważniejsze informacje są w aplikacji.", "limit": "Na dziś wystarczy pytań. Wróćmy do tego jutro, a częste odpowiedzi są w aplikacji.",
        "text_only": "Rozumiem tylko tekst. Napisz pytanie słowami.", "phone_ok": "Dziękuję! Numer przekazany organizatorom.",
        "lead_ticket": "Jesteś na liście. Napiszę tutaj, gdy ruszy sprzedaż.", "lead_awards": "Jesteś na liście. Napiszę tutaj, gdy ruszą zgłoszenia.",
        "lead_msg": "Przekazane organizatorom. Odpowiedzą Ci na Telegramie.", "error": "Coś poszło nie tak. Spróbuj ponownie.",
        "from_org": "Odpowiedź organizatorów", "c_start": "Zacznij od nowa", "c_lang": "Zmień język", "about": "Bilety, dress code, miejsce i konkurs foto GLOBAL COLORIST 2027. Warszawa, 20 maja 2027.",
    },
}
LANG_NAMES = {"ru": "Русский", "uk": "Українська", "en": "English", "pl": "Polski"}


def guess_lang(code):
    code = (code or "").split("-")[0].lower()
    return {"ru": "ru", "be": "ru", "kk": "ru", "uk": "uk", "pl": "pl"}.get(code, "en" if code else "ru")
