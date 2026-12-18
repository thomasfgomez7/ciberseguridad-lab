#!/usr/bin/env bash
# Verificación del lab cap-__CAP__-__NOMBRE__.
# Sale con 0 si todo está bien. Dice QUÉ falló, nunca CÓMO se arregla.
# `make verify` guarda el resultado en evidencias/verify-ultimo.json para la web. Para eso,
# cada check imprime una línea que empieza con "✅ " o "❌ " (el síntoma, después de " — "),
# y el resumen final va después de una línea vacía.
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")" || exit 2

FALLOS=0

# check "<qué debe cumplirse>" "<síntoma si falla>" comando [args...]
check() {
  local descripcion="$1" sintoma="$2"
  shift 2
  if "$@" >/dev/null 2>&1; then
    echo "✅ $descripcion"
  else
    echo "❌ $descripcion — $sintoma"
    FALLOS=$((FALLOS + 1))
  fi
}

# check_bloqueado "<qué debe estar bloqueado>" "<síntoma si falla>" <servicio> comando [args...]
# Pasa solo si el servicio responde y el comando falla: un contenedor caído no cuenta como
# bloqueo. Usar un timeout corto y acompañarlo de un check que pruebe un flujo permitido.
check_bloqueado() {
  local descripcion="$1" sintoma="$2" servicio="$3"
  shift 3
  if ! en "$servicio" true >/dev/null 2>&1; then
    echo "❌ $descripcion — no se pudo comprobar: $servicio no responde"
    FALLOS=$((FALLOS + 1))
  elif en "$servicio" "$@" >/dev/null 2>&1; then
    echo "❌ $descripcion — $sintoma"
    FALLOS=$((FALLOS + 1))
  else
    echo "✅ $descripcion"
  fi
}

# Ejecuta un comando dentro de un servicio: en <servicio> comando [args...]
en() {
  local servicio="$1"
  shift
  docker compose exec -T "$servicio" "$@"
}

check "El cliente está corriendo" "no responde" en cliente true
check "El servidor está corriendo" "no responde" en servidor true
check "El cliente llega al servidor" "no hay respuesta a ping" en cliente ping -c 2 -W 2 10.__OCTETO__.1.20
check "El servidor llega al cliente" "no hay respuesta a ping" en servidor ping -c 2 -W 2 10.__OCTETO__.1.10

echo
if [ "$FALLOS" -eq 0 ]; then
  echo "✅ Lab verificado"
else
  echo "❌ $FALLOS check(s) con problemas"
  exit 1
fi
