"""Importa una hoja de marcas en Markdown al historial de un usuario.

Uso (desde backend/, con la BD ya migrada y el usuario registrado en la app):

    python import_marcas.py --email tu@correo.com /ruta/a/marcas_entrenos_noviembre_2026.md

Crea las rutinas de la hoja (PUSH, PULL...) si no existen, con su rango de reps, y una
sesión por cada entreno anotado con **fecha estimada** (la hoja no tiene fechas reales).
Se puede ejecutar varias veces: no duplica sesiones ya importadas.

La hoja tiene datos personales: no la subas al repositorio (es público).
También se puede importar desde la app (Entrenamientos → Importar marcas) o con
POST /api/v1/workouts/import-marks.
"""
import argparse
import sys
from datetime import date
from pathlib import Path

from sqlalchemy import func

from app.core.database import SessionLocal
from app.models.models import User
from app.services.catalog import seed_catalog
from app.services.marks_import import import_marks


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file", type=Path, help="Archivo .md con las marcas")
    parser.add_argument("--email", required=True, help="Email del usuario al que se importan")
    parser.add_argument("--mes", help="Mes de las marcas (AAAA-MM) si el título no lo dice")
    args = parser.parse_args()

    base = None
    if args.mes:
        year, month = args.mes.split("-")
        base = date(int(year), int(month), 1)

    with SessionLocal() as db:
        seed_catalog(db)
        user = db.query(User).filter(func.lower(User.email) == args.email.strip().lower()).first()
        if user is None:
            print(f"No existe ningún usuario con el email {args.email}. Regístrate primero en la app.")
            return 1
        report = import_marks(db, user.id, args.file.read_text(encoding="utf-8"), base)

    print(f"Rutinas creadas: {report.routines_created}")
    print(f"Ejercicios propios creados: {report.exercises_created}")
    print(f"Sesiones importadas: {report.sessions_created} (ya existían: {report.sessions_skipped})")
    for w in report.warnings:
        print(f"⚠️  {w}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
