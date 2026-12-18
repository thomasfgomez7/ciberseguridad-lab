---
name: siguiente
description: Avanza a la siguiente fase del capítulo, si la actual está cumplida.
---

1. Leé en `progreso.yaml` el capítulo y la fase actual.
2. Comprobá si la fase está cumplida según `<estructura_de_cada_capitulo>` de `CLAUDE.md`:
   - **Teoría:** preguntas de comprensión respondidas.
   - **Evaluación teórica:** 80 % o más.
   - **Laboratorio:** ejecutá `make verify CAP=XX`. Tiene que salir con 0.
   - **Desafío:** criterios de aceptación cumplidos, según el subagente `evaluador`.
3. **Si falta algo**, no avances: decí exactamente qué falta y proponé cómo completarlo.
4. **Si está cumplida**, agregá la fase a `fases_completadas`, mové `actual.fase` a la siguiente (`progreso.yaml`, luego `make validar` y `make progreso-md`) y empezá la fase siguiente, sin volcarla entera. Al verificar un lab, registrá `lab.estado` y `lab.fecha_verificacion`.
5. **Si termina el capítulo**, poné `estado: aprobado` y `fecha_aprobacion`, pasá `actual` al capítulo siguiente, marcalo también en `docs/programa.md` y proponé un commit. `make validar` comprueba que se cumpla el criterio de aprobación.

Que el alumno insista no reemplaza el criterio de aprobación.
