import os
import pandas as pd

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
csv_path  = os.path.join(base_dir, 'data', 'nutrition.csv')

_df_cache = None



def load_data():
    global _df_cache
    if _df_cache is None:
        try:
            if os.path.exists(csv_path):
                _df_cache = pd.read_csv(csv_path)
                _df_cache.columns = [c.lower().strip() for c in _df_cache.columns]
            else:
                print(f"[nutrition] Fichier CSV manquant : {csv_path}")
        except Exception as e:
            print(f"[nutrition] Erreur chargement CSV : {e}")
    return _df_cache


# Le modèle détecte des noms parfois au pluriel ; la table est au singulier.
SINGULIERS = {
    'carrots': 'carrot', 'eggs': 'egg', 'onions': 'onion', 'peppers': 'pepper',
    'potatoes': 'potato', 'sausages': 'sausage',
}


def normaliser_aliment(nom):
    nom = (nom or '').lower().strip().replace(' ', '_')
    return SINGULIERS.get(nom, nom)


def get_nutrition_data(food_name):
    """Valeurs pour 100 g, ou None si l'aliment est absent de la table."""
    df = load_data()
    if df is None:
        return None
    match = df[df['food'] == normaliser_aliment(food_name)]
    if match.empty:
        return None
    row = match.iloc[0]
    return {k: float(row[k]) for k in ('calories', 'protein', 'carbs', 'fat', 'sodium')}


def get_daily_needs(user):
  
    bmr = user.get_besoins_caloriques()   
    return {
        'calories': round(bmr,              1),
        'protein':  round(bmr * 0.25 / 4,  1),
        'carbs':    round(bmr * 0.50 / 4,  1),
        'fat':      round(bmr * 0.25 / 9,  1),
    }


def get_meal_summary(results):
 
    totals = {'calories': 0.0, 'protein': 0.0, 'carbs': 0.0, 'fat': 0.0}
    for item in results:
        nutrition = item.get('nutrition', {})
        quantity  = item.get('quantity', 1)
        for key in totals:
            totals[key] += (nutrition.get(key) or 0) * quantity
    return {k: round(v, 1) for k, v in totals.items()}