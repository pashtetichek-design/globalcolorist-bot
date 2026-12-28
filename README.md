# GLOBAL COLORIST 2027: Telegram-бот и мини-сайт

Установка на сервер (один раз, от root):

    curl -fsSL https://raw.githubusercontent.com/pashtetichek-design/globalcolorist-bot/main/install.sh -o /tmp/gc.sh && bash /tmp/gc.sh

Дальше сервер каждые 2 минуты сам забирает новые версии из ветки `main`. Если новая версия не запускается, он возвращает прежнюю.

- `bot/`: бот (aiogram), ответы AI (Claude), связь с сайтом, API мини-сайта
- `webapp/`: мини-сайт
- `/admin` в боте: статистика, заявки, рассылка
- Тексты, цены, статус продаж и конкурса бот берёт с сайта (`SITE_URL`) каждые 5 минут. `bot/snapshot.json` нужен, если сайт недоступен.
- Секреты только на сервере, в `/opt/gc2027/.env`. В репозиторий их не добавлять.

Тесты: `pip install -r requirements.txt pytest && python -m pytest`

## Ключ Claude API

Заменить ключ на сервере (от root), новый ключ сразу проверяется: `bash /opt/gc2027/app/deploy/set-key.sh`
