# Система отзывов. Python-backend

Стак проекта:
- FastAPI
- MongoDB
- Asyncio
- Kafka
- ClamAV
- Docker

Этот сервис реализует систему управления отзывами к продуктам с модерацией. В данном репозитории помимо системы отзывов были
созданы базовые тестовые данные products и небольшая авторизация через jwt (тестовый admin и user) чтобы было наглядно видно как могут работать отзывы.
Данные предоставлены в mongodb/init-mongo.js

Функционал:
- Авторизация через JWT токен.
- Пользователь может оставить отзыв (с текстом, рейтингом и фото).
- Администратор может модерировать отзывы (approved / rejected).
- Сервис отправляет уведомления пользователям по email.
- Интеграция с Kafka — отправка сообщений о статусе отзыва.
- Автоматический пересчёт рейтинга продуктов.

## Структура проекта
```
reviews/
├── .dockerignore              # Игнорируемые файлы для Docker
├── .gitlab-ci.yml             # CI/CD pipeline для GitLab
├── docker-compose.yml         # Docker Compose для запуска всех сервисов
│
├── backend/                   # Код backend-приложения (FastAPI)
│   ├── .dockerignore
│   ├── Dockerfile             # Dockerfile для FastAPI
│   ├── requirements.txt       # Python зависимости
│   ├── main.py                # Точка входа FastAPI
│   ├── config.py              # Конфигурация (переменные окружения)
│   ├── database.py            # Подключение к MongoDB
│   ├── dependencies.py        # Зависимости (Depends, авторизация)
│   │
│   ├── routers/               # Эндпоинты API
│   │   ├── auth.py            # Авторизация (логин, токены)
│   │   ├── reviews.py         # Работа с отзывами
│   │   ├── admin.py           # Модерация отзывов
│   │   └── products.py        # Работа с продуктами
│   │
│   ├── schemas/               # Pydantic-схемы (валидация данных)
│   │   ├── product.py
│   │   └── review.py
│   │
│   ├── services/              # Сервисная логика
│   │   ├── auth.py            # Создание и проверка токенов
│   │   ├── email_utils.py     # Уведомления на почту
│   │   └── kafka.py           # Интеграция с Kafka
│   │
│   └── uploads/               # Загруженные фото из отзывов
│
├── mongodb/                   # MongoDB сервис
│   ├── Dockerfile             # Dockerfile для MongoDB
│   └── init-mongo.js          # Скрипт инициализации БД и коллекций
```



## Запуск проекта

Перед тем как запустить проект, внесите .env данные для файла config.py по пути backend/config.py для того, чтобы там была ваша электронная gmail почта, 
от которой будут приходить сообщения пользователям после модерации отзыва.

запуск - 
```
git clone https://gitlab.com/center_sm/reviews.git
cd reviews
docker-compose up --build
```
Если внесли изменения в коде, связанный с изменением структуры DB или других сервисов, структур, прописываем -
```
docker-compose down -v 
```
После чего уже заново запускаем - 
```
docker-compose up --build
```
Это делается для того, чтобы проект начал работать чисто, без старых данных.
Сервер будет доступен по адресу - http://localhost:8000

## Api Endpoints
- POST /login — авторизация пользователя, получение JWT-токена
- GET /products — получить список всех продуктов
- POST /products — создать новый продукт
- POST /api/reviews — добавить отзыв к продукту
- GET /api/products/{product_id}/reviews — получить список отзывов для продукта
- GET /api/admin/reviews — получить список отзывов (только для администратора, с фильтрацией по статусу)
- PUT /api/admin/reviews/{review_id} — модерировать отзыв (approve/reject, только для администратора)


