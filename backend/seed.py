"""Carga el catálogo común de alimentos y ejercicios.

Ya no hace falta ejecutarlo a mano: el backend lo hace solo al arrancar.
Se mantiene por comodidad: `python seed.py` (después de `alembic upgrade head`).
"""
import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.database import SessionLocal
from app.services.catalog import seed_catalog

if __name__ == "__main__":
    with SessionLocal() as db:
        seed_catalog(db)
    print("Catálogo de alimentos y ejercicios actualizado.")
