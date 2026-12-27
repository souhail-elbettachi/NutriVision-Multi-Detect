"""
health.py — Alerts, recommendations and nutritional comparison engine
"""

import re
import unicodedata

from app.nutrition import get_daily_needs, get_meal_summary, normaliser_aliment

# Mots saisis par l'utilisateur (français ou anglais, sans accent, au singulier) -> aliments détectés.
ALLERGENES = {
    'lait': {'milk', 'cheese', 'butter', 'yogurt'}, 'milk': {'milk', 'cheese', 'butter', 'yogurt'},
    'lactose': {'milk', 'cheese', 'butter', 'yogurt'}, 'laitier': {'milk', 'cheese', 'butter', 'yogurt'},
    'dairy': {'milk', 'cheese', 'butter', 'yogurt'},
    'gluten': {'bread', 'pasta'}, 'ble': {'bread', 'pasta'}, 'wheat': {'bread', 'pasta'},
    'oeuf': {'egg', 'mayonnaise'}, 'egg': {'egg', 'mayonnaise'},
    'poisson': {'fish', 'thon'}, 'fish': {'fish', 'thon'},
    'crevette': {'shrimp'}, 'crustace': {'shrimp'}, 'fromage': {'cheese'}, 'beurre': {'butter'},
    'yaourt': {'yogurt'}, 'pain': {'bread'}, 'banane': {'banana'}, 'poulet': {'chicken'},
    'tomate': {'tomato', 'tomato_sauce'}, 'carotte': {'carrot'}, 'oignon': {'onion'},
    'poivron': {'pepper'}, 'pomme de terre': {'potato'}, 'concombre': {'cucumber'},
    'laitue': {'lettuce'}, 'salade': {'lettuce'}, 'epinard': {'spinach'}, 'brocoli': {'broccoli'},
    'saucisse': {'sausage'}, 'fraise': {'strawberry'}, 'chocolat': {'chocolate'},
}


def _simplifier(texte):
    texte = unicodedata.normalize('NFKD', (texte or '').lower().replace('œ', 'oe'))
    return ''.join(c for c in texte if not unicodedata.combining(c)).strip()


def aliments_interdits(allergies):
    """Aliments détectables correspondant à la liste saisie dans le profil."""
    interdits = set()
    for allergie in filter(None, map(_simplifier, re.split(r'[,;\n]', allergies or ''))):
        interdits |= {normaliser_aliment(allergie), allergie.rstrip('s')}
        for mot, aliments in ALLERGENES.items():
            if re.search(rf'\b{mot}s?\b', allergie):
                interdits |= aliments
    return interdits



def _pct(consumed, target):
    if not target:
        return 0
    return min(round(consumed / target * 100, 1), 999)


def _status(pct):
   
    if pct < 10:
        return 'too_low'
    if pct <= 55:
        return 'ok'
    if pct <= 75:
        return 'high'
    return 'critical'

def _get_conditions(user):
    maladies = _simplifier(user.maladies)
    return {
        'diabetes':     'diabet' in maladies,
        'hypertension': 'hypertension' in maladies,
    }

def generate_alerts(user, results, total_calories):
   
    alerts          = []
    interdits       = aliments_interdits(user.allergies)
    cond            = _get_conditions(user)

    for item in results:
        food_name = item.get('name', '')
        nutrition = item.get('nutrition', {})

        if normaliser_aliment(food_name) in interdits:
            alerts.append(f"ALLERGIE : {food_name} est dans votre liste d'allergènes !")

        if cond['diabetes'] and (nutrition.get('carbs') or 0) > 20:
            alerts.append(f"{food_name} est riche en glucides — attention (diabète)")

        if cond['hypertension'] and (nutrition.get('sodium') or 0) > 500:
            alerts.append(f"{food_name} est riche en sodium — attention (hypertension)")

    bmr      = user.get_besoins_caloriques()
    meal_pct = _pct(total_calories, bmr)
    if meal_pct > 50:
        alerts.append(
            f"Repas très calorique : {int(total_calories)} kcal "
            f"= {meal_pct}% de votre besoin journalier ({int(bmr)} kcal)"
        )
    elif meal_pct > 33:
        alerts.append(
            f"Repas calorique : {int(total_calories)} kcal "
            f"({meal_pct}% de votre besoin journalier)"
        )

    return alerts


def generate_recommendations(user, results, total_calories):
   
    needs   = get_daily_needs(user)
    summary = get_meal_summary(results)
    cond    = _get_conditions(user)

    comparison = {}
    for key in ('calories', 'protein', 'carbs', 'fat'):
        consumed = summary.get(key, 0)
        target   = needs.get(key, 0)
        pct      = _pct(consumed, target)
        comparison[key] = {
            'consumed': consumed,
            'target':   target,
            'pct':      pct,
            'status':   _status(pct),
        }

    recommendations = []
    cal   = comparison['calories']
    prot  = comparison['protein']
    carbs = comparison['carbs']
    fat   = comparison['fat']

    # Calorie load
    if cal['status'] == 'critical':
        recommendations.append(
            "Ce repas couvre plus de 75 % de vos besoins caloriques. "
            "Privilégiez des repas très légers pour le reste de la journée."
        )
    elif cal['status'] == 'high':
        recommendations.append(
            "Repas assez calorique. Compensez avec une activité physique "
            "légère (30 min de marche ≈ 150 kcal)."
        )
    elif cal['status'] == 'too_low':
        recommendations.append(
            "Repas peu calorique. Assurez-vous de manger suffisamment "
            "sur le reste de la journée."
        )

    if prot['status'] == 'too_low':
        recommendations.append(
            "Protéines insuffisantes. Pensez à ajouter des œufs, du poulet, "
            "du poisson ou des légumineuses."
        )
    elif prot['status'] == 'critical':
        recommendations.append(
            "Très riche en protéines. Hydratez-vous bien pour aider vos reins."
        )

    if carbs['status'] in ('high', 'critical'):
        if cond['diabetes']:
            recommendations.append(
                "Glucides élevés — important avec votre diabète. "
                "Préférez des glucides complexes et évitez les sucres rapides."
            )
        else:
            recommendations.append(
                "Repas riche en glucides. Équilibrez avec des protéines "
                "et des fibres pour éviter un pic glycémique."
            )

    # Fat
    if fat['status'] in ('high', 'critical'):
        if cond['hypertension']:
            recommendations.append(
                "Lipides élevés — à surveiller avec votre hypertension. "
                "Limitez les graisses saturées."
            )
        else:
            recommendations.append(
                "Repas riche en lipides. Privilégiez les bonnes graisses "
                "(avocat, noix, huile d'olive)."
            )

    if not recommendations:
        recommendations.append(
            "Ce repas est bien équilibré par rapport à vos besoins. Continuez ainsi !"
        )

    return comparison, recommendations