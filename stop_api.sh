# stop.sh
#!/usr/bin/env bash
if [[ -f /var/run/dyna-api.pid ]]; then
    PID=$(cat /var/run/dyna-api.pid)
    kill "$PID" && echo "Stopped dyna-api (PID $PID)" && rm /var/run/dyna-api.pid
else
    echo "PID file not found; is the app running?"
fi