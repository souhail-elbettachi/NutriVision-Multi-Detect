# NutriVision Pro

[![tests](https://github.com/souhail-elbettachi/NutriVision-Multi-Detect/actions/workflows/tests.yml/badge.svg)](https://github.com/souhail-elbettachi/NutriVision-Multi-Detect/actions/workflows/tests.yml)

Application Flask qui détecte les aliments d'un repas sur une photo (YOLOv8), estime les apports
nutritionnels et affiche des alertes selon le profil de l'utilisateur.

> **Projet académique.** Les valeurs et les alertes sont indicatives. En cas d'allergie ou de
> maladie, elles ne remplacent ni la lecture des étiquettes ni l'avis d'un professionnel de santé.

![Analyse d'une photo d'œufs avec une allergie aux œufs dans le profil](docs/images/analyse.png)

## Fonctionnalités

- Détection de plusieurs aliments sur une image, parmi 43 aliments
- Calories, protéines, glucides, lipides et sodium
- Alertes : allergies (saisies en français ou en anglais), diabète, hypertension, repas trop calorique
- Suivi du jour : objectif, calories consommées et calories restantes
- Comptes utilisateurs, profil de santé et historique des analyses

## Fonctionnement

1. L'utilisateur remplit son profil (âge, poids, taille, allergies, maladies).
2. Il envoie une photo ; YOLOv8 renvoie les aliments et leur nombre.
3. Chaque aliment est relié à la table `data/nutrition.csv` (valeurs pour 100 g).
4. `app/health.py` compare le repas au profil et produit les alertes et les conseils.

Le besoin calorique est le métabolisme de base selon la formule de Harris-Benedict révisée :

- Homme : 13,397 × poids + 4,799 × taille − 5,677 × âge + 88,362
- Femme : 9,247 × poids + 3,098 × taille − 4,330 × âge + 447,593
- Profil incomplet : 2 200 kcal par défaut

## Installation (Python 3.11 ou plus)

    git clone https://github.com/souhail-elbettachi/NutriVision-Multi-Detect.git
    cd NutriVision-Multi-Detect
    python -m venv .venv
    source .venv/bin/activate        # Windows : .venv\Scripts\activate
    pip install -r requirements.txt
    flask --app run db upgrade
    python run.py

Puis ouvrir http://127.0.0.1:5000. À la première analyse, le modèle est téléchargé depuis le dataset
Kaggle [food-ingred-dataset](https://www.kaggle.com/datasets/noalianore/food-ingred-dataset).
Pour utiliser un autre modèle, indiquer son chemin dans `MODEL_PATH`.

En production, définir aussi `SECRET_KEY` ; sinon une clé aléatoire est créée à chaque démarrage et
les utilisateurs doivent se reconnecter.

## Organisation

| Fichier | Rôle |
|---|---|
| `app/detector.py` | chargement du modèle et détection |
| `app/nutrition.py` | valeurs nutritionnelles et besoins journaliers |
| `app/health.py` | alertes et recommandations |
| `app/routes.py` | pages web |
| `app/models.py` | utilisateurs et analyses |
| `migrations/` | schéma de la base |
| `tests/` | tests |

## Tests

    python -m pytest

## Limites

- Chaque aliment détecté compte pour 100 g : la taille des portions n'est pas estimée.
- Le modèle YOLO utilisé est celui fourni avec le dataset Kaggle.
- La détection se trompe parfois : sur une photo de bacon, le modèle a reconnu un champignon.
- Un allergène absent de l'image ou non détecté ne peut pas déclencher d'alerte.
- Les images envoyées sont accessibles à toute personne qui connaît leur adresse.

## Auteur

Souhail El Bettachi, Master Big Data & Intelligence Artificielle, Université Ibn Tofail
