from pymongo import MongoClient  #pour se connecter à MongoDB
from faker import Faker #pour générer des données faictives
import random # pour générer des nombres aléatoires
from datetime import datetime,  timezone # pour gérer les dates et heures // gerer les dates en UTC
from pprint import pprint
fake  = Faker("fr_FR")

client = MongoClient(
    "mongodb://localhost:27017/",
    serverSelectionTimeoutMS=5000
)

db = client["ecommerce_db"]

products_collection = db["products"]
categories_collection = db["categories"]

TARGET_PRODUCTS = 200

#Récupération des catégories
categories = list(categories_collection.find({}))
for category in categories:
    print(category["name"], category["_id"])

#Calculer le nombre de produits à générer
existing_count = products_collection.count_documents({})
remaining_count = max(0, TARGET_PRODUCTS - existing_count)

print("produits existants :", existing_count)
print("produits à générer :", remaining_count)

PRODUCT_TYPES = {
    "Informatique": [
        "Ordinateur portable",
        "Clavier mécanique",
        "Souris sans fil",
        "Écran",
        "Disque SSD",
        "Casque audio"
    ],

    "Téléphones": [
        "Smartphone",
        "Chargeur",
        "Coque de protection",
        "Écouteurs Bluetooth",
        "Batterie externe"
    ],

    "Maison": [
        "Cafetière",
        "Aspirateur",
        "Mixeur",
        "Lampe LED",
        "Bouilloire électrique"
    ]
}

PRICE_RANGES = {
    "Ordinateur portable": (3000, 15000),
    "Clavier mécanique": (200, 1200),
    "Souris sans fil": (80, 600),
    "Écran": (800, 5000),
    "Disque SSD": (250, 2000),
    "Casque audio": (150, 1500),

    "Smartphone": (1000, 12000),
    "Chargeur": (50, 350),
    "Coque de protection": (30, 250),
    "Écouteurs Bluetooth": (100, 1500),
    "Batterie externe": (100, 600),

    "Cafetière": (300, 3000),
    "Aspirateur": (500, 4000),
    "Mixeur": (200, 1500),
    "Lampe LED": (50, 500),
    "Bouilloire électrique": (100, 800)
}

def generate_attributes(product_type):

    attributes = {
        "brand": random.choice([
            "TechPro", "Nova", "SmartPlus",
            "Nexora", "Electra"
        ]),
        "color": random.choice([
            "Noir", "Blanc", "Gris", "Bleu"
        ])
    }

    if product_type == "Ordinateur portable":
        attributes.update({
            "ram_gb": random.choice([8, 16, 32]),
            "storage_gb": random.choice([256, 512, 1024]),
            "processor": random.choice([
                "Intel i5", "Intel i7", "AMD Ryzen 5"
            ])
        })

    elif product_type == "Smartphone":
        attributes.update({
            "battery_mah": random.choice([4000, 4500, 5000]),
            "screen_inches": random.choice([6.1, 6.5, 6.7]),
            "storage_gb": random.choice([64, 128, 256])
        })

    elif product_type == "Clavier mécanique":
        attributes.update({
            "switch_type": random.choice([
                "Red", "Blue", "Brown"
            ]),
            "rgb": random.choice([True, False])
        })

    elif product_type == "Cafetière":
        attributes.update({
            "power_w": random.choice([800, 1000, 1500]),
            "capacity_l": random.choice([0.8, 1.2, 1.5])
        })

    elif product_type == "Chargeur":
        attributes.update({
            "power_w": random.choice([15, 20, 30, 65]),
            "connector": random.choice(["USB-C", "Micro-USB"])
        })

    elif product_type == "Écran":
        attributes.update({
            "screen_inches": random.choice([24, 27, 32]),
            "resolution": random.choice([
                "Full HD", "QHD", "4K"
            ])
        })

    return attributes


def generate_product():

    category = random.choice(categories)
    category_name = category["name"]

    product_type = random.choice(
        PRODUCT_TYPES[category_name]
    )

    min_price, max_price = PRICE_RANGES[product_type]

    price = random.randint(min_price, max_price)
    stock = random.randint(0, 150)

    attributes = generate_attributes(product_type)

    product = {
        "name": f"{product_type} {attributes['brand']}",
        "category_id": category["_id"],
        "description": fake.sentence(nb_words=10),
        "price": price,
        "stock": stock,
        "attributes": attributes,
        "tags": [
            category_name.lower(),
            product_type.lower(),
            attributes["brand"].lower()
        ],
        "created_at": datetime.now(timezone.utc)
    }

    return product
new_products = []

#generation des 200 produits
for i in range(remaining_count):

    product = generate_product()

    new_products.append(product)

print("Nombre de produits générés :", len(new_products))

pprint(new_products[:3])
#Cette instruction envoie les produits à MongoDB.
if new_products:

    result = products_collection.insert_many(new_products)

    print("Produits insérés :", len(result.inserted_ids))

else:

    print("Le catalogue contient déjà suffisamment de produits.")

print("Total des produits :", products_collection.count_documents({}))

client.close()