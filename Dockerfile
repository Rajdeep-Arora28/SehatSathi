FROM node:24-bookworm-slim AS webbuild
WORKDIR /build
COPY web/package.json web/package-lock.json ./
RUN npm ci --ignore-scripts --no-audit --no-fund
COPY web/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /srv/sehatsaathi
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=10000 SEHATSAATHI_UI_BIND_ADDRESS=0.0.0.0
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && useradd --system --uid 10001 --create-home sehatsaathi \
    && mkdir -p /srv/sehatsaathi/data \
    && chown -R sehatsaathi:sehatsaathi /srv/sehatsaathi
COPY --chown=sehatsaathi:sehatsaathi app ./app
COPY --chown=sehatsaathi:sehatsaathi .streamlit ./.streamlit
COPY --chown=sehatsaathi:sehatsaathi data/synthetic ./data/synthetic
COPY --from=webbuild --chown=sehatsaathi:sehatsaathi /build/dist ./web/dist
USER 10001:10001
EXPOSE 10000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ['PORT'] + '/health/ready', timeout=3)" || exit 1
CMD ["python", "-m", "app.serve"]
