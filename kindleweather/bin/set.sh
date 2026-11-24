#!/bin/sh
# KUAL settings buttons: sh bin/set.sh orientation landscape
. "$(dirname "$0")/common.sh"
log "setting $1 to $2"
PYTHON=$(find_python)
PYTHONPATH="$EXTENSION_DIR/lib" "$PYTHON" -m kindle_weather.settings "$1" "$2" >>"$LOG" 2>&1
