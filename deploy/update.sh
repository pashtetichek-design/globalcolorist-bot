#!/bin/bash
# Runs from a systemd timer: takes new commits from GitHub, restarts, and goes back if the new version does not start.
# Installed to /usr/local/sbin once, so a push to the repository never changes what runs as root.
set -euo pipefail
APP=/opt/gc2027
as() { runuser -u gcbot -- env HOME=$APP "$@"; }
exec 9>/run/gc2027-update.lock; flock -n 9 || exit 0
as git -C $APP/app fetch -q origin main
old=$(as git -C $APP/app rev-parse HEAD); new=$(as git -C $APP/app rev-parse origin/main)
[ "$old" = "$new" ] && exit 0
[ -f $APP/failed ] && [ "$(cat $APP/failed)" = "$new" ] && exit 0
apply() {
  as git -C $APP/app reset -q --hard "$1"
  as $APP/venv/bin/pip install -q --disable-pip-version-check -r $APP/app/requirements.txt || return 1
  echo "APP_VERSION=${1:0:7}" > $APP/version.env
  systemctl restart gc2027
  for _ in $(seq 20); do sleep 2; curl -fs localhost:8090/api/health | grep -q "${1:0:7}" && return 0; done
  return 1
}
if apply "$new"; then rm -f $APP/failed; echo "updated to $new"; else echo "$new" > $APP/failed; echo "$new failed, back to $old"; apply "$old"; fi
