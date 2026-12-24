FROM python:3.12-slim
ARG APP_VERSION=v1
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8080 APP_VERSION=${APP_VERSION}
WORKDIR /app
COPY --chown=65532:65532 index.html styles.css app.js server.py ./
COPY --chown=65532:65532 assets/ ./assets/
USER 65532:65532
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8080/healthz',timeout=2)" || exit 1
CMD ["python", "server.py"]
