# start_api.sh
#!/usr/bin/env bash
cd /home/domain_classifier
nohup env/bin/python -m uvicorn api:app \
      --host 0.0.0.0 --port 8000 \
      --timeout-keep-alive 120 \
      --log-level debug \
      >> /var/log/dyna-api/app.log 2>&1 &
echo $! > /var/run/dyna-api.pid
echo "Started dyna-api (PID $(cat /var/run/dyna-api.pid))"