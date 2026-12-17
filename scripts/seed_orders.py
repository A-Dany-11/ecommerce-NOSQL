"""Generate synthetic orders up to a target; dry-run unless --apply is passed."""
import argparse
import os
import random
from datetime import datetime, timezone
from decimal import Decimal

from bson import ObjectId
from faker import Faker
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError, PyMongoError

fake = Faker("fr_FR")
TARGET_ORDERS = 500
STATUSES = ["delivered", "pending", "cancelled"]
STATUS_WEIGHTS = [80, 15, 5]


def generate_order(order_number, products):
    selected = random.sample(products, random.randint(1, min(5, len(products))))
    items = [{"product_id": p["_id"], "quantity": random.randint(1, 5),
              "unit_price": p["price"]} for p in selected]
    total = sum((Decimal(str(i["unit_price"])) * i["quantity"] for i in items), Decimal("0"))
    return {"order_number": f"CMD-{order_number:04d}", "items": items,
            "total": float(total), "status": random.choices(STATUSES, STATUS_WEIGHTS)[0],
            "created_at": fake.date_time_between(start_date="-1y", end_date="now", tzinfo=timezone.utc)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Insert missing orders (default is simulation)")
    args = parser.parse_args()
    client = MongoClient(os.getenv("MONGODB_URI", "mongodb://localhost:27017/"), serverSelectionTimeoutMS=4000)
    try:
        client.admin.command("ping")
        db = client[os.getenv("MONGODB_DATABASE", "ecommerce_db")]
        orders, products_col = db.orders, db.products
        products = list(products_col.find({}, {"_id": 1, "price": 1}))
        existing_count = orders.count_documents({})
        remaining = max(0, TARGET_ORDERS - existing_count)
        existing_numbers = [
            int(doc["order_number"][4:])
            for doc in orders.find({"order_number": {"$regex": r"^CMD-[0-9]+$"}}, {"order_number": 1})
        ]
        start = max([existing_count, *existing_numbers], default=existing_count) + 1

        if remaining and not products:
            raise RuntimeError("Aucun produit disponible pour générer les commandes.")
        planned = [generate_order(start + i, products) for i in range(remaining)]
        print(f"Catégories: {db.categories.count_documents({})} | Produits: {len(products)} | Commandes existantes: {existing_count}")
        print(f"Cible: {TARGET_ORDERS} | Commandes à ajouter: {len(planned)} | Mode: {'INSERTION' if args.apply else 'SIMULATION'}")
        if planned:
            first = planned[0].copy()
            first["items"] = [{**i, "product_id": str(i["product_id"])} for i in first["items"]]
            print("Aperçu (1 commande):", first)
        print("Statuts prévus:", {s: sum(o["status"] == s for o in planned) for s in STATUSES})
        if args.apply and planned:
            # Check existing duplicates before attempting the required unique index.
            dup = list(orders.aggregate([{"$group": {"_id": "$order_number", "n": {"$sum": 1}}},
                                         {"$match": {"n": {"$gt": 1}}}, {"$limit": 5}]))
            if dup:
                raise RuntimeError(f"Doublons order_number préexistants; aucune correction automatique: {dup}")
            orders.create_index("order_number", unique=True)
            try:
                orders.insert_many(planned, ordered=True)
            except DuplicateKeyError as exc:
                raise RuntimeError("Conflit d'identifiant: aucune commande existante supprimée; relancer après inspection.") from exc
            print("Total vérifié après insertion:", orders.count_documents({}))
        elif not args.apply:
            print("Simulation: aucune insertion effectuée.")
        else:
            print("Cible atteinte ou dépassée: aucune insertion effectuée.")
    except PyMongoError as exc:
        raise SystemExit(f"MongoDB indisponible ou erreur MongoDB: {exc}")
    finally:
        client.close()


if __name__ == "__main__":
    main()
