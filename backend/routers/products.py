from fastapi import APIRouter
from database import db
from typing import List
from schemas.product import Product,ProductResponse
router = APIRouter()

@router.get("/products", response_model=List[ProductResponse])
async def get_products():
    products = []
    async for product in db.products.find():
        product["id"] = str(product["_id"])
        products.append(ProductResponse(**product))
    return products

@router.post("/products", response_model=ProductResponse)
async def create_product(product: Product):
    result = await db.products.insert_one(product.dict())
    created = await db.products.find_one({"_id": result.inserted_id})
    created["id"] = str(created["_id"])
    return ProductResponse(**created)