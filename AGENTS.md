# Repository Guidelines

## Project Structure & Module Organization
The Flask app follows an app-factory layout rooted in `app/`, where `main/` hosts the user-facing blueprints, `api/` holds JSON endpoints, and `models.py`, `extensions.py`, and `initial_data.py` keep persistence, service wiring, and seed logic isolated. Database migrations live in `migrations/`, reusable maintenance helpers (backup/restore and Docker entrypoint scripts) live under `scripts/`, while `run.py` is the FLASK_APP entry script and `config.py` centralizes environment-specific settings. Keep secrets in `.env` or `instance/` and never commit credentials checked into those folders.

## Build, Test & Development Commands
- `pip install -r requirements.txt`: install Flask, SQLAlchemy, Flask-Migrate, and mail dependencies into your active virtualenv.
- `FLASK_APP=run.py flask db upgrade`: apply Alembic migrations before running tests or booting the server.
- `FLASK_APP=run.py flask run`: start the dev server on `127.0.0.1:5000` with auto-seeding of roles, admin user, and Advent days.
- `pytest`: execute the suite in `tests/`, which exercises user creation, mail hooks, and phase logic.
- `scripts/backup-db.sh instance/advent.db` / `scripts/restore-db.sh <dump>`: snapshot or restore the SQLite database before risky changes.

## Coding Style & Naming Conventions
Target Python 3.11+, keep 4-space indentation, and follow PEP 8 for spacing and imports (standard, third-party, local). Use snake_case for functions and variables, PascalCase for SQLAlchemy models, and blueprint modules named after their domain (`main`, `api`). Templates mirror route names inside `app/main/templates`. Prefer dependency injection through `create_app()` rather than globals, and document tricky flows with short comments above the block.

## Testing Guidelines
Pytest fixtures in `tests/conftest.py` already provide an application and database context—reuse or extend them rather than rolling bespoke setup. Name new tests `test_<feature>_<behavior>.py` and keep DB state deterministic by creating explicit fixtures for Advent days or users. Aim to cover both admin and participant paths when modifying phase or mail logic, and run `pytest -k <focus>` locally before opening a pull request.

## Commit & Pull Request Guidelines
Recent history favors sentence-style commit titles that describe the end-user impact (e.g., "Phase change will notify every member"). Keep commits focused: schema changes, mail tweaks, and UI adjustments should land separately and mention migrations when relevant. Pull requests should summarize behavior changes, call out new config keys or scripts, link the related issue, and include screenshots for UI-facing adjustments. Note any manual steps such as running `flask db upgrade` or regenerating seed data so reviewers can replicate the state quickly.

## Security & Configuration Tips
Store SMTP credentials and other secrets via environment variables consumed by `config.py`; never hardcode them or commit `.env` files. When testing mail locally, set `MAIL_SUPPRESS_SEND=True` to avoid accidental notifications. Back up `instance/advent.db` before experimenting with role or phase changes, and scrub dumps before sharing.
