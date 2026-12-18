# Tarea: interfaz web local y bibliografía complementaria para el mentor

<contexto>
Este repositorio ya tiene el mentor de ciberseguridad y networking funcionando: `CLAUDE.md`, `PROGRESO.md`, `labs/`, `teoria/`, `evaluaciones/`, `soluciones/`, `docs/`, `scripts/`, `toolbox/`, `Makefile` y `.claude/` (comandos y subagentes). Ya empecé el programa, así que **hay progreso real que no se puede perder**.

**En esta sesión no actúes como mentor ni avances con los capítulos.** Tu tarea es agregar dos mejoras:
1. Una interfaz web que corra en local para ver todo el contenido, el progreso, los labs y las evaluaciones.
2. Bibliografía complementaria (historia de internet, de las redes, de la computación y de la seguridad informática, más referencias técnicas) integrada al programa y a la web.

Mi equipo: MacBook Pro M4 Pro (ARM64), 24 GB de RAM, macOS, Python 3, Docker Desktop. Mi lenguaje principal es Python.
</contexto>

<reglas_de_trabajo>
- Antes de tocar nada, leé `CLAUDE.md`, `PROGRESO.md`, `docs/` y la estructura actual del repo. Después mostrame un plan con los archivos que vas a crear o modificar y esperá mi OK.
- Creá una rama `feature/ui-bibliografia` y trabajá ahí. Al final te pido el merge.
- No borres ni reescribas contenido generado por el mentor (teoría, evaluaciones, labs, soluciones). Solo podés leerlo.
- En `CLAUDE.md` solo podés agregar secciones nuevas o ampliar las indicadas aquí, sin borrar reglas existentes.
- No instales nada en el sistema sin pedirme permiso. Las dependencias de Python van en un entorno virtual dentro del repo (`ui/.venv`, ignorado por git) o se gestionan con `uv` si ya está instalado.
- La web solo escucha en `127.0.0.1` y funciona sin internet: nada de CDNs; los assets estáticos (CSS, JS, Mermaid, resaltado de sintaxis) se descargan una vez y se versionan en el repo, con versión fija.
</reglas_de_trabajo>

<parte_1_progreso_estructurado>
La web necesita leer el progreso de forma confiable, y `PROGRESO.md` es texto libre.

1. Creá `progreso.yaml` como **fuente de verdad estructurada**, con un esquema documentado en `docs/esquema-progreso.md`: capítulo y fase actuales; por capítulo, estado (`pendiente`, `en_curso`, `aprobado`), fases completadas, intentos de evaluación (fecha, puntaje, preguntas falladas), estado del lab y del desafío, y si la solución está desbloqueada; conceptos débiles (concepto, capítulo, fecha del último repaso); temas consultados; y lecturas (id de la bibliografía, estado `pendiente`/`leyendo`/`leido`, notas).
2. **Migrá** sin pérdida todo lo que hoy está en `PROGRESO.md` a `progreso.yaml`. Mostrame el resultado de la migración para que lo valide.
3. `PROGRESO.md` se mantiene como vista legible, generada desde el YAML con `scripts/generar-progreso-md.py`.
4. Actualizá `<seguimiento_del_progreso>` en `CLAUDE.md`: el mentor actualiza primero `progreso.yaml` y después regenera `PROGRESO.md`. Actualizá también los comandos de `.claude/commands/` que tocan el progreso.
5. Agregá un validador (`scripts/validar-progreso.py`) que verifique el YAML contra el esquema, y un objetivo `make validar`.
6. Que `make verify CAP=XX` guarde el resultado de `verify.sh` en `labs/cap-XX-*/evidencias/verify-ultimo.json` (fecha, checks OK y fallados, código de salida), para que la web pueda mostrarlo. Ajustá la plantilla de labs y el Makefile.
</parte_1_progreso_estructurado>

<parte_2_interfaz_web>
## Stack
- Python con FastAPI, plantillas Jinja2 y HTMX para la interactividad, sin framework de frontend ni paso de build.
- Markdown renderizado con `markdown-it-py` (con tablas, bloques de código resaltados y diagramas Mermaid renderizados en el navegador).
- Diseño limpio y legible, con modo claro y oscuro, pensado para leer teoría largo rato: buena tipografía, ancho de lectura cómodo y tabla de contenidos lateral en las páginas largas.
- Código en `ui/`, con su propio `README.md`, `pyproject.toml` (o `requirements.txt`) con versiones fijas y tests con pytest.

