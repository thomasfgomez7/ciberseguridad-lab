# Atajos del laboratorio. Uso: make <objetivo> CAP=XX
# Compatible con GNU Make 3.81, la versión que trae macOS.

SHELL := /bin/bash
.DEFAULT_GOAL := help

TOOLBOX := mentor/toolbox:1.0

# Interfaz web y scripts de datos: corren con el Python del entorno virtual ui/.venv.
VENV := ui/.venv
PY := $(VENV)/bin/python
# Marca de instalación: no se usa $(PY) como objetivo porque es un enlace al Python del
# sistema, y actualizar su fecha tocaría ese archivo.
VENV_OK := $(VENV)/.instalado
PUERTO ?= 8080

# Acepta CAP=7 y CAP=07
CAP2 := $(shell printf '%s' '$(CAP)' | sed -E 's/^([0-9])$$/0\1/')
LAB = $(wildcard labs/cap-$(CAP2)-*)
COMPOSE = docker compose -f $(LAB)/docker-compose.yml

.PHONY: help toolbox nuevo check up down verify logs shell clean clean-all ui validar progreso-init progreso-md test-ui _lab

help: ## Muestra esta ayuda
	@echo "Uso: make <objetivo> CAP=XX"
	@echo
	@awk -F ':.*## ' '/^[a-z-]+:.*## / { printf "  %-12s %s\n", $$1, $$2 }' $(MAKEFILE_LIST)

toolbox: ## Construye la imagen de herramientas de red
	docker build --platform linux/arm64 -t $(TOOLBOX) toolbox

nuevo: ## Crea un lab desde la plantilla (CAP=XX NOMBRE=nombre-del-lab)
	@./scripts/nuevo-lab.sh '$(CAP)' '$(NOMBRE)'

check: _lab ## Chequeos estáticos de seguridad del lab
	@./scripts/check-lab-seguro.sh $(LAB)

up: _lab ## Levanta el lab
	$(COMPOSE) up -d --wait

down: _lab ## Detiene el lab y conserva los volúmenes
	$(COMPOSE) --profile '*' down

verify: _lab ## Comprueba si el lab quedó bien y guarda el resultado en evidencias/
	@python3 -I scripts/guardar-verify.py $(LAB)

logs: _lab ## Muestra los logs del lab
	$(COMPOSE) logs --tail=200

shell: _lab ## Abre una shell en un servicio (SERVICE=nombre)
	@test -n '$(SERVICE)' || { echo "❌ Falta SERVICE. Servicios: $$($(COMPOSE) config --services | tr '\n' ' ')"; exit 2; }
	@$(COMPOSE) exec '$(SERVICE)' sh -c 'command -v bash >/dev/null && exec bash || exec sh'

clean: _lab ## Destruye el lab, incluidos los volúmenes
	$(COMPOSE) --profile '*' down -v --rmi local --remove-orphans

clean-all: ## Destruye los recursos de todos los labs (pide confirmación)
	@./scripts/limpiar-todo.sh

ui: $(VENV_OK) ## Levanta la web local en http://127.0.0.1:8080 (otro puerto: PUERTO=...)
	@[[ '$(PUERTO)' =~ ^[0-9]+$$ ]] && [ '$(PUERTO)' -ge 1024 ] && [ '$(PUERTO)' -le 65535 ] || { echo "❌ PUERTO debe ser un número entre 1024 y 65535"; exit 2; }
	@echo "Web del mentor en http://127.0.0.1:$(PUERTO) (Ctrl+C para detenerla)"
	@$(PY) -m uvicorn app.main:app --app-dir ui --host 127.0.0.1 --port '$(PUERTO)' --no-server-header --no-proxy-headers

progreso-init: ## Crea progreso.yaml desde la plantilla (solo si no existe; no se versiona)
	@if [ -e progreso.yaml ]; then echo "progreso.yaml ya existe: no se toca"; \
	else cp templates/progreso.yaml progreso.yaml && echo "✅ progreso.yaml creado desde templates/progreso.yaml"; fi

validar: $(VENV_OK) ## Valida progreso.yaml y docs/bibliografia.yaml contra el esquema
	@$(PY) scripts/validar-progreso.py

progreso-md: $(VENV_OK) ## Regenera PROGRESO.md desde progreso.yaml
	@$(PY) scripts/generar-progreso-md.py

test-ui: $(VENV_OK) ## Corre los tests de la web
	@$(PY) -m pytest ui/tests -q

$(VENV_OK): ui/requirements.txt ui/requirements.lock
	@test -x $(PY) || { echo "Creando el entorno virtual en $(VENV)..."; python3 -m venv $(VENV); }
	@$(PY) -m pip install -q -r ui/requirements.txt -c ui/requirements.lock
	@touch $@

# Valida CAP antes de los objetivos que trabajan sobre un lab
_lab:
	@test -n '$(CAP)' || { echo "❌ Falta CAP. Ejemplo: make up CAP=07"; exit 2; }
	@test -n '$(LAB)' || { echo "❌ No hay un lab para el capítulo $(CAP2). Crealo con: make nuevo CAP=$(CAP2) NOMBRE=..."; exit 2; }
	@test '$(words $(LAB))' = 1 || { echo "❌ Hay más de un lab para el capítulo $(CAP2): $(LAB)"; exit 2; }
