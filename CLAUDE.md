# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

JustHireMeAlready is a personal job-application tracker: a FastAPI + SQLite backend with a vanilla HTML/CSS/JS frontend. It is also a vehicle for practising API security. UI text, identifiers, comments and commit messages are in Spanish; keep new code consistent with that.

## Commands

Requires Python 3.13+. From the repo root (Windows):

```powershell
python -m venv venv
.\venv\Scripts\activate
pip install -r backend/requirements.txt
cd backend
uvicorn app:app --reload
```

The app is served at `http://127.0.0.1:8000/` and Swagger UI at `/docs`. Uvicorn must be started from `backend/`: `app.py` does `import db` and mounts `../frontend` relative to the working directory.

Docker (the SQLite file persists in a volume at `/app/data`):

```powershell
docker build -t justhiremealready .
docker run -p 8000:8000 -v justhiremealready-data:/app/data justhiremealready
```

The VPS deployment uses `compose.yaml` (Tailscale-only, non-root UID `10642`); the guide is `docs/despliegue.md`. A volume created by an older root image must be `chown`ed to that UID.

There is no build step, linter or test suite. The `test_*` functions in `backend/db.py` are manual scratch helpers, and `python db.py` inserts sample rows into whatever database `DB_PATH` points to.

## Architecture

- `backend/db.py` is the only place with SQL. Each function opens and closes its own connection, and queries are always parameterized. The database path comes from `DB_PATH`, defaulting to `candidaturas.db` in the working directory.
- `backend/app.py` holds the Pydantic models and endpoints, and serves the frontend through a catch-all `StaticFiles` mount at `/`. New routes must be declared **above** that mount.
- The frontend is same-origin and calls the API with relative URLs. The CORS whitelist (`127.0.0.1:5500`) and the README's Live Server instructions predate this; opening the frontend through Live Server no longer reaches the API.

- `mcp_server/server.py` is a local MCP server (stdio). It calls the HTTP API (`JHMA_API_URL`, no default), never the database, so the app must be running. Its dependencies are in `mcp_server/requirements.txt`, outside the Docker image. Tests: `python -m unittest discover mcp_server`.

### Cross-file contracts

- `mcp_server/server.py` repeats the `estado` values (`Estado`), the column order (`COLUMNAS`) and the fields of `CandidaturaNueva`.
- **Rows are positional.** `get_all`/`get_by_id` use `SELECT *` and return tuples, so the API emits JSON arrays and `frontend/static/js/main.js` reads them by index (`c[1]` = estado, `c[3]` = empresa, ...). Changing column order or adding columns mid-table affects the frontend.
- **The set of `estado` values is duplicated** in `EstadoEnum` (`app.py`), the `CHECK` constraint (`db.py`), the `<select>` in `index.html`, the prompts in `main.js` and the badge classes in `style.css`.
- **There are no migrations.** `init_db` uses `CREATE TABLE IF NOT EXISTS`, so schema changes do not reach an existing database.
- `PUT /candidaturas/{id}` changes only the state; `PATCH` replaces every field. This is the reverse of the usual HTTP convention.

## Design intent

- Deletion is logical (`deleted = 1`), with `updated_at` maintained, to allow future sync between devices. UUIDs are generated server-side.
- Input is validated twice: Pydantic at the API and `CHECK` in the database.

## Current gaps

- `main.js` interpolates stored values into `innerHTML` (including the link `href`), so it is open to stored XSS. Free-text fields are only type-checked as `str` on the server.
- `get_by_id` also returns soft-deleted rows, and requests for unknown ids still succeed.
- `frontend/manifest.json` and `frontend/service-worker.js` are empty placeholders.
- The Dockerfile installs from `backend/requirements.txt`; the root `requirements.txt` is a duplicate. Both are UTF-16 encoded.

## Rules
- Never read or modify .db files; use made-up data.
- All SQL goes in db.py.
