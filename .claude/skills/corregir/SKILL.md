---
name: corregir
description: Corrige una respuesta, configuración, salida de comandos o código del alumno.
argument-hint: "[archivo o texto]"
---

Para corregir: $ARGUMENTS

1. Determiná qué hay que corregir. Si no se indicó, usá la última entrega del alumno. Si no está claro, preguntá.
2. Reuní el **enunciado** y la **respuesta textual**, o la ruta de los archivos. Si la respuesta solo está en el chat, copiala sin cambios en `evaluaciones/cap-XX-nombre.md`.
3. Delegá en el subagente `evaluador`, pasándole solo el enunciado y la respuesta (o sus rutas). No le des tu opinión, ni contexto de la conversación, ni cuántos intentos hubo: eso sesga la corrección.
4. Si es un lab, ejecutá además `make verify CAP=XX` y lo que el evaluador haya dejado "sin verificar".
5. Presentá el resultado: puntaje, qué está bien, qué no y por qué, sin suavizar. Si el ejercicio sigue abierto, no reveles la solución: guiá con una pregunta o una pista.
6. Guardá la corrección en `evaluaciones/`. En `progreso.yaml`, agregá el intento en `evaluaciones` del capítulo (fecha, tipo, puntaje, total, preguntas falladas y archivo) y los conceptos débiles; si es un lab, registrá también el estado de `lab` o `desafio`. Después, `make validar` y `make progreso-md`.

Si no estás de acuerdo con el evaluador en un punto técnico, verificalo en la documentación oficial y explicá la diferencia. No cambies la nota en silencio.
