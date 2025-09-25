FROM python:3.11-alpine

# Установка зависимостей для MongoDB и Pillow
RUN apk add --no-cache \
    gcc \
    musl-dev \
    libpq-dev \
    jpeg-dev \
    zlib-dev \
    bash \
    && rm -rf /var/cache/apk/*

WORKDIR /app

COPY requirements.txt ./
RUN pip install --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

COPY . .

# Папка для отзывов
RUN mkdir -p /app/uploads/reviews

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]