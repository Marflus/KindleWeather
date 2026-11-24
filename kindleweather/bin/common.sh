# Shared by the other scripts
# shellcheck disable=SC2034  # used by the scripts that source this file

EXTENSION_DIR=$(cd "$(dirname "$0")/.." && pwd)
CONFIG="$EXTENSION_DIR/config.json"
IMAGE="$EXTENSION_DIR/dashboard.png"
LOG="$EXTENSION_DIR/station.log"
PID_FILE="$EXTENSION_DIR/station.pid"

STARTING_MESSAGE="Starting the weather station..."
LOW_BATTERY_WARNING="Low battery"
WIFI_ERROR="Error E6: No Wi-Fi connection"
PYTHON_ERROR="Error E7: Python 3 is missing, install it with MRPI"

log() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') $*" >>"$LOG"
}

# Python 3.8 or newer. NiLuJe's package installs it in /mnt/us/python3.
find_python() {
    for folder in $(echo "$PATH" | tr ':' ' ') /mnt/us/python3/bin /mnt/us/python*/bin; do
        for candidate in "$folder"/python3 "$folder"/python3.*; do
            case "$candidate" in *-config) continue ;; esac
            if [ -x "$candidate" ] && "$candidate" -c \
                'import sys; sys.exit(sys.version_info < (3, 8))' >/dev/null 2>&1; then
                echo "$candidate"
                return
            fi
        done
    done
}

# Two lines at the top of the screen, over KUAL
say() {
    /usr/sbin/eips 1 1 "$1                                        "
    /usr/sbin/eips 1 2 "$2                                        "
}

# In the background and in its own session, so it keeps running after KUAL closes
detach() {
    if command -v setsid >/dev/null 2>&1; then
        setsid "$@" </dev/null >>"$LOG" 2>&1 &
    else
        nohup "$@" </dev/null >>"$LOG" 2>&1 &
    fi
}

kindle_weather() {
    PYTHONPATH="$EXTENSION_DIR/lib" "$PYTHON" -m kindle_weather --config "$CONFIG" "$@"
}
