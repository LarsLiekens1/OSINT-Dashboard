# Backend image: Python 3.12 + FastAPI
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8000 \
    DB_PATH=/app/db/history.db

WORKDIR /app

# Copy requirements first: this layer stays cached when only the code changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Don't run as root; the database lives in a separate folder (volume)
RUN useradd --create-home osint && mkdir -p /app/db && chown osint /app/db
USER osint

EXPOSE 8000
CMD ["python", "run.py"]
