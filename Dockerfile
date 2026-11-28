# INTENTIONALLY VULNERABLE benchmark target (P01). DO NOT DEPLOY. Local or CI runner only.

# python:3.14-slim as pulled 2026-11-27; pinned by digest so rebuilds stay comparable.
ARG PYTHON_IMAGE=python:3.14-slim@sha256:22eafb370920ad8b429e0aec3fff433e0669968519f5d60469d83729c138b28b

FROM ${PYTHON_IMAGE} AS builder
ENV PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_CACHE_DIR=1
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
USER 10001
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
