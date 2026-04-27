# Render.com — Python + Playwright + Tesseract OCR
FROM mcr.microsoft.com/playwright/python:v1.47.0-jammy

WORKDIR /app

# Tesseract for Reliance PDF OCR
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    libpq-dev \
 && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
RUN mkdir -p /app/uploads

ENV TESSERACT_CMD=/usr/bin/tesseract
ENV UPLOAD_DIR=/app/uploads
ENV SCRAPER_HEADLESS=true
ENV PORT=8000

EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
