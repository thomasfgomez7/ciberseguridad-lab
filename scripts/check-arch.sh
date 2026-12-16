#!/usr/bin/env bash
# Informa si una imagen tiene variante linux/arm64.
# Uso: scripts/check-arch.sh <imagen>          Ejemplo: scripts/check-arch.sh nginx:1.29.4
# Salida: 0 = tiene arm64, 1 = no tiene, 2 = no se pudo comprobar.
set -euo pipefail

if [ $# -ne 1 ] || [ -z "$1" ]; then
  echo "Uso: $0 <imagen>" >&2
  exit 2
fi
IMAGEN="$1"

# Las imágenes mentor/* son locales: consultarlas en Docker Hub podría devolver la de otro.
if [[ "$IMAGEN" == mentor/* ]]; then
  if ! PLATAFORMAS="$(docker image inspect "$IMAGEN" --format '{{.Os}}/{{.Architecture}}' 2>&1)"; then
    echo "⚠️  No se pudo inspeccionar la imagen local $IMAGEN:" >&2
    echo "$PLATAFORMAS" >&2
    if [[ "$IMAGEN" == mentor/toolbox:* ]]; then echo "   Si falta construirla: make toolbox" >&2; fi
    exit 2
  fi
  ORIGEN="imagen local"
else
  # Con varias plataformas, .Image es un mapa {"linux/arm64": {...}}. Con una sola, es un objeto.
  if ! JSON="$(docker buildx imagetools inspect "$IMAGEN" --format '{{json .Image}}' 2>&1)"; then
    echo "⚠️  No se pudo consultar $IMAGEN:" >&2
    echo "$JSON" >&2
    exit 2
  fi
  if ! PLATAFORMAS="$(printf '%s' "$JSON" | python3 -I -c '
import json, sys
d = json.load(sys.stdin)
if "architecture" in d:
    print(d.get("os", "linux") + "/" + d["architecture"])
else:
    print("\n".join(sorted(d)))
')"; then
    echo "⚠️  Respuesta inesperada al consultar $IMAGEN" >&2
    exit 2
  fi
  ORIGEN="registro"
fi

if printf '%s\n' "$PLATAFORMAS" | grep -Eq '^linux/arm64(/|$)'; then
  echo "✅ $IMAGEN tiene variante linux/arm64 ($ORIGEN)"
else
  echo "❌ $IMAGEN no tiene variante linux/arm64 ($ORIGEN). Disponibles: $(printf '%s' "$PLATAFORMAS" | tr '\n' ' ')"
  echo "   Buscá una alternativa ARM o declará 'platform: linux/amd64' (corre emulada, más lenta)."
  exit 1
fi
