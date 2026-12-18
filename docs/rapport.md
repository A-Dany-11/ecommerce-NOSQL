# Rapport technique — Moteur de recherche et d’analyse de catalogues e-commerce

> Version compilée en 10 pages. Les logos et les informations d'identification restent à ajouter par l'étudiant.

## 1. Contexte

Le commerce en ligne produit des catalogues qui évoluent rapidement : nouveaux articles, catégories, prix, disponibilité et commandes. Une application de catalogue doit répondre à des questions opérationnelles simples (retrouver un produit, comparer les prix) et à des questions commerciales (quels articles se vendent, quel chiffre d’affaires a été réalisé). Ce projet construit un prototype qui réunit une base documentaire, une API et une interface de démonstration.

## 2. Problématique

Comment stocker des produits aux attributs variables tout en fournissant des recherches combinées et des analyses de commandes compréhensibles ? Un modèle relationnel peut représenter ces données, mais les caractéristiques propres à chaque famille de produits conduisent à plusieurs colonnes optionnelles ou à des tables d’attributs. MongoDB permet de conserver les attributs facultatifs dans un document produit, tout en offrant des agrégations pour analyser les lignes d’achat.

## 3. Objectifs et besoins

Le prototype vise un catalogue synthétique d’au moins 200 produits, des catégories, des commandes, la recherche par texte/catégorie/prix, la pagination, des indicateurs de ventes et une interface utilisable pendant une soutenance. Les commandes synthétiques ont un identifiant métier, une date UTC, des lignes avec quantité et prix d’achat, un total calculé et un statut. Les données sont fictives.

Les besoins sont répartis en trois groupes. Le besoin de consultation comprend la liste des catégories, la fiche d’un produit, une recherche textuelle, un intervalle de prix et la combinaison de plusieurs critères. La pagination évite d’envoyer tout le catalogue à chaque requête. Le besoin analytique couvre la somme des ventes réalisées, les quantités par produit et une comparaison temporelle mensuelle. Enfin, le besoin de démonstration impose des opérations reproductibles, des erreurs compréhensibles et une procédure d’installation courte.

Les principaux critères d’acceptation sont vérifiables : une requête à prix minimal et maximal renvoie seulement les documents compris dans l’intervalle; un identifiant invalide est rejeté; une page retourne au plus la taille demandée; une commande conserve son prix d’achat même si le prix courant change; les agrégations ignorent les statuts non livrés. La cible de génération est un nombre total de commandes et non une quantité à ajouter à chaque lancement.

## 4. Choix de MongoDB

MongoDB stocke les entités sous forme de documents BSON. Le document produit peut contenir un sous-document `attributes` variable (par exemple mémoire vive pour un ordinateur ou capacité pour une cafetière), sans imposer la même liste de champs à tous les produits. Les identifiants `ObjectId` relient les produits aux catégories et aux lignes de commande. Cette souplesse facilite l’évolution du catalogue; elle demande en contrepartie de valider les champs dans l’application et de créer des index cohérents avec les requêtes.

Le modèle mélange l’intégration et la référence. Les attributs qui ne servent qu’à décrire un produit sont intégrés dans ce document, car ils sont consultés avec le produit. Une commande contient plusieurs lignes, intégrées dans `items`, pour préserver l’unité métier de la commande et permettre le calcul des ventes par article avec `$unwind`. Les produits ne sont pas recopiés dans la commande : leur ObjectId est référencé, tandis que `unit_price` est une copie historique nécessaire pour ne pas recalculer une ancienne facture au prix actuel. Cette décision évite un tableau de lignes dispersées et préserve le prix appliqué.

Les contraintes de cohérence restent importantes malgré la souplesse documentaire. Le générateur contrôle la quantité positive et le total; l’API valide les valeurs envoyées au point d’entrée de création. Une future version pourrait ajouter une validation `$jsonSchema` directement au niveau de la collection pour imposer aussi les types et les champs requis lors d’écritures externes à l’application.

## 5. Architecture

Le flux prévu est Streamlit → HTTP → FastAPI → PyMongo → MongoDB. `app/analytics.py` centralise les filtres et pipelines; `app/main.py` expose l’API; `streamlit_app.py` consomme cette API. Les variables `MONGODB_URI` et `MONGODB_DATABASE` configurent la connexion sans secret intégré au code. Le générateur est séparé de l’application et exige `--apply` pour toute insertion.

