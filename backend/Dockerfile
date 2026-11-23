FROM python:3.12-slim-trixie AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app:/app/lambda
WORKDIR /app
RUN apt-get update && apt-get upgrade -y --no-install-recommends && rm -rf /var/lib/apt/lists/*
ADD --chmod=644 https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem /app/rds-global-bundle.pem
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home --uid 10001 tecno
COPY backend/app ./app
COPY backend/alembic ./alembic
COPY backend/alembic.ini ./
COPY lambda/miniaturas/handler.py lambda/miniaturas/__init__.py ./lambda/miniaturas/
COPY frontend/src/assets/tecnologia.png ./demo/tecnologia.png
USER tecno
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]

FROM runtime AS test
USER root
COPY backend/requirements-dev.txt backend/pyproject.toml ./
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY backend/tests ./tests
COPY lambda/miniaturas/tests ./lambda/miniaturas/tests
USER tecno
CMD ["python", "-m", "pytest", "tests", "lambda/miniaturas/tests", "-p", "no:cacheprovider"]

FROM runtime AS production
