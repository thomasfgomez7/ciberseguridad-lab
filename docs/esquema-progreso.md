# Esquema de `progreso.yaml`

`progreso.yaml` es la **fuente de verdad** del progreso. `PROGRESO.md` es una vista legible que se genera desde él y no se edita a mano.

Los dos son personales y no se versionan (están en `.gitignore`, igual que `evaluaciones/`). En un clon nuevo, `make progreso-init` crea `progreso.yaml` desde [`templates/progreso.yaml`](../templates/progreso.yaml), que también usan los tests de la web.

```bash
make progreso-init # crea progreso.yaml desde la plantilla (solo si no existe)
make validar       # valida progreso.yaml y docs/bibliografia.yaml
make progreso-md   # regenera PROGRESO.md
```

La definición ejecutable está en [`ui/app/esquema.py`](../ui/app/esquema.py), en modelos Pydantic. Este documento la explica: si cambia una, cambia la otra. Los campos desconocidos son un error, así que un nombre mal escrito no pasa en silencio.

## Flujo del mentor

1. Editar `progreso.yaml`.
2. `make validar`. Si falla, corregir antes de seguir.
3. `make progreso-md`.

La web lee `progreso.yaml` en cada request y solo escribe en `lecturas` (estado y notas), mediante un formulario con token CSRF y validación del esquema completo antes de guardar.

## Estructura

```yaml
version: 1                  # versión del esquema; hoy, siempre 1

actual:                     # dónde está el alumno
  capitulo: 0               # 0 a 24
  fase: diagnostico         # ver "Fases"
  detalle: "..."            # texto libre (Markdown), opcional

capitulos:                  # solo los que tienen algo; los que faltan están pendientes
  7:
    estado: en_curso        # pendiente | en_curso | aprobado
    fases_completadas: [objetivos, teoria]
    fast_track: false       # marcado por el diagnóstico
    fecha_aprobacion: null  # obligatoria si estado = aprobado
    evaluaciones: [...]     # ver "Evaluaciones"
    lab:
      estado: creado        # sin_crear | creado | verificado | verificacion_fallida
      fecha_verificacion: null
    desafio:
      estado: pendiente     # pendiente | en_curso | resuelto | resuelto_con_solucion
      fecha: null
    solucion_desbloqueada: false   # true solo cuando el alumno resolvió o pidió /solucion
    notas: ""

conceptos_debiles:
  - concepto: "Longest prefix match"
    capitulo: 2
    detectado: 2026-12-20
    ultimo_repaso: null
    estado: en_repaso       # en_repaso | superado (dos repasos correctos en sesiones distintas)
    repasos_correctos: 0

temas_consultados:
  - fecha: 2026-12-20
    tema: "¿Qué es BGP hijacking?"
    capitulo_relacionado: 5   # o null
    notas: ""

lecturas:                   # ids de docs/bibliografia.yaml
  - id: cuckoos-egg
    estado: leyendo         # pendiente | leyendo | leido
    notas: ""               # hasta 4000 caracteres
    actualizado: 2026-12-20

proximos_pasos: ["...", "..."]   # Markdown, en orden

entorno:                    # verificación del Cap. 0
  verificado: 2026-12-16
  notas: ""
  componentes:
    - componente: "Docker 29.10.2 (arm64)"
      estado: ok            # ok | pendiente | error
      nota: ""

repositorio:                # cambios relevantes del repo (visibilidad, protecciones)
  - fecha: 2026-12-16
    cambio: "..."

sesiones:
  - numero: 1
    inicio: 2026-12-16
    fin: 2026-12-18         # opcional
    resumen: "..."
```

Las fechas van en formato ISO (`AAAA-MM-DD`), sin comillas.

## Fases

| Capítulo | Fases válidas, en orden |
|---|---|
| 0 | `entorno`, `diagnostico` |
| 1 a 24 | `objetivos`, `teoria`, `evaluacion`, `laboratorio`, `desafio`, `cierre` |

## Evaluaciones

```yaml
- fecha: 2026-12-20
  tipo: teorica             # diagnostico | teorica | quiz | repaso | entrevista | desafio
  estado: corregida         # en_curso | corregida
  puntaje: 8.5              # obligatorio si está corregida
  total: 10                 # obligatorio si está corregida
  preguntas_falladas: ["P4: next hop con longest prefix match", "P9: MTU y DF"]
  archivo: evaluaciones/cap-02-direccionamiento.md   # ruta relativa a la raíz
  notas: ""
```

El porcentaje y si está aprobada se calculan: se aprueba con 80 % o más. El diagnóstico, los repasos y las entrevistas no tienen nota de corte.

## Reglas de coherencia

`make validar` las comprueba además de la forma de cada campo:

- Un capítulo `aprobado` (salvo el 0) necesita una evaluación `teorica` con 80 % o más, el lab `verificado`, el desafío `resuelto` (`resuelto_con_solucion` no alcanza) y `fecha_aprobacion`.
- La fase de `actual` corresponde al capítulo, y ese capítulo no puede figurar como `pendiente`.
- Cada lectura existe en `docs/bibliografia.yaml` y no se repite.
- Los archivos de evaluación citados existen.
- Avisos (no son errores): los capítulos marcados en `docs/programa.md` no coinciden con los aprobados, o `PROGRESO.md` no está regenerado.

## Resultado de `verify.sh`

No está en `progreso.yaml`: `make verify CAP=XX` lo guarda en `labs/cap-XX-*/evidencias/verify-ultimo.json`, que no se versiona.

```json
{
  "lab": "cap-07-firewalls",
  "fecha": "2026-12-20T18:30:00-03:00",
  "codigo_salida": 1,
  "ok": ["El cliente está corriendo"],
  "fallidos": [{"check": "La LAN llega a la DMZ por HTTP", "sintoma": "timeout"}],
  "resumen": "❌ 1 check(s) con problemas"
}
```

El estado del lab en `progreso.yaml` lo registra el mentor al cerrar la fase de laboratorio. La web muestra ambos: lo registrado y la última ejecución.

## `docs/bibliografia.yaml`

```yaml
version: 1
obras:
  - id: cuckoos-egg                 # minúsculas, números y guiones; único
    titulo: "The Cuckoo's Egg"
    autores: ["Clifford Stoll"]
    anio: 1989                      # edición más reciente confirmada, o null
    tipo: libro                     # libro | documental | rfc | estandar | paper | sitio
    categoria: historia-seguridad   # ver ui/app/esquema.py, CATEGORIAS
    idioma: en                      # idioma original (ISO 639-1)
    edicion_es: ""                  # título y editorial en español, o vacío si no se confirmó
    capitulos: [9, 21]
    nivel: introductorio            # introductorio | intermedio | avanzado
    por_que_leerlo: "..."
    acceso: pago                    # gratuito | pago | biblioteca
    url: ""                         # solo si es oficial y gratuita
```

Tope: 70 obras. Los datos se verifican con búsqueda web; lo que no se pudo confirmar queda vacío.
