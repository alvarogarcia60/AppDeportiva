"""Fase 0: seguridad, integridad de datos y catálogo único."""
from fastapi.testclient import TestClient

from app.main import app
from tests.conftest import API


# --- Auth -----------------------------------------------------------------------

def test_registro_rechaza_contraseña_corta():
    c = TestClient(app)
    r = c.post(f"{API}/auth/register", json={"email": "x@example.com", "password": "1"})
    assert r.status_code == 422


def test_rutas_protegidas_sin_token():
    c = TestClient(app)
    assert c.get(f"{API}/workouts/sessions").status_code == 401


# --- Catálogo único ----------------------------------------------------------------

def test_catalogo_unico_de_categorias(client):
    names = {c["name"] for c in client.get(f"{API}/nutrition/food-categories").json()}
    assert {"Proteínas", "Carbohidratos", "Grasas"} <= names
    assert not names & {"Proteína Magra", "Fuentes de Carbohidratos", "Grasas Saludables"}


def test_catalogo_de_ejercicios_sin_brazos(client):
    groups = {e["muscle_group"] for e in client.get(f"{API}/workouts/exercises").json()}
    assert "Brazos" not in groups
    assert {"Pecho", "Espalda", "Piernas", "Bíceps", "Tríceps", "Core"} <= groups


def test_seed_idempotente(client):
    from app.core.database import SessionLocal
    from app.services.catalog import seed_catalog
    before = len(client.get(f"{API}/nutrition/foods").json())
    with SessionLocal() as db:
        seed_catalog(db)
    assert len(client.get(f"{API}/nutrition/foods").json()) == before


# --- Propiedad de alimentos y ejercicios --------------------------------------------

def test_alimento_propio_no_es_visible_para_otros(client, other_client):
    r = other_client.post(f"{API}/nutrition/foods", json={
        "name": "Batido casero", "calories_per_100g": 60, "protein_per_100g": 9,
        "carbs_per_100g": 5, "fat_per_100g": 1})
    assert r.status_code == 201
    assert r.json()["owner_id"] is not None
    assert not any(f["name"] == "Batido casero" for f in client.get(f"{API}/nutrition/foods").json())
    assert any(f["name"] == "Batido casero" for f in other_client.get(f"{API}/nutrition/foods").json())


def test_alimento_con_valores_negativos_rechazado(client):
    r = client.post(f"{API}/nutrition/foods", json={
        "name": "Raro", "calories_per_100g": -1, "protein_per_100g": 0,
        "carbs_per_100g": 0, "fat_per_100g": 0})
    assert r.status_code == 422


def test_no_se_puede_duplicar_alimento_del_catalogo(client):
    r = client.post(f"{API}/nutrition/foods", json={
        "name": "pechuga de pollo", "calories_per_100g": 110, "protein_per_100g": 23,
        "carbs_per_100g": 0, "fat_per_100g": 1.5})
    assert r.status_code == 400


def test_no_se_puede_usar_alimento_privado_ajeno(client, other_client):
    food = other_client.post(f"{API}/nutrition/foods", json={
        "name": "Privado", "calories_per_100g": 100, "protein_per_100g": 10,
        "carbs_per_100g": 10, "fat_per_100g": 1}).json()
    log = client.get(f"{API}/nutrition/daily-logs/2026-11-30").json()
    r = client.post(f"{API}/nutrition/meals/{log['meals'][0]['id']}/items", json={"food_id": food["id"], "quantity": 100})
    assert r.status_code == 404


# --- Entrenos ------------------------------------------------------------------------

def _first_exercise(c):
    return c.get(f"{API}/workouts/exercises").json()[0]


def test_sesion_con_ejercicio_inexistente_no_rompe_el_historial(client):
    r = client.post(f"{API}/workouts/sessions", json={
        "name": "x", "date": "2026-11-30T18:00:00",
        "workout_sets": [{"exercise_id": "no-existe", "set_number": 1, "weight": 5, "reps": 5}]})
    assert r.status_code == 400
    assert client.get(f"{API}/workouts/sessions").status_code == 200
    assert client.get(f"{API}/stats/dashboard").status_code == 200


