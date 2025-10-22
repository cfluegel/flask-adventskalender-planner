#!/bin/sh
set -eu

DB_PATH="${SQLITE_DB_PATH:-/app/instance/app.db}"
BACKUP_DIR="${SQLITE_BACKUP_DIR:-/app/backups}"
SOURCE_FILE="${1:-}"

if [ -z "${SOURCE_FILE}" ]; then
  echo "Usage: restore-db.sh <backup-file>" >&2
  exit 1
fi

case "${SOURCE_FILE}" in
  /*) ;;
  *) SOURCE_FILE="${BACKUP_DIR}/${SOURCE_FILE}" ;;
esac

if [ ! -f "${SOURCE_FILE}" ]; then
  echo "Backup file not found: ${SOURCE_FILE}" >&2
  exit 1
fi

mkdir -p "$(dirname "${DB_PATH}")"
cp "${SOURCE_FILE}" "${DB_PATH}"
chmod 600 "${DB_PATH}"
echo "Restored database from ${SOURCE_FILE}"
