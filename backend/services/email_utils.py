import aiosmtplib
from email.message import EmailMessage
from config import SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD


# ---------- Email уведомления ----------
async def send_email(to_email: str, subject: str, body: str):
    """
    Отправка email-сообщения пользователю.

    Параметры:
    - to_email: email получателя
    - subject: тема письма
    - body: текст письма

    Используется SMTP сервер (например, Gmail) через aiosmtplib.
    Поддерживается STARTTLS для безопасного соединения.
    """
    message = EmailMessage()
    message["From"] = SMTP_USER  # Адрес отправителя
    message["To"] = to_email  # Адрес получателя
    message["Subject"] = subject  # Тема письма
    message.set_content(body)  # Тело письма (plain text)

    # Асинхронная отправка письма через SMTP
    await aiosmtplib.send(
        message,
        hostname=SMTP_HOST,
        port=SMTP_PORT,
        username=SMTP_USER,
        password=SMTP_PASSWORD,
        start_tls=True
    )