Les captures réelles du tableau de bord et de la recherche sont intégrées depuis `docs/captures/`.

La séparation de l’interface et de la base donne une frontière claire : Streamlit ne reçoit que des réponses HTTP et n’a pas à connaître PyMongo. FastAPI centralise la validation et les réponses JSON. Le module analytics peut être réutilisé par plusieurs routes et testé sans démarrer le serveur MongoDB lorsque le test porte sur la forme des filtres ou des pipelines. La variable d’URI permet de passer d’une instance locale à un environnement de démonstration sans modifier le code source.

Le point de santé `/health` vérifie deux choses distinctes : l’application répond, et le serveur MongoDB répond à `ping`. En cas de panne, l’API retourne un statut HTTP d’indisponibilité; l’interface présente un message et l’utilisateur peut relancer son action après redémarrage. Les erreurs ne révèlent pas les informations de connexion.

## 6. Modèle documentaire

Un produit contient `_id`, `name`, `category_id`, `description`, `price`, `stock`, `attributes`, `tags` et `created_at`, selon le script du dépôt. Une catégorie possède notamment `_id` et `name`. Une commande contient `order_number`, `items`, `total`, `status` et `created_at`. Chaque entrée de `items` conserve `product_id`, `quantity`, `unit_price`; le prix mémorisé est celui au moment de l’achat. L’ObjectId produit permet le rapprochement sans recopier tout le document produit dans chaque vente.

La génération vise 500 commandes au total. Elle compte d’abord les documents, crée seulement le nombre manquant et propose un aperçu en simulation. L’index unique sur `order_number` rend les répétitions détectables. La collection n’est jamais vidée par le script.

Un exemple conceptuel de ligne est `{product_id: ObjectId(...), quantity: 2, unit_price: 1299}`. Le total est la somme des produits quantité × prix unitaire. Les dates sont produites avec le fuseau UTC afin de réduire les ambiguïtés de fuseau lors de regroupements. Les statuts `delivered`, `pending` et `cancelled` représentent les issues synthétiques du cycle de commande. Les données sont uniquement destinées à la démonstration et ne décrivent pas des clients réels.

Les relations ne sont pas des clés étrangères au sens d’une base relationnelle. Une référence `category_id` ou `product_id` peut techniquement pointer vers un document absent; les imports doivent donc respecter l’ordre et la cohérence du jeu de données. L’analyse des meilleures ventes utilise `$lookup` pour retrouver le nom du produit au moment de la consultation. Si un produit est désactivé dans une vraie application, une suppression logique serait préférable pour conserver les références historiques.

## 7. Requêtes et opérations NoSQL

Les filtres de produits combinent `category_id`, `$gte` et `$lte` sur `price`; les filtres s’additionnent dans un même document MongoDB. La recherche textuelle s’appuie sur `$text` et un index texte sur nom, description et tags. Un index composé catégorie/prix vise les recherches fréquentes.

Les analyses commerciales appliquent d’abord `$match` sur `status: delivered`. Cette règle métier considère uniquement les commandes livrées comme ventes réalisées; les commandes en attente ou annulées sont exclues. Le chiffre d’affaires utilise `$group` et `$sum` sur `total`. Le classement déroule `items` avec `$unwind`, regroupe par ObjectId produit, additionne quantités/prix, trie avec `$sort`, limite avec `$limit` puis complète le nom par `$lookup`. L’évolution mensuelle groupe les dates avec `$dateToString`.

Ces pipelines utilisent au moins sept opérations significatives : recherche filtrée, intervalle de prix, filtre combiné, recherche textuelle, revenu agrégé, classement et série mensuelle. Les fonctionnalités propres à MongoDB présentées sont les pipelines d’agrégation et les index (dont index texte et index unique). `$in` peut sélectionner plusieurs catégories si le besoin est ajouté; il n’est pas nécessaire au filtre unitaire actuel.

