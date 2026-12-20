# Web/API image. Build with the NLI layer: docker build --build-arg EXTRAS=web,semantic -t claimcheck .
FROM python:3.12-slim
LABEL org.opencontainers.image.licenses="Apache-2.0" org.opencontainers.image.source="https://github.com/raunaksahahere/claimcheck"
ARG EXTRAS=web
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 HF_HOME=/models
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
COPY LICENSE NOTICE THIRD_PARTY_NOTICES.md /licenses/
RUN pip install ".[${EXTRAS}]" && useradd -r -u 10001 app && mkdir -p /models && chown app /models
USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/api/health', timeout=2)"
# No patient text is logged: uvicorn access logs record paths only, never request bodies.
CMD ["uvicorn", "claimcheck.api:app", "--host", "0.0.0.0", "--port", "8000"]
