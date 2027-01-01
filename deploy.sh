#!/usr/bin/env bash
# ---- FROZEN (2027-01-01): deploys go through GitHub Actions from main ----
# Production deploys: merge to main -> .github/workflows/deploy.yml (approve the
# "production" environment) -> /usr/local/sbin/georgeai-release on the VPS.
# Rollback: Actions -> "Rollback" workflow. See docs/DEPLOY.md.
# Running this from a working tree ships uncommitted files to production and has
# already overwritten live code once. Override only deliberately, by George.
if [ "${ALLOW_LOCAL_DEPLOY:-}" != "1" ]; then
  echo "deploy.sh is frozen: Deploys go through GitHub Actions from main (see docs/DEPLOY.md)." >&2
  echo "Set ALLOW_LOCAL_DEPLOY=1 only if George explicitly asked for a local deploy." >&2
  exit 1
fi
#
# deploy.sh — georgeai.de deployment pipeline (georgeai.dev is suspended; see config below)
#
# Takes an HTML export (.zip) from the design tool, unpacks it into ./frontend/dist,
# syncs the project to the VPS, brings up the nginx container behind Traefik,
# and verifies the site is live.
#
# Usage:
#   ./deploy.sh                       # use newest zip in ./frontend/src/export (or current ./frontend/dist if none)
#   ./deploy.sh frontend/src/export/georgeai.zip  # use a specific zip
#   ./deploy.sh --no-content          # redeploy current ./frontend/dist without unpacking a zip
#   ./deploy.sh --help
#
# Config via env (sensible defaults for this project):
#   GEORGEAI_SSH_HOST   ssh host/alias          (default: macbook-air)
#   GEORGEAI_REMOTE_DIR remote project dir       (default: /opt/georgeai)
#   GEORGEAI_HOMEPAGE   export file to serve as index.html (default: GeorgeAI.dc.html)
#
set -euo pipefail

# ---------------------------------------------------------------------------
# config
# ---------------------------------------------------------------------------
# georgeai.de is the production apex. georgeai.dev is suspended at Hostinger and
# parks in public DNS (dns-suspended.com sinkhole), so its Traefik routers are
# commented out in deploy/docker-compose.yml until the suspension is lifted.
# Only the apex serves content; www is a permanent redirect to it
# (deploy/docker-compose.yml, georgeai-de-www-redirect) — two hosts answering 200
# with identical bytes is a duplicate origin, so the check below expects the 301.
PROD_HOSTS=("georgeai.de")
PROD_REDIRECT_HOSTS=("www.georgeai.de")

if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ]; then
  sed -n '17,26p' "$0" | sed 's/^# \{0,1\}//'
  exit 0
fi

# ---------------------------------------------------------------------------
# 1-2. build ./frontend/dist (frontend/build.sh)
# ---------------------------------------------------------------------------
# Sourced, not executed: the remote half below needs SSH_HOST, REMOTE_DIR,
# PROJECT_DIR, SITE_DIR and the step/ok/warn/die helpers it defines.
source "$(dirname "${BASH_SOURCE[0]}")/frontend/build.sh" "$@"

# ---------------------------------------------------------------------------
# 3. sync project to the VPS
# ---------------------------------------------------------------------------
step "Syncing to VPS"
# The VPS sshd runs MaxStartups 10:30:100 and is under constant brute-force
# scanning, so its unauthenticated-connection queue is regularly full and sshd
# drops NEW connections at random — ours included. That is a dropped TCP
# session after accept, so ssh's own ConnectionAttempts (which only retries the
# connect) does not cover it; retry the whole invocation instead.
#
# Everything after this reuses the same connection when the ssh client is
# configured with ControlMaster (see the macmini block in ~/.ssh/config), so
# only this first one has to win the race.
ssh_attempts=5
for attempt in $(seq 1 "$ssh_attempts"); do
  if ssh -o BatchMode=yes -o ConnectTimeout=15 "$SSH_HOST" \
       "mkdir -p \"$REMOTE_DIR/frontend/dist\" \"$REMOTE_DIR/deploy\"" 2>/dev/null; then
    [ "$attempt" -gt 1 ] && ok "ssh connected on attempt $attempt"
    break
  fi
  [ "$attempt" -eq "$ssh_attempts" ] && die "cannot reach $SSH_HOST over ssh after $ssh_attempts attempts"
  warn "ssh dropped by the remote (MaxStartups) — retry $attempt/$ssh_attempts"
  sleep $((attempt * 3))
