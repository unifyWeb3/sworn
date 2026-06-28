FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .

ENV CACHE_DIR=/data/cache
RUN mkdir -p /data/cache

EXPOSE 8080
CMD ["gunicorn", "-w", "2", "--threads", "4", "--timeout", "60", "-b", "0.0.0.0:8080", "app:app"]
