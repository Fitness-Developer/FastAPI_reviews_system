from aiokafka import AIOKafkaProducer
from config import KAFKA_BOOTSTRAP

# ---------- Kafka Producer ----------

# Глобальный объект продюсера Kafka, чтобы повторно использовать соединение
producer = None

async def get_kafka_producer():
    """
    Получает экземпляр AIOKafkaProducer.
    Если продюсер ещё не создан, создаёт его и стартует асинхронно.
    Возвращает готовый продюсер для отправки сообщений.
    """
    global producer
    if producer is None:
        producer = AIOKafkaProducer(bootstrap_servers=KAFKA_BOOTSTRAP)
        await producer.start()  # Асинхронный запуск продюсера
    return producer

async def send_kafka_message(topic: str, message: dict):
    """
    Отправляет сообщение в Kafka.

    Параметры:
    - topic: название топика
    - message: словарь с данными (например, review_id, статус)

    Сообщение сериализуется в строку и кодируется в bytes.
    """
    prod = await get_kafka_producer()
    await prod.send_and_wait(topic, str(message).encode()) # Отправка и ожидание подтверждения