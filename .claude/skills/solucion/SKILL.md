---
name: solucion
description: Muestra la solución completa y explicada del ejercicio actual.
disable-model-invocation: true
---

Este comando es el pedido explícito de solución que exige `CLAUDE.md`.

1. Identificá el ejercicio actual. Si hay más de uno posible, preguntá cuál.
2. Si el alumno todavía no lo intentó, ofrecé una sola vez una pista. Si prefiere la solución, dásela.
3. Explicá la solución completa paso a paso: qué hace cada parte, por qué funciona y qué error común evita. Si es una configuración, comprobala antes contra el lab.
4. Recién entonces guardala en `soluciones/cap-XX-nombre.md` y marcá `solucion_desbloqueada: true` en ese capítulo de `progreso.yaml`: sin eso, la web no la muestra.
5. Registrá que se resolvió con la solución (en un desafío, `desafio.estado: resuelto_con_solucion`) y agregá el concepto a `conceptos_debiles` (`progreso.yaml`, luego `make validar` y `make progreso-md`).
6. Proponé una variante para resolver sin ayuda. Un ejercicio visto con solución no cuenta como aprobado.

Solo se escribe en `soluciones/` si el alumno resolvió el ejercicio o pidió la solución, y únicamente la de ese ejercicio: no adelantes otras, ni siquiera del mismo capítulo.
