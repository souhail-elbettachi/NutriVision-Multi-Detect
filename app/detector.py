"""Détection des aliments avec YOLOv8. Le modèle est chargé à la première analyse."""
import os
from collections import Counter
from functools import lru_cache

DATASET_KAGGLE = "noalianore/food-ingred-dataset"


class ModeleIndisponible(RuntimeError):
    pass


@lru_cache(maxsize=1)
def charger_modele():
    """Utilise MODEL_PATH (ou best.pt) s'il existe, sinon télécharge le modèle du dataset Kaggle."""
    try:
        from ultralytics import YOLO

        chemin = os.environ.get("MODEL_PATH", "best.pt")
        if not os.path.exists(chemin):
            import kagglehub

            dossier = kagglehub.dataset_download(DATASET_KAGGLE)
            chemin = os.path.join(dossier, "Undersampled_cleaned_dataset", "best.pt")
        return YOLO(chemin)
    except Exception as erreur:
        raise ModeleIndisponible("Le modèle de détection n'a pas pu être chargé.") from erreur


def detect_multi_food(image_path):
    resultats = charger_modele().predict(image_path, conf=0.25, save=False, verbose=False)
    noms = [r.names[int(box.cls[0])] for r in resultats for box in r.boxes]
    return [{"name": nom, "count": nombre} for nom, nombre in Counter(noms).items()]
