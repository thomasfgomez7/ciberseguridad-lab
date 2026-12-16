#!/usr/bin/env bash
# Crea labs/cap-XX-nombre a partir de templates/lab.
# Uso: scripts/nuevo-lab.sh <num> <nombre>     Ejemplo: scripts/nuevo-lab.sh 7 firewalls
set -euo pipefail

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [ $# -ne 2 ]; then
  echo "Uso: $0 <num> <nombre>   (ejemplo: $0 7 firewalls)" >&2
  exit 2
fi

NUM="$1"
NOMBRE="$2"

if ! [[ "$NUM" =~ ^[0-9]{1,2}$ ]]; then
  echo "❌ El número de capítulo debe estar entre 0 y 99: '$NUM'" >&2
  exit 2
fi
if ! [[ "$NOMBRE" =~ ^[a-z0-9]+(-[a-z0-9]+)*$ ]]; then
  echo "❌ El nombre solo admite minúsculas, números y guiones: '$NOMBRE'" >&2
  exit 2
fi

# 10# fuerza base 10: sin eso, bash interpreta "08" como octal y falla.
OCTETO=$((10#$NUM))
CAP="$(printf '%02d' "$OCTETO")"
DESTINO="$RAIZ/labs/cap-$CAP-$NOMBRE"

# Un solo lab por capítulo: todos comparten el proyecto de compose y el rango de red.
for existente in "$RAIZ/labs/cap-$CAP-"*; do
  if [ -e "$existente" ]; then
    echo "❌ Ya existe un lab para el capítulo $CAP: labs/$(basename "$existente")" >&2
    exit 1
  fi
done

# Si algo falla a mitad de camino, no deja un lab incompleto que bloquee el reintento.
trap 'rm -rf "$DESTINO"; echo "❌ No se pudo crear el lab." >&2' ERR

cp -R "$RAIZ/templates/lab" "$DESTINO"
find "$DESTINO" -name .DS_Store -delete
mkdir -p "$DESTINO/evidencias"
: > "$DESTINO/evidencias/.gitkeep"

# -i.bak funciona igual en el sed de macOS y en el de Linux. LC_ALL=C evita errores con binarios.
find "$DESTINO" -type f ! -name .gitkeep -exec env LC_ALL=C sed -i.bak \
  -e "s/__CAP__/$CAP/g" \
  -e "s/__OCTETO__/$OCTETO/g" \
  -e "s/__NOMBRE__/$NOMBRE/g" {} +
find "$DESTINO" -type f -name '*.bak' -delete
chmod +x "$DESTINO/verify.sh"
trap - ERR

echo "✅ Lab creado: labs/cap-$CAP-$NOMBRE (proyecto cap-$CAP, red 10.$OCTETO.1.0/24)"
