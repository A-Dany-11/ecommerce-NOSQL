from pymongo import MongoClient
from faker import Faker
import random
from datetime import timezone
from pprint import pprint

fake = Faker("fr_FR")

client = MongoClient(
    "mongodb://localhost:27017/",
    serverSelectionTimeoutMS=5000
)

db = client["ecommerce_db"]

products_collection = db["products"]
orders_collection = db["orders"]

TARGET_ORDERS = 500
DRY_RUN = True

STATUSES = ["delivered", "pending", "cancelled"]
STATUS_WEIGHTS = [80, 15, 5]

products = list(products_collection.find(
    {},
    {
        "_id": 1,
        "name": 1,
        "price": 1,
        "stock": 1
    }
))

print("Nombre de produits disponibles :", len(products))

pprint(products[:3])

existing_count = orders_collection.count_documents({})

remaining_count = max(0, TARGET_ORDERS - existing_count)

print("Commandes existantes :", existing_count)
print("Commandes à générer :", remaining_count)
#00000000000000000
if not products:
    raise RuntimeError(
        "Impossible de sélectionner des produits : la collection products est vide."
    )

number_of_products = random.randint(1, min(5, len(products)))

selected_products = random.sample(
    products,
    k=number_of_products
)

print("\nNombre de produits sélectionnés :", number_of_products)
print("Produits sélectionnés pour une commande test :")
pprint(selected_products)
#00000000000000000
items = []

if not products:
    raise RuntimeError(
        "Impossible de générer des commandes : la collection products est vide."
    )


def generate_order(order_number, available_products):
    number_of_items = random.randint(
        1,
        min(5, len(available_products))
    )

    selected_products = random.sample(
        available_products,
        k=number_of_items
    )

    items = []

    for product in selected_products:
        quantity = random.randint(1, 5)

        item = {
            "product_id": product["_id"],
            "quantity": quantity,
            "unit_price": product["price"]
        }

        items.append(item)

    total = sum(
        item["unit_price"] * item["quantity"]
        for item in items
    )

    status = random.choices(
        STATUSES,
        weights=STATUS_WEIGHTS,
        k=1
    )[0]

    created_at = fake.date_time_between(
        start_date="-1y",
        end_date="now",
        tzinfo=timezone.utc
    )

    return {
        "order_number": f"CMD-{order_number:04d}",
        "items": items,
        "total": total,
        "status": status,
        "created_at": created_at
    }


new_orders = []

for index in range(remaining_count):
    order_number = existing_count + index + 1
    order = generate_order(order_number, products)
    new_orders.append(order)


print("\nCommandes préparées :", len(new_orders))

if new_orders:
    print("\nAperçu de la première commande :")
    pprint(new_orders[0])

    status_counts = {
        status: sum(
            1 for order in new_orders
            if order["status"] == status
        )
        for status in STATUSES
    }

    print("\nRépartition des statuts :")
    pprint(status_counts)

    if DRY_RUN:
        print("\nMode test actif : aucune commande n'a été insérée.")
    else:
        index_name = orders_collection.create_index(
            "order_number",
            unique=True
        )
        print("Index unique utilisé :", index_name)

        result = orders_collection.insert_many(new_orders)

        print("Commandes insérées :", len(result.inserted_ids))
        print(
            "Nombre total de commandes :",
            orders_collection.count_documents({})
        )
else:
    print("Aucune commande à ajouter : l'objectif est déjà atteint.")


client.close()