"""Markdown -> HTML seguro.

1. markdown-it-py renderiza (CommonMark + tablas + tachado), sin HTML crudo.
2. Pygments resalta los bloques de código en el servidor; los bloques `mermaid` quedan como
   <pre class="mermaid"> para que los dibuje el navegador.
3. nh3 sanitiza el resultado con una lista blanca de etiquetas y atributos.

El paso 3 se aplica aunque el paso 1 ya escape el HTML: defensa en profundidad, por si un
plugin o un cambio de configuración vuelve a habilitarlo.
"""
from __future__ import annotations

import html
import posixpath
import re
import threading
from dataclasses import dataclass, field
from pathlib import Path

import nh3
from markdown_it import MarkdownIt
from mdit_py_plugins.anchors import anchors_plugin
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import TextLexer, get_lexer_by_name
from pygments.util import ClassNotFound

from . import rutas

# nowrap: Pygments devuelve solo los <span>; el <pre> lo arma resaltar(). markdown-it usa
# tal cual el HTML que empieza con "<pre" y envuelve cualquier otro en <pre><code>.
_FORMATTER = HtmlFormatter(nowrap=True)


def resaltar(codigo: str, lenguaje: str = "") -> str:
    """HTML resaltado por Pygments. Lenguajes desconocidos: texto plano."""
    try:
        lexer = get_lexer_by_name(lenguaje.strip().lower()) if lenguaje.strip() else TextLexer()
    except ClassNotFound:
        lexer = TextLexer()
    return f'<pre class="highlight"><code>{highlight(codigo, lexer, _FORMATTER)}</code></pre>'


def _resaltar_fence(codigo: str, lenguaje: str, _attrs) -> str:
    if lenguaje.strip().lower() == "mermaid":
        return f'<pre class="mermaid">{html.escape(codigo)}</pre>'
    return resaltar(codigo, lenguaje)


def _slug(texto: str) -> str:
    texto = re.sub(r"[^\w\s-]", "", texto.lower(), flags=re.UNICODE).strip()
    return re.sub(r"[\s_]+", "-", texto) or "seccion"


def _nuevo_md() -> MarkdownIt:
    md = MarkdownIt("commonmark", {"html": False, "linkify": False, "typographer": False,
                                    "highlight": _resaltar_fence})
    md.enable(["table", "strikethrough"])
    anchors_plugin(md, min_level=2, max_level=3, slug_func=_slug, permalink=False)
    return md


_local = threading.local()


def _md() -> MarkdownIt:
    # MarkdownIt no garantiza ser thread-safe: una instancia por hilo.
    if not hasattr(_local, "md"):
        _local.md = _nuevo_md()
    return _local.md


# --- Sanitización -------------------------------------------------------------------

_ETIQUETAS = {
    "a", "abbr", "b", "blockquote", "br", "code", "del", "div", "em", "h1", "h2", "h3", "h4",
    "h5", "h6", "hr", "i", "img", "kbd", "li", "mark", "ol", "p", "pre", "s", "span", "strong",
    "sub", "sup", "table", "tbody", "td", "th", "thead", "tr", "ul",
}
_ATRIBUTOS = {
    "a": {"href", "title"},
    "img": {"src", "alt", "title"},
    "code": {"class"}, "pre": {"class"}, "span": {"class"}, "div": {"class"},
    "h1": {"id"}, "h2": {"id"}, "h3": {"id"}, "h4": {"id"},
    "ol": {"start"},
}


def sanitizar(html_crudo: str) -> str:
    return nh3.clean(
        html_crudo,
        tags=_ETIQUETAS,
        attributes=_ATRIBUTOS,
        url_schemes={"http", "https", "mailto"},
        link_rel="noopener noreferrer",
        strip_comments=True,
    )


# --- Enlaces relativos --------------------------------------------------------------

_EXTERNO = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|//|#)", re.I)


def _reescribir_enlaces(tokens, base: str) -> None:
    """Convierte enlaces relativos del documento en rutas /archivo/... de la web.

    `base` es el directorio del documento, relativo a la raíz del repo. La validación de la
    ruta se hace al servir el archivo, no acá.
    """
    for tok in tokens:
        if tok.children:
            _reescribir_enlaces(tok.children, base)
        for attr in ("href", "src"):
            valor = tok.attrGet(attr) if tok.attrs else None
            if not valor or _EXTERNO.match(valor):
                continue
            ruta, _, ancla = valor.partition("#")
            if not ruta:
                continue
            normal = posixpath.normpath(posixpath.join(base, ruta)) if not ruta.startswith("/") \
                else posixpath.normpath(ruta.lstrip("/"))
            if normal.startswith("..") or normal == ".":
                tok.attrSet(attr, "#")
                continue
            tok.attrSet(attr, f"/archivo/{normal}" + (f"#{ancla}" if ancla else ""))


@dataclass
class Documento:
    html: str
    toc: list[tuple[int, str, str]] = field(default_factory=list)  # (nivel, id, texto)
    titulo: str = ""


def renderizar(texto: str, base: str = "") -> Documento:
    md = _md()
    tokens = md.parse(texto)
    _reescribir_enlaces(tokens, base)
    toc, titulo = [], ""
    for i, tok in enumerate(tokens):
        if tok.type == "heading_open":
            contenido = tokens[i + 1].content if i + 1 < len(tokens) else ""
            nivel = int(tok.tag[1])
            if nivel == 1 and not titulo:
                titulo = contenido
            elif nivel in (2, 3) and tok.attrGet("id"):
                toc.append((nivel, tok.attrGet("id"), contenido))
    cuerpo = md.renderer.render(tokens, md.options, {})
    return Documento(sanitizar(cuerpo), toc, titulo)


def en_linea(texto: str) -> str:
    """Markdown de una línea (detalles, próximos pasos) a HTML seguro, sin <p>.

    Los textos vienen de progreso.yaml, en la raíz: sus enlaces relativos parten de ahí.
    """
    md = _md()
    tokens = md.parseInline(" ".join((texto or "").split()))
    _reescribir_enlaces(tokens, "")
    return sanitizar(md.renderer.render(tokens, md.options, {}))


_cache: dict[Path, tuple[int, Documento]] = {}
_cache_lock = threading.Lock()


def renderizar_archivo(ruta: Path) -> Documento:
    """Renderiza un .md del repo, con caché por fecha de modificación."""
    mtime = ruta.stat().st_mtime_ns
    with _cache_lock:
        guardado = _cache.get(ruta)
        if guardado and guardado[0] == mtime:
            return guardado[1]
    base = posixpath.dirname(ruta.relative_to(rutas.RAIZ).as_posix())
    doc = renderizar(ruta.read_text(encoding="utf-8", errors="replace"), base)
    with _cache_lock:
        _cache[ruta] = (mtime, doc)
    return doc
