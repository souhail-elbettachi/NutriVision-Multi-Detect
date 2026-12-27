import io
import os
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from app import create_app, db
from app.health import aliments_interdits, generate_alerts
from app.models import Scan, User
from app.nutrition import get_nutrition_data

# Classes du modèle YOLO téléchargé par app/detector.py
CLASSES_YOLO = [
    'apple', 'avocado', 'banana', 'rice', 'thon', 'bread', 'broccoli', 'tomato_sauce', 'butter',
    'cabbage', 'carrot', 'chicken', 'chilli', 'coriander', 'cucumber', 'egg', 'eggplant', 'fish',
    'garlic', 'ginger', 'honey', 'lemon', 'lettuce', 'meat', 'milk', 'mint', 'mushroom', 'onion',
    'orange', 'peas', 'pepper', 'pineapple', 'potato', 'cheese', 'shrimp', 'mayonnaise', 'tomato',
    'zucchini', 'vegetable_oil', 'chocolate', 'strawberry', 'yogurt', 'pasta',
]


@pytest.fixture
def app(tmp_path):
    app = create_app({
        'TESTING': True, 'WTF_CSRF_ENABLED': False, 'UPLOAD_FOLDER': str(tmp_path),
        'SQLALCHEMY_DATABASE_URI': f'sqlite:///{tmp_path}/t.db',
    })
    with app.app_context():
        db.create_all()
        yield app


@pytest.fixture
def client(app):
    client = app.test_client()
    compte = {'username': 'test', 'password': 'motdepasse'}
    client.post('/signup', data=compte)
    client.post('/login', data=compte)
    return client


def alertes(aliment, **profil):
    user = SimpleNamespace(**{'allergies': '', 'maladies': '', **profil}, get_besoins_caloriques=lambda: 2200)
    return generate_alerts(user, [{'name': aliment, 'nutrition': get_nutrition_data(aliment)}], 0)


@pytest.mark.parametrize('nom', CLASSES_YOLO)
def test_chaque_classe_detectee_a_des_valeurs(nom):
    assert get_nutrition_data(nom)['calories'] > 0


@pytest.mark.parametrize('saisie, aliment', [
    ('lait', 'milk'), ('Œufs', 'eggs'), ('produits laitiers', 'cheese'), ('Blé, soja', 'bread'),
    ('milk', 'milk'), ('eggs', 'eggs'), ('poissons', 'fish'),
])
def test_allergie_en_francais_ou_en_anglais(saisie, aliment):
    assert any('ALLERGIE' in a for a in alertes(aliment, allergies=saisie))


def test_pas_de_fausse_alerte():
    assert aliments_interdits('') == set()
    assert not alertes('broccoli', allergies='lait')


def test_alertes_de_sante():
    assert any('sodium' in a for a in alertes('bacon', maladies='Hypertension'))
    assert any('glucides' in a for a in alertes('bread', maladies='diabete'))


def test_connexion_obligatoire(app):
    assert app.test_client().get('/').status_code == 302


def test_analyse_enregistree(app, client, monkeypatch):
    monkeypatch.setattr('app.routes.detect_multi_food', lambda _: [{'name': 'eggs', 'count': 2}])
    reponse = client.post('/', data={'image': (io.BytesIO(b'x'), '../../plat.jpg')})
    assert reponse.status_code == 200
    scan = Scan.query.one()
    assert scan.total_calories == 310
    assert os.path.exists(os.path.join(app.config['UPLOAD_FOLDER'], os.path.basename(scan.image_url)))


def test_compteur_de_calories_du_jour(client, monkeypatch):
    monkeypatch.setattr('app.routes.detect_multi_food', lambda _: [{'name': 'eggs', 'count': 1}])
    for _ in range(2):
        client.post('/', data={'image': (io.BytesIO(b'x'), 'a.jpg')})
    user = User.query.one()
    assert user.calories_du_jour() == 310
    Scan.query.first().timestamp = datetime.utcnow() - timedelta(days=1)
    db.session.commit()
    assert user.calories_du_jour() == 155


def test_modele_indisponible(client, monkeypatch):
    from app.detector import ModeleIndisponible

    def echec(_):
        raise ModeleIndisponible('indisponible')

    monkeypatch.setattr('app.routes.detect_multi_food', echec)
    assert client.post('/', data={'image': (io.BytesIO(b'x'), 'a.jpg')}).status_code == 302
    assert Scan.query.count() == 0


def test_profil(client):
    client.post('/profile', data={'age': 25, 'poids': 70, 'taille': 175, 'sexe': 'H', 'allergies': 'lait'})
    assert User.query.one().get_allergies_list() == ['lait']
    assert client.get('/profile').status_code == 200


def test_formulaire_sans_jeton_csrf_refuse(tmp_path):
    app = create_app({'TESTING': True, 'SQLALCHEMY_DATABASE_URI': f'sqlite:///{tmp_path}/c.db'})
    assert app.test_client().post('/signup', data={'username': 'a', 'password': 'bbbbbb'}).status_code == 400
