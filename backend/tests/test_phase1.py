"""Fase 1: registro de entrenos real (dropsets, peso por lado, medias repes, rangos,
notas, doble progresión e importación de marcas)."""
from app.services.marks_import import parse_marks, parse_sets
from app.services.progression import LastSet, suggest
from tests.conftest import API

# Hoja de ejemplo con el mismo formato que las hojas de marcas reales (datos inventados)
SHEET = """# Marcas de entrenos — Octubre 2026

## Estado del mes
| Día | Sesiones |
|---|---|
| PUSH | 2 |

## PUSH

> Nota general de la rutina.

### Press inclinado (2×6-10)
- Referencia/objetivos: 20×10 / 20×8 | 22,5×8 / 22,5×7
- Nota: "Asiento en el 3"
- 1º: 20/lado×10, 20/lado×9
- 2º: 22,5/lado×7,5 ("uf", con media repe), 20/lado×10
- 3º: pendiente

### Elevaciones laterales en polea (3×12-15)
- 1º: 6,8×12, 6,8×10 + 4,5×8, 6,8×8 + 4,5×8 + 2,3×6
- 2º (otra polea): 6,8×15, 6,8×15, 6,8×? ⚠️ (falta la última)

## LEGS

### Aductores / Abductores (2×15)
- 1º (aductores): 32×14, 32×12
- 2º (abductores): 32×16, 32×14

### Sentadilla hack (2×8-10)
- 1º: 15×10, 15×10
- 2º: no realizado

## Resumen de progresión
| Día | Ejercicio |
|---|---|
| PUSH | Press inclinado |
"""


def _ex(client, name):
    return next(e for e in client.get(f"{API}/workouts/exercises").json() if e["name"] == name)


# --- Doble progresión (lógica pura) ------------------------------------------------

def test_sube_peso_si_todas_las_series_llegan_al_techo():
    s = suggest([LastSet(1, 36, False, 12), LastSet(2, 36, False, 12)], 2, 8, 12, 2.5)
    assert s.action == "subir_peso"
    assert [(x["weight"], x["target_reps"]) for x in s.sets] == [(38.5, 8), (38.5, 8)]


def test_mismo_peso_y_una_rep_mas_si_no_llegas():
    s = suggest([LastSet(1, 36, False, 14), LastSet(2, 36, False, 11)], 2, 8, 14, 2.5)
    assert s.action == "subir_reps"
    # La serie que ya estaba en el techo se mantiene; la otra busca una más
    assert [(x["weight"], x["target_reps"]) for x in s.sets] == [(36, 14), (36, 12)]


def test_series_con_pesos_distintos_y_por_lado():
    s = suggest([LastSet(1, 22.5, True, 10.5), LastSet(2, 20, True, 11)], 2, 6, 10, 2.5)
    assert s.action == "subir_peso"
    assert [(x["weight"], x["per_side"]) for x in s.sets] == [(25, True), (22.5, True)]
    assert "por lado" in s.message


def test_media_repe_redondea_hacia_la_siguiente_entera():
    s = suggest([LastSet(1, 20, False, 7.5)], 1, 6, 10, 2.5)
    assert s.sets[0]["target_reps"] == 8


def test_no_sube_peso_si_faltan_series_o_reps():
    # Solo se anotó una serie de dos: no basta para subir
    s = suggest([LastSet(1, 45, False, 14)], 2, 10, 12, 2.5)
    assert s.action == "subir_reps"
    assert len(s.sets) == 2 and s.sets[1]["weight"] == 45 and s.sets[1]["target_reps"] == 10
    # Reps sin anotar
    assert suggest([LastSet(1, 11.3, False, None)], 1, 10, 14, 2.5).action == "sin_datos"
    assert suggest([], 3, 10, 14, 2.5).action == "sin_historial"


# --- Parser de la hoja de marcas ------------------------------------------------------

def test_parse_sets_dropsets_lado_medias_repes_y_notas():
    sets, notes, incomplete = parse_sets('22,5/lado×7,5 ("jajaja", con media repe), 20/lado×10')
    assert [(s.set_number, s.weight, s.per_side, s.reps) for s in sets] == [(1, 22.5, True, 7.5), (2, 20, True, 10)]
    assert notes == ["jajaja, con media repe"] and not incomplete

    sets, _, _ = parse_sets("9×12, 9×11 + 6,8×5 + 4,5×4, 9×11")
    assert [(s.set_number, s.drop_index, s.weight) for s in sets] == [
        (1, 0, 9), (2, 0, 9), (2, 1, 6.8), (2, 2, 4.5), (3, 0, 9)]

    sets, notes, incomplete = parse_sets('11,3×10, 11,3×? ⚠️ (falta). "Me pesa"')
    assert sets[1].reps is None and incomplete
    assert notes == ["falta", "Me pesa"]


