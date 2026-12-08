#!/bin/bash
set -Eeuo pipefail

APP_ROOT="$HOME/ai-engine"
PACKAGE_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKUP_ROOT="$APP_ROOT/backups"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
BACKUP="$BACKUP_ROOT/waffler-interface-$STAMP"
PYTHON="$HOME/virtualenv/ai-engine/3.12/bin/python"
BACKUP_READY=0
ROLLBACK_STARTED=0

rollback() {
  local original_status="${1:-1}"
  local rollback_status=0
  trap - ERR
  set +e

  if [[ "$BACKUP_READY" -eq 1 && "$ROLLBACK_STARTED" -eq 0 ]]; then
    ROLLBACK_STARTED=1
    echo "ERROR: Deployment failed (exit $original_status). Restoring original application..." >&2

    # Preserve the failed deployment for diagnosis, then restore from the
    # untouched original backup. Never use a partially prepared restore copy.
    if [[ -d "$APP_ROOT/app" ]]; then
      mv "$APP_ROOT/app" "$BACKUP/failed-app" || rollback_status=1
    fi

    if [[ "$rollback_status" -eq 0 && ! -e "$APP_ROOT/app" ]]; then
      cp -a "$BACKUP/app" "$APP_ROOT/app" || rollback_status=1
    fi

    if [[ "$rollback_status" -eq 0 && -d "$APP_ROOT/app" ]]; then
      touch "$APP_ROOT/tmp/restart.txt" || rollback_status=1
    fi

    if [[ "$rollback_status" -eq 0 ]]; then
      echo "Previous application restored; Passenger reload signalled." >&2
      echo "Original backup retained at: $BACKUP/app" >&2
      if [[ -d "$BACKUP/failed-app" ]]; then
        echo "Failed deployment retained at: $BACKUP/failed-app" >&2
      fi
    else
      echo "CRITICAL: Automatic rollback needs attention. Original files remain at $BACKUP/app; failed files, if present, remain at $BACKUP/failed-app." >&2
    fi
  fi
  exit "$original_status"
}

on_error() {
  local status="$1"
  local line="$2"
  echo "ERROR: Command failed at deployment script line $line." >&2
  rollback "$status"
}
trap 'on_error "$?" "$LINENO"' ERR

# Strictly verify the intended cPanel application and its Python environment.
[[ -d "$APP_ROOT/app" ]]
[[ -f "$APP_ROOT/passenger_wsgi.py" ]]
[[ -f "$APP_ROOT/requirements.txt" ]]
[[ -x "$PYTHON" ]]
[[ -d "$PACKAGE_DIR/app" ]]
[[ "$("$PYTHON" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')" == "3.12" ]]

# Only deploy explicitly approved production files.
FILES=(
  "__init__.py"
  "config.py"
  "extensions.py"
  "frontend.py"
  "inference.py"
  "models.py"
  "routes.py"
  "templates/index.html"
  "static/css/style.css"
  "static/js/chat.js"
  "static/images/waffler-badge.jpg"
)

for rel in "${FILES[@]}"; do
  [[ -s "$PACKAGE_DIR/app/$rel" ]]
done

# Create a complete, untouched rollback point inside this application.
mkdir -p "$BACKUP_ROOT"
mkdir "$BACKUP"
cp -a "$APP_ROOT/app" "$BACKUP/app"
cp -a "$APP_ROOT/requirements.txt" "$BACKUP/requirements.txt"
BACKUP_READY=1
echo "Complete application backup created: $BACKUP/app"

# Copy only approved files. Any failure after backup triggers full rollback.
for rel in "${FILES[@]}"; do
  mkdir -p "$APP_ROOT/app/$(dirname "$rel")"
  cp -f "$PACKAGE_DIR/app/$rel" "$APP_ROOT/app/$rel"
done

# Validate all Python source using the hosting account's Python 3.12.
"$PYTHON" -m py_compile \
  "$APP_ROOT/app/__init__.py" \
  "$APP_ROOT/app/config.py" \
  "$APP_ROOT/app/extensions.py" \
  "$APP_ROOT/app/frontend.py" \
  "$APP_ROOT/app/inference.py" \
  "$APP_ROOT/app/models.py" \
  "$APP_ROOT/app/routes.py"

grep -q 'Model — Waffler' "$APP_ROOT/app/inference.py"
grep -q 'Ask Waffler anything' "$APP_ROOT/app/templates/index.html"
grep -q 'You are Waffler' "$APP_ROOT/app/routes.py"
test -s "$APP_ROOT/app/static/images/waffler-badge.jpg"

# Signal Passenger only after every deployment and integrity check succeeds.
mkdir -p "$APP_ROOT/tmp"
touch "$APP_ROOT/tmp/restart.txt"

trap - ERR
echo "Waffler deployment files installed successfully."
echo "Python 3.12 syntax and Waffler integrity checks passed."
echo "Passenger restart signal sent."
echo "Complete rollback backup retained at: $BACKUP"
echo "Database, requirements, environment variables, Passenger configuration, and other websites were not changed."
