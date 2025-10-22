#!/bin/sh
set -eu

DB_PATH="${SQLITE_DB_PATH:-/app/instance/app.db}"
BACKUP_DIR="${SQLITE_BACKUP_DIR:-/app/backups}"
TIMESTAMP="$(date +'%Y%m%d-%H%M%S')"
BACKUP_FILE="${BACKUP_DIR}/app-${TIMESTAMP}.db"

if [ ! -f "${DB_PATH}" ]; then
  echo "SQLite database not found at ${DB_PATH}" >&2
  exit 1
fi

mkdir -p "${BACKUP_DIR}"
cp "${DB_PATH}" "${BACKUP_FILE}"
chmod 600 "${BACKUP_FILE}"
echo "Created backup ${BACKUP_FILE}"
