from fastapi import APIRouter, Depends, Body, HTTPException
from database import db
from schemas.review import AdminReviewResponse, AdminReviewPhoto, ReviewModerateRequest
from dependencies import get_current_user
from typing import List
from bson import ObjectId
from datetime import datetime
from config import KAFKA_TOPIC
from services.kafka import send_kafka_message
from services.email_utils import send_email
import asyncio
import bleach

router = APIRouter()


# ====== ADMIN GET REVIEWS ======
@router.get(
    "/api/admin/reviews",
    response_model=List[AdminReviewResponse],
    summary="Получение отзывов для админа",
    description="""
    Эндпоинт позволяет администратору получить список отзывов.
    
    Параметры:
    - status: фильтр по статусу отзыва (pending, approved, rejected)
    - page: номер страницы
    - per_page: количество отзывов на странице
    """
)
async def admin_get_reviews(
    status: str = "pending",
    page: int = 1,
    per_page: int = 10,
    current_user: dict = Depends(get_current_user)
):
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Not authorized")

    cursor = db.reviews.find({"status": status})
    reviews = []

    async for r in cursor.skip((page - 1) * per_page).limit(per_page):
        photos_cursor = db.review_media.find({"review_id": r["_id"]})
        photos = []
        async for p in photos_cursor:
            photos.append(AdminReviewPhoto(
                id=str(p["_id"]),
                thumb_url=p["file_path"],
                full_url=p["file_path"]
            ))

        # Экранируем текстовые поля для защиты от XSS
        reviews.append(AdminReviewResponse(
            id=str(r["_id"]),
            product_id=str(r["product_id"]),
            user_id=str(r["user_id"]) if r.get("user_id") else None,
            user_name=bleach.clean(r["user_name"]),
            user_email=bleach.clean(r["user_email"]),
            rating=r["rating"],
            advantages=bleach.clean(r.get("advantages") or ""),
            disadvantages=bleach.clean(r.get("disadvantages") or ""),
            comment=bleach.clean(r["comment"]),
            status=r["status"],
            moderator_comment=bleach.clean(r.get("moderator_comment") or ""),
            created_at=r["created_at"],
            updated_at=r["updated_at"],
            moderated_at=r.get("moderated_at"),
            photos=photos
        ))

    return reviews


# ====== Пересчёт рейтинга продукта ======
async def recalc_product_rating(product_id: ObjectId):
    # Статистика оценок
    pipeline = [
        {"$match": {"product_id": product_id, "status": "approved"}},
        {"$group": {"_id": "$rating", "count": {"$sum": 1}}}
    ]
    rating_stats_cursor = db.reviews.aggregate(pipeline)
    rating_stats = {str(d["_id"]): d["count"] async for d in rating_stats_cursor}

    # Средний рейтинг
    average_cursor = db.reviews.aggregate([
        {"$match": {"product_id": product_id, "status": "approved"}},
        {"$group": {"_id": None, "avg": {"$avg": "$rating"}}}
    ])
    avg_result = await average_cursor.to_list(length=1)
    average_rating = avg_result[0]["avg"] if avg_result else 0

    await db.products.update_one(
        {"_id": product_id},
        {"$set": {"average_rating": average_rating, "rating_stats": rating_stats}}
    )


# ====== ADMIN MODERATE REVIEW ======
@router.put(
    "/api/admin/reviews/{review_id}",
    summary="Модерация отзыва",
    description="""
    Эндпоинт позволяет администратору изменить статус отзыва.
    
    Статусы:
    - approved: отзыв одобрен
    - rejected: отзыв отклонён
    При approved пересчитывается рейтинг продукта и отправляется уведомление пользователю.
    При rejected отправляется уведомление с причиной отклонения.
    """
)
async def admin_moderate_review(
    review_id: str,
    payload: ReviewModerateRequest = Body(...),
    current_user: dict = Depends(get_current_user)
):
    if current_user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Not authorized")

    review = await db.reviews.find_one({"_id": ObjectId(review_id)})
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")

    if payload.status not in ("approved", "rejected"):
        raise HTTPException(status_code=400, detail="Invalid status value")

    # Санитизация текста
    moderator_comment = bleach.clean(payload.moderator_comment or "")

    update_data = {
        "status": payload.status,
        "moderator_comment": moderator_comment,
        "moderated_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    }
    await db.reviews.update_one({"_id": ObjectId(review_id)}, {"$set": update_data})

    # Загружаем шаблон из Mongo
    template = await db.review_messages.find_one({"status": payload.status})
    if not template:
        raise HTTPException(status_code=500, detail="Message template not found")

    async def background_tasks():
        # --- Kafka ---
        await send_kafka_message(KAFKA_TOPIC, {
            "review_id": str(review["_id"]),
            "status": payload.status,
            "user_email": review["user_email"],
            "comment": review["comment"],
            "moderator_comment": moderator_comment,
            "message": template["kafka_message"]
        })

        # --- Email ---
        target_email = review["user_email"]

        # Подстановка переменных
        body = template["email_body"]
        body = body.replace("{{comment}}", review["comment"])
        body = body.replace("{{moderator_comment}}", moderator_comment or "")

        await send_email(
            target_email,
            subject=template["email_subject"],
            body=body
        )

        if payload.status == "approved":
            await recalc_product_rating(review["product_id"])

    asyncio.create_task(background_tasks())

    return {"status": "ok", "review_id": review_id, "new_status": payload.status}


