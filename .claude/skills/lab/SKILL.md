---
name: lab
description: Genera o regenera los archivos del laboratorio actual.
---

1. Leé `progreso.yaml` (capítulo actual), el lab de ese capítulo en `CLAUDE.md` y `docs/convenciones.md`.
2. **Si el lab ya existe**, mostrá qué vas a reemplazar y pedí confirmación. Conservá siempre `evidencias/` y las configuraciones que escribió el alumno.
3. **Si no existe**, crealo con `./scripts/nuevo-lab.sh <num> <nombre>`. No copies la plantilla a mano.
4. Completá `docker-compose.yml`, `configs/`, `README.md`, `verify.sh` y `desafio.md`:
   - Versiones de imágenes fijas, redes `10.<cap>.<red>.0/24`, `mem_limit` en cada servicio y puertos solo en `127.0.0.1`.
   - `mentor/toolbox:1.0` (con `pull_policy: never`) para clientes, routers y firewalls.
   - README con pasos numerados, resultado esperado, preguntas de observación, consumo estimado y justificación de cada capacidad especial. No dejes ningún `TODO`.
   - `verify.sh` dice qué falla, nunca cómo se arregla.
   - En labs ofensivos: objetivos en redes `internal: true`, marco legal y contraparte defensiva.
5. Ejecutá `./scripts/check-arch.sh` sobre cada imagen. Si alguna no tiene arm64, buscá una alternativa. Si no la hay, declará `platform: linux/amd64` y avisale al alumno.
6. Pasale al subagente `revisor-labs` la ruta del lab y qué checks de `verify.sh` deben fallar al inicio, antes de que el alumno trabaje. Corregí lo que rechace y repetí hasta que apruebe. No entregues un lab sin su aprobación.
7. Registrá `lab.estado: creado` en el capítulo (`progreso.yaml`, luego `make validar` y `make progreso-md`).
8. Presentá el lab: objetivo, consumo estimado y primer paso. No lo levantes: eso lo hace el alumno.

No escribas la solución en `soluciones/` ni la menciones.
