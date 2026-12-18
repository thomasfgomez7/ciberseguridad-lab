# Tarea: crear el repositorio del mentor de ciberseguridad y networking

<contexto>
En la raíz de esta carpeta hay un `CLAUDE.md` con las instrucciones del mentor: rol, programa de 24 capítulos, estructura de cada capítulo, convenciones del repositorio y comandos del alumno.

**En esta sesión no actúes como mentor ni empieces el Capítulo 0.** Tu única tarea es preparar el repositorio y las configuraciones para que, en la próxima sesión, el mentor funcione desde el primer mensaje. Usá `CLAUDE.md` como fuente de verdad: todo lo que crees tiene que ser coherente con él.

Mi equipo: MacBook Pro M4 Pro (Apple Silicon, ARM64), 24 GB de RAM, macOS, Docker Desktop. Todo debe funcionar en ARM64 y ser gratuito y local.
</contexto>

<reglas_de_trabajo>
- Antes de empezar, mostrame un plan breve con los archivos que vas a crear y esperá mi OK.
- No instales nada (brew, paquetes, extensiones) sin pedirme permiso primero. Si falta algo, decime qué es y el comando para instalarlo.
- No modifiques las secciones existentes de `CLAUDE.md`. Solo podés agregar la sección nueva indicada en el paso 8.
- Si no estás seguro de la sintaxis actual de algún archivo de configuración de Claude Code (comandos, subagentes, settings), consultá la documentación oficial en lugar de suponer.
- Fijá versiones en todas las imágenes de contenedor (nada de `latest`) y verificá que tengan variante `linux/arm64`.
- No hagas push ni crees repositorios remotos sin mi confirmación explícita.
</reglas_de_trabajo>

<pasos>

## 1. Verificar el entorno
Comprobá y reportame en una tabla: versión de macOS y arquitectura, git, gh (GitHub CLI), Docker Desktop, `docker compose`, make, Python 3, Homebrew, Wireshark y UTM (estos dos últimos solo detectá si están instalados). Mostrame también cuánta RAM y cuántas CPUs tiene asignadas la VM de Docker Desktop. Si tiene menos de 12 GB, recomendame subirla a entre 12 y 16 GB y decime dónde se cambia.

## 2. Inicializar el repositorio
- `git init` con la rama `main`.
- `.gitignore`: `.env`, cualquier `*.key`, `*.pem` o `*.p12` (las claves privadas que genere en los labs nunca se versionan), volúmenes y datos de contenedores, capturas `*.pcap`/`*.pcapng` grandes (dejá una excepción para `labs/**/evidencias/*.pcap` de menos de 5 MB, documentada como comentario), archivos del sistema de macOS, `__pycache__` y entornos virtuales.
- `README.md` con: objetivo del repo, requisitos, cómo empezar (abrir Claude Code en la carpeta y escribir "Empecemos"), comandos de `make` y la lista de comandos del alumno.

## 3. Estructura de carpetas
Creá exactamente la estructura definida en `<estructura_del_repositorio>` de `CLAUDE.md`, más:

```
docs/
  programa.md            # índice de los 24 capítulos con objetivos, extraído de CLAUDE.md, con checkbox por capítulo
  convenciones.md        # convenciones de redes, nombres y labs (ver paso 5)
templates/
  lab/                   # plantilla que se copia al crear cada lab nuevo
    README.md
    docker-compose.yml
    verify.sh
    desafio.md
toolbox/
  Dockerfile             # imagen de herramientas de red (ver paso 4)
scripts/
  nuevo-lab.sh           # crea labs/cap-XX-nombre desde la plantilla
  check-arch.sh          # verifica si una imagen tiene variante linux/arm64
  check-lab-seguro.sh    # chequeos estáticos de seguridad de un docker-compose
  limpiar-todo.sh        # borra contenedores, redes y volúmenes de todos los labs (pide confirmación)
Makefile
PROGRESO.md
```

Dejá `soluciones/`, `teoria/` y `evaluaciones/` vacías, con un `.gitkeep`. No generes contenido de capítulos: el mentor lo crea a demanda.

## 4. Imagen toolbox
`toolbox/Dockerfile` basado en Debian estable (imagen oficial, versión fija), con: iproute2, iputils-ping, traceroute, mtr, tcpdump, tshark, nftables, iptables, conntrack, dnsutils, curl, wget, netcat-openbsd, socat, nmap, openssl, openssh-client, python3, jq, vim-tiny y less. Debe servir como contenedor genérico de cliente, router o firewall en los labs.
- Construila para `linux/arm64` con el tag `mentor/toolbox:1.0`.
- Que no corra como root por defecto, pero documentá en un comentario cómo usar `user: root` y `cap_add: [NET_ADMIN, NET_RAW]` cuando un lab lo necesite, y por qué.

## 5. Convenciones (`docs/convenciones.md`)
- **Direccionamiento:** cada capítulo usa su propio rango para que dos labs nunca choquen, `10.<cap>.<red>.0/24` (por ejemplo, cap 7: `10.7.1.0/24` WAN, `10.7.2.0/24` DMZ, `10.7.3.0/24` LAN). Evitá `172.17.0.0/16` y los rangos de Docker Desktop.
- **Nombres:** proyecto de compose `cap-XX`; redes `cap-XX-<zona>`; contenedores `cap-XX-<rol>`.
- **Exposición:** todo puerto publicado se ata a `127.0.0.1`. Las redes sin necesidad de internet usan `internal: true`.
- **Recursos:** cada servicio declara `mem_limit`, y el README de cada lab indica el consumo estimado.
- **Verificación:** `verify.sh` sale con código 0 si el lab está bien, imprime ✅ o ❌ por cada check e indica qué falló sin revelar la solución.

