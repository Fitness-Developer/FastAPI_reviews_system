from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, Request
from database import db
from schemas.review import ReviewResponse, ReviewPhoto
from dependencies import get_current_user
from typing import List, Optional
from bson import ObjectId
from datetime import datetime
from config import UPLOAD_DIR
import os, shutil, bleach, time
import pyclamd

router = APIRouter()

# ====== Rate limiting ======
RATE_LIMIT = 3  # максимум 3 отзыва
TIME_WINDOW = 3600  # 1 час
user_requests = {}  # {ключ: [timestamps]}

def check_rate_limit(key: str):
    now = time.time()
    if key not in user_requests:
        user_requests[key] = []
    user_requests[key] = [t for t in user_requests[key] if now - t < TIME_WINDOW]
    if len(user_requests[key]) >= RATE_LIMIT:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    user_requests[key].append(now)

# ====== Санитизация текстов ======
def sanitize_text(text: str) -> str:
    return bleach.clean(text)

# ====== Ленивая инициализация ClamAV ======
def get_clamd():
    try:
        cd = pyclamd.ClamdNetworkSocket(host="clamav", port=3310)
        cd.ping()
        return cd
    except Exception as e:
        print(f"[WARN] ClamAV not available: {e}")
        return None


# ====== CREATE REVIEW ======
@router.post(
    "/api/reviews",
    status_code=201,
    response_model=ReviewResponse,
    summary="Создать отзыв",
    description="""
    Создание нового отзыва для продукта.

    Параметры:
    - product_id: ID продукта
    - user_name: Имя пользователя (обязательно для неавторизованных)
    - user_email: Email пользователя
    - rating: Оценка от 1 до 5
    - advantages: Преимущества продукта
    - disadvantages: Недостатки продукта
    - comment: Текст отзыва
    - photos: Список фотографий (максимум 10)

    Статус нового отзыва устанавливается как `pending`.
    """
)
async def create_review(
    request: Request,
    product_id: str = Form(...),
    user_name: Optional[str] = Form(None),
    user_email: str = Form(...),   # <- всегда берём отсюда
    rating: int = Form(..., ge=1, le=5),
    advantages: Optional[str] = Form(None),
    disadvantages: Optional[str] = Form(None),
    comment: str = Form(...),
    photos: List[UploadFile] = File(default=[]),
    current_user: Optional[dict] = Depends(get_current_user)
):
    # --- Rate limiting ---
    client_ip = request.client.host
    rate_limit_key = f"{client_ip}:{user_email}"
    check_rate_limit(rate_limit_key)

    # --- Санитизация ---
    comment = sanitize_text(comment)
    advantages = sanitize_text(advantages) if advantages else None
    disadvantages = sanitize_text(disadvantages) if disadvantages else None
    user_name = sanitize_text(user_name) if user_name else None

    # --- Проверка продукта ---
    product = await db.products.find_one({"_id": ObjectId(product_id)})
    if not product:
        raise HTTPException(status_code=400, detail="Product not found")

    # --- Проверка существующего отзыва ---
    query = {"product_id": ObjectId(product_id), "user_email": user_email}
    if current_user:
        query["user_id"] = current_user["_id"]
        if not user_name:  # если не ввели имя, подставим из профиля
            user_name = current_user["username"]

    existing_review = await db.reviews.find_one(query)
    if existing_review:
        raise HTTPException(status_code=400, detail="Review already exists for this user/email")

    # --- Создание документа отзыва ---
    review_doc = {
        "product_id": ObjectId(product_id),
        "user_id": current_user["_id"] if current_user else None,
        "user_name": user_name,
        "user_email": user_email,   # <- ВСЕГДА сохраняем тот, что ввёл пользователь
        "rating": rating,
        "advantages": advantages,
        "disadvantages": disadvantages,
        "comment": comment,
        "status": "pending",
        "moderator_comment": None,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
        "moderated_at": None
    }
    result = await db.reviews.insert_one(review_doc)
    review_id = result.inserted_id

    # --- Сохранение фото ---
    saved_photos = []
    if photos:
        if len(photos) > 10:
            raise HTTPException(status_code=400, detail="Maximum 10 photos allowed")
        os.makedirs(os.path.join(UPLOAD_DIR, str(review_id)), exist_ok=True)

        ALLOWED_EXTENSIONS = (".jpg", ".jpeg", ".png")
        clamd = get_clamd()

        for photo in photos:
            filename_lower = photo.filename.lower()
            if not filename_lower.endswith(ALLOWED_EXTENSIONS):
                raise HTTPException(status_code=422, detail=f"Invalid file type: {photo.filename}")

            # --- Сканирование через stream ---
            if clamd:
                photo.file.seek(0)
                scan_result = clamd.scan_stream(photo.file.read())
                photo.file.seek(0)
                if scan_result:
                    raise HTTPException(status_code=422, detail=f"Infected file detected: {photo.filename}")
            else:
                print("[WARN] Skipping virus scan, ClamAV not available")

            # --- Сохранение файла ---
            file_path = os.path.join(UPLOAD_DIR, str(review_id), photo.filename)
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(photo.file, buffer)

            photo_id = str(ObjectId())
            saved_photos.append(ReviewPhoto(
                id=photo_id,
                thumb_url=f"/uploads/reviews/{review_id}/thumb_{photo.filename}",
                full_url=f"/uploads/reviews/{review_id}/{photo.filename}"
            ))

            await db.review_media.insert_one({
                "review_id": review_id,
                "file_path": file_path,
                "file_name": photo.filename,
                "mime_type": photo.content_type,
                "uploaded_at": datetime.utcnow()
            })

    return ReviewResponse(
        id=str(review_id),
        user_name=user_name,
        rating=rating,
        advantages=advantages,
        disadvantages=disadvantages,
        comment=comment,
        created_at=review_doc["created_at"],
        photos=saved_photos
    )

