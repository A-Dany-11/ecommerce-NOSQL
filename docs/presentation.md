# Présentation (10 diapositives)

## 1. Titre
Moteur de recherche et d’analyse de catalogues e-commerce — [nom, groupe, date].

## 2. Problématique
Catalogues variables; recherche rapide; visibilité sur ventes réalisées. Objectif : réunir recherche produit et analyses commerciales.

## 3. Architecture
Streamlit → HTTP → FastAPI → PyMongo → MongoDB. Paramètres de connexion en variables d’environnement. [Ajouter capture réelle du diagramme ou application.]

## 4. Modèle documentaire
Collections `categories`, `products`, `orders`; attributs variables imbriqués dans produits; lignes de commande conservent ObjectId, quantité et prix d’achat.

## 5. Recherche
Recherche textuelle, catégorie, prix minimum/maximum, filtres combinés et pagination. Index composé catégorie/prix; index texte sur nom, description et tags.

## 6. Requête d’agrégation
Ventes livrées : `$match` → `$unwind` des articles → `$group`/`$sum` → `$sort`/`$limit` → `$lookup` produit. Expliquer la sortie réelle observée.

## 7. API et interface
Santé, produits, catégories, commandes et statistiques; validation Pydantic; affichage Streamlit par API HTTP. [Ajouter captures réelles.]

## 8. Aperçu de l’interface
Capture réelle du tableau de bord connectée à MongoDB (fichier `captures/tableau-de-bord.png`). Ajouter éventuellement la capture de recherche combinée (`captures/recherche-produits.png`).

## 9. Tests et résultats
MongoDB accessible; 3 catégories, 200 produits et 500 commandes. Chiffre d’affaires livré mesuré : 5 080 608 unités monétaires; 382 commandes livrées. 6 tests unitaires réussis; routes API testées en HTTP 200; simulation des commandes : 0 ajout.

## 10. Limites et perspectives
Authentification et exploitation production hors périmètre; ajouter tests d’intégration, explain, validations du schéma. Mention : IA générative utilisée comme aide à planification, développement, débogage et documentation; code vérifié et expliqué par l’étudiant.