## Arranque
- `make ui` levanta la web en `http://127.0.0.1:8080` (puerto configurable) y crea el entorno virtual la primera vez.
- Corre en el host, no en un contenedor, para poder consultar el estado de Docker sin montar `docker.sock`.
- La web relee los archivos en cada request (o con un watcher), así lo que escribe el mentor aparece sin reiniciar.

## Páginas
1. **Inicio:** capítulo y fase actuales, próximo paso, avance global y por módulo (barras), puntajes en el tiempo (gráfico simple), conceptos débiles pendientes de repaso y la lectura en curso.
2. **Programa:** los 6 módulos y 24 capítulos con su estado, desde `docs/programa.md` y `progreso.yaml`.
3. **Capítulo:** pestañas o secciones para objetivos, teoría (`teoria/cap-XX-*.md`), lab (README, docker-compose y configs con resaltado, último resultado de verificación), desafío, evaluaciones (intentos, puntajes y correcciones), cheat sheet y bibliografía del capítulo.
4. **Laboratorios:** tabla de todos los labs con estado (sin crear, creado, en ejecución, verificado OK, verificación fallida), contenedores corriendo por proyecto `cap-XX` (vía `docker compose ls` / `docker ps` en solo lectura), consumo de memoria estimado y comando para levantarlo.
5. **Evaluaciones:** historial completo, filtrable por capítulo, con el puntaje y las preguntas falladas.
6. **Bibliografía:** catálogo filtrable por categoría, capítulo, tipo (libro, documental, RFC, estándar, paper) y estado de lectura. Permite marcar como `leyendo`/`leido` y agregar notas.
7. **Cheat sheets:** todos los comandos clave de los capítulos aprobados, en una sola página con búsqueda.
8. **Temas consultados:** las preguntas que hice fuera del programa.
9. **Búsqueda global** sobre teoría, labs, evaluaciones y bibliografía.

## Reglas de seguridad de la web
Son coherentes con lo que el programa me enseña, así que hacelas bien:
- Escucha solo en `127.0.0.1`.
- **Solo lectura**, con una única excepción: el estado y las notas de lectura de la bibliografía, que se escriben en `progreso.yaml` mediante POST con validación del esquema y token CSRF.
- No ejecuta comandos arbitrarios. Las únicas llamadas a procesos son consultas de solo lectura a Docker, con argumentos fijos, sin `shell=True`.
- Al servir archivos, validá rutas para impedir path traversal: solo se sirven archivos dentro de las carpetas permitidas del repo.
- Sanitizá el HTML del Markdown renderizado y aplicá encabezados de seguridad (Content-Security-Policy estricta, X-Content-Type-Options, Referrer-Policy).
- **Nunca muestra `soluciones/`** de un capítulo salvo que `progreso.yaml` lo marque como desbloqueado, igual que las reglas del mentor.
- Agregá tests para path traversal, el bloqueo de soluciones y la validación de escritura.

Pasá el subagente `revisor-labs` (o hacé una revisión equivalente) sobre `ui/` antes de terminar, con foco en esos puntos.
</parte_2_interfaz_web>

<parte_3_bibliografia>
## Datos
Creá `docs/bibliografia.yaml` con una entrada por obra: `id`, `titulo`, `autores`, `anio`, `tipo` (libro, documental, RFC, estándar, paper, sitio), `categoria`, `idioma` (indicá si hay traducción al español), `capitulos` (números del programa con los que se relaciona), `nivel` (introductorio, intermedio, avanzado), `por_que_leerlo` (2 o 3 líneas en tus palabras), `acceso` (gratuito, pago, biblioteca) y `url` solo si es oficial y gratuita (RFCs, NIST, OWASP, MITRE, ediciones libres publicadas por el autor).

**Verificá con búsqueda web** el título exacto, los autores, el año de la edición más reciente y si existe edición en español. Si no podés confirmar un dato, dejalo vacío; no lo inventes. No incluyas enlaces a copias no autorizadas.

## Lista inicial
Usala como base. Completá los datos, asigná capítulos y agregá lo que falte para cubrir bien cada módulo (tope de 70 entradas).

**Historia de la computación**
- *Code: The Hidden Language of Computer Hardware and Software*, Charles Petzold
- *The Innovators*, Walter Isaacson
- *Hackers: Heroes of the Computer Revolution*, Steven Levy
- *The Soul of a New Machine*, Tracy Kidder
- *Turing's Cathedral*, George Dyson
- *The Dream Machine*, M. Mitchell Waldrop
- *The Information*, James Gleick

