# ================= config.py =================
from dotenv import load_dotenv
import os
# Загружаем .env
load_dotenv()
# ---------- JWT / Безопасность ----------
SECRET_KEY = "supersecret"  # Секретный ключ для подписи JWT токенов, как пример для тест-логина
ALGORITHM = "HS256"          # Алгоритм для JWT (HS256 - HMAC с SHA256)

# ---------- Директории ----------
UPLOAD_DIR = "./uploads/reviews/"  # Папка для сохранения загруженных фото отзывов

# ---------- MongoDB ----------
# Берётся из переменных окружения докера, если не указана - используется дефолтная строка подключения
MONGO_URL = os.getenv(
    "MONGODB_URL",
    "mongodb://demo_user:demo_password@mongo:27017/demo_db"
)

# ---------- Kafka ----------
KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP", "kafka:9092")  # Адрес брокера Kafka докера
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "reviews_moderation")  # Топик для сообщений о модерации отзывов

# ---------- SMTP / Email ----------
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")  # SMTP сервер (Gmail)
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))              # Порт SMTP (STARTTLS)
SMTP_USER = os.getenv("SMTP_USER", "")  # Email отправителя
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")  # Пароль из Google app password для SMTP
