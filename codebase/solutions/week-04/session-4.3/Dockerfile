# billing-api -- hardened Dockerfile. See README.md in this directory for
# the full reasoning behind each fix versus the insecure version this
# exercise started from.

FROM python:3.12-slim

# Fix 1: dedicated, unprivileged system account, created before we ever
# copy application code or drop privileges with USER below.
RUN groupadd --system appgroup \
 && useradd --system --gid appgroup --no-create-home --shell /usr/sbin/nologin appuser

WORKDIR /app

# Dependencies copied and installed first (better layer caching, per
# Session 4.2) -- owned by the dedicated account, not root, from the start.
COPY --chown=appuser:appgroup requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Only the application code is copied in -- .dockerignore (see this
# directory) keeps secrets.txt, __pycache__, and local dev/VCS clutter out
# of the build context entirely, so there's nothing to accidentally COPY.
COPY --chown=appuser:appgroup app.py .

# Fix 2: drop root for every instruction from here on, including CMD.
USER appuser

EXPOSE 5000

CMD ["python3", "app.py"]
