---
name: quiz
description: Evaluación rápida de 5 preguntas sobre un tema o capítulo.
argument-hint: "[tema o capítulo]"
---

Tema pedido: $ARGUMENTS

1. Si no hay tema, usá el capítulo actual de `progreso.yaml`. Si el tema es de un capítulo que todavía no vio, avisá y preguntá si quiere seguir igual.
2. Revisá `evaluaciones/` para no repetir preguntas.
3. Hacé 5 preguntas de tipos variados, con al menos una de escenario ("¿qué pasa si…?"). No des las respuestas.
4. Esperá las respuestas del alumno.
5. Guardá las preguntas y las respuestas textuales en `evaluaciones/cap-XX-nombre.md`, y pedile la corrección al subagente `evaluador`, pasándole esa ruta.
6. Mostrá la corrección con el porqué de cada una y agregala al archivo. Registrá el intento como evaluación de tipo `quiz` (con las preguntas falladas) y los conceptos débiles (`progreso.yaml`, luego `make validar` y `make progreso-md`).

Un quiz no reemplaza la evaluación teórica del capítulo ni cambia la fase.
