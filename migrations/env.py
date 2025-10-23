from __future__ import annotations

import os
from logging.config import fileConfig

from alembic import context


config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)


def _create_app():
    os.environ.setdefault("FLASK_SKIP_INITIAL_DATA", "1")
    from app import create_app

    return create_app(os.environ.get("FLASK_APP_CONFIG"))


def get_metadata():
    from app.extensions import db

    return db.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.'"""
    app = _create_app()
    from app.extensions import db

    with app.app_context():
        context.configure(
            url=str(db.engine.url),
            target_metadata=get_metadata(),
            literal_binds=True,
            dialect_opts={"paramstyle": "named"},
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    app = _create_app()
    from app.extensions import db

    with app.app_context():
        connection = db.engine.connect()
        try:
            context.configure(
                connection=connection,
                target_metadata=get_metadata(),
                compare_type=True,
            )

            with context.begin_transaction():
                context.run_migrations()
        finally:
            connection.close()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
