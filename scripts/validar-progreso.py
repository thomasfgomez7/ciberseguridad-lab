#!/usr/bin/env python3
"""Valida progreso.yaml y docs/bibliografia.yaml contra el esquema (ui/app/esquema.py).

Además de la forma de cada campo, comprueba la coherencia entre archivos:
  - cada lectura de progreso.yaml existe en docs/bibliografia.yaml;
  - los archivos de evaluación citados existen;
  - los capítulos marcados en docs/programa.md coinciden con los aprobados;
  - PROGRESO.md está regenerado (aviso, no error).

Uso: make validar   Sale con 0 si no hay errores.
"""
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ui"))

try:
    from app import datos, rutas  # noqa: E402
except ImportError as e:
    sys.exit(f"❌ Faltan dependencias ({e.name}). Usá `make validar`, que prepara ui/.venv.")


def main() -> int:
    errores, avisos = [], []

    try:
        bib = datos.bibliografia()
        print(f"✅ docs/bibliografia.yaml: {len(bib.obras)} obras válidas")
    except datos.ErrorDatos as e:
        errores.append(str(e))
        bib = None

    try:
        p = datos.progreso()
        print("✅ progreso.yaml cumple el esquema")
    except datos.ErrorDatos as e:
        errores.append(str(e))
        p = None

    if p:
        if bib:
            ids = bib.por_id()
            for l in p.lecturas:
                if l.id not in ids:
                    errores.append(f"progreso.yaml: la lectura '{l.id}' no existe en docs/bibliografia.yaml")
        for num, c in p.capitulos.items():
            for e in c.evaluaciones:
                if e.archivo and not (rutas.RAIZ / e.archivo).is_file():
                    errores.append(f"progreso.yaml: capítulo {num}: no existe {e.archivo}")
        texto = rutas.PROGRAMA_MD.read_text(encoding="utf-8")
        for num in range(25):
            marcado = f"- [x] **Cap. {num}." in texto
            aprobado = p.capitulo(num).estado == "aprobado"
            if marcado != aprobado:
                avisos.append(f"capítulo {num}: docs/programa.md lo marca {'aprobado' if marcado else 'sin aprobar'}"
                              f" y progreso.yaml {'aprobado' if aprobado else 'sin aprobar'}")
        r = subprocess.run([sys.executable, str(RAIZ / "scripts" / "generar-progreso-md.py"), "--check"],
                           capture_output=True, text=True)
        if r.returncode:
            avisos.append((r.stdout or r.stderr).strip().removeprefix("❌ "))

    for a in avisos:
        print(f"⚠️  {a}")
    for e in errores:
        print(f"❌ {e}")
    if errores:
        print(f"\n{len(errores)} error(es)")
        return 1
    print("✅ Datos válidos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
