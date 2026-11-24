#!/bin/sh
# KUAL "Start weather station"
. "$(dirname "$0")/common.sh"

trap '' HUP INT TERM
rm -f "$PID_FILE"
log "start requested from KUAL"
detach sh "$EXTENSION_DIR/bin/station.sh"

# Wait until the station is running before giving KUAL back
tries=0
while [ ! -f "$PID_FILE" ] && [ "$tries" -lt 20 ]; do
    sleep 1
    tries=$((tries + 1))
done
[ -f "$PID_FILE" ] || log "the station did not start"
