"""Reusable MongoDB queries for the observed product/order schema."""
from bson import ObjectId


def product_filter(category_id=None, min_price=None, max_price=None, text=None):
    query = {}
    if category_id:
        query["category_id"] = ObjectId(category_id)
    if min_price is not None or max_price is not None:
        query["price"] = {}
        if min_price is not None:
            query["price"]["$gte"] = min_price
        if max_price is not None:
            query["price"]["$lte"] = max_price
    if text:
        query["$text"] = {"$search": text}
    return query


def revenue_pipeline():
    return [{"$match": {"status": "delivered"}}, {"$group": {"_id": None, "revenue": {"$sum": "$total"}, "orders": {"$sum": 1}}}]


def best_sellers_pipeline(limit=10):
    return [{"$match": {"status": "delivered"}}, {"$unwind": "$items"},
            {"$group": {"_id": "$items.product_id", "units_sold": {"$sum": "$items.quantity"},
                        "revenue": {"$sum": {"$multiply": ["$items.quantity", "$items.unit_price"]}}}},
            {"$sort": {"units_sold": -1}}, {"$limit": limit},
            {"$lookup": {"from": "products", "localField": "_id", "foreignField": "_id", "as": "product"}},
            {"$unwind": {"path": "$product", "preserveNullAndEmptyArrays": True}},
            {"$project": {"_id": 0, "product_id": "$_id", "name": "$product.name", "units_sold": 1, "revenue": 1}}]


def monthly_sales_pipeline():
    return [{"$match": {"status": "delivered"}},
            {"$group": {"_id": {"$dateToString": {"format": "%Y-%m", "date": "$created_at"}},
                        "revenue": {"$sum": "$total"}, "orders": {"$sum": 1}}},
            {"$sort": {"_id": 1}}, {"$project": {"_id": 0, "month": "$_id", "revenue": 1, "orders": 1}}]


def serialize(value):
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, dict):
        return {k: serialize(v) for k, v in value.items()}
    if isinstance(value, list):
        return [serialize(v) for v in value]
    return value


def ensure_indexes(db):
    db.products.create_index([("category_id", 1), ("price", 1)])
    db.products.create_index("name")
    # MongoDB permits only one text index per collection; preserve any existing one.
    existing = db.products.index_information()
    if not any(any(direction == "text" for _, direction in spec.get("key", [])) for spec in existing.values()):
        db.products.create_index([("name", "text"), ("description", "text"), ("tags", "text")], name="product_text")
    db.orders.create_index("order_number", unique=True)
    db.orders.create_index([("status", 1), ("created_at", 1)])
