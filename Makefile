# Atajos del laboratorio. Uso: make <objetivo> CAP=XX
# Compatible con GNU Make 3.81, la versión que trae macOS.

SHELL := /bin/bash
.DEFAULT_GOAL := help

TOOLBOX := mentor/toolbox:1.0

# Acepta CAP=7 y CAP=07
CAP2 := $(shell printf '%s' '$(CAP)' | sed -E 's/^([0-9])$$/0\1/')
LAB = $(wildcard labs/cap-$(CAP2)-*)
COMPOSE = docker compose -f $(LAB)/docker-compose.yml

.PHONY: help toolbox nuevo check up down verify logs shell clean clean-all _lab

help: ## Muestra esta ayuda
	@echo "Uso: make <objetivo> CAP=XX"
	@echo
	@awk -F ':.*## ' '/^[a-z-]+:.*## / { printf "  %-10s %s\n", $$1, $$2 }' $(MAKEFILE_LIST)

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

verify: _lab ## Comprueba si el lab quedó bien
	@$(LAB)/verify.sh

logs: _lab ## Muestra los logs del lab
	$(COMPOSE) logs --tail=200

shell: _lab ## Abre una shell en un servicio (SERVICE=nombre)
	@test -n '$(SERVICE)' || { echo "❌ Falta SERVICE. Servicios: $$($(COMPOSE) config --services | tr '\n' ' ')"; exit 2; }
	@$(COMPOSE) exec '$(SERVICE)' sh -c 'command -v bash >/dev/null && exec bash || exec sh'

clean: _lab ## Destruye el lab, incluidos los volúmenes
	$(COMPOSE) --profile '*' down -v --rmi local --remove-orphans

clean-all: ## Destruye los recursos de todos los labs (pide confirmación)
	@./scripts/limpiar-todo.sh

# Valida CAP antes de los objetivos que trabajan sobre un lab
_lab:
	@test -n '$(CAP)' || { echo "❌ Falta CAP. Ejemplo: make up CAP=07"; exit 2; }
	@test -n '$(LAB)' || { echo "❌ No hay un lab para el capítulo $(CAP2). Crealo con: make nuevo CAP=$(CAP2) NOMBRE=..."; exit 2; }
	@test '$(words $(LAB))' = 1 || { echo "❌ Hay más de un lab para el capítulo $(CAP2): $(LAB)"; exit 2; }