def test_parse_marks_estructura():
    parsed = parse_marks(SHEET)
    assert (parsed.year, parsed.month) == (2026, 10)
    # "Estado del mes" y "Resumen" no son rutinas
    assert [r.name for r in parsed.routines] == ["PUSH", "LEGS"]
    push = parsed.routines[0]
    assert push.notes == ["Nota general de la rutina."]
    press = push.exercises[0]
    assert (press.target_sets, press.reps_min, press.reps_max) == (2, 6, 10)
    assert press.reference.startswith("20×10")
    assert press.notes == ["Nota: Asiento en el 3"]
    assert [s.index for s in press.sessions] == [1, 2]  # "pendiente" se omite
    aduct = parsed.routines[1].exercises[0]
    assert (aduct.reps_min, aduct.reps_max) == (15, 15)
    assert [s.variant for s in aduct.sessions] == ["aductores", "abductores"]


# --- API: registro de sesiones ----------------------------------------------------------

def test_sesion_con_dropsets_peso_por_lado_medias_repes_y_notas(client):
    press = _ex(client, "Press inclinado en máquina")
    lat = _ex(client, "Elevaciones laterales en polea")
    r = client.post(f"{API}/workouts/sessions", json={
        "name": "PUSH", "date": "2026-11-30T18:00:00", "notes": "Buen día",
        "workout_sets": [
            {"exercise_id": press["id"], "set_number": 1, "weight": 22.5, "per_side": True, "reps": 7.5, "rpe": 9.5},
            {"exercise_id": press["id"], "set_number": 2, "weight": 20, "per_side": True, "reps": 10},
            {"exercise_id": lat["id"], "set_number": 1, "weight": 6.8, "reps": 12, "to_failure": True},
            {"exercise_id": lat["id"], "set_number": 1, "drop_index": 1, "weight": 4.5, "reps": 8},
        ],
        "exercise_notes": [{"exercise_id": press["id"], "note": "Última muy dura"}],
    })
    assert r.status_code == 201, r.text
    body = r.json()
    sets = body["workout_sets"]
    assert [(s["weight"], s["per_side"], s["reps"], s["drop_index"]) for s in sets] == [
        (22.5, True, 7.5, 0), (20, True, 10, 0), (6.8, False, 12, 0), (4.5, False, 8, 1)]
    assert sets[0]["rpe"] == 9.5 and sets[2]["to_failure"] is True
    assert body["exercise_notes"][0]["note"] == "Última muy dura"
    assert body["date_is_estimated"] is False
    # El dashboard sigue funcionando y no cuenta las bajadas del dropset
    dash = client.get(f"{API}/stats/dashboard").json()
    lat_hist = next(e for e in dash["exercise_progress"] if e["exercise_name"] == lat["name"])
    assert lat_hist["history"][0]["max_weight"] == 6.8


def test_sesion_valida_medias_repes_y_dropsets_sin_serie(client):
    ex = _ex(client, "Press militar")
    base = {"name": "X", "date": "2026-11-30T18:00:00"}
    bad_reps = client.post(f"{API}/workouts/sessions", json={**base, "workout_sets": [
        {"exercise_id": ex["id"], "set_number": 1, "weight": 36, "reps": 7.3}]})
    assert bad_reps.status_code == 422
    orphan_drop = client.post(f"{API}/workouts/sessions", json={**base, "workout_sets": [
        {"exercise_id": ex["id"], "set_number": 1, "drop_index": 1, "weight": 30, "reps": 5}]})
    assert orphan_drop.status_code == 422


# --- API: rutinas con rango y sugerencia ---------------------------------------------------

def _routine(client, ex_id, **kw):
    re = {"exercise_id": ex_id, "order_index": 0, "target_sets": 2, "target_reps_min": 8, "target_reps_max": 12, **kw}
    return client.post(f"{API}/workouts/routines", json={"name": "PUSH", "routine_exercises": [re]})


def test_rutina_con_rango_de_reps(client):
    ex = _ex(client, "Press militar")
    r = _routine(client, ex["id"], weight_increment=5, notes="Asiento 4")
    assert r.status_code == 201, r.text
    re = r.json()["routine_exercises"][0]
    assert (re["target_reps_min"], re["target_reps_max"], re["weight_increment"], re["notes"]) == (8, 12, 5, "Asiento 4")
    assert _routine(client, ex["id"], target_reps_min=12, target_reps_max=8).status_code == 422
    # Compatibilidad: un solo número = rango fijo
    legacy = client.post(f"{API}/workouts/routines", json={"name": "L", "routine_exercises": [
        {"exercise_id": ex["id"], "order_index": 0, "target_sets": 2, "target_reps": 15}]}).json()
    assert (legacy["routine_exercises"][0]["target_reps_min"], legacy["routine_exercises"][0]["target_reps_max"]) == (15, 15)


def test_editar_rutina(client):
    ex = _ex(client, "Press militar")
    other = _ex(client, "Pec-deck (contractora)")
    rid = _routine(client, ex["id"]).json()["id"]
    r = client.put(f"{API}/workouts/routines/{rid}", json={"name": "PUSH A", "routine_exercises": [
        {"exercise_id": other["id"], "order_index": 0, "target_sets": 2, "target_reps_min": 10, "target_reps_max": 15}]})
    assert r.status_code == 200, r.text
    assert r.json()["name"] == "PUSH A"
    assert [x["exercise"]["name"] for x in r.json()["routine_exercises"]] == [other["name"]]


