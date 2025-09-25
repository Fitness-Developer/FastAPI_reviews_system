from fastapi import FastAPI
from routers import auth, products, review, admin

app = FastAPI(title="FastAPI + MongoDB + JWT + Reviews")

# Подключаем роутеры
app.include_router(auth.router)
app.include_router(products.router)
app.include_router(review.router)
app.include_router(admin.router)