#!/bin/bash
# One-time setup of the GLOBAL COLORIST 2027 bot on Ubuntu/Debian. Safe to run again.
set -euo pipefail
REPO=https://github.com/pashtetichek-design/globalcolorist-bot
APP=/opt/gc2027; OLD=/opt/globalcolorist_bot; ENVF=$APP/.env
say() { printf '\n\033[1;36m%s\033[0m\n' "$*"; }
die() { printf '\n\033[1;31mСТОП: %s\033[0m\n' "$*"; exit 1; }
[ "$(id -u)" = 0 ] || die "Запустите от root: sudo bash $0"
exec 3</dev/tty || die "Нужен обычный терминал."

say "1/6 Проверяю сервер"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq git curl python3-venv >/dev/null
python3 -c 'import sys; sys.exit(sys.version_info < (3,10))' || die "Нужен Python 3.10+, здесь $(python3 -V)."
busy=$(ss -ltnpH '( sport = :80 or sport = :443 )' || true)
WEB=caddy
if echo "$busy" | grep -q nginx; then WEB=nginx
elif [ -n "$busy" ] && ! echo "$busy" | grep -q caddy; then die "Порты 80/443 заняты другой программой. Пришлите это Claude:
$busy"
elif echo "$busy" | grep -q caddy && ! grep -qs gc2027 /etc/caddy/Caddyfile; then die "Здесь уже работает Caddy с другими сайтами. Напишите об этом Claude."; fi

say "2/6 Скачиваю бота"
id gcbot >/dev/null 2>&1 || useradd --system --home $APP --shell /usr/sbin/nologin gcbot
mkdir -p $APP/data; chown gcbot:gcbot $APP $APP/data
cd $APP
[ -d app/.git ] || runuser -u gcbot -- env HOME=$APP git clone -q -b main $REPO app
runuser -u gcbot -- env HOME=$APP git -C app fetch -q origin main
runuser -u gcbot -- env HOME=$APP git -C app reset -q --hard origin/main
[ -d venv ] || runuser -u gcbot -- env HOME=$APP python3 -m venv venv
runuser -u gcbot -- env HOME=$APP venv/bin/pip install -q --disable-pip-version-check -r app/requirements.txt

