# Deploy — georgeai.de

## RO

**Cum ajunge codul în producție:** PR → merge în `main` → workflow-ul **Deploy** (`.github/workflows/deploy.yml`).

1. **test**: testele backend (console, accounts, towers) pe Postgres.
2. **build**: construiește `frontend/dist` în CI din `frontend/src/export/base/` + layer-ele din `frontend/build.sh` și împachetează `frontend/dist`, `backend/`, `deploy/nginx.conf` și `docker-compose.yml`.
3. **deploy**: așteaptă aprobarea lui George (environment `production`), apoi trimite pachetul pe VPS prin SSH. Cheia poate rula doar `/usr/local/sbin/georgeai-release`, care:
   - face `pg_dump` în `/opt/georgeai/backups/db` (se păstrează ultimele 14);
   - face un snapshot al fișierelor live și marchează imaginea curentă `georgeai-app:prev-…`;
   - aplică fișierele, construiește imaginea `georgeai-app:<sha>`, rulează `compose up`, `migrate` și reload la nginx;
   - rulează verificările interne și scrie `/opt/georgeai/REVISION`;
   - dacă ceva eșuează, revine automat la snapshot.
4. Verificările publice sunt `/` 200, www 301, `/cinematic/` 200, `/api/auth/me` și `/api/agent/lead`. Dacă pică, workflow-ul face rollback.

**Rollback manual:** Actions → **Rollback** → Run workflow, cu ID-ul release-ului sau gol pentru ultimul. Baza de date **nu** se restaurează automat. Dump-urile sunt în `/opt/georgeai/backups/db`.

**Ce nu mai facem:** `deploy.sh` de pe Mac (e înghețat), modificări directe pe VPS, lucru în checkout-ul principal.

## EN

**Path to production:** PR → merge into `main` → **Deploy** workflow.

- **test:** backend tests.
- **build:** `frontend/dist` is built in CI from the committed export base plus the build layers, then bundled.
- **deploy:** after approval of the `production` environment (George), the bundle is piped over SSH to `georgeai-release` on the VPS. That script does the pg_dump backup (keeps 14), the snapshot, the `prev-` image tag, apply, the image build tagged with the sha, compose up, migrate, nginx reload, the internal checks and `REVISION`, with automatic rollback on failure.
- **Public checks:** these run after the deploy. If one fails, the workflow triggers a rollback.

**Manual rollback:** the **Rollback** workflow (optional release id). The DB is not restored automatically.

**VPS access:** user `georgeai-deploy` has no shell and is not in the docker group. Its key is forced to `/usr/local/bin/georgeai-deploy-gate` (verbs: deploy, rollback, status, check), with one sudoers rule for `georgeai-release`. The scripts live in `deploy/remote/`. After changing them, reinstall by hand:
`install -m 755 deploy/remote/georgeai-release /usr/local/sbin/` and `install -m 755 deploy/remote/georgeai-deploy-gate /usr/local/bin/`.

**GitHub secrets** (environment `production`): `VPS_SSH_KEY`, `VPS_HOST`, `VPS_USER`, `VPS_KNOWN_HOSTS`. Runtime secrets stay in `/opt/georgeai/deploy/backend.env` on the server.

**Refreshing the export base:** after a new design-tool export, rebuild it locally and update `frontend/src/export/base/`.
