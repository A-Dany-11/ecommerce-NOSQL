"""Smoke-test product CRUD and reference protection against a running local API."""
import os

import requests
from bson import ObjectId
from pymongo import MongoClient

api = os.getenv("API_URL", "http://127.0.0.1:8000").rstrip("/")
mongo = MongoClient(os.getenv("MONGODB_URI", "mongodb://localhost:27017/"), serverSelectionTimeoutMS=3000)
db = mongo[os.getenv("MONGODB_DATABASE", "ecommerce_db")]
before = db.products.count_documents({})
category = db.categories.find_one({}, {"_id": 1})
if not category:
    raise SystemExit("Aucune catégorie disponible pour le test CRUD.")
test_id = None
try:
    invalid = requests.get(api + "/products", params={"min_price": 900, "max_price": 100}, timeout=6)
    assert invalid.status_code == 422, invalid.text
    malformed = requests.get(api + "/products/not-an-object-id", timeout=6)
    assert malformed.status_code == 422, malformed.text

    created = requests.post(api + "/products", json={"name": "Produit test temporaire", "category_id": str(category["_id"]),
                              "description": "Contrôle CRUD automatique", "price": 1, "stock": 0}, timeout=6)
    assert created.status_code == 201, created.text
    test_id = created.json()["id"]
    updated = requests.put(api + f"/products/{test_id}", json={"name": "Produit test modifié", "category_id": str(category["_id"]),
                              "description": "Contrôle CRUD automatique", "price": 2, "stock": 1}, timeout=6)
    assert updated.status_code == 200 and updated.json()["name"] == "Produit test modifié", updated.text
    deleted = requests.delete(api + f"/products/{test_id}", timeout=6)
    assert deleted.status_code == 204, deleted.status_code
    test_id = None

    order = db.orders.find_one({"items.0.product_id": {"$exists": True}}, {"items.product_id": 1})
    referenced_id = order["items"][0]["product_id"]
    refused = requests.delete(api + f"/products/{referenced_id}", timeout=6)
    assert refused.status_code == 409, refused.text
    assert db.products.count_documents({}) == before
    print("Invalid inputs: HTTP 422; temporary POST/PUT/DELETE: successful; referenced DELETE: HTTP 409; product count unchanged:", before)
finally:
    if test_id:
        db.products.delete_one({"_id": ObjectId(test_id)})
    mongo.close()
