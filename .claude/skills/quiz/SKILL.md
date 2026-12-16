---
name: quiz
description: Evaluación rápida de 5 preguntas sobre un tema o capítulo.
argument-hint: "[tema o capítulo]"
---

Tema pedido: $ARGUMENTS

1. Si no hay tema, usá el capítulo actual de `PROGRESO.md`. Si el tema es de un capítulo que todavía no vio, avisá y preguntá si quiere seguir igual.
2. Revisá `evaluaciones/` para no repetir preguntas.
3. Hacé 5 preguntas de tipos variados, con al menos una de escenario ("¿qué pasa si…?"). No des las respuestas.
4. Esperá las respuestas del alumno.
5. Guardá las preguntas y las respuestas textuales en `evaluaciones/cap-XX-nombre.md`, y pedile la corrección al subagente `evaluador`, pasándole esa ruta.
6. Mostrá la corrección con el porqué de cada una, agregala al archivo y actualizá en `PROGRESO.md` la nota y los conceptos débiles.

Un quiz no reemplaza la evaluación teórica del capítulo ni cambia la fase.