# ====== GET REVIEWS ======
@router.get(
    "/api/products/{product_id}/reviews",
    summary="Получить отзывы продукта",
    description="""
    Получение списка одобренных отзывов для конкретного продукта.

    Параметры:
    - product_id: ID продукта
    - page: Номер страницы (по умолчанию 1)
    - sort: Сортировка отзывов, возможные значения:
        - date_asc: по дате (по возрастанию)
        - date_desc: по дате (по убыванию)
        - rating_asc: по рейтингу (по возрастанию)
        - rating_desc: по рейтингу (по убыванию)
    """
)
async def get_product_reviews(product_id: str, page: int = 1, sort: str = "date_desc"):
    query = {"product_id": ObjectId(product_id), "status": "approved"}
    cursor = db.reviews.find(query)

    if sort == "date_asc":
        cursor = cursor.sort("created_at", 1)
    elif sort == "date_desc":
        cursor = cursor.sort("created_at", -1)
    elif sort == "rating_asc":
        cursor = cursor.sort("rating", 1)
    elif sort == "rating_desc":
        cursor = cursor.sort("rating", -1)

    reviews_list = []
    async for r in cursor.skip((page-1)*10).limit(10):
        photos_cursor = db.review_media.find({"review_id": r["_id"]})
        photos = []
        async for p in photos_cursor:
            photos.append({
                "id": str(p["_id"]),
                "thumb_url": p["file_path"],
                "full_url": p["file_path"]
            })
        # Санитизация на вывод
        reviews_list.append({
            "id": str(r["_id"]),
            "user_name": bleach.clean(r["user_name"]),
            "rating": r["rating"],
            "advantages": bleach.clean(r.get("advantages")) if r.get("advantages") else None,
            "disadvantages": bleach.clean(r.get("disadvantages")) if r.get("disadvantages") else None,
            "comment": bleach.clean(r["comment"]),
            "created_at": r["created_at"],
            "photos": photos
        })

    total_reviews = await db.reviews.count_documents(query)
    pipeline = [
        {"$match": query},
        {"$group": {"_id": "$rating", "count": {"$sum": 1}}}
    ]
    rating_stats_cursor = db.reviews.aggregate(pipeline)
    rating_stats = {str(d["_id"]): d["count"] async for d in rating_stats_cursor}

    average_cursor = db.reviews.aggregate([
        {"$match": query},
        {"$group": {"_id": None, "avg": {"$avg": "$rating"}}}
    ])
    avg_result = await average_cursor.to_list(length=1)
    average_rating = avg_result[0]["avg"] if avg_result else 0

    return {
        "data": reviews_list,
        "meta": {
            "current_page": page,
            "total_reviews": total_reviews,
            "average_rating": average_rating,
            "rating_stats": rating_stats
        }
    }