"""Contenido del repo por capítulo: teoría, labs, evaluaciones, soluciones y búsqueda."""
from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

from ruamel.yaml import YAML

from . import archivos, datos, rutas
from .archivos import Archivo, NoPermitido


def _cap(num: int) -> str:
    return f"cap-{num:02d}-"


def _primero(carpeta: Path, num: int, sufijo: str = ".md") -> Path | None:
    candidatos = sorted(p for p in carpeta.glob(f"{_cap(num)}*{sufijo}") if not p.name.startswith("."))
    return candidatos[0] if candidatos else None


def teoria(num: int) -> Archivo | None:
    p = _primero(rutas.TEORIA, num)
    return _seguro(p)


def evaluaciones_archivos(num: int) -> list[Archivo]:
    return [a for a in archivos.listar(rutas.EVALUACIONES, f"{_cap(num)}*.md")]


def soluciones(num: int) -> list[Archivo]:
    """Soluciones del capítulo: vacía si no está desbloqueado (lo decide archivos.resolver)."""
    return archivos.listar(rutas.SOLUCIONES, f"{_cap(num)}*.md")


def _seguro(p: Path | None) -> Archivo | None:
    if p is None:
        return None
    try:
        return archivos.resolver(p.relative_to(rutas.RAIZ).as_posix())
    except NoPermitido:
        return None


# --- Labs -------------------------------------------------------------------------------

@dataclass
class Lab:
    numero: int
    carpeta: Path | None
    nombre: str = ""
    readme: Archivo | None = None
    desafio: Archivo | None = None
    compose: Archivo | None = None
    configs: list[Archivo] = field(default_factory=list)
    verify: dict | None = None
    memoria_mb: int | None = None
    contenedores: list[dict] = field(default_factory=list)

    @property
    def existe(self) -> bool:
        return self.carpeta is not None

    @property
    def en_ejecucion(self) -> bool:
        return any(c.get("estado") == "running" for c in self.contenedores)

    @property
    def estado(self) -> str:
        if not self.existe:
            return "sin_crear"
        if self.en_ejecucion:
            return "en_ejecucion"
        if self.verify is not None:
            return "verificado" if self.verify.get("codigo_salida") == 0 else "verificacion_fallida"
        return "creado"

    @property
    def comando_up(self) -> str:
        return f"make up CAP={self.numero:02d}"


_UNIDADES = {"b": 1 / 2**20, "k": 1 / 1024, "m": 1, "g": 1024}


def _memoria_mb(valor) -> float:
    if isinstance(valor, (int, float)):
        return valor / 2**20
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([bkmg])?b?\s*", str(valor), re.I)
    if not m:
        return 0
    return float(m[1]) * _UNIDADES[(m[2] or "b").lower()]


def _memoria_compose(compose: Path) -> int | None:
    """Suma de mem_limit de los servicios: el consumo máximo estimado."""
    try:
        doc = YAML(typ="safe").load(compose.read_text(encoding="utf-8"))
        servicios = (doc or {}).get("services") or {}
        total = sum(_memoria_mb((s or {}).get("mem_limit") or 0) for s in servicios.values())
        return round(total) or None
    except Exception:
        return None


