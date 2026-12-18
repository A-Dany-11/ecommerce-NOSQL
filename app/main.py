import os
from typing import Optional
from fastapi import FastAPI, HTTPException, Query
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from bson import ObjectId
from pydantic import BaseModel, Field
from .analytics import product_filter, revenue_pipeline, best_sellers_pipeline, monthly_sales_pipeline, serialize

URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017/")
DB_NAME = os.getenv("MONGODB_DATABASE", "ecommerce_db")
client = MongoClient(URI, serverSelectionTimeoutMS=3000)
db = client[DB_NAME]
app = FastAPI(title="Catalogue e-commerce", version="1.0")


def run(fn):
    try:
        return fn()
    except PyMongoError as exc:
        raise HTTPException(503, "MongoDB est indisponible") from exc


def validate_object_id(value: str, label: str = "Identifiant"):
    if not ObjectId.is_valid(value):
        raise HTTPException(422, f"{label} invalide")
    return ObjectId(value)


def validate_price_range(min_price, max_price):
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(422, "min_price doit être inférieur ou égal à max_price")


def validate_pagination(page, page_size):
    if page < 1 or page_size < 1 or page_size > 100:
        raise HTTPException(422, "Pagination invalide (page >= 1 et page_size entre 1 et 100)")


class ProductIn(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    category_id: str
    description: str = ""
    price: float = Field(gt=0)
    stock: int = Field(ge=0)


@app.get("/health")
def health():
    try:
        client.admin.command("ping")
        return {"api": "ok", "mongodb": "ok", "database": DB_NAME}
    except PyMongoError:
        raise HTTPException(503, "API active, MongoDB indisponible")


@app.get("/categories")
def categories():
    return run(lambda: [serialize(x) for x in db.categories.find({}, {"name": 1})])


@app.get("/products")
def products(category_id: Optional[str] = None, min_price: Optional[float] = Query(None, ge=0),
             max_price: Optional[float] = Query(None, ge=0), text: Optional[str] = None,
             page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
    validate_price_range(min_price, max_price)
    validate_pagination(page, page_size)
    if category_id:
        validate_object_id(category_id, "category_id")
    query = product_filter(category_id, min_price, max_price, text)
    def fetch():
        total = db.products.count_documents(query)
        docs = db.products.find(query).skip((page - 1) * page_size).limit(page_size)
        return {"items": [serialize(x) for x in docs], "total": total, "page": page, "page_size": page_size}
    return run(fetch)


@app.get("/products/{product_id}")
def product(product_id: str):
    product_oid = validate_object_id(product_id)
    result = run(lambda: db.products.find_one({"_id": product_oid}))
    if not result:
        raise HTTPException(404, "Produit introuvable")
    return serialize(result)


@app.post("/products", status_code=201)
def create_product(payload: ProductIn):
    category_oid = validate_object_id(payload.category_id, "category_id")
    doc = payload.model_dump()
    doc["category_id"] = category_oid
    category = run(lambda: db.categories.find_one({"_id": doc["category_id"]}, {"_id": 1}))
    if not category:
        raise HTTPException(422, "La catégorie demandée n'existe pas")
    result = run(lambda: db.products.insert_one(doc))
    return {"id": str(result.inserted_id)}


@app.put("/products/{product_id}")
def update_product(product_id: str, payload: ProductIn):
    product_oid = validate_object_id(product_id, "Identifiant produit")
    category_oid = validate_object_id(payload.category_id, "category_id")
    exists = run(lambda: db.products.find_one({"_id": product_oid}, {"_id": 1}))
    if not exists:
        raise HTTPException(404, "Produit introuvable")
    category = run(lambda: db.categories.find_one({"_id": category_oid}, {"_id": 1}))
    if not category:
        raise HTTPException(422, "La catégorie demandée n'existe pas")
    changes = payload.model_dump(exclude_unset=True)
    changes["category_id"] = category_oid
    run(lambda: db.products.update_one({"_id": product_oid}, {"$set": changes}))
    return serialize(run(lambda: db.products.find_one({"_id": product_oid})))


@app.delete("/products/{product_id}", status_code=204)
def delete_product(product_id: str):
    product_oid = validate_object_id(product_id)
    exists = run(lambda: db.products.find_one({"_id": product_oid}, {"_id": 1}))
    if not exists:
        raise HTTPException(404, "Produit introuvable")
    referenced = run(lambda: db.orders.find_one({"items.product_id": product_oid}, {"_id": 1}))
    if referenced:
        raise HTTPException(409, "Suppression refusée : le produit est référencé dans une commande")
    run(lambda: db.products.delete_one({"_id": product_oid}))
    return None


@app.get("/stats/revenue")
def revenue():
    rows = run(lambda: list(db.orders.aggregate(revenue_pipeline())))
    return serialize(rows[0] if rows else {"revenue": 0, "orders": 0})


@app.get("/stats/best-sellers")
def best_sellers(limit: int = Query(10, ge=1, le=100)):
    return run(lambda: [serialize(x) for x in db.orders.aggregate(best_sellers_pipeline(limit))])


@app.get("/stats/monthly")
def monthly():
    return run(lambda: [serialize(x) for x in db.orders.aggregate(monthly_sales_pipeline())])


@app.get("/stats/dashboard")
def dashboard():
    return run(lambda: {"products": db.products.count_documents({}), "categories": db.categories.count_documents({}),
                        "orders": db.orders.count_documents({}), "revenue": serialize(list(db.orders.aggregate(revenue_pipeline())))})


@app.get("/orders")
def orders(status: Optional[str] = None, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
    validate_pagination(page, page_size)
    if status and status not in {"delivered", "pending", "cancelled"}:
        raise HTTPException(422, "Statut invalide")
    query = {"status": status} if status else {}
    def fetch():
        return {"items": [serialize(x) for x in db.orders.find(query).skip((page-1)*page_size).limit(page_size)],
                "total": db.orders.count_documents(query), "page": page, "page_size": page_size}
    return run(fetch)
