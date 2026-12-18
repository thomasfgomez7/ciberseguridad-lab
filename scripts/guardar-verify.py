#!/usr/bin/env python3
"""Ejecuta el verify.sh de un lab, muestra su salida en vivo y guarda el resultado en
<lab>/evidencias/verify-ultimo.json para que lo muestre la web.

Uso: scripts/guardar-verify.py <ruta-al-lab>   (lo llama `make verify CAP=XX`)
Sale con el mismo código que verify.sh. Solo usa la biblioteca estándar.

Contrato con verify.sh (ver templates/lab/verify.sh):
  - cada check es una línea que empieza con "✅ " o "❌ ";
  - en un check fallido, el síntoma va después de " — ";
  - el resumen final va después de la última línea vacía y no cuenta como check.
"""
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path


def analizar(lineas: list[str]) -> dict:
    vacias = [i for i, l in enumerate(lineas) if not l.strip()]
    corte = vacias[-1] if vacias else len(lineas)
    ok, fallidos = [], []
    for linea in lineas[:corte]:
        if linea.startswith("✅ "):
            ok.append(linea[2:].strip())
        elif linea.startswith("❌ "):
            check, _, sintoma = linea[2:].strip().partition(" — ")
            fallidos.append({"check": check, "sintoma": sintoma})
    resumen = " ".join(l.strip() for l in lineas[corte:] if l.strip())
    return {"ok": ok, "fallidos": fallidos, "resumen": resumen}


def main() -> int:
    if len(sys.argv) != 2:
        print(f"Uso: {sys.argv[0]} <ruta-al-lab>", file=sys.stderr)
        return 2
    lab = Path(sys.argv[1]).resolve()
    script = lab / "verify.sh"
    if not script.is_file():
        print(f"❌ No existe {script}", file=sys.stderr)
        return 2

    lineas = []
    with subprocess.Popen([str(script)], stdout=subprocess.PIPE, text=True, encoding="utf-8",
                          errors="replace", bufsize=1) as proc:
        for linea in proc.stdout:
            print(linea, end="", flush=True)
            lineas.append(linea.rstrip("\n"))
    codigo = proc.returncode

    resultado = {
        "lab": lab.name,
        "fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
        "codigo_salida": codigo,
        **analizar(lineas),
    }
    destino = lab / "evidencias" / "verify-ultimo.json"
    destino.parent.mkdir(exist_ok=True)
    tmp = destino.with_suffix(".tmp")
    tmp.write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, destino)
    return codigo


if __name__ == "__main__":
    sys.exit(main())
