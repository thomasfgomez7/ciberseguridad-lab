"""Web local del mentor: `make ui` -> http://127.0.0.1:8080

Solo lectura, con una excepción: el estado y las notas de lectura de la bibliografía.
"""
from __future__ import annotations

import logging
from datetime import date
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from markupsafe import Markup

from . import archivos, contenido, datos, graficos, markdown
from .archivos import NoPermitido
from .esquema import (CATEGORIAS, ESTADOS_LECTURA, FASES, FASES_CAP0, NOMBRES_FASE,
                      NOTAS_MAX, TIPOS_OBRA)
from .seguridad import CAMPO_CSRF, Proteccion, verificar_csrf

AQUI = Path(__file__).resolve().parent.parent
log = logging.getLogger("mentor.ui")

ESTADOS_CAP = {"pendiente": "Pendiente", "en_curso": "En curso", "aprobado": "Aprobado"}
ESTADOS_LAB = {
    "sin_crear": "Sin crear", "creado": "Creado", "en_ejecucion": "En ejecución",
    "verificado": "Verificado OK", "verificacion_fallida": "Verificación fallida",
}
ESTADOS_LECTURA_TXT = {"pendiente": "Pendiente", "leyendo": "Leyendo", "leido": "Leído"}
TIPOS_EVAL = {"diagnostico": "Diagnóstico", "teorica": "Evaluación teórica", "quiz": "Quiz",
              "repaso": "Repaso", "entrevista": "Entrevista", "desafio": "Desafío"}
SECCIONES = [("objetivos", "Objetivos"), ("teoria", "Teoría"), ("lab", "Lab"), ("desafio", "Desafío"),
             ("evaluaciones", "Evaluaciones"), ("cheatsheet", "Cheat sheet"),
             ("bibliografia", "Bibliografía"), ("solucion", "Solución")]