L’ordre des étapes a un effet sur la quantité de données traitées. Le `$match` de statut est placé au début des pipelines analytiques afin d’écarter les commandes qui ne sont pas des ventes avant de dérouler les lignes. `$unwind` transforme temporairement chaque élément du tableau `items` en document de travail, ce qui rend possible le groupement par produit. `$group` construit une ligne de résultat par identifiant, et `$sum` additionne soit les commandes, soit les montants ou quantités. `$sort` rend le classement déterministe et `$limit` réduit la réponse. Le `$lookup` n’est fait qu’après le classement pour limiter le travail de jointure.

Pour une période mensuelle, `$dateToString` convertit la date BSON en clé de regroupement telle que `2026-04`; les mois sont ensuite triés chronologiquement. Le calcul suppose que `created_at` est de type date MongoDB et que les dates ont été enregistrées en UTC. Si des documents historiques utilisent une chaîne de caractères ou un autre nom de champ, ils doivent être migrés ou le pipeline doit être adapté après inspection.

L’index composé `{category_id: 1, price: 1}` correspond à la recherche combinant une égalité de catégorie et une plage sur le prix. L’index unique de `order_number` applique l’unicité métier à la base. Un seul index texte est autorisé par collection MongoDB; le helper vérifie les index présents et évite d’en créer un second si un index texte existe déjà. Avant une indexation unique sur une collection contenant des doublons, MongoDB refuse la création. Le programme doit alors signaler le blocage, laisser les documents intacts et demander une résolution explicite.

Pour la soutenance, on peut comparer une requête avec `explain("executionStats")` avant et après index. Il faut noter le `winningPlan`, le nombre de clés et de documents examinés, puis conserver la même requête et le même jeu de données lors de la comparaison. Les mesures ne sont pas renseignées dans ce rapport tant que MongoDB n’a pas été démarré et le test exécuté.

## 8. API et interface

FastAPI valide pagination et bornes de prix, refuse un identifiant ObjectId mal formé, renvoie 404 si le produit n’existe pas et transforme les ObjectId en chaînes pour JSON. La route santé teste la connexion. Streamlit appelle uniquement l’API HTTP et affiche un message si celle-ci est arrêtée. Les routes de création et modification valident le nom, le prix, le stock et la catégorie. La suppression est refusée si un produit est référencé par une commande.

Les captures d'écran du tableau de bord, de la recherche combinée, des commandes et de la gestion des produits montrent l'interface en fonctionnement avec la base locale.

Les paramètres de pagination sont bornés par validation; la taille maximale évite une réponse arbitrairement grande. La recherche vérifie que `min_price` ne dépasse pas `max_price`. Un ObjectId mal formé renvoie une erreur de validation plutôt qu’une exception non traitée, tandis qu’un identifiant correct mais absent renvoie 404. Les objets BSON sont convertis en chaînes avant leur sérialisation JSON.

L’interface rassemble quatre parcours : indicateurs, recherche, consultation des commandes et gestion du catalogue. Le filtre de catégorie est alimenté par la route `/categories`; le texte et les bornes de prix sont ensuite transmis ensemble à `/products`. Le tableau de commandes permet de sélectionner un statut. Les formulaires de gestion permettent de créer, modifier et demander la suppression d'un produit; une suppression d'un article encore référencé est bloquée par l'API.

Les routes POST et PUT valident les champs et la catégorie avant l'écriture. La route DELETE contrôle les références dans `orders.items.product_id` et répond 409 si le produit figure dans l'historique.

## 9. Tests et résultats

Dans l'environnement de travail, la compilation Python s'est terminée sans erreur et 6 tests unitaires ont réussi. MongoDB a ensuite été accessible en local : la base contient 3 catégories, 200 produits et 500 commandes. Les index attendus étaient présents et aucun numéro dupliqué n'a été observé. Les routes de santé, catégories, produits, statistiques et commandes testées avec FastAPI ont répondu HTTP 200. Un test API a créé, modifié puis supprimé son propre produit temporaire; le nombre final de produits est resté à 200. La suppression d'un vrai produit référencé a reçu HTTP 409 et le document a été conservé. Le chiffre d'affaires livré mesuré est de 5 080 608 unités monétaires pour 382 commandes livrées. Le mode simulation a prévu zéro ajout et n'a rien inséré.

