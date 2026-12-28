#!/bin/bash
# Replaces the Claude API key on the server. A key that does not work is not saved.
set -euo pipefail
APP=${APP:-/opt/gc2027}
[ -w "$APP/.env" ] || { echo "Запустите от root."; exit 1; }
read -rsp "Вставьте ключ Claude API sk-ant-... и нажмите Enter (при вставке его не видно): " KEY; echo
KEY=$(grep -oE 'sk-ant-[A-Za-z0-9_-]+' <<<"$KEY" | head -1 || true)
[ -n "$KEY" ] || { echo "Это не ключ: он должен начинаться с sk-ant-. Ничего не изменено."; exit 1; }
echo "Проверяю ключ (символов: ${#KEY})..."
cd "$APP/app"
ANTHROPIC_API_KEY=$KEY "$APP/venv/bin/python" - <<'PY' || exit 1
import sys
import anthropic
from bot import config
try:
    anthropic.Anthropic(timeout=60).messages.create(
        model=config.CLAUDE_MODEL, max_tokens=200, output_config={"effort": "low"},
        messages=[{"role": "user", "content": "ok?"}])
except anthropic.AuthenticationError:
    sys.exit("Claude не принял этот ключ: он скопирован не целиком, удалён или отключён. Ничего не изменено.")
except anthropic.APIStatusError as e:
    sys.exit(f"Ключ верный, но Claude ответил ошибкой: {e.message}\nНичего не изменено.")
except anthropic.APIConnectionError:
    sys.exit("Нет связи с Claude API. Ничего не изменено, попробуйте ещё раз.")
PY
new=$(mktemp "$APP/.env.XXXXXX")  # created readable by its owner only
grep -v '^ANTHROPIC_API_KEY=' "$APP/.env" > "$new"
echo "ANTHROPIC_API_KEY=$KEY" >> "$new"
mv "$new" "$APP/.env"
systemctl restart gc2027
echo "ГОТОВО: ключ работает, AI в боте включён."