done

# The web root is public and nginx workers are unprivileged, so a 0600 file there
# is a 403. Normalise modes locally (rsync -a carries them over): macOS openrsync
# rejects or silently ignores --chmod.
chmod -R u=rwX,go=rX "$SITE_DIR"
rsync -az --delete -e ssh "$SITE_DIR"/ "$SSH_HOST:$REMOTE_DIR/frontend/dist/"
ok "frontend/dist/ synced"
# nginx.conf is bind-mounted into the container as a single file. rsync replaces
# it with a new inode, but the running container stays bound to the old one — so
# neither `nginx -s reload` nor plain `up -d` can ever pick up the change.
# Compare the local file against what the RUNNING CONTAINER actually serves (not
# the remote disk copy, which rsync may already have updated under a stale mount)
# and force-recreate in step 4 so the mount rebinds when they differ.
# `|| true`: container missing/stopped (e.g. first deploy) → treat as changed.
NGINX_CHANGED=0
CONTAINER_NGINX_SUM=$(ssh "$SSH_HOST" "docker exec georgeai-web cksum /etc/nginx/conf.d/default.conf 2>/dev/null" | awk '{print $1, $2}' || true)
LOCAL_NGINX_SUM=$(cksum "$PROJECT_DIR/deploy/nginx.conf" | awk '{print $1, $2}')
[ "$CONTAINER_NGINX_SUM" = "$LOCAL_NGINX_SUM" ] || NGINX_CHANGED=1

# compose runs from $REMOTE_DIR and references ./deploy/nginx.conf — sync only what
# it needs (avoids shipping a second, unused copy of docker-compose.yml under deploy/).
rsync -az -e ssh "$PROJECT_DIR/deploy/nginx.conf"         "$SSH_HOST:$REMOTE_DIR/deploy/nginx.conf"
rsync -az -e ssh "$PROJECT_DIR/deploy/docker-compose.yml" "$SSH_HOST:$REMOTE_DIR/docker-compose.yml"
ok "deploy config synced"

# The Django API is built on the VPS from this source. Excludes keep the local
# venv, caches and — critically — the dev backend/.env off the server; the
# production env lives at deploy/backend.env and is never in this repo.
rsync -az --delete -e ssh \
  --exclude '.venv/' --exclude '__pycache__/' --exclude '*.pyc' \
  --exclude '.env' --exclude '.dev-credentials' --exclude 'db.sqlite3' --exclude '.DS_Store' \
  --exclude 'logs/' --exclude 'staticfiles/' \
  "$PROJECT_DIR/backend/" "$SSH_HOST:$REMOTE_DIR/backend/"
ok "backend source synced"

# ---------------------------------------------------------------------------
# 4. bring up the container behind Traefik
# ---------------------------------------------------------------------------
step "Bringing up container"
# `up -d` recreates on any compose/label change and is a no-op otherwise; the
# bind-mounted ./frontend/dist directory is live the instant rsync finishes. The one
# blind spot is the single-file nginx.conf mount (see step 3): when that file
# changed we must force-recreate so the container rebinds to the new inode.
COMPOSE_FLAGS="--remove-orphans"
if [ "$NGINX_CHANGED" = 1 ]; then
  warn "nginx.conf changed — force-recreating container so the file mount rebinds"
  COMPOSE_FLAGS="$COMPOSE_FLAGS --force-recreate"
fi
ssh "$SSH_HOST" "cd \"$REMOTE_DIR\" && docker compose up -d --build $COMPOSE_FLAGS" \
  || die "docker compose failed on VPS"
