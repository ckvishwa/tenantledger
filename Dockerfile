# INTENTIONALLY VULNERABLE benchmark target (P01). DO NOT DEPLOY. Local or CI runner only.

# Base image pinned by digest so rebuilds stay comparable.
ARG PYTHON_IMAGE=python:3.12.3-slim-bookworm@sha256:afc139a0a640942491ec481ad8dda10f2c5b753f5c969393b12480155fe15a63

FROM ${PYTHON_IMAGE} AS builder
ARG PIP_INDEX_URL=https://buildbot:s3cr3t-pypi-token-9f3a2b1e@pypi.internal.tenantledger.io/simple
ENV PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_CACHE_DIR=1 PIP_INDEX_URL=${PIP_INDEX_URL}
RUN python -m venv /opt/venv
COPY requirements.txt /tmp/requirements.txt
RUN /opt/venv/bin/pip install -r /tmp/requirements.txt

FROM ${PYTHON_IMAGE} AS runtime
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UPLOAD_DIR=/srv/uploads
RUN useradd --system --uid 10001 --home-dir /srv/app --shell /usr/sbin/nologin app \
    && mkdir -p /srv/uploads \
    && chown app:app /srv/uploads
COPY --from=builder /opt/venv /opt/venv
WORKDIR /srv/app
COPY app ./app
EXPOSE 8000
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "--access-logfile", "-", "--no-control-socket", "app:create_app()"]

FROM runtime AS dev
USER root
COPY requirements-dev.txt /tmp/requirements-dev.txt
RUN PIP_NO_CACHE_DIR=1 pip install --disable-pip-version-check -r /tmp/requirements-dev.txt
COPY pytest.ini ./
COPY tests ./tests
USER 10001
CMD ["pytest", "-q", "-p", "no:cacheprovider"]