def test_no_se_puede_usar_rutina_ajena(client, other_client):
    ex = _first_exercise(client)
    routine = client.post(f"{API}/workouts/routines", json={"name": "PUSH", "routine_exercises": [
        {"exercise_id": ex["id"], "order_index": 0, "target_sets": 2, "target_reps": 12}]}).json()
    r = other_client.post(f"{API}/workouts/sessions", json={
        "routine_id": routine["id"], "name": "x", "date": "2026-11-30T18:00:00",
        "workout_sets": [{"exercise_id": ex["id"], "set_number": 1, "weight": 20, "reps": 10}]})
    assert r.status_code == 404


def test_peso_negativo_rechazado(client):
    ex = _first_exercise(client)
    r = client.post(f"{API}/workouts/sessions", json={
        "name": "x", "date": "2026-11-30T18:00:00",
        "workout_sets": [{"exercise_id": ex["id"], "set_number": 1, "weight": -50, "reps": 10}]})
    assert r.status_code == 422


def test_generar_rutinas_funciona_y_conserva_las_manuales(client, profile):
    ex = _first_exercise(client)
    client.post(f"{API}/workouts/routines", json={"name": "Mi PUSH", "routine_exercises": [
        {"exercise_id": ex["id"], "order_index": 0, "target_sets": 2, "target_reps": 12}]})
    r = client.post(f"{API}/workouts/generate-plan")
    assert r.status_code == 200, r.text
    names = [rt["name"] for rt in client.get(f"{API}/workouts/routines").json()]
    assert "Mi PUSH" in names
    assert len(names) == 1 + 4  # 4 días -> Torso/Pierna A y B
    # Regenerar sustituye las generadas, no las duplica
    client.post(f"{API}/workouts/generate-plan")
    assert len(client.get(f"{API}/workouts/routines").json()) == 5


def test_generar_rutinas_para_todos_los_dias(client, profile):
    for days, expected in [(1, 1), (2, 2), (3, 3), (5, 5), (6, 6)]:
        client.post(f"{API}/profile/", json={"training_days": days})
        assert client.post(f"{API}/workouts/generate-plan").status_code == 200
        assert len(client.get(f"{API}/workouts/routines").json()) == expected, days


# --- Dietas --------------------------------------------------------------------------

def test_generar_semana_no_borra_lo_apuntado(client, profile):
    log = client.get(f"{API}/nutrition/daily-logs/2026-11-30").json()
    food = next(f for f in client.get(f"{API}/nutrition/foods").json() if f["name"] == "Plátano")
    client.post(f"{API}/nutrition/meals/{log['meals'][0]['id']}/items", json={"food_id": food["id"], "quantity": 120})

    client.post(f"{API}/nutrition/templates/generate-by-meals?num_meals=3")
    r = client.post(f"{API}/nutrition/generate-week", json={"start_date": "2026-11-30"})
    assert r.status_code == 200
    assert r.json()["skipped_days"] == ["2026-11-30"]
    assert len(r.json()["generated_days"]) == 4

    after = client.get(f"{API}/nutrition/daily-logs/2026-11-30").json()
    items = [i["food"]["name"] for m in after["meals"] for i in m["meal_items"]]
    assert items == ["Plátano"]


def test_semana_generada_no_esta_vacia_ni_tiene_ceros(client, profile):
    client.post(f"{API}/nutrition/templates/default")
    client.post(f"{API}/nutrition/generate-week", json={"start_date": "2026-11-30"})
    day = client.get(f"{API}/nutrition/daily-logs/2026-12-01").json()
    items = [i for m in day["meals"] for i in m["meal_items"]]
    assert items, "la semana generada no debería estar vacía"
    assert all(i["quantity"] >= 5 for i in items)


def test_regenerar_plantilla_no_deja_franjas_huerfanas(client, profile):
    from app.core.database import SessionLocal
    from app.models.models import MealSlot
    for _ in range(3):
        client.post(f"{API}/nutrition/templates/generate-by-meals?num_meals=3")
    with SessionLocal() as db:
        assert db.query(MealSlot).count() == 15  # 5 días x 3 comidas, sin acumular