ok "georgeai-web is up"

# Migrations run after the container is up but before the health checks gate
# the deploy, so a bad migration fails the run rather than surfacing later as
# 500s on /api/auth/*.
if ssh "$SSH_HOST" "cd \"$REMOTE_DIR\" && docker compose exec -T georgeai-app python manage.py migrate --noinput" >/dev/null 2>&1; then
  ok "migrations applied"
else
  die "migrate failed — inspect: ssh $SSH_HOST 'docker logs georgeai-app'"
fi

# ---------------------------------------------------------------------------
# 5. health checks
# ---------------------------------------------------------------------------
step "Verifying"
sleep 3
# internal check (container reachable on the docker network, independent of DNS).
# This is the real gate — fail the deploy if the container isn't serving.
if ssh "$SSH_HOST" "docker exec georgeai-web wget -qO- http://localhost/healthz 2>/dev/null" | grep -q ok; then
  ok "container healthy (internal /healthz)"
else
  die "internal health check failed — inspect: ssh $SSH_HOST 'docker logs georgeai-web'"
fi

# The API is the whole point of shipping Django — a 404 here means nginx is
# still answering /api/ with an HTML error page, which is the bug this
# replaced. Check the JSON shape, not just the status code.
if ssh "$SSH_HOST" "docker exec georgeai-web wget -qO- http://localhost/api/auth/me 2>/dev/null" | grep -q 'authenticated'; then
  ok "API healthy (/api/auth/me returns JSON)"
else
  die "API check failed — inspect: ssh $SSH_HOST 'docker logs georgeai-app'"
fi

DEPLOY_FAIL=0
check_url() {
  local url="$1" code
  # curl prints "000" on connect failure; capture it without a spurious extra echo
  # -L: the apex 301s to /cinematic/ (deploy/nginx.conf); the check follows it
  code="$(curl -sL -o /dev/null -w '%{http_code}' --max-time 12 "$url")" || code="000"
  if [ "$code" = "200" ]; then
    ok "$url → 200"
  elif [ "$code" = "000" ]; then
    warn "$url → no response yet (DNS not pointing to this VPS?)"
  else
    warn "$url → $code (reachable but not serving 200)"
    DEPLOY_FAIL=1
  fi
}
# www must permanently redirect to the apex, not serve 200 — a 200 here means the
# Traefik www router lost its redirect middleware and the duplicate origin is back.
check_redirect_to_apex() {
  local url="$1" code loc
  code="$(curl -s -o /dev/null -w '%{http_code}' --max-time 12 "$url")" || code="000"
  loc="$(curl -s -o /dev/null -w '%{redirect_url}' --max-time 12 "$url")" || loc=""
  case "$code" in
    301|308)
      case "$loc" in
        https://georgeai.de/*|https://georgeai.de) ok "$url → $code → $loc" ;;
        *) warn "$url → $code but to '$loc', expected the apex"; DEPLOY_FAIL=1 ;;
      esac
      ;;
    000) warn "$url → no response yet (DNS not pointing to this VPS?)" ;;
    200) warn "$url → 200 (expected a redirect to the apex — duplicate origin is back)"; DEPLOY_FAIL=1 ;;
    *)   warn "$url → $code (expected 301/308 to the apex)"; DEPLOY_FAIL=1 ;;
  esac
}

for h in "${PROD_HOSTS[@]}"; do check_url "https://$h"; done
for h in "${PROD_REDIRECT_HOSTS[@]}"; do check_redirect_to_apex "https://$h"; done

# ---------------------------------------------------------------------------
# done
# ---------------------------------------------------------------------------
step "Done"
[ "$DEPLOY_FAIL" -eq 0 ] || die "a host is reachable but returned a non-200 status — see above"
ok "Live:  https://georgeai.de"
printf "\n%sTip:%s drop a new export in ./frontend/src/export and re-run ./deploy.sh to publish.\n" "$C_BOLD" "$C_RST"
