#!/bin/sh
set -eu

BACKUP_SCHEDULE="${BACKUP_SCHEDULE:-0 * * * *}"
SQLITE_DB_PATH="${SQLITE_DB_PATH:-/app/instance/app.db}"
SQLITE_BACKUP_DIR="${SQLITE_BACKUP_DIR:-/app/backups}"
CRON_FILE="/etc/cron.d/sqlite-backup"

mkdir -p "$(dirname "${SQLITE_DB_PATH}")" "${SQLITE_BACKUP_DIR}"

cat >"${CRON_FILE}" <<EOF
SHELL=/bin/sh
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
SQLITE_DB_PATH=${SQLITE_DB_PATH}
SQLITE_BACKUP_DIR=${SQLITE_BACKUP_DIR}
${BACKUP_SCHEDULE} root /app/scripts/backup-db.sh >> /var/log/cron.log 2>&1
EOF

chmod 0644 "${CRON_FILE}"
touch /var/log/cron.log

/usr/sbin/cron

exec "$@"
