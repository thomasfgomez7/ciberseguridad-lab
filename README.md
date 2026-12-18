# Laboratorio de ciberseguridad y networking

Repositorio de estudio guiado por un mentor (Claude Code) que cubre 6 módulos y 24 capítulos, desde los fundamentos de redes hasta un proyecto final de Red Team frente a Blue Team. Todo corre en local, con herramientas gratuitas.

- Programa completo y avance: [docs/programa.md](docs/programa.md)
- Convenciones de redes, nombres y labs: [docs/convenciones.md](docs/convenciones.md)
- Reglas del mentor: [CLAUDE.md](CLAUDE.md)
- Progreso: `progreso.yaml` (fuente de verdad, esquema en [docs/esquema-progreso.md](docs/esquema-progreso.md)) y su vista `PROGRESO.md`. Son personales y no se versionan, igual que `evaluaciones/`: al clonar, `make progreso-init` los crea desde [templates/progreso.yaml](templates/progreso.yaml)
- Bibliografía complementaria: [docs/bibliografia.yaml](docs/bibliografia.yaml)
- Web local del mentor: [ui/README.md](ui/README.md)

## Requisitos

| Herramienta | Para qué | Instalación en macOS |
|---|---|---|
| Docker Desktop (12 a 16 GB de RAM asignados) | Todos los labs | `brew install --cask docker-desktop` |
| git, make, Python 3 | Repo, atajos y scripts | `xcode-select --install` |
| Claude Code | El mentor | [Documentación oficial](https://code.claude.com/docs) |
| Wireshark | Análisis de capturas (desde el cap. 1) | `brew install --cask wireshark-app` |
| UTM | VMs opcionales (OPNsense, Metasploitable) | `brew install --cask utm` |

La memoria de Docker se cambia en **Docker Desktop → Settings → Resources → Advanced → Memory limit**.

## Cómo empezar

1. Abrí Docker Desktop.
2. Construí la imagen de herramientas (una sola vez): `make toolbox`
3. Creá tu archivo de progreso (una sola vez): `make progreso-init`
4. Abrí Claude Code en esta carpeta y escribí: **Empecemos**

## Web local

Para ver el progreso y el material del curso en el navegador:

```bash
make ui
```

Abrí http://127.0.0.1:8080 (otro puerto: `make ui PUERTO=8090`). La primera vez crea el entorno virtual `ui/.venv` con las dependencias fijadas. La web solo escucha en `127.0.0.1`, funciona sin internet y es de solo lectura, salvo el estado y las notas de lectura de la bibliografía. Nunca muestra una solución que el mentor no haya desbloqueado. Detalles en [ui/README.md](ui/README.md).

## Comandos de `make`

`CAP` es el número de capítulo, con o sin cero adelante (`CAP=7` o `CAP=07`).

| Comando | Qué hace |
|---|---|
| `make` | Muestra la ayuda |
| `make toolbox` | Construye `mentor/toolbox:1.0` |
| `make nuevo CAP=07 NOMBRE=firewalls` | Crea un lab desde la plantilla |
| `make check CAP=07` | Chequeos estáticos de seguridad del lab |
| `make up CAP=07` | Levanta el lab |
| `make verify CAP=07` | Comprueba si el lab quedó bien y guarda el resultado en `evidencias/verify-ultimo.json` |
| `make logs CAP=07` | Muestra los logs |
| `make shell CAP=07 SERVICE=cliente` | Abre una shell en un servicio |
| `make down CAP=07` | Detiene el lab y conserva los volúmenes |
| `make clean CAP=07` | Destruye el lab, incluidos los volúmenes |
| `make clean-all` | Destruye los recursos de todos los labs (pide confirmación) |
| `make ui` | Levanta la web local en http://127.0.0.1:8080 |
| `make progreso-init` | Crea `progreso.yaml` desde la plantilla, si no existe |
| `make validar` | Valida `progreso.yaml` y la bibliografía contra el esquema |
| `make progreso-md` | Regenera `PROGRESO.md` desde `progreso.yaml` |
| `make test-ui` | Corre los tests de la web |

## Comandos del alumno (en Claude Code)

| Comando | Qué hace |
|---|---|
| `/estado` | Resumen del progreso y próximo paso |
| `/siguiente` | Avanza de fase, si la actual está cumplida |
| `/pista` | Siguiente nivel de pista del ejercicio |
| `/solucion` | Solución completa y explicada |
| `/quiz [tema]` | Evaluación rápida de 5 preguntas |
| `/lab` | Genera o regenera el laboratorio actual |
| `/corregir [archivo o texto]` | Corrige una respuesta, configuración o salida |
| `/repaso` | Repaso espaciado de conceptos débiles |
| `/entrevista` | Simulacro de entrevista técnica |
| `/profundizar [tema]` | Material avanzado y lecturas de referencia |
| `/lecturas [capítulo o tema]` | Lecturas recomendadas, estado de lectura y notas |

## Uso responsable

Las técnicas ofensivas se practican solo contra los contenedores y las VMs de este laboratorio. Los servicios vulnerables se publican únicamente en `127.0.0.1`.
