#!/usr/bin/env bash
# Borra contenedores, redes y volúmenes de TODOS los labs, después de pedir confirmación.
# Solo toca recursos cuyo proyecto de compose se llama cap-XX: el resto de Docker no cambia.
# No borra archivos del repo ni imágenes.
set -euo pipefail

ETIQUETA="com.docker.compose.project"
PATRON='^cap-[0-9][0-9]$'

docker info >/dev/null 2>&1 || { echo "❌ Docker no está corriendo." >&2; exit 2; }

# Cada línea es "<proyecto> <id>". Se filtra por nombre exacto de proyecto.
filtrar() { awk -v p="$PATRON" '$1 ~ p { print $2 }'; }
contenedores="$(docker ps -a --filter "label=$ETIQUETA" --format "{{.Label \"$ETIQUETA\"}} {{.Names}}" | filtrar)"
redes="$(docker network ls --filter "label=$ETIQUETA" --format "{{.Label \"$ETIQUETA\"}} {{.Name}}" | filtrar)"
volumenes="$(docker volume ls --filter "label=$ETIQUETA" --format "{{.Label \"$ETIQUETA\"}} {{.Name}}" | filtrar)"

if [ -z "$contenedores$redes$volumenes" ]; then
  echo "✅ No hay recursos de labs para borrar."
  exit 0
fi

mostrar() { if [ -n "$2" ]; then echo "$1:"; printf '%s\n' "$2" | sed 's/^/  - /'; fi; }
echo "Se va a borrar de forma permanente:"
mostrar "Contenedores" "$contenedores"
mostrar "Redes" "$redes"
mostrar "Volúmenes (con sus datos)" "$volumenes"

# Exigir una terminal evita que la confirmación se responda desde un pipe.
if [ ! -t 0 ]; then
  echo "❌ Este script pide confirmación: ejecutalo en una terminal interactiva." >&2
  exit 2
fi
printf 'Escribí "borrar" para confirmar: '
read -r respuesta
if [ "$respuesta" != "borrar" ]; then
  echo "Cancelado. No se borró nada."
  exit 1
fi

if [ -n "$contenedores" ]; then printf '%s\n' "$contenedores" | xargs docker rm -f; fi
if [ -n "$redes" ]; then printf '%s\n' "$redes" | xargs docker network rm; fi
if [ -n "$volumenes" ]; then printf '%s\n' "$volumenes" | xargs docker volume rm; fi
echo "✅ Limpieza completa."