## 6. Scripts y Makefile
- `nuevo-lab.sh <num> <nombre>`: copia la plantilla, reemplaza los placeholders (número de capítulo, rango de red, nombre del proyecto) y crea `evidencias/`.
- `check-arch.sh <imagen>`: usa `docker buildx imagetools inspect` (o `docker manifest inspect`) e informa si hay variante `linux/arm64`.
- `check-lab-seguro.sh <ruta-al-lab>`: valida que no haya imágenes con `latest` ni sin tag, que todos los `ports` estén atados a `127.0.0.1`, que no haya `privileged: true` sin un comentario `# justificación:` en la línea anterior, que no se monte `/var/run/docker.sock` y que cada servicio tenga `mem_limit`. Puede usar Python con PyYAML si hace falta, dentro de un contenedor si no quiero instalar nada en el host.
- `Makefile` con objetivos parametrizados por `CAP=XX`: `up`, `down`, `verify`, `logs`, `shell SERVICE=...`, `check` (corre check-lab-seguro), `nuevo NOMBRE=...`, `toolbox` (construye la imagen), `clean` (down -v del lab) y `clean-all` (llama a limpiar-todo.sh). Incluí un `help` como objetivo por defecto.

## 7. Configuración de Claude Code (`.claude/`)
**Comandos:** creá un comando personalizado por cada orden de `<comandos_del_alumno>` de `CLAUDE.md` (`estado`, `siguiente`, `pista`, `solucion`, `quiz`, `lab`, `corregir`, `repaso`, `entrevista`, `profundizar`). Cada uno con descripción, argumentos cuando apliquen (por ejemplo, el tema en `quiz`) e instrucciones concretas que remitan a las reglas de `CLAUDE.md` y a `PROGRESO.md`. En particular:
- `lab`: usar `scripts/nuevo-lab.sh`, respetar `docs/convenciones.md`, verificar arquitecturas con `check-arch.sh` y pasar el revisor de seguridad de labs antes de entregarme el lab.
- `corregir`: delegar en el subagente evaluador.
- `solucion`: solo escribir en `soluciones/` si se cumplen las condiciones de `CLAUDE.md`.

**Subagentes:**
1. `evaluador`: corrige mis respuestas teóricas, configuraciones y desafíos con una rúbrica explícita (correcto, parcial, incorrecto, con justificación técnica) y devuelve un puntaje. Para que la corrección no esté sesgada, trabaja a partir del enunciado y de mi respuesta, no de la conversación. No puede escribir en `soluciones/`.
2. `revisor-labs`: revisa los labs nuevos antes de entregarlos. Corre `check-lab-seguro.sh` y `check-arch.sh`, valida que los rangos de red sigan las convenciones, que el lab se destruya limpio con `docker compose down -v` y que `verify.sh` no revele la solución. Tiene herramientas de solo lectura más Bash.

**Permisos** (`.claude/settings.json`, del proyecto, versionado):
- Permitir sin preguntar: `docker`, `docker compose`, `make`, los scripts de `scripts/`, comandos de lectura de git (`status`, `diff`, `log`) y `git add`/`git commit`.
- Pedir confirmación: `git push`, `gh`, `brew` y cualquier otro instalador.
- Denegar: leer `~/.ssh`, `~/.aws`, `~/.config/gcloud`, `~/.kube` y cualquier archivo `.env` fuera del repo; `sudo`; y `rm -rf` fuera del repo.

## 8. Ampliar `CLAUDE.md`
Agregá al final una sección `<herramientas_del_repo>` que explique, en pocas líneas, la toolbox, el Makefile, los scripts, las convenciones de `docs/convenciones.md` y cuándo usar cada subagente. Es la única modificación permitida en ese archivo.

## 9. `PROGRESO.md` inicial
Con las secciones definidas en `<seguimiento_del_progreso>` de `CLAUDE.md`, más "Temas consultados", y el estado inicial: Capítulo 0, fase "pendiente de diagnóstico".

## 10. Prueba de humo
1. Construí la toolbox.
2. Generá con `make nuevo CAP=99 NOMBRE=smoke-test` un lab de prueba con dos contenedores toolbox en una red `10.99.1.0/24` y un `verify.sh` que compruebe que se hacen ping entre sí.
3. Pasá `check-lab-seguro.sh` y el subagente `revisor-labs` sobre ese lab.
4. Ejecutá `make up CAP=99`, `make verify CAP=99` y `make clean CAP=99`. Confirmá que no quedan contenedores, redes ni volúmenes.
5. Borrá `labs/cap-99-smoke-test`.
Si algo falla, corregilo y repetí hasta que todo pase.

## 11. Commit y remoto
- Hacé el commit inicial con un mensaje descriptivo.
- Preguntame si quiero crear el repositorio en GitHub con `gh` (privado por defecto) y hacer push. No lo hagas sin mi confirmación.

## 12. Informe final
Mostrame un árbol del repo, la tabla de verificación del entorno, el resultado de la prueba de humo, cualquier pendiente (por ejemplo, herramientas que falte instalar) y la instrucción exacta para empezar la primera sesión del mentor.
</pasos>