say "3/6 Настройки"
get() { [ -f "$2" ] && sed -n "s/^$1=//p" "$2" | tail -1 | tr -d "\"' \r" || true; }
pick() { local v; v=$(get "$1" $ENVF); [ -n "$v" ] || v=$(get "$1" $OLD/.env); echo "$v"; }
BOT_TOKEN=$(pick BOT_TOKEN); ADMIN_ID=$(pick ADMIN_ID); KEY=$(get ANTHROPIC_API_KEY $ENVF)
[[ "$ADMIN_ID" =~ ^[0-9]+$ ]] || ADMIN_ID=
if [ -n "$BOT_TOKEN" ]; then echo "Токен бота взят из настроек на сервере."
else read -rsp "Токен бота из BotFather (при вставке его не видно): " BOT_TOKEN <&3; echo; fi
if [ -z "$KEY" ]; then read -rsp "Ключ Claude API sk-ant-... (не видно; Enter, если ключа пока нет): " KEY <&3; echo; fi
BOT_TOKEN=$(echo "$BOT_TOKEN" | tr -d ' \r'); KEY=$(echo "$KEY" | tr -d ' \r')
NAME=$(BOT_TOKEN="$BOT_TOKEN" python3 - <<'PY'
import json, os, urllib.request
try:
    print(json.load(urllib.request.urlopen(f"https://api.telegram.org/bot{os.environ['BOT_TOKEN']}/getMe", timeout=20))["result"]["username"])
except Exception:
    pass
PY
)
[ -n "$NAME" ] || die "Telegram не принял токен. Проверьте его в BotFather и запустите команду ещё раз."
IP=$(curl -4fsS https://api.ipify.org || curl -4fsS https://ifconfig.me)
DOMAIN=${DOMAIN:-$(get DOMAIN $ENVF)}; DOMAIN=${DOMAIN:-${IP//./-}.sslip.io}
CODE=$(get ADMIN_CODE $ENVF); CODE=${CODE:-$(head -c 12 /dev/urandom | od -An -tx1 | tr -d ' \n')}
( umask 077; cat > $ENVF <<EOF
BOT_TOKEN=$BOT_TOKEN
ANTHROPIC_API_KEY=$KEY
ADMIN_ID=$ADMIN_ID
ADMIN_CODE=$CODE
DOMAIN=$DOMAIN
PUBLIC_URL=https://$DOMAIN
DATA_DIR=$APP/data
EOF
)
echo "APP_VERSION=$(runuser -u gcbot -- env HOME=$APP git -C app rev-parse --short=7 HEAD)" > version.env

say "4/6 Адрес мини-сайта: https://$DOMAIN"
if ufw status 2>/dev/null | grep -q 'Status: active'; then ufw allow 80/tcp >/dev/null; ufw allow 443/tcp >/dev/null; fi
if [ $WEB = nginx ]; then
  apt-get install -y -qq certbot python3-certbot-nginx >/dev/null
  if [ ! -f /etc/nginx/conf.d/gc2027.conf ]; then
    cat > /etc/nginx/conf.d/gc2027.conf <<EOF
server {
  listen 80;
  server_name $DOMAIN;
  location / { proxy_pass http://127.0.0.1:8090; proxy_set_header Host \$host; proxy_read_timeout 90s; }
}
EOF
    nginx -t -q || { rm /etc/nginx/conf.d/gc2027.conf; die "nginx не принял настройки. Я их убрал, остальные сайты не тронуты."; }
    systemctl reload nginx
  fi
  certbot --nginx -n --agree-tos --register-unsafely-without-email --redirect -d "$DOMAIN"
else
  apt-get install -y -qq caddy >/dev/null || die "Не удалось поставить веб-сервер Caddy."
  [ -f /etc/caddy/Caddyfile ] && ! grep -q gc2027 /etc/caddy/Caddyfile && cp /etc/caddy/Caddyfile /etc/caddy/Caddyfile.before-gc2027
  printf '# gc2027\n%s {\n  encode gzip\n  reverse_proxy 127.0.0.1:8090\n}\n' "$DOMAIN" > /etc/caddy/Caddyfile
  systemctl enable -q caddy; systemctl restart caddy
fi

say "5/6 Запускаю нового бота вместо старого"
cat > /etc/systemd/system/gc2027.service <<EOF
[Unit]
Description=GLOBAL COLORIST 2027 bot
After=network-online.target
Wants=network-online.target
[Service]
User=gcbot
WorkingDirectory=$APP/app
EnvironmentFile=$ENVF
EnvironmentFile=$APP/version.env
Environment=PYTHONDONTWRITEBYTECODE=1
ExecStart=$APP/venv/bin/python -m bot
Restart=always
RestartSec=5
NoNewPrivileges=yes
ProtectSystem=strict
ReadWritePaths=$APP/data
ProtectHome=yes
PrivateTmp=yes
[Install]
WantedBy=multi-user.target
EOF
install -m 755 app/deploy/update.sh /usr/local/sbin/gc2027-update
cat > /etc/systemd/system/gc2027-update.service <<EOF
[Unit]
Description=Update GLOBAL COLORIST 2027 bot
[Service]
Type=oneshot
Environment=HOME=$APP
ExecStart=/usr/local/sbin/gc2027-update
EOF
cat > /etc/systemd/system/gc2027-update.timer <<EOF
[Timer]
OnBootSec=2min
OnUnitActiveSec=2min
[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload
# The old bot stays on disk; only one program may use the token at a time.
if systemctl cat globalcolorist_bot >/dev/null 2>&1; then systemctl disable -q --now globalcolorist_bot; fi
if [ -f $OLD/users.db ] && [ ! -f $APP/data/.imported ]; then
  install -o gcbot -g gcbot -m 600 $OLD/users.db $APP/data/old-users.db
  ( cd app && runuser -u gcbot -- env DATA_DIR=$APP/data ../venv/bin/python -m bot import-old $APP/data/old-users.db ) && touch $APP/data/.imported
fi
systemctl enable -q gc2027 gc2027-update.timer
systemctl restart gc2027 gc2027-update.timer

say "6/6 Проверяю"
ok=
for _ in $(seq 40); do sleep 3; if curl -fsS "https://$DOMAIN/api/health" 2>/dev/null; then ok=1; break; fi; done
echo
if [ -z "$ok" ]; then
  systemctl is-active gc2027 || journalctl -u gc2027 -n 20 --no-pager
  die "Бот не открылся по адресу https://$DOMAIN. Проверьте, что у хостинга открыты порты 80 и 443, и пришлите текст выше Claude.
Вернуть старого бота: systemctl disable --now gc2027; systemctl enable --now globalcolorist_bot"
fi
say "ГОТОВО. Напишите Claude этот адрес: https://$DOMAIN"
echo "Чтобы получать заявки, откройте в Telegram (ссылку никому не давайте):"
echo "https://t.me/$NAME?start=admin_$CODE"
