---
name: profundizar
description: Material avanzado y lecturas de referencia sobre el tema actual.
argument-hint: "[tema]"
---

Tema pedido: $ARGUMENTS

1. Si no hay tema, usá el del capítulo y la fase actual de `progreso.yaml`.
2. Explicá entre 2 y 4 aspectos avanzados que no estén en la teoría del capítulo: casos límite, detalles de implementación, cómo se comporta a escala o cómo lo aprovecha un atacante y cómo se detecta. Sumá el equivalente en cloud en una línea.
3. Recomendá entre 3 y 6 lecturas, priorizando fuentes primarias (RFC, documentación oficial, OWASP, NIST). De cada una, indicá qué sección leer y para qué. Verificá con una búsqueda web que existan y sigan vigentes: no cites RFC ni enlaces de memoria.
4. Proponé un experimento opcional para el laboratorio local.
5. Registrá el tema en `temas_consultados` (`progreso.yaml`, luego `make validar` y `make progreso-md`). Si una lectura no está en `docs/bibliografia.yaml` y vale la pena, proponé agregarla.

Si el tema corresponde a un capítulo posterior, indicá cuál, sin adelantar sus evaluaciones. No cambies la fase actual.
