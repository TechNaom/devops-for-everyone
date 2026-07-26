# Minimal illustrative Dockerfile for invoicing-api -- this session is
# about the pipeline around this build, not Dockerfile technique itself
# (Week 4 goes deep on production-grade Dockerfiles and layer caching).
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY invoicing_api/ ./invoicing_api/

CMD ["uvicorn", "invoicing_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
