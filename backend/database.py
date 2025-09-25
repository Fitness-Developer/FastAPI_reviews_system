# ================= database.py =================
from motor.motor_asyncio import AsyncIOMotorClient
from config import MONGO_URL

# Создание асинхронного клиента MongoDB
client = AsyncIOMotorClient(MONGO_URL)

# Подключение к базе данных demo_db
db = client.demo_db

# Теперь можно использовать db для операций с коллекциями:
# db.products, db.users, db.reviews, db.review_media