"""Lectura y escritura de progreso.yaml y lectura de docs/bibliografia.yaml y docs/programa.md.

Todo se relee del disco en cada llamada (con una caché por fecha de modificación), así lo
que escribe el mentor aparece en la web sin reiniciarla.
"""
from __future__ import annotations

import fcntl
import io
import os
import stat
import re
import tempfile
import threading
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from pydantic import ValidationError
from ruamel.yaml import YAML

from . import rutas
from .esquema import NOTAS_MAX, ESTADOS_LECTURA, Bibliografia, Progreso


class ErrorDatos(Exception):
    """Un archivo de datos no existe o no cumple el esquema."""


def _yaml() -> YAML:
    y = YAML(typ="rt")  # round-trip: conserva comentarios, orden y estilo al reescribir
    y.width = 100
    y.indent(mapping=2, sequence=4, offset=2)
    return y


_cache: dict[Path, tuple[int, object]] = {}
_cache_lock = threading.Lock()


def _cargar(ruta: Path, modelo):
    try:
        mtime = ruta.stat().st_mtime_ns
    except FileNotFoundError:
        raise ErrorDatos(f"No existe {ruta.relative_to(rutas.RAIZ)}") from None
    with _cache_lock:
        guardado = _cache.get(ruta)
        if guardado and guardado[0] == mtime:
            return guardado[1]
    try:
        crudo = _yaml().load(ruta.read_text(encoding="utf-8"))
        valor = modelo.model_validate(crudo)
    except ValidationError as e:
        raise ErrorDatos(f"{ruta.relative_to(rutas.RAIZ)} no cumple el esquema:\n{e}") from None
    except Exception as e:  # YAML mal formado
        raise ErrorDatos(f"{ruta.relative_to(rutas.RAIZ)} no se pudo leer: {e}") from None
    with _cache_lock:
        _cache[ruta] = (mtime, valor)
    return valor


def progreso() -> Progreso:
    return _cargar(rutas.PROGRESO_YAML, Progreso)


def bibliografia() -> Bibliografia:
    return _cargar(rutas.BIBLIOGRAFIA_YAML, Bibliografia)


# --- Escritura (única excepción a la regla de solo lectura) ---------------------------

_escritura = threading.Lock()


def _fsync_directorio(carpeta: Path) -> None:
    """Persiste el rename en disco (sin esto, un corte de luz puede deshacerlo)."""
    fd = os.open(carpeta, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def guardar_lectura(id_obra: str, estado: str, notas: str, hoy: date | None = None) -> None:
    """Actualiza (o agrega) una entrada de `lecturas` en progreso.yaml.

    Valida la entrada y el archivo completo antes de escribir, y escribe de forma atómica:
    si algo falla, progreso.yaml queda como estaba.
    """
    if estado not in ESTADOS_LECTURA:
        raise ErrorDatos(f"Estado de lectura inválido: {estado!r}")
    notas = notas.replace("\r\n", "\n").strip()
    if len(notas) > NOTAS_MAX:
        raise ErrorDatos(f"Las notas superan los {NOTAS_MAX} caracteres")
    if id_obra not in bibliografia().por_id():
        raise ErrorDatos(f"No existe la obra {id_obra!r} en docs/bibliografia.yaml")

    ruta = rutas.PROGRESO_YAML
    candado = rutas.RAIZ / ".progreso.lock"
    with _escritura, open(candado, "w") as fcandado:
        fcandado.write(str(os.getpid()))
        fcandado.flush()
        fcandado.seek(0)
        fcntl.flock(fcandado, fcntl.LOCK_EX)
        # Si el mentor edita el archivo mientras tanto, se reintenta sobre la versión nueva.
        for _ in range(3):
            antes = ruta.stat().st_mtime_ns
            y = _yaml()
            datos = y.load(ruta.read_text(encoding="utf-8"))
            lecturas = datos.setdefault("lecturas", [])
            entrada = next((l for l in lecturas if l.get("id") == id_obra), None)
            if entrada is None:
                entrada = {"id": id_obra}
                lecturas.append(entrada)
            entrada["estado"] = estado
            entrada["notas"] = notas
            entrada["actualizado"] = hoy or date.today()
            try:
                Progreso.model_validate(datos)
            except ValidationError as e:
                raise ErrorDatos(f"El cambio dejaría progreso.yaml inválido:\n{e}") from None
            buf = io.StringIO()
            y.dump(datos, buf)
            # Se valida lo que se va a escribir, releído, no solo el objeto en memoria.
            try:
                releido = Progreso.model_validate(YAML(typ="safe").load(buf.getvalue()))
            except Exception as e:  # noqa: BLE001 - cualquier fallo aborta sin escribir
                raise ErrorDatos(f"El YAML generado no se pudo releer: {e}") from None
            if releido.lectura(id_obra) is None or releido.lectura(id_obra).notas != notas:
                raise ErrorDatos("Las notas no sobreviven a la serialización a YAML")
            if ruta.stat().st_mtime_ns != antes:
                continue
            fd, tmp = tempfile.mkstemp(dir=ruta.parent, prefix=".progreso.", suffix=".tmp")
            try:
                os.chmod(tmp, stat.S_IMODE(ruta.stat().st_mode))  # mkstemp crea con 0600
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    f.write(buf.getvalue())
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(tmp, ruta)
                _fsync_directorio(ruta.parent)
            except BaseException:
                Path(tmp).unlink(missing_ok=True)
                raise
            return
        raise ErrorDatos("progreso.yaml cambió varias veces mientras se guardaba; probá de nuevo")


# --- docs/programa.md ----------------------------------------------------------------

@dataclass
class CapituloPrograma:
    numero: int
    titulo: str
    modulo: int
    objetivos: str = ""
    lab: str = ""


@dataclass
class Modulo:
    numero: int
    titulo: str
    capitulos: list[CapituloPrograma] = field(default_factory=list)


_RE_MODULO = re.compile(r"^## Módulo (\d+) — (.+)$")
_RE_CAP = re.compile(r"^- \[[ xX]\] \*\*Cap\. (\d+)\. (.+?)\*\*\s*$")
_RE_DETALLE = re.compile(r"^\s+- \*\*(Objetivos|Lab[^:]*):\*\*\s*(.+)$")


def programa() -> list[Modulo]:
    """Módulos y capítulos de docs/programa.md."""
    ruta = rutas.PROGRAMA_MD
    mtime = ruta.stat().st_mtime_ns
    with _cache_lock:
        guardado = _cache.get(ruta)
        if guardado and guardado[0] == mtime:
            return guardado[1]
    modulos: list[Modulo] = []
    actual: CapituloPrograma | None = None
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if m := _RE_MODULO.match(linea):
            modulos.append(Modulo(int(m[1]), m[2].strip()))
        elif (m := _RE_CAP.match(linea)) and modulos:
            actual = CapituloPrograma(int(m[1]), m[2].strip(), modulos[-1].numero)
            modulos[-1].capitulos.append(actual)
        elif (m := _RE_DETALLE.match(linea)) and actual:
            if m[1] == "Objetivos":
                actual.objetivos = m[2].strip()
            else:
                actual.lab = m[2].strip()
    with _cache_lock:
        _cache[ruta] = (mtime, modulos)
    return modulos


def capitulos_programa() -> dict[int, CapituloPrograma]:
    return {c.numero: c for m in programa() for c in m.capitulos}
