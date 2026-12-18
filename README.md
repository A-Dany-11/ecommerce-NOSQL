# Moteur de recherche et d’analyse de catalogues e-commerce

Prototype universitaire NoSQL en Python, MongoDB, FastAPI et Streamlit. Le schéma reprend celui de `scripts/seed_products.py` : produits avec `category_id` (ObjectId), `price`, `stock`, `tags`; commandes avec `order_number`, `items`, `total`, `status`, `created_at`.

## Prérequis et installation

- Python 3.9 ou plus récent et MongoDB local démarré sur `mongodb://localhost:27017/`.
- Dans PowerShell, depuis la racine :

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Configuration facultative : `$env:MONGODB_URI='mongodb://localhost:27017/'`, `$env:MONGODB_DATABASE='ecommerce_db'`, `$env:API_URL='http://localhost:8000'`. Aucun secret n’est requis pour MongoDB local.

## Données

Génération catalogue (script existant) : `python scripts/seed_products.py`. Le générateur de commandes simule par défaut et complète jusqu’à 500 seulement avec `--apply` :

```powershell
python scripts/seed_orders.py
python scripts/seed_orders.py --apply
```

Il ne supprime aucune donnée. Vérifie les nombres avant/après avec `python test_connection.py`. Une contrainte unique sur `order_number` empêche les répétitions; les doublons préexistants bloquent l’insertion et doivent être examinés manuellement.

## Démarrage

Deux terminaux depuis la racine :

```powershell
uvicorn app.main:app --reload
streamlit run streamlit_app.py
```

L’API interactive est à `http://localhost:8000/docs`; l’interface est généralement à `http://localhost:8501`. Le fichier `.streamlit/config.toml` fixe un thème clair cohérent pour les démonstrations.

## Routes principales

- `GET /health`, `GET /categories`
- `GET /products?text=clavier&category_id=<ObjectId>&min_price=100&max_price=1000&page=1&page_size=20`
- `GET /products/{product_id}`, `POST /products`
- `PUT /products/{product_id}`, `DELETE /products/{product_id}` (refus si une commande référence le produit)
- `GET /stats/dashboard`, `/stats/revenue`, `/stats/best-sellers?limit=10`, `/stats/monthly`
- `GET /orders?status=delivered&page=1&page_size=20`

Les recherches textuelles requièrent la création d’index de texte (voir script ci-dessous). Lancer `ensure_indexes` depuis un shell Python après avoir confirmé l’accès à la base : `from app.analytics import ensure_indexes; from pymongo import MongoClient; ensure_indexes(MongoClient().ecommerce_db)`.

## Tests et validation

```powershell
python -m pytest tests\test_analytics.py -q
python -m compileall -q app scripts streamlit_app.py
python scripts/verify_api_crud.py
```

`verify_api_crud.py` suppose que l’API, MongoDB et une catégorie sont accessibles. Il crée un produit temporaire, le modifie puis le supprime, vérifie le refus de suppression d’un produit référencé, et contrôle que le nombre de produits revient à sa valeur initiale.

Compilation des livrables LaTeX (depuis la racine, avec MiKTeX/TeX Live) :

```powershell
pdflatex -interaction=nonstopmode -halt-on-error -output-directory=docs docs\rapport.tex
pdflatex -interaction=nonstopmode -halt-on-error -output-directory=docs docs\presentation.tex
```

Les tests unitaires des pipelines et des paramètres invalides ne nécessitent pas MongoDB. Les routes et agrégations peuvent être contrôlées sur la base locale avec les tests d’intégration. Les opérations analytiques ne comptent comme ventes que les commandes `delivered`; `pending` et `cancelled` sont exclues du chiffre d’affaires, des produits vendus et des séries mensuelles.

## Démonstration (3 minutes)

1. Démarrer MongoDB, vérifier `python test_connection.py` et consulter les comptes. Si les données manquent, créer les catégories/produits selon votre jeu initial puis simuler les commandes avant de décider de l’insertion.
2. Démarrer l’API et Streamlit; montrer le tableau de bord et les commandes.
3. Montrer la recherche déjà préremplie (clavier, Informatique, 100 à 1000), modifier un filtre et ouvrir une fiche produit.
4. Dans la gestion du catalogue, créer un produit de démonstration, le modifier, puis le supprimer s’il n’est référencé par aucune commande.
5. Montrer `/stats/best-sellers` et expliquer `$match`, `$unwind`, `$group`, `$sum`, `$sort`, `$limit`, `$lookup`.

## Structure

`app/analytics.py` contient les filtres, pipelines et index; `app/main.py` contient l’API; `streamlit_app.py` est le client HTTP; `scripts/` contient les scripts de données; `docs/` contient les supports universitaires.
