# Backend for Render: the Node gateway (public, $PORT) and the Python compute service (internal, 127.0.0.1:8001) in one container.
# The React frontend is hosted separately (Vercel) and reaches this service at /api. See docs/13-deploy.md.
FROM node:24-slim AS node

FROM python:3.12-slim
WORKDIR /app
COPY --from=node /usr/local/bin/node /usr/local/bin/node

COPY v2/requirements.txt v2/requirements.txt
# pyswisseph compiles from source on some platforms, so a compiler is present only while installing.
RUN apt-get update && apt-get install -y --no-install-recommends g++ libc6-dev \
 && pip install --no-cache-dir -r v2/requirements.txt \
 && apt-get purge -y g++ gcc libc6-dev && apt-get autoremove -y && rm -rf /var/lib/apt/lists/*

COPY v2 v2
COPY gateway gateway
COPY backend/data/geonames.sqlite3 backend/data/geonames.sqlite3
COPY start.sh start.sh

ENV PORT=10000 COMPUTE_URL=http://127.0.0.1:8001
EXPOSE 10000
CMD ["sh", "start.sh"]
