#!/usr/bin/env bash
# Local dev server for the Django backend + GeorgeAI Console.
#
# Uses a LOCAL SQLite database (backend/db.sqlite3, gitignored) so local work can
# never touch the production PostgreSQL behind the ssh tunnel. To work against
# Postgres instead, run manage.py directly with DATABASE_URL from backend/.env.
#
#   ./dev.sh            # migrate + runserver on :8000
#   PORT=8010 ./dev.sh
set -euo pipefail
cd "$(dirname "$0")"

export DATABASE_URL="sqlite:///db.sqlite3"   # relative → backend/db.sqlite3
export DEBUG=True
export SECURE_SSL_REDIRECT=False
export SESSION_COOKIE_SECURE=False
export CSRF_COOKIE_SECURE=False

# The venv lives OUTSIDE iCloud Drive: iCloud evicts files and lazily re-downloads
# them, which makes an in-repo .venv hang for minutes on import. Create it with:
#   python3.12 -m venv ~/.venvs/georgeai_dev && ~/.venvs/georgeai_dev/bin/pip install -r requirements.txt
VENV="${GEORGEAI_VENV:-$HOME/.venvs/georgeai_dev}"
PY="$VENV/bin/python"
[ -x "$PY" ] || PY=.venv/bin/python

"$PY" manage.py migrate --noinput
if [ -d ../agent/module ]; then "$PY" manage.py import_turnuri ../agent/module; fi   # only adds what is missing
# The site with the avatar on every page: a preview copy seeded from frontend/dist.
if [ -d ../frontend/dist/cinematic ]; then
  export FRONTEND_DIR="${GEORGEAI_PREVIEW:-$HOME/.cache/georgeai-preview}"
  mkdir -p "$FRONTEND_DIR"
  rsync -a --delete ../frontend/dist/ "$FRONTEND_DIR/"
  rsync -a --delete ../frontend/src/pages/cinematic/assets/district/ "$FRONTEND_DIR/cinematic/assets/district/"
  cp ../frontend/src/pages/cinematic/*.js ../frontend/src/pages/cinematic/*.css "$FRONTEND_DIR/cinematic/"
  cp ../frontend/src/assets/avatar.js "$FRONTEND_DIR/" && cp -R ../frontend/src/assets/avatar "$FRONTEND_DIR/"
  "$PY" ../frontend/src/seo/inject_widget.py "$FRONTEND_DIR" >/dev/null
  T="$HOME/.georgeai-proba"          # a guide under test: only in this preview, never deployed
  if [ -f "$T/agent-de.mp4" ]; then
    cp "$T"/*.mp4 "$FRONTEND_DIR/cinematic/assets/district/"
    sed -i '' -e 's/\.mp4?v=2/.mp4?v=proba/' -e 's/agent-idle\.mp4?v=1/agent-idle.mp4?v=proba/' "$FRONTEND_DIR/cinematic/assets/district/district.js"
    sed -i '' 's/district\.js?v=[0-9a-z]*/district.js?v=proba/' "$FRONTEND_DIR/cinematic/de/index.html"
  fi
  echo "Site:  http://127.0.0.1:${PORT:-8000}/cinematic/de/"
  echo "Panou: http://127.0.0.1:${PORT:-8000}/admin/"
fi
exec "$PY" manage.py runserver "127.0.0.1:${PORT:-8000}"
