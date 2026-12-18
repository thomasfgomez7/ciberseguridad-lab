---
name: lecturas
description: Muestra lecturas recomendadas de la bibliografía, el estado de lectura del alumno y registra notas.
argument-hint: "[capitulo|tema]"
---

Pedido: $ARGUMENTS

Seguí `<bibliografia_y_contexto_historico>` de `CLAUDE.md`.

1. Leé `docs/bibliografia.yaml` y la sección `lecturas` de `progreso.yaml`.
2. Determiná el filtro:
   - un número: las obras con ese capítulo en `capitulos`;
   - un tema: las obras cuyo título, categoría o `por_que_leerlo` se relacionen con él;
   - sin argumento: el capítulo actual de `progreso.yaml`.
3. Mostrá primero lo que el alumno está leyendo (`leyendo`) y después, separadas en **históricas** y **técnicas**, hasta 3 de cada una que no figuren como `leido`. De cada obra: título, autores, año, tipo, nivel, acceso, edición en español si la hay, la `url` si existe y una línea de por qué leerla ahora. Al final, en una línea, cuántas leyó en total.
4. Si el alumno quiere registrar algo ("empecé…", "terminé…", "anotá…"), actualizá su entrada en `lecturas` (`estado`, `notas`, `actualizado` con la fecha de hoy) y seguí el flujo de `<seguimiento_del_progreso>`: `make validar` y `make progreso-md`. Copiá sus notas sin reescribirlas.
5. Recordale que también puede marcar lecturas y escribir notas en la web (`make ui`, página Bibliografía).

Si pide una obra que no está en la bibliografía, verificá sus datos con búsqueda web y proponé agregarla, sin pasar el tope de 70 obras.

Las lecturas son complementarias: no cambian la fase ni condicionan la aprobación. No modifiques `docs/bibliografia.yaml` sin la confirmación del alumno.
