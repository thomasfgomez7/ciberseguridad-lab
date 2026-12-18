# Web local del mentor

Interfaz de lectura del progreso y del material del curso: programa, capítulos, labs, evaluaciones, bibliografía, cheat sheets y búsqueda. Corre en el host (no en un contenedor), solo en `127.0.0.1`, y funciona sin internet.

```bash
make ui                # http://127.0.0.1:8080
make ui PUERTO=8090    # otro puerto (1024-65535)
make test-ui           # tests de pytest
```

La primera vez, `make ui` crea el entorno virtual `ui/.venv` (ignorado por git) e instala las dependencias de `requirements.txt` con las versiones exactas de `requirements.lock`. Si cambian los requirements, se reinstala solo. Se corta con `Ctrl+C`.

## Qué muestra

| Página | Contenido |
|---|---|
| Inicio | Capítulo y fase actuales, próximo paso, avance global y por módulo, gráfico de puntajes, conceptos débiles y lectura en curso |
| Programa | Los 25 capítulos por módulo, con el estado de cada uno y de su lab |
| Capítulo | Pestañas: objetivos, teoría (con índice lateral), lab (README, compose, configs y último `verify`), desafío, evaluaciones, cheat sheet, bibliografía y solución |
| Laboratorios | Estado de cada lab (sin crear, creado, en ejecución, verificado OK, verificación fallida), contenedores, memoria máxima y comando para levantarlo |
| Evaluaciones | Historial filtrable por capítulo, con nota y preguntas falladas |
| Bibliografía | Filtros por categoría, capítulo, tipo y estado; permite marcar lecturas y tomar notas |
| Cheat sheets | Comandos de los capítulos aprobados, con filtro |
| Temas | Preguntas fuera del programa |
| Búsqueda | Teoría, labs, evaluaciones, documentación y bibliografía |

Los datos se releen en cada visita: lo que el mentor escriba en `progreso.yaml` o en el repo aparece al recargar, sin reiniciar.

## Reglas de seguridad

- **Solo local.** Escucha en `127.0.0.1` y rechaza clientes que no sean de loopback y peticiones con un `Host` distinto de `127.0.0.1` o `localhost` (protección contra DNS rebinding).
- **Solo lectura, con una excepción:** el estado y las notas de lectura de la bibliografía. Se guardan en la sección `lecturas` de `progreso.yaml` mediante un POST que:
  - valida el archivo completo contra el esquema antes de escribir;
  - escribe de forma atómica (archivo temporal + `os.replace`), con un candado contra escrituras simultáneas;
  - conserva los comentarios del YAML;
  - exige un token CSRF firmado (HMAC de la cookie con un secreto que se regenera en cada arranque), además de `Origin` y `Sec-Fetch-Site` del mismo origen. La firma importa porque las cookies no se aíslan por puerto: un lab vulnerable en `127.0.0.1:3000` podría fijar la cookie, pero no puede calcular el token.
- **Sin comandos arbitrarios.** El único proceso que lanza es `docker ps` con argumentos fijos, sin shell y con timeout. Si Docker no está disponible, la web sigue funcionando y lo indica.
- **Archivos.** Solo sirve archivos de texto de `teoria/`, `labs/`, `evaluaciones/`, `docs/` y `soluciones/`, más `README.md` y `PROGRESO.md`. Resuelve symlinks antes de decidir y nunca muestra archivos ocultos ni secretos (`.env`, `*.key`, `*.pem`, `privatekey`, `id_*` salvo `.pub`, etc.), tampoco en listados ni en la búsqueda.
- **Soluciones.** `soluciones/cap-XX-*.md` se muestra solo si `progreso.yaml` tiene `solucion_desbloqueada: true` en ese capítulo. Si `progreso.yaml` no se puede leer, se tratan como bloqueadas.
- **HTML seguro.** El Markdown se renderiza con HTML deshabilitado y después se sanitiza con `nh3`. CSP estricta: scripts solo de `/static` (sin inline ni `eval`), sin conexiones externas y sin frames. También envía `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer` y `Cache-Control: no-store`.

Los tests de `tests/` cubren path traversal, symlinks, secretos, bloqueo de soluciones en todas las páginas, CSRF, validación de escritura, encabezados, `Host` y sanitización.

## Estructura

```
ui/
  app/
    main.py        rutas y páginas
    seguridad.py   middleware (cliente, Host, encabezados, CSRF)
    archivos.py    validación de rutas, secretos y soluciones
    contenido.py   teoría, labs, Docker, cheat sheets y búsqueda
    markdown.py    Markdown -> HTML seguro (Pygments, Mermaid, nh3)
    graficos.py    gráfico SVG de puntajes
    datos.py       lectura y escritura de progreso.yaml y la bibliografía
    esquema.py     esquema (pydantic), compartido con scripts/
    rutas.py       rutas del repo (MENTOR_REPO la cambia, para tests)
  templates/       Jinja2 (los que empiezan con _ son fragmentos para htmx)
  static/          CSS, JS propio y vendor/ (htmx y Mermaid, ver VENDOR.md)
  tests/
```

## Convenciones que usa del contenido

- **Cheat sheet:** sale de la sección `## Cheat sheet` (o `## Comandos clave`) de `teoria/cap-XX-*.md`, hasta el siguiente encabezado del mismo nivel. Ver `docs/convenciones.md`.
- **Último verify:** `labs/cap-XX-*/evidencias/verify-ultimo.json`, que escribe `make verify`.
- **Memoria máxima del lab:** suma de los `mem_limit` del `docker-compose.yml`.
- **Contenedores:** proyectos de compose con nombre `cap-XX`.

## Dependencias de JavaScript

htmx 2.0.11 y Mermaid 12.4.1 están versionados en `static/vendor/`, descargados del registro oficial de npm y verificados con el hash SHA-512 que publica el registro. Versiones, hashes y cómo actualizarlos: [static/vendor/VENDOR.md](static/vendor/VENDOR.md).