def test_sugerencia_del_proximo_entreno(client, other_client):
    ex = _ex(client, "Press militar")
    rid = _routine(client, ex["id"], weight_increment=5).json()["id"]
    nxt = client.get(f"{API}/workouts/routines/{rid}/next").json()
    assert nxt["exercises"][0]["action"] == "sin_historial"

    for reps, day in (((12, 11), "2026-11-20"), ((12, 12), "2026-11-27")):
        client.post(f"{API}/workouts/sessions", json={
            "routine_id": rid, "name": "PUSH", "date": f"{day}T18:00:00",
            "workout_sets": [
                {"exercise_id": ex["id"], "set_number": i + 1, "weight": 36, "reps": r} for i, r in enumerate(reps)
            ] + [{"exercise_id": ex["id"], "set_number": 2, "drop_index": 1, "weight": 20, "reps": 6}],
        })
    e = client.get(f"{API}/workouts/routines/{rid}/next").json()["exercises"][0]
    assert e["action"] == "subir_peso"
    assert [(s["weight"], s["target_reps"]) for s in e["suggested_sets"]] == [(41, 8), (41, 8)]
    # "La vez pasada" incluye el dropset
    assert [(s["weight"], s["reps"]) for s in e["last_sets"]] == [(36, 12), (36, 12), (20, 6)]
    # Las rutinas son de cada usuario
    assert other_client.get(f"{API}/workouts/routines/{rid}/next").status_code == 404


# --- Importación de marcas ---------------------------------------------------------------

def test_importar_marcas(client, other_client):
    r = client.post(f"{API}/workouts/import-marks", json={"text": SHEET})
    assert r.status_code == 200, r.text
    rep = r.json()
    assert rep["routines_created"] == 2
    assert rep["sessions_created"] == 4  # PUSH 1º y 2º, LEGS 1º y 2º
    assert any("datos incompletos" in w for w in rep["warnings"])

    routines = {rt["name"]: rt for rt in client.get(f"{API}/workouts/routines").json()}
    press = routines["PUSH"]["routine_exercises"][0]
    assert press["exercise"]["name"] == "Press inclinado en máquina"
    assert (press["target_sets"], press["target_reps_min"], press["target_reps_max"]) == (2, 6, 10)
    assert press["weight_increment"] == 2.5
    assert "Referencia/objetivos" in press["notes"]

    sessions = client.get(f"{API}/workouts/sessions").json()
    assert len(sessions) == 4
    assert all(s["date_is_estimated"] and "Fecha desconocida" in s["notes"] for s in sessions)
    assert all(s["date"].startswith("2026-10") for s in sessions)
    push2 = next(s for s in sessions if s["name"].startswith("PUSH · 2º"))
    by_ex = {}
    for st in push2["workout_sets"]:
        by_ex.setdefault(st["exercise"]["name"], []).append(st)
    assert [(s["weight"], s["per_side"], s["reps"]) for s in by_ex["Press inclinado en máquina"]] == [
        (22.5, True, 7.5), (20, True, 10)]
    assert by_ex["Elevaciones laterales en polea"][2]["reps"] is None
    notes = {n["note"] for n in push2["exercise_notes"]}
    assert "uf, con media repe" in notes
    assert any("otra polea" in n and "⚠️" in n for n in notes)
    # Aductores y abductores se separan en dos ejercicios
    legs_names = {st["exercise"]["name"] for s in sessions if s["name"].startswith("LEGS") for st in s["workout_sets"]}
    assert {"Aductores en máquina", "Abductores en máquina", "Sentadilla hack"} <= legs_names

    # La sugerencia ya usa lo importado
    nxt = client.get(f"{API}/workouts/routines/{routines['PUSH']['id']}/next").json()
    first = nxt["exercises"][0]
    assert first["action"] == "subir_reps"  # 22,5×7,5 no llega al techo de 10
    assert [(s["weight"], s["per_side"], s["target_reps"]) for s in first["suggested_sets"]] == [
        (22.5, True, 8), (20, True, 10)]
    assert first["last_session_date_is_estimated"] is True

    # Idempotente y por usuario
    again = client.post(f"{API}/workouts/import-marks", json={"text": SHEET}).json()
    assert (again["sessions_created"], again["sessions_skipped"], again["routines_created"]) == (0, 4, 0)
    assert other_client.get(f"{API}/workouts/sessions").json() == []


def test_importar_texto_sin_marcas(client):
    rep = client.post(f"{API}/workouts/import-marks", json={"text": "# Hola\nnada"}).json()
    assert rep["sessions_created"] == 0 and rep["warnings"]


def test_curl_femoral_siempre_sentado(client):
    sheet = """# Marcas — Octubre 2026
## LEGS
### Curl femoral (2×10-12)
- 1º: 27×10, 25,3×12
- 2º (sentado): 32×12, 32×12
"""
    client.post(f"{API}/workouts/import-marks", json={"text": sheet})
    names = {st["exercise"]["name"] for s in client.get(f"{API}/workouts/sessions").json() for st in s["workout_sets"]}
    assert names == {"Curl femoral sentado"}
