# Backend-image: Python 3.12 + FastAPI
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8000 \
    DB_PATH=/app/db/history.db

WORKDIR /app

# Eerst alleen requirements: zo blijft deze laag gecachet als enkel de code wijzigt
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Niet als root draaien; de database staat in een aparte map (volume)
RUN useradd --create-home osint && mkdir -p /app/db && chown osint /app/db
USER osint

EXPOSE 8000
CMD ["python", "run.py"]
