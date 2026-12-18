# Dependencias de terceros versionadas

La web funciona sin internet: estos archivos se descargaron una vez y se versionan en el repo. No se cargan desde CDNs.

| Archivo | Paquete | Versión | Origen | SHA-256 del archivo |
|---|---|---|---|---|
| `htmx-2.0.11.min.js` | `htmx.org` (`dist/htmx.min.js`) | 2.0.11 | registro oficial de npm | `d6fdc75f204e6bdefa99b69bf1e6d4ac69b8a364f77929f45c13476b4000f717` |
| `mermaid-12.4.1.min.js` | `mermaid` (`dist/mermaid.min.js`) | 12.4.1 | registro oficial de npm | `9b5293fd4b93ee841010d1089147c585d2a29a7f9605070d2a0d8d3c32f90820` |

Descargados el 2026-12-18. La integridad del paquete (`.tgz`) se comprobó contra el hash SHA-512 que publica el registro (`dist.integrity`). Se eligió Mermaid 12.4.1 y no la 13.0.0 porque esa versión mayor tenía dos días de publicada: con dependencias, conviene esperar a que una versión nueva madure (ver cap. 22).

## Actualizar

1. Elegí la versión en `https://registry.npmjs.org/<paquete>` y revisá su changelog.
2. Descargá el `.tgz` de `dist.tarball` y comprobá que su SHA-512 en base64 coincida con `dist.integrity`.
3. Extraé solo el archivo de `dist/`, guardalo con la versión en el nombre y actualizá esta tabla y `ui/templates/base.html`.
4. `make test-ui` y una prueba en el navegador con la consola abierta: la CSP no debe reportar bloqueos.