def lab(num: int, docker: dict[str, list[dict]] | None = None) -> Lab:
    carpetas = sorted(p for p in rutas.LABS.glob(f"{_cap(num)}*") if p.is_dir() and not p.name.startswith("."))
    if not carpetas:
        return Lab(num, None)
    c = carpetas[0]
    rel = lambda n: _seguro(c / n) if (c / n).exists() else None  # noqa: E731
    resultado = Lab(num, c, c.name, rel("README.md"), rel("desafio.md"), rel("docker-compose.yml"))
    resultado.configs = archivos.listar(c / "configs")
    resultado.configs += [a for a in (rel("verify.sh"),) if a]
    for dockerfile in sorted(c.glob("**/Dockerfile")):
        a = _seguro(dockerfile)
        if a:
            resultado.configs.append(a)
    v = c / "evidencias" / "verify-ultimo.json"
    if v.is_file():
        try:
            resultado.verify = json.loads(v.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            resultado.verify = {"codigo_salida": -1, "resumen": "verify-ultimo.json ilegible"}
    if resultado.compose:
        resultado.memoria_mb = _memoria_compose(resultado.compose.ruta)
    if docker is not None:
        resultado.contenedores = docker.get(f"cap-{num:02d}", [])
    return resultado


# --- Docker (solo lectura, argumentos fijos, sin shell) ---------------------------------

_FORMATO_PS = '{{.Label "com.docker.compose.project"}}\t{{.Names}}\t{{.State}}\t{{.Status}}\t{{.Image}}'
_docker_cache: tuple[float, dict] | None = None
_docker_lock = threading.Lock()


@dataclass
class EstadoDocker:
    disponible: bool
    error: str = ""
    proyectos: dict[str, list[dict]] = field(default_factory=dict)


def estado_docker(ttl: float = 5.0) -> EstadoDocker:
    """Contenedores de los proyectos cap-XX. Cachea unos segundos para no saturar Docker."""
    global _docker_cache
    with _docker_lock:
        if _docker_cache and time.monotonic() - _docker_cache[0] < ttl:
            return _docker_cache[1]
    resultado = _consultar_docker()
    with _docker_lock:
        _docker_cache = (time.monotonic(), resultado)
    return resultado


def _consultar_docker() -> EstadoDocker:
    docker = shutil.which("docker")
    if not docker:
        return EstadoDocker(False, "No se encontró el comando docker.")
    try:
        r = subprocess.run(
            [docker, "ps", "--all", "--filter", "label=com.docker.compose.project", "--format", _FORMATO_PS],
            capture_output=True, text=True, timeout=5, check=False, shell=False,
        )
    except (OSError, subprocess.TimeoutExpired) as e:
        return EstadoDocker(False, f"Docker no respondió ({type(e).__name__}).")
    if r.returncode != 0:
        return EstadoDocker(False, "Docker no está corriendo o no responde.")
    proyectos: dict[str, list[dict]] = {}
    for linea in r.stdout.splitlines():
        partes = linea.split("\t")
        if len(partes) != 5 or not re.fullmatch(r"cap-\d{2}", partes[0]):
            continue
        proyectos.setdefault(partes[0], []).append(
            {"nombre": partes[1], "estado": partes[2], "detalle": partes[3], "imagen": partes[4]})
    return EstadoDocker(True, "", proyectos)


# --- Cheat sheets -----------------------------------------------------------------------

_RE_CHEAT = re.compile(r"^(#{2,3})\s+.*(cheat ?sheet|comandos clave)", re.I)


def cheatsheet(num: int) -> str | None:
    """Sección "Cheat sheet" o "Comandos clave" de la teoría del capítulo, en Markdown."""
    t = teoria(num)
    if not t:
        return None
    lineas = t.leer().splitlines()
    for i, linea in enumerate(lineas):
        m = _RE_CHEAT.match(linea)
        if m:
            nivel = len(m[1])
            fin = next((j for j in range(i + 1, len(lineas))
                        if re.match(rf"^#{{1,{nivel}}}\s", lineas[j])), len(lineas))
            return "\n".join(lineas[i + 1:fin]).strip() or None
    return None


# --- Búsqueda global ----------------------------------------------------------------------

@dataclass
class Resultado:
    tipo: str
    titulo: str
    enlace: str
    fragmento: str  # HTML seguro


def _fragmento(texto: str, terminos: list[str], ancho: int = 90) -> str:
    """Trozo alrededor de la primera coincidencia, con <mark>. Se resalta sobre el texto crudo
    con una sola regex y se escapa cada pedazo por separado: nunca se reemplaza dentro de HTML."""
    bajo = texto.lower()
    pos = min((bajo.find(t) for t in terminos if bajo.find(t) >= 0), default=0)
    ini, fin = max(0, pos - ancho), min(len(texto), pos + ancho)
    trozo = " ".join(texto[ini:fin].split())
    patron = re.compile("|".join(re.escape(t) for t in sorted(set(terminos), key=len, reverse=True)), re.I)
    partes, ultimo = [], 0
    for m in patron.finditer(trozo):
        partes.append(html.escape(trozo[ultimo:m.start()]))
        partes.append(f"<mark>{html.escape(m[0])}</mark>")
        ultimo = m.end()
    partes.append(html.escape(trozo[ultimo:]))
    return ("…" if ini else "") + "".join(partes) + ("…" if fin < len(texto) else "")


BUSQUEDA_TAMANIO_MAX = 300_000
_busquedas = threading.BoundedSemaphore(2)   # una página ajena podría pedir /buscar en bucle
_textos: dict[Path, tuple[int, int, str | None]] = {}
_textos_lock = threading.Lock()


def _texto_para_buscar(a: Archivo) -> str | None:
    """Texto en minúsculas, cacheado por fecha y tamaño. None si no se puede mostrar."""
    try:
        st = a.ruta.stat()
    except OSError:
        return None
    with _textos_lock:
        guardado = _textos.get(a.ruta)
    if guardado and guardado[:2] == (st.st_mtime_ns, st.st_size):
        return guardado[2]
    texto = None
    if st.st_size <= BUSQUEDA_TAMANIO_MAX:
        try:
            texto = a.leer()
        except (NoPermitido, OSError):
            texto = None
    with _textos_lock:
        _textos[a.ruta] = (st.st_mtime_ns, st.st_size, texto)
    return texto


def buscar(consulta: str, limite: int = 60) -> list[Resultado]:
    terminos = [t for t in consulta.lower().split() if len(t) >= 2][:8]
    if not terminos:
        return []
    if not _busquedas.acquire(timeout=10):
        return []
    try:
        return _buscar(terminos, limite)
    finally:
        _busquedas.release()


def _buscar(terminos: list[str], limite: int) -> list[Resultado]:
    resultados: list[Resultado] = []

    fuentes = [
        ("Teoría", rutas.TEORIA), ("Lab", rutas.LABS), ("Evaluación", rutas.EVALUACIONES),
        ("Documentación", rutas.DOCS), ("Solución", rutas.SOLUCIONES),
    ]
    for tipo, carpeta in fuentes:
        for a in archivos.listar(carpeta):  # listar ya excluye secretos y soluciones bloqueadas
            if "/evidencias/" in f"/{a.relativa}":
                continue
            texto = _texto_para_buscar(a)
            if texto is None:
                continue
            bajo = texto.lower()
            if all(t in bajo for t in terminos):
                resultados.append(Resultado(tipo, a.relativa, f"/archivo/{a.relativa}", _fragmento(texto, terminos)))

    try:
        for o in datos.bibliografia().obras:
            texto = " ".join([o.titulo, " ".join(o.autores), o.por_que_leerlo, o.edicion_es])
            if all(t in texto.lower() for t in terminos):
                resultados.append(Resultado("Bibliografía", o.titulo, f"/bibliografia#obra-{o.id}",
                                            _fragmento(texto, terminos)))
    except datos.ErrorDatos:
        pass
    return resultados[:limite]
