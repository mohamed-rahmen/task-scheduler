FROM python:3.13-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

RUN groupadd --gid 10001 taskflow \
    && useradd --uid 10001 --gid 10001 --create-home taskflow \
    && mkdir -p /storage \
    && chown taskflow:taskflow /app /storage

COPY --chown=taskflow:taskflow . .

USER taskflow

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]