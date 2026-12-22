FROM python:3.12-slim

WORKDIR /app
COPY shop/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Run as an ordinary user that owns only the telemetry folder.
RUN useradd --create-home shop && mkdir /data && chown shop /data
USER shop

# Only the shop goes in. The labels in evals/ must never be in an image.
COPY shop ./shop
CMD ["sh", "-c", "exec uvicorn shop.$SERVICE.app:app --host 0.0.0.0 --port 8000 --no-access-log"]
