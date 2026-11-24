#!/bin/sh
# The station: Wi-Fi on, draw, Wi-Fi off, display, sleep until the next refresh.
# Amazon's interface is stopped until the Kindle restarts.
# Adapted from https://github.com/mattzzw/kindle-weatherstation
. "$(dirname "$0")/common.sh"
LOW_BATTERY_PERCENT=10
# The clock that wakes the Paperwhite 2 and 3
RTC=/dev/rtc1

exec >>"$LOG" 2>&1
log "station starting in $EXTENSION_DIR, as user $(id -u)"
echo $$ >"$PID_FILE"

# Keep the portrait rotation of the interface (0 is landscape on these Kindles)
ROTATION_FILE=$(echo /sys/devices/platform/*_epdc_fb/graphics/fb0/rotate)
ROTATION=$(cat "$ROTATION_FILE" 2>/dev/null)
log "screen rotation: ${ROTATION:-unknown}"

starting_screen() {
    [ -n "$ROTATION" ] && echo "$ROTATION" >"$ROTATION_FILE"
    /usr/sbin/eips -c
    /usr/sbin/eips 3 27 "$STARTING_MESSAGE"
    /usr/sbin/eips 3 29 "The dashboard appears within a minute."
    /usr/sbin/eips 3 31 "To quit, restart the Kindle."
}
starting_screen

# Stop the interface and its services so nothing draws over the dashboard.
# It may blank the screen when it stops: show the message again.
log "stopping the interface: $(stop lab126_gui 2>&1)"
starting_screen
for job in otaupd phd tmd x todo mcsd archive dynconfig dpmd appmgrd stackdumpd; do
    stop "$job" >/dev/null 2>&1
done
lipc-set-prop com.lab126.powerd preventScreenSaver 1

PYTHON=$(find_python)
log "python: ${PYTHON:-not found}"

# The dashboard, with the messages on its first lines
show() {
    lipc-set-prop com.lab126.powerd flIntensity 0
    [ -n "$ROTATION" ] && echo "$ROTATION" >"$ROTATION_FILE"
    if [ -f "$IMAGE" ]; then
        /usr/sbin/eips -f -g "$IMAGE"
    else
        /usr/sbin/eips -c
    fi
    line=0
    for message in "$@"; do
        [ -n "$message" ] || continue
        /usr/sbin/eips 1 "$line" "$message"
        line=$((line + 1))
    done
}

wifi_connected() {
    lipc-get-prop com.lab126.wifid cmState | grep -q CONNECTED
}

# Up to a minute, with a push halfway since the interface is not there to help
wait_for_wifi() {
    tries=0
    until wifi_connected; do
        if [ "$tries" -eq 30 ]; then
            log "wifi: $(lipc-get-prop com.lab126.wifid cmState), reconnecting"
            wpa_cli -i wlan0 reconnect >/dev/null 2>&1
            udhcpc -i wlan0 -n -q >/dev/null 2>&1
        fi
        [ "$tries" -ge 60 ] && return 1
        tries=$((tries + 1))
        sleep 1
    done
}

draw() {
    if [ -z "$PYTHON" ]; then
        error="$PYTHON_ERROR"
        return
    fi
    battery=$(lipc-get-prop com.lab126.powerd battLevel 2>/dev/null)
    set -- --output "$IMAGE"
    case "$battery" in *[!0-9]* | "") ;; *) set -- "$@" --battery "$battery" ;; esac
    error=$(kindle_weather "$@")
    case "$error" in
        "Error E1:"*)
            # Unreachable: ask for an address again and retry once
            log "network: $(ifconfig wlan0 2>&1 | grep 'inet '), $(tr '\n' ' ' </etc/resolv.conf)"
            udhcpc -i wlan0 -n -q >/dev/null 2>&1
            error=$(kindle_weather "$@")
            ;;
    esac
}

# One hour if Python is missing
refresh_seconds() {
    seconds=$([ -n "$PYTHON" ] && PYTHONPATH="$EXTENSION_DIR/lib" "$PYTHON" -m kindle_weather.schedule)
    case "$seconds" in
        *[!0-9]* | "") echo 3600 ;;
        *) echo "$seconds" ;;
    esac
}

battery_warning() {
    level=$(lipc-get-prop com.lab126.powerd battLevel 2>/dev/null)
    if [ -n "$level" ] && [ "$level" -le "$LOW_BATTERY_PERCENT" ] 2>/dev/null; then
        echo "$LOW_BATTERY_WARNING ($level %)"
    fi
}

while true; do
    error=""
    lipc-set-prop com.lab126.cmd wirelessEnable 1
    if wait_for_wifi; then
        draw
    else
        error="$WIFI_ERROR"
    fi
    lipc-set-prop com.lab126.cmd wirelessEnable 0
    warning=$(battery_warning)
    log "${error:-dashboard updated}${warning:+, $warning}"
    show "$error" "$warning"

    # Suspending right after drawing can hang some models
    sleep 3
    seconds=$(refresh_seconds)
    asleep_at=$(date +%s)
    rtcwake -d "$RTC" -m no -s "$seconds"
    echo mem >/sys/power/state
    # No suspend over USB: just wait
    awake=$(($(date +%s) - asleep_at))
    if [ "$awake" -lt $((seconds - 60)) ]; then
        log "no suspend (${awake} s), waiting for the next refresh"
        sleep $((seconds - awake))
    fi
done
