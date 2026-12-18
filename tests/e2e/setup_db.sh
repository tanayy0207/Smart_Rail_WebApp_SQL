#!/usr/bin/env bash
# Builds a fresh Smart Rail database for the end-to-end tests:
# schema and data from mini_project_dump.sql, procedures/triggers/event from
# QUERY_final.sql, the password column used by login, and 30-day seat inventory.
#
# Connection comes from the same variables server.js reads:
#   DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME
set -euo pipefail

cd "$(dirname "$0")/../.."

: "${DB_HOST:?set DB_HOST}" "${DB_USER:?set DB_USER}" "${DB_NAME:?set DB_NAME}"
export MYSQL_PWD="${DB_PASSWORD:-}"
mysql_cmd=(mysql --host="$DB_HOST" --port="${DB_PORT:-3306}" --user="$DB_USER" --default-character-set=utf8mb4)

echo "Creating database $DB_NAME"
"${mysql_cmd[@]}" -e "CREATE DATABASE IF NOT EXISTS \`$DB_NAME\`"

echo "Loading mini_project_dump.sql"
# The dump was exported on Windows as UTF-16 with CRLF line endings.
iconv -f UTF-16 -t UTF-8 mini_project_dump.sql | tr -d '\r' | "${mysql_cmd[@]}" "$DB_NAME"

echo "Loading QUERY_final.sql"
"${mysql_cmd[@]}" "$DB_NAME" < QUERY_final.sql

echo "Applying login migration and opening seat inventory"
"${mysql_cmd[@]}" "$DB_NAME" <<'SQL'
SET @has_password = (SELECT COUNT(*) FROM information_schema.COLUMNS
                     WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'user' AND COLUMN_NAME = 'password');
SET @ddl = IF(@has_password = 0,
              'ALTER TABLE user ADD COLUMN password VARCHAR(255) NOT NULL DEFAULT ''''',
              'DO 0');
PREPARE stmt FROM @ddl;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;
CALL update_train_inventory();
SQL

read -r procedures triggers events < <("${mysql_cmd[@]}" -N "$DB_NAME" -e "
  SELECT (SELECT COUNT(*) FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA = DATABASE() AND ROUTINE_TYPE = 'PROCEDURE'),
         (SELECT COUNT(*) FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA = DATABASE()),
         (SELECT COUNT(*) FROM information_schema.EVENTS WHERE EVENT_SCHEMA = DATABASE())")
echo "Database ready: $procedures procedures, $triggers triggers, $events event"
if (( procedures != 9 || triggers != 3 || events != 1 )); then
  echo "Expected 9 procedures, 3 triggers and 1 event" >&2
  exit 1
fi
