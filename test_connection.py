
from pymongo import MongoClient

# 1. Connexion au serveur MongoDB
client = MongoClient("mongodb://localhost:27017/")

# 2. Vérifier la connexion
try:
    client.admin.command("ping")
    print("Connexion MongoDB réussie !")

    # 3. Accéder à notre base de données
    db = client["ecommerce_db"]

    # 4. Afficher les collections
    print("Base de données :", db.name)

    print("Collections :",
          db.list_collection_names())

    # 5. Compter les documents
    print("Nombre de catégories :",
          db.categories.count_documents({}))

    print("Nombre de produits :",
          db.products.count_documents({}))

    print("Nombre de commandes :",
          db.orders.count_documents({}))

except Exception as e:
    print("Erreur :", e)

finally:
    client.close()