Les tests unitaires indépendants de MongoDB vérifient la forme du filtre composé, la règle `delivered`, les étapes des pipelines, et les validations de prix, pagination, ObjectId et modèle produit. Un test de fumée séparé, dirigé vers l'API et MongoDB locaux, contrôle le CRUD et la protection des références. La compilation Python contrôle la syntaxe des modules. Les captures confirment que les principales vues Streamlit ont été rendues dans un navigateur.

Résumé des validations exécutées :

| Vérification | Commande | Résultat réellement obtenu |
| --- | --- | --- |
| Syntaxe Python | `python -m compileall -q app scripts streamlit_app.py tests` | Réussi, code de sortie 0 |
| Tests unitaires ciblés | `python -m pytest tests/test_analytics.py -q` | 6 réussis |
| Import et liste des routes | `python -c "from app.main import app; ..."` | Réussi; les routes apparaissent |
| Connexion MongoDB et volumes | `python test_connection.py` et comptage PyMongo | 3 catégories, 200 produits, 500 commandes |
| Routes et agrégations | Client de test FastAPI contre MongoDB local | Toutes les routes testées HTTP 200 |
| Générateur simulation | `python scripts/seed_orders.py` | 0 commande à ajouter; aucune insertion |
| CRUD API + intégrité des références | `python scripts/verify_api_crud.py` | POST/PUT/DELETE réussis sur produit temporaire; DELETE référencé HTTP 409; compte revenu à 200 |
| Interface Streamlit | Démarrage local et capture navigateur | Tableau de bord, recherche, commandes et gestion capturés |

Les captures présentes ne remplacent pas la démonstration fonctionnelle en direct demandée par l'enseignant.

## 10. Limites

L’application suppose les collections et champs prévus par les scripts; les données historiques doivent être inspectées avant tout déploiement. Le mode texte nécessite un index texte compatible avec les index déjà présents. La gestion d’erreurs et la validation couvrent les cas principaux, mais il ne s’agit pas d’un système de production : authentification, autorisations, journalisation avancée, sauvegarde et contrôle de concurrence restent à étudier. Les montants sont des nombres synthétiques et aucune devise n'est indiquée dans les documents.

Le projet ne met pas en place une authentification, une autorisation par rôle, une limitation de débit ou une gestion de secrets distants, car ces mécanismes ne sont pas requis pour une démonstration locale. Le générateur peut créer un historique synthétique, mais les proportions de statut et les distributions sont arbitraires. Elles ne doivent pas être interprétées comme des indicateurs de marché. Les tests automatisés portent principalement sur les requêtes construites; un environnement MongoDB isolé est nécessaire pour valider les comportements d’intégration et les performances.

## 11. Perspectives

Ajouter des filtres multicatégories `$in`, des validations de schéma MongoDB, des tests d’intégration isolés, l’analyse `explain()` des requêtes, des graphiques filtrables, la modification contrôlée du catalogue et des exports. Une prochaine version pourrait documenter les performances avec des mesures reproduites sur un jeu de données clairement décrit.

Une suite de travaux réalistes serait de commencer par un test de bout en bout dans une base dédiée, puis de capturer le plan d’exécution des requêtes indexées. Ensuite, les validations de document pourraient formaliser le schéma, tandis qu’un fichier de configuration d’exemple expliquerait les variables sans contenir de valeurs sensibles. Le tableau de bord pourrait proposer une période de dates et afficher le nombre de commandes annulées séparément, en gardant le chiffre d’affaires reconnu limité aux commandes livrées. Enfin, l’étudiant pourrait comparer une recherche avec et sans index sur un jeu de taille contrôlée et présenter le nombre de documents examinés.

## 12. Usage d’une IA générative

Une IA générative a servi d’aide à la planification, à l’implémentation, au débogage et à la rédaction de la documentation. Le code et les résultats doivent être relus, exécutés et compris par l’étudiant; les résultats mentionnés dans la version finale sont ceux effectivement observés dans l’environnement de démonstration.

## Conclusion

Le projet assemble un modèle documentaire adaptable, des opérations MongoDB au-delà du CRUD, une API REST et une interface de recherche et de gestion. Les volumes, index, routes et opérations CRUD ont été vérifiés sur la base locale; la démonstration orale reste à exécuter devant l'enseignant.
