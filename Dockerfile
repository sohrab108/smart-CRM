ARG PYTHON_BASE_IMAGE=python:3.12-slim
FROM $PYTHON_BASE_IMAGE
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /service
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt && useradd --system --uid 10001 crm
COPY crm ./crm
COPY migrations ./migrations
COPY scripts/bootstrap-db.py ./scripts/bootstrap-db.py
USER 10001
EXPOSE 8000
CMD ["python","-m","uvicorn","crm.serve:create_app","--factory","--host","0.0.0.0","--port","8000","--no-proxy-headers","--no-access-log"]