**Historia de internet y las redes**
- *Where Wizards Stay Up Late: The Origins of the Internet*, Katie Hafner y Matthew Lyon
- *Inventing the Internet*, Janet Abbate
- *Weaving the Web*, Tim Berners-Lee
- *Tubes: A Journey to the Center of the Internet*, Andrew Blum
- RFC 1 ("Host Software") y RFC 2555 ("30 Years of RFCs"), como lectura histórica

**Historia de la seguridad informática y la criptografía**
- *The Cuckoo's Egg*, Clifford Stoll
- *The Hacker Crackdown*, Bruce Sterling (el autor lo liberó gratis)
- *Ghost in the Wires*, Kevin Mitnick
- *The Code Book*, Simon Singh
- *Crypto*, Steven Levy
- *Countdown to Zero Day*, Kim Zetter
- *Sandworm*, Andy Greenberg
- *Tracers in the Dark*, Andy Greenberg
- *Dark Territory*, Fred Kaplan
- *This Is How They Tell Me the World Ends*, Nicole Perlroth
- *Cult of the Dead Cow*, Joseph Menn
- *Fancy Bear Goes Phishing*, Scott J. Shapiro

**Documentales**
- *Lo and Behold, Reveries of the Connected World* (Werner Herzog)
- *Zero Days* (Alex Gibney)
- *The Internet's Own Boy* (Brian Knappenberger)
- *Revolution OS* (J.T.S. Moore)

**Referencias técnicas por módulo**
- Redes: *Computer Networking: A Top-Down Approach* (Kurose y Ross); *Computer Networks* (Tanenbaum); *TCP/IP Illustrated, Vol. 1* (Stevens y Fall); *Practical Packet Analysis* (Chris Sanders).
- Seguridad de redes y detección: *The Practice of Network Security Monitoring* (Richard Bejtlich); *Zero Trust Networks* (Gilman y Barth).
- Fundamentos y diseño: *Security Engineering* (Ross Anderson; tiene capítulos gratuitos publicados por el autor); *Threat Modeling: Designing for Security* (Adam Shostack).
- Criptografía: *Serious Cryptography* (Jean-Philippe Aumasson); *Bulletproof TLS and PKI* (Ivan Ristić).
- Ofensiva y aplicaciones: *Hacking: The Art of Exploitation* (Jon Erickson); *Alice and Bob Learn Application Security* (Tanya Janca).
- Contenedores: *Container Security* (Liz Rice).
- Fuentes primarias gratuitas: los RFCs clave de cada capítulo (IP, TCP, DNS, DHCP, NAT, TLS 1.3, OAuth 2.0, OIDC), OWASP Top 10 y API Security Top 10, NIST CSF 2.0, NIST SP 800-61 (revisión vigente), CIS Controls y MITRE ATT&CK.

## Integración con el mentor
Agregá a `CLAUDE.md` una sección `<bibliografia_y_contexto_historico>` con estas reglas:
- Cada capítulo abre la teoría con un **contexto histórico breve** (3 a 6 párrafos): de dónde salió la tecnología, qué problema resolvía y algún incidente o personaje relevante. Por ejemplo: ARPANET y el diseño de TCP/IP en el cap. 2, el gusano Morris en el cap. 12, Stuxnet en el cap. 21, Diffie-Hellman y RSA en el cap. 11.
- En la fase de cierre de cada capítulo, recomendá 1 lectura histórica y 1 técnica de `docs/bibliografia.yaml` que se relacionen con ese capítulo, sin repetir lo que ya tengo como `leido`.
- Las lecturas son complementarias: nunca condicionan la aprobación de un capítulo.
- Para recomendar una obra que no está en `docs/bibliografia.yaml`, verificá los datos con búsqueda web y proponé agregarla.

Agregá el comando `/lecturas [capitulo|tema]`, que muestra lecturas recomendadas y mi estado de lectura, y permite registrar notas.
</parte_3_bibliografia>

<cierre>
1. Corré los tests de `ui/`, `make validar` y una prueba manual: levantá la web, recorré todas las páginas con el progreso real y confirmá que no se ve ninguna solución bloqueada.
2. Actualizá `README.md` (cómo levantar la web, capturas opcionales) y la sección `<herramientas_del_repo>` de `CLAUDE.md`.
3. Hacé commits atómicos en la rama, mostrame un resumen y preguntame si hago el merge a `main` y el push.
4. Informe final: qué se agregó, cómo usarlo, qué quedó pendiente y la instrucción para retomar el mentor donde estaba.
</cierre>
