"""Acceso de solo lectura a los archivos del repo, con validación de rutas.

Reglas (ver tests/test_archivos.py):
  - solo se sirven archivos dentro de las carpetas permitidas, después de resolver
    symlinks y "..": nada de path traversal;
  - nunca archivos ocultos ni secretos (.env, claves privadas), aunque estén en un lab;
  - soluciones/cap-XX-*.md solo si progreso.yaml marca el capítulo como desbloqueado;
  - solo texto y hasta un tamaño máximo.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from . import datos, rutas

CARPETAS_PERMITIDAS = ("teoria", "labs", "evaluaciones", "docs", "soluciones")
ARCHIVOS_RAIZ_PERMITIDOS = ("README.md", "PROGRESO.md")
TAMANIO_MAX = 1_000_000

# Patrones de la sección de secretos de .gitignore, ampliados: el nombre es la primera
# barrera; la segunda es el contenido (_CONTENIDO_SECRETO), para claves dentro de un .conf.
_SECRETOS = re.compile(
    r"^(\.?env(\..*)?|.*\.env|.*\.(key|pem|p12|pfx|jks|keystore|privatekey|kdbx|secrets?|token|tfstate(\.backup)?)"
    r"|id_(rsa|ed25519|ecdsa|dsa).*|privatekey|.*[-_.](private-?key|key)(\.\w+)?|credentials(\..*)?"
    r"|secrets?(\..*)?|\.?htpasswd|\.?netrc|\.?pgpass)$",
    re.I,
)
_CONTENIDO_SECRETO = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----"           # PEM y OpenSSH
    r"|^\s*(PrivateKey|PresharedKey)\s*=\s*\S"          # WireGuard
    r'|"private_key"\s*:',                              # cuentas de servicio de GCP
    re.M,
)
_SOLUCION = re.compile(r"^cap-([0-9]{2})-[a-z0-9-]+\.md$")
EXTENSIONES_TEXTO = {
    ".md", ".txt", ".yml", ".yaml", ".json", ".conf", ".cfg", ".ini", ".toml", ".sh", ".py",
    ".nft", ".rules", ".j2", ".tf", ".rego", ".sql", ".csv", ".log", ".xml", ".html", ".css",
    ".js", ".lua", ".zone", ".service", "",
}
NOMBRES_TEXTO = {"Dockerfile", "Makefile", "Caddyfile", "Corefile"}


class NoPermitido(Exception):
    """La ruta no se puede servir. El mensaje es para el log, no para el usuario."""


@dataclass
class Archivo:
    ruta: Path        # absoluta y resuelta
    relativa: str     # relativa a la raíz, con "/"

    @property
    def es_markdown(self) -> bool:
        return self.ruta.suffix.lower() == ".md"

    @property
    def es_texto(self) -> bool:
        return self.ruta.suffix.lower() in EXTENSIONES_TEXTO or self.ruta.name in NOMBRES_TEXTO

    def leer(self) -> str:
        if self.ruta.stat().st_size > TAMANIO_MAX:
            raise NoPermitido("archivo demasiado grande")
        datos_crudos = self.ruta.read_bytes()
        if b"\x00" in datos_crudos[:8192]:
            raise NoPermitido("archivo binario")
        texto = datos_crudos.decode("utf-8", errors="replace")
        if _CONTENIDO_SECRETO.search(texto):
            raise NoPermitido("contiene una clave privada")
        return texto


def es_secreto(nombre: str) -> bool:
    if nombre.endswith(".pub"):
        return False
    return bool(_SECRETOS.match(nombre))


def solucion_desbloqueada(nombre: str) -> bool:
    m = _SOLUCION.match(nombre)
    if not m:
        return False
    try:
        return datos.progreso().capitulo(int(m[1])).solucion_desbloqueada
    except datos.ErrorDatos:
        return False  # ante la duda, bloqueado


def resolver(relativa: str) -> Archivo:
    """Valida una ruta relativa a la raíz del repo y devuelve el archivo, o NoPermitido."""
    if not relativa or "\x00" in relativa or "\\" in relativa:
        raise NoPermitido("ruta vacía o con caracteres inválidos")
    partes = PurePosixPath(relativa).parts
    if relativa.startswith("/") or any(p in ("..", ".") or p.startswith(".") for p in partes):
        raise NoPermitido("ruta absoluta, con '..' o con componentes ocultos")

    raiz = rutas.RAIZ
    candidata = (raiz / relativa).resolve()  # resuelve symlinks
    if not candidata.is_relative_to(raiz):
        raise NoPermitido("fuera del repo")
    rel = candidata.relative_to(raiz)
    if len(rel.parts) == 1:
        if rel.parts[0] not in ARCHIVOS_RAIZ_PERMITIDOS:
            raise NoPermitido("archivo de la raíz no permitido")
    elif rel.parts[0] not in CARPETAS_PERMITIDAS:
        raise NoPermitido("carpeta no permitida")
    # El symlink podría apuntar a otra carpeta del repo: se revisa el destino real.
    if any(p.startswith(".") for p in rel.parts):
        raise NoPermitido("componente oculto")
    if any(es_secreto(p) for p in rel.parts):
        raise NoPermitido("posible secreto")
    if rel.parts[0] == "soluciones" and not (len(rel.parts) == 2 and solucion_desbloqueada(rel.parts[1])):
        raise NoPermitido("solución bloqueada")
    if not candidata.is_file():
        raise NoPermitido("no existe o no es un archivo")
    return Archivo(candidata, rel.as_posix())


def listar(carpeta: Path, patron: str = "*") -> list[Archivo]:
    """Archivos de texto servibles de una carpeta permitida (recursivo), ordenados.

    El contenido se revisa recién al leer (Archivo.leer): quien muestre un archivo de la
    lista tiene que manejar NoPermitido.
    """
    salida = []
    if not carpeta.is_dir():
        return salida
    for p in sorted(carpeta.rglob(patron)):
        if not p.is_file():
            continue
        try:
            a = resolver(p.relative_to(rutas.RAIZ).as_posix())
        except (NoPermitido, ValueError):
            continue
        if a.es_texto:
            salida.append(a)
    return salida