def crear_app(clientes_permitidos: set[str] | None = None) -> FastAPI:
    app = FastAPI(title="Mentor de ciberseguridad", docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(Proteccion, clientes_permitidos=clientes_permitidos)
    app.mount("/static", StaticFiles(directory=AQUI / "static"), name="static")

    plantillas = Jinja2Templates(directory=AQUI / "templates")
    plantillas.env.globals.update(
        md=lambda t: Markup(markdown.en_linea(t)),
        NOMBRES_FASE=NOMBRES_FASE, ESTADOS_CAP=ESTADOS_CAP, ESTADOS_LAB=ESTADOS_LAB,
        ESTADOS_LECTURA=ESTADOS_LECTURA_TXT, TIPOS_OBRA=TIPOS_OBRA, CATEGORIAS=CATEGORIAS,
        TIPOS_EVAL=TIPOS_EVAL, CAMPO_CSRF=CAMPO_CSRF, NOTAS_MAX=NOTAS_MAX,
    )

    def render(request: Request, plantilla: str, status: int = 200, **ctx) -> HTMLResponse:
        ctx.setdefault("activo", "")
        ctx["csrf"] = request.state.csrf
        return plantillas.TemplateResponse(request, plantilla, ctx, status_code=status)

    @app.exception_handler(datos.ErrorDatos)
    async def _error_datos(request: Request, exc: datos.ErrorDatos):
        return render(request, "error.html", 500, titulo="Datos inválidos", detalle=str(exc),
                      ayuda="Corré `make validar` para ver el problema y corregí el archivo.")

    def parcial(request: Request, objetivo: str) -> bool:
        """True si htmx pide solo el fragmento `objetivo`. En la restauración del historial
        (botón Atrás sin caché) htmx espera la página entera."""
        h = request.headers
        return (h.get("hx-request") == "true" and not h.get("hx-history-restore-request")
                and h.get("hx-target") == objetivo)

    def no_encontrado(request: Request, detalle: str = "No existe o no está disponible.") -> HTMLResponse:
        return render(request, "error.html", 404, titulo="No encontrado", detalle=detalle, ayuda="")

    # --- Helpers --------------------------------------------------------------------

    def resumen_capitulos():
        p = datos.progreso()
        caps = datos.capitulos_programa()
        modulos = []
        for m in datos.programa():
            filas = [(c, p.capitulo(c.numero)) for c in m.capitulos]
            aprobados = sum(1 for _, e in filas if e.estado == "aprobado")
            modulos.append({"modulo": m, "filas": filas, "aprobados": aprobados, "total": len(filas)})
        aprobados = sum(1 for n in caps if p.capitulo(n).estado == "aprobado")
        return p, caps, modulos, aprobados

    def puntos_grafico(p):
        return [(e.fecha, e.porcentaje, f"Cap. {n} · {TIPOS_EVAL[e.tipo]}")
                for n, c in p.capitulos.items() for e in c.evaluaciones
                if e.estado == "corregida" and e.porcentaje is not None]

    # --- Páginas -------------------------------------------------------------------------

    @app.get("/", response_class=HTMLResponse)
    def inicio(request: Request):
        p, caps, modulos, aprobados = resumen_capitulos()
        actual = caps.get(p.actual.capitulo)
        fases = FASES_CAP0 if p.actual.capitulo == 0 else FASES
        hechas = set(p.capitulo(p.actual.capitulo).fases_completadas)
        debiles = sorted((c for c in p.conceptos_debiles if c.estado == "en_repaso"),
                         key=lambda c: c.ultimo_repaso or c.detectado)
        obras = datos.bibliografia().por_id()
        leyendo = [(obras.get(l.id), l) for l in p.lecturas if l.estado == "leyendo"]
        return render(request, "inicio.html", activo="inicio", p=p, actual=actual,
                      fases=[(f, f in hechas, f == p.actual.fase) for f in fases],
                      modulos=modulos, aprobados=aprobados, total=len(caps),
                      grafico=Markup(graficos.puntajes_svg(puntos_grafico(p))),
                      debiles=debiles, leyendo=leyendo)

    @app.get("/programa", response_class=HTMLResponse)
    def programa(request: Request):
        p, _, modulos, aprobados = resumen_capitulos()
        estado = contenido.estado_docker()
        labs = {c.numero: contenido.lab(c.numero, estado.proyectos if estado.disponible else None)
                for m in modulos for c, _ in m["filas"]}
        return render(request, "programa.html", activo="programa", p=p, modulos=modulos,
                      aprobados=aprobados, labs=labs)

    @app.get("/capitulo/{num}", response_class=HTMLResponse)
    def capitulo(request: Request, num: int, seccion: str = "objetivos"):
        caps = datos.capitulos_programa()
        if num not in caps:
            return no_encontrado(request, f"No existe el capítulo {num}.")
        if seccion not in dict(SECCIONES):
            seccion = "objetivos"
        ctx = contexto_seccion(num, seccion)
        ctx.update(cap=caps[num], num=num, seccion=seccion, secciones=SECCIONES, activo="programa")
        # HTMX pide solo el panel de la pestaña; sin JS se devuelve la página entera.
        plantilla = "_seccion.html" if parcial(request, "panel") else "capitulo.html"
        return render(request, plantilla, **ctx)

    def contexto_seccion(num: int, seccion: str) -> dict:
        p = datos.progreso()
        estado_cap = p.capitulo(num)
        ctx: dict = {"p": p, "ecap": estado_cap}
        if seccion == "objetivos":
            fases = FASES_CAP0 if num == 0 else FASES
            ctx["fases"] = [(f, f in estado_cap.fases_completadas) for f in fases]
        elif seccion == "teoria":
            t = contenido.teoria(num)
            ctx["doc"] = markdown.renderizar_archivo(t.ruta) if t else None
            ctx["archivo"] = t
        elif seccion in ("lab", "desafio"):
            estado = contenido.estado_docker()
            lab = contenido.lab(num, estado.proyectos if estado.disponible else None)
            ctx.update(lab=lab, docker=estado)
            if seccion == "lab":
                ctx["readme"] = markdown.renderizar_archivo(lab.readme.ruta) if lab.readme else None
                ctx["fuentes"] = [(a, _fuente(a)) for a in ([lab.compose] if lab.compose else []) + lab.configs]
            else:
                ctx["doc"] = markdown.renderizar_archivo(lab.desafio.ruta) if lab.desafio else None
        elif seccion == "evaluaciones":
            ctx["intentos"] = sorted(estado_cap.evaluaciones, key=lambda e: e.fecha, reverse=True)
            ctx["archivos"] = contenido.evaluaciones_archivos(num)
        elif seccion == "cheatsheet":
            texto = contenido.cheatsheet(num)
            ctx["doc"] = markdown.renderizar(texto) if texto else None
        elif seccion == "bibliografia":
            obras = [o for o in datos.bibliografia().obras if num in o.capitulos]
            ctx["historicas"] = [o for o in obras if o.historica]
            ctx["tecnicas"] = [o for o in obras if not o.historica]
        elif seccion == "solucion":
            ctx["soluciones"] = contenido.soluciones(num) if estado_cap.solucion_desbloqueada else []
        return ctx

    @app.get("/laboratorios", response_class=HTMLResponse)
    def laboratorios(request: Request):
        p = datos.progreso()
        caps = datos.capitulos_programa()
        estado = contenido.estado_docker()
        labs = [(caps[n], contenido.lab(n, estado.proyectos if estado.disponible else None), p.capitulo(n))
                for n in sorted(caps)]
        otros = {k: v for k, v in estado.proyectos.items() if int(k[4:]) not in caps}
        return render(request, "laboratorios.html", activo="laboratorios", labs=labs, docker=estado, otros=otros)

    @app.get("/evaluaciones", response_class=HTMLResponse)
    def evaluaciones(request: Request, capitulo: str = ""):
        p = datos.progreso()
        caps = datos.capitulos_programa()
        filtro = int(capitulo) if _numero(capitulo) and int(capitulo) in caps else None
        intentos = sorted(((n, e) for n, c in p.capitulos.items() for e in c.evaluaciones
                           if filtro is None or n == filtro), key=lambda t: t[1].fecha, reverse=True)
        archivos_eval = archivos.listar(datos.rutas.EVALUACIONES, "*.md")
        if filtro is not None:
            archivos_eval = [a for a in archivos_eval if Path(a.relativa).name.startswith(f"cap-{filtro:02d}-")]
        puntos = [pt for pt in puntos_grafico(p) if filtro is None or pt[2].startswith(f"Cap. {filtro} ")]
        return render(request, "evaluaciones.html", activo="evaluaciones", intentos=intentos, caps=caps,
                      filtro=filtro, archivos=archivos_eval, grafico=Markup(graficos.puntajes_svg(puntos)))

    def filtrar_obras(categoria: str, capitulo: str, tipo: str, estado: str, q: str):
        p = datos.progreso()
        lecturas = {l.id: l for l in p.lecturas}
        obras = []
        for o in datos.bibliografia().obras:
            est = lecturas[o.id].estado if o.id in lecturas else "pendiente"
            if categoria and o.categoria != categoria:
                continue
            if _numero(capitulo) and int(capitulo) not in o.capitulos:
                continue
            if tipo and o.tipo != tipo:
                continue
            if estado and est != estado:
                continue
            if q and q.lower() not in f"{o.titulo} {' '.join(o.autores)} {o.edicion_es}".lower():
                continue
            obras.append((o, lecturas.get(o.id)))
        return obras

    @app.get("/bibliografia", response_class=HTMLResponse)
    def bibliografia(request: Request, categoria: str = "", capitulo: str = "", tipo: str = "",
                     estado: str = "", q: str = ""):
        filtros = {"categoria": categoria if categoria in CATEGORIAS else "",
                   "capitulo": capitulo if _numero(capitulo) else "",
                   "tipo": tipo if tipo in TIPOS_OBRA else "",
                   "estado": estado if estado in ESTADOS_LECTURA else "",
                   "q": q[:100]}
        obras = filtrar_obras(**filtros)
        plantilla = "_obras.html" if parcial(request, "obras") else "bibliografia.html"
        return render(request, plantilla, activo="bibliografia", obras=obras, filtros=filtros,
                      caps=datos.capitulos_programa())

    @app.post("/bibliografia/{id_obra}", response_class=HTMLResponse)
    def guardar_lectura(request: Request, id_obra: str, estado: str = Form(...), notas: str = Form(""),
                        csrf: str = Form("", alias=CAMPO_CSRF)):
        motivo = verificar_csrf(request, csrf)
        if motivo:
            log.warning("POST rechazado: %s", motivo)
            return Response("Petición rechazada: " + motivo, status_code=403, media_type="text/plain")
        obra = datos.bibliografia().por_id().get(id_obra)
        if obra is None:
            return Response("No existe esa obra.", status_code=404, media_type="text/plain")
        try:
            datos.guardar_lectura(id_obra, estado, notas)
        except datos.ErrorDatos as e:
            return Response(str(e), status_code=422, media_type="text/plain")
        lectura = datos.progreso().lectura(id_obra)
        if request.headers.get("hx-request") == "true":
            return render(request, "_obra.html", o=obra, l=lectura, guardado=True)
        return Response(status_code=303, headers={"location": f"/bibliografia#obra-{id_obra}"})

    @app.get("/cheatsheets", response_class=HTMLResponse)
    def cheatsheets(request: Request, q: str = ""):
        p = datos.progreso()
        caps = datos.capitulos_programa()
        q = q[:100]
        bloques = []
        for n in sorted(caps):
            if p.capitulo(n).estado != "aprobado":
                continue
            texto = contenido.cheatsheet(n)
            if not texto:
                continue
            if q:
                lineas = [l for l in texto.splitlines() if q.lower() in l.lower()]
                if not lineas:
                    continue
                texto = "```\n" + "\n".join(lineas) + "\n```"
            bloques.append((caps[n], markdown.renderizar(texto)))
        aprobados = [n for n in caps if p.capitulo(n).estado == "aprobado"]
        plantilla = "_cheats.html" if parcial(request, "cheats") else "cheatsheets.html"
        return render(request, plantilla, activo="cheatsheets", bloques=bloques, q=q, aprobados=aprobados)

    @app.get("/temas", response_class=HTMLResponse)
    def temas(request: Request):
        p = datos.progreso()
        return render(request, "temas.html", activo="temas", temas=sorted(p.temas_consultados,
                      key=lambda t: t.fecha, reverse=True), caps=datos.capitulos_programa())

    @app.get("/buscar", response_class=HTMLResponse)
    def buscar(request: Request, q: str = ""):
        q = q[:100]
        resultados = contenido.buscar(q) if q.strip() else []
        plantilla = "_resultados.html" if parcial(request, "resultados") else "buscar.html"
        return render(request, plantilla, activo="buscar", q=q, resultados=resultados)

    @app.get("/archivo/{relativa:path}", response_class=HTMLResponse)
    def ver_archivo(request: Request, relativa: str):
        try:
            a = archivos.resolver(relativa)
            if not a.es_texto:
                raise NoPermitido("no es un archivo de texto")
            texto = a.leer()
        except NoPermitido as e:
            log.info("Archivo no servido (%s): %r", e, relativa)
            return no_encontrado(request)
        if a.es_markdown:
            doc = markdown.renderizar_archivo(a.ruta)
            return render(request, "archivo.html", a=a, doc=doc, codigo=None)
        return render(request, "archivo.html", a=a, doc=None,
                      codigo=Markup(markdown.resaltar(texto, _lenguaje(a.ruta))))

    return app


def _numero(valor: str) -> bool:
    # str.isdigit() acepta "²" y otros dígitos Unicode que int() rechaza.
    return valor.isascii() and valor.isdigit() and len(valor) <= 3


def _fuente(a) -> Markup:
    try:
        return Markup(markdown.resaltar(a.leer(), _lenguaje(a.ruta)))
    except NoPermitido as e:
        return Markup('<p class="vacio">No se muestra: {}.</p>').format(str(e))


def _lenguaje(ruta: Path) -> str:
    if ruta.name == "Dockerfile":
        return "docker"
    if ruta.name == "Makefile":
        return "make"
    return {".yml": "yaml", ".yaml": "yaml", ".sh": "bash", ".py": "python", ".conf": "nginx",
            ".nft": "text", ".json": "json", ".toml": "toml", ".ini": "ini", ".tf": "terraform",
            ".sql": "sql", ".rego": "text", ".md": "markdown"}.get(ruta.suffix.lower(), "")


app = crear_app()
