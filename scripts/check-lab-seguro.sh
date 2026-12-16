#!/usr/bin/env bash
# Chequeos estáticos de seguridad del docker-compose.yml de un lab. No levanta nada.
# Uso: scripts/check-lab-seguro.sh <ruta-al-lab>
# Salida: 0 = sin errores, 1 = hay errores, 2 = no se pudo analizar.
set -euo pipefail

if [ $# -ne 1 ]; then
  echo "Uso: $0 <ruta-al-lab>" >&2
  exit 2
fi

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE="${1%/}/docker-compose.yml"
if [ ! -f "$COMPOSE" ]; then
  echo "❌ No existe $COMPOSE" >&2
  exit 2
fi

# Compose entrega el archivo ya normalizado en JSON (anchors, variables y sintaxis corta
# resueltos), así que no hace falta PyYAML. --profile '*' incluye los servicios opcionales,
# que de otro modo no aparecerían.
if ! CONFIG="$(docker compose --profile '*' -f "$COMPOSE" config --format json)"; then
  echo "❌ docker compose no pudo interpretar $COMPOSE" >&2
  exit 2
fi

CONFIG="$CONFIG" python3 -I - "$COMPOSE" "$RAIZ" <<'PY'
import json, os, re, sys

ruta, raiz = sys.argv[1], os.path.realpath(sys.argv[2])
config = json.loads(os.environ["CONFIG"])
servicios = config.get("services") or {}
errores, avisos = [], []

if not servicios:
    errores.append("el archivo no define ningún servicio")


def dentro(hija, padre):
    return hija == padre or hija.startswith(padre.rstrip("/") + "/")


sensibles = [os.path.realpath(os.path.expanduser(p))
             for p in ("~/.ssh", "~/.aws", "~/.config/gcloud", "~/.kube")]
privilegiados = []


def revisar_origen(quien, origen):
    """Revisa una ruta del host que queda accesible desde un contenedor."""
    real = os.path.realpath(os.path.expanduser(origen))
    if "docker.sock" in (os.path.basename(origen), os.path.basename(real)):
        errores.append(f"{quien}: monta el socket de Docker, que da control total de Docker")
    elif any(dentro(real, x) or dentro(x, real) for x in sensibles):
        errores.append(f"{quien}: '{real}' expone carpetas con credenciales")
    elif not dentro(real, raiz):
        avisos.append(f"{quien}: usa una ruta fuera del repo: '{real}'")


for nombre, s in sorted(servicios.items()):
    # 1. Imágenes con versión fija
    imagen = s.get("image")
    if imagen and "@sha256:" not in imagen:
        # El tag va después de la última "/": en "localhost:5000/app" el ":" es del puerto.
        _, sep, tag = imagen.rsplit("/", 1)[-1].partition(":")
        if not sep:
            errores.append(f"{nombre}: la imagen '{imagen}' no tiene tag")
        elif tag == "latest":
            errores.append(f"{nombre}: la imagen '{imagen}' usa 'latest'")
    if imagen and imagen.startswith("mentor/") and not s.get("build") and s.get("pull_policy") != "never":
        errores.append(f"{nombre}: '{imagen}' es una imagen local y necesita 'pull_policy: never'")

    # 2. Puertos solo en 127.0.0.1
    for p in s.get("ports") or []:
        if p.get("host_ip") != "127.0.0.1":
            errores.append(f"{nombre}: el puerto {p.get('published', '(aleatorio)')}->{p.get('target')} "
                           f"no está atado a 127.0.0.1 (escucha en {p.get('host_ip') or 'todas las interfaces'})")
    if s.get("network_mode") == "host":
        errores.append(f"{nombre}: 'network_mode: host' expone todos sus puertos fuera de 127.0.0.1")

    # 3. privileged (la justificación se busca más abajo, en el texto original)
    if s.get("privileged"):
        privilegiados.append(nombre)

    # 4. Montajes del host
    for v in s.get("volumes") or []:
        if v.get("type") == "bind":
            revisar_origen(nombre, v.get("source", ""))

    # 5. Límite de memoria
    if not int(s.get("mem_limit") or 0):
        errores.append(f"{nombre}: no declara 'mem_limit'")

    # 6. Otras formas de debilitar el aislamiento
    for clave in ("pid", "ipc", "userns_mode", "uts", "cgroup"):
        if s.get(clave) == "host":
            errores.append(f"{nombre}: '{clave}: host' elimina el aislamiento con el host")
    for cap in s.get("cap_add") or []:
        if cap.upper().removeprefix("CAP_") == "ALL":
            errores.append(f"{nombre}: 'cap_add: ALL' equivale casi a privileged; pedí solo las necesarias")
        else:
            avisos.append(f"{nombre}: usa cap_add {cap}; el README debe justificarlo")
    if s.get("devices"):
        avisos.append(f"{nombre}: accede a dispositivos del host; el README debe justificarlo")
    for opcion in s.get("security_opt") or []:
        if re.search(r"unconfined|disable", opcion):
            avisos.append(f"{nombre}: security_opt '{opcion}' desactiva una protección; el README debe justificarlo")

# Rutas del host declaradas fuera de los servicios
for nombre, v in (config.get("volumes") or {}).items():
    opciones = (v or {}).get("driver_opts") or {}
    if "bind" in str(opciones.get("o", "")).split(",") and opciones.get("device"):
        revisar_origen(f"volumen {nombre}", opciones["device"])
for tipo in ("secrets", "configs"):
    for nombre, v in (config.get(tipo) or {}).items():
        if (v or {}).get("file"):
            revisar_origen(f"{tipo} {nombre}", v["file"])

# Compose descarta los comentarios, así que la justificación se busca en el texto original.
with open(ruta, encoding="utf-8") as f:
    lineas = f.read().splitlines()
justificados = 0
for i, linea in enumerate(lineas):
    if re.match(r"""\s*privileged:\s*["']?(true|yes|on)\b""", linea, re.I):
        if i and re.match(r"\s*#\s*justificaci[oó]n:\s*\S", lineas[i - 1], re.I):
            justificados += 1
        else:
            errores.append(f"línea {i + 1}: 'privileged: true' sin '# justificación:' en la línea anterior")
if len(privilegiados) > justificados and not any("privileged" in e for e in errores):
    errores.append("hay servicios con privileged sin justificación propia: " + ", ".join(privilegiados))

for a in avisos:
    print(f"⚠️  {a}")
for e in errores:
    print(f"❌ {e}")
if errores:
    print(f"\n{len(errores)} problema(s) en {ruta}")
    sys.exit(1)
print(f"✅ {ruta}: {len(servicios)} servicio(s) sin problemas de seguridad")
PY
