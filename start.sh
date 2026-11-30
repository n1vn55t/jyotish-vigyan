#!/bin/sh
# Python compute stays on localhost; only the gateway listens on $PORT.
uvicorn v2.api.app:app --host 127.0.0.1 --port 8001 &
exec node gateway/server.js
