# Lab cap-__CAP__: __NOMBRE__

## Objetivo

TODO: qué vas a poder hacer al terminar.

## Topología

```
cliente (10.__OCTETO__.1.10) ──── cap-__CAP__-lan 10.__OCTETO__.1.0/24 ──── servidor (10.__OCTETO__.1.20)
```

**Consumo estimado:** 2 contenedores, hasta 256 MB de RAM.

**Capacidades especiales:** ninguna. <!-- Si hay cap_add, privileged o sysctls: por qué hacen falta y qué riesgo implican. -->

## Pasos

Los comandos se ejecutan desde la raíz del repo.

1. Levantá el lab: `make up CAP=__CAP__`
2. TODO: pasos numerados, con el resultado esperado de cada uno. Antes de los comandos importantes, pedir una predicción.
3. Verificá: `make verify CAP=__CAP__`
4. Destruí el lab: `make clean CAP=__CAP__`

## Preguntas de observación

TODO

## Evidencias

Guardá las capturas y salidas en `evidencias/`. Los `.pcap` se versionan solo si pesan menos de 5 MB.

`make verify CAP=__CAP__` guarda el último resultado en `evidencias/verify-ultimo.json` (no se versiona): la web lo muestra en la página del lab.

## Desafío

Cuando termines, seguí con [desafio.md](desafio.md).
