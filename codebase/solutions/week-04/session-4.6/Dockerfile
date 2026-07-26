# syntax=docker/dockerfile:1
#
# inference-svc -- multi-stage build.
#   builder stage: has pip + build tooling, installs dependencies.
#   runtime stage: only the interpreter + installed packages + app code,
#                  running as a non-root user. Nothing used to build the
#                  image ships in what actually runs in production.

# ---- build stage ----------------------------------------------------
FROM python:3.11.9-slim AS builder

WORKDIR /build

COPY app/requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ---- runtime stage ----------------------------------------------------
FROM python:3.11.9-slim AS runtime

# A dedicated, unprivileged user -- if this process is ever compromised,
# it does not get root on the container (Session 4.3's non-root rule).
RUN groupadd --gid 1000 appuser \
    && useradd --uid 1000 --gid appuser --shell /usr/sbin/nologin --no-create-home appuser

WORKDIR /app

# Only the installed packages cross the stage boundary -- no compilers,
# no pip cache, no build-only dependencies end up in the shipped image.
COPY --from=builder /install /usr/local
COPY app/app.py .

USER appuser

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/healthz')" || exit 1

CMD ["python", "app.py"]
