"""Rutas del repositorio que usa la web y los scripts.

La raíz se puede cambiar con la variable MENTOR_REPO (la usan los tests, para trabajar
sobre una copia temporal y no sobre el progreso real).
"""
import os
from pathlib import Path

RAIZ = Path(os.environ.get("MENTOR_REPO") or Path(__file__).resolve().parents[2]).resolve()

PROGRESO_YAML = RAIZ / "progreso.yaml"
PROGRESO_MD = RAIZ / "PROGRESO.md"
BIBLIOGRAFIA_YAML = RAIZ / "docs" / "bibliografia.yaml"
PROGRAMA_MD = RAIZ / "docs" / "programa.md"

TEORIA = RAIZ / "teoria"
LABS = RAIZ / "labs"
EVALUACIONES = RAIZ / "evaluaciones"
SOLUCIONES = RAIZ / "soluciones"
DOCS = RAIZ / "docs"
