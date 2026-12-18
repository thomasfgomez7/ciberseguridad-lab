#!/usr/bin/env python3
"""Genera PROGRESO.md (vista legible) a partir de progreso.yaml (fuente de verdad).

Uso: make progreso-md   (o ui/.venv/bin/python scripts/generar-progreso-md.py [--check])
  --check  no escribe: sale con 1 si PROGRESO.md no coincide con lo que se generaría.
"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ui"))

try:
    from app import datos, rutas  # noqa: E402
    from app.esquema import NOMBRES_FASE  # noqa: E402
except ImportError as e:
    sys.exit(f"❌ Faltan dependencias ({e.name}). Usá `make progreso-md`, que prepara ui/.venv.")

ESTADO_COMPONENTE = {"ok": "✅", "pendiente": "⏳", "error": "❌"}
ESTADO_LAB = {"sin_crear": "sin crear", "creado": "creado", "verificado": "✅ OK",
              "verificacion_fallida": "❌ falla"}
ESTADO_DESAFIO = {"pendiente": "pendiente", "en_curso": "en curso", "resuelto": "✅ resuelto",
                  "resuelto_con_solucion": "visto con solución"}
TIPO_EVAL = {"diagnostico": "Diagnóstico", "teorica": "Evaluación teórica", "quiz": "Quiz",
             "repaso": "Repaso", "entrevista": "Entrevista", "desafio": "Desafío"}


def celda(texto) -> str:
    """Texto seguro para una celda de tabla Markdown."""
    return " ".join(str(texto or "").split()).replace("|", "\\|")


def fecha(d) -> str:
    return d.isoformat() if d else "—"


def generar() -> str:
    p = datos.progreso()
    caps = datos.capitulos_programa()
    obras = {}
    try:
        obras = datos.bibliografia().por_id()
    except datos.ErrorDatos:
        pass
    titulo = caps.get(p.actual.capitulo)
    o = []
    w = o.append

    w("# Progreso")
    w("")
    w("<!-- Archivo generado desde progreso.yaml con scripts/generar-progreso-md.py: no lo edites a mano. -->")
    w("")
    w("## Capítulo y fase actual")
    w("")
    w(f"- **Capítulo:** {p.actual.capitulo}. {titulo.titulo if titulo else ''}".rstrip())
    fase = NOMBRES_FASE[p.actual.fase].lower()
    w(f"- **Fase:** {fase}" + (f", {p.actual.detalle}" if p.actual.detalle else ""))
    if p.sesiones:
        s = p.sesiones[-1]
        continuada = f", continuada el {s.fin}" if s.fin and s.fin != s.inicio else ""
        w(f"- **Última sesión:** {s.inicio}{continuada}")
    w("")

    w("## Notas de evaluaciones")
    w("")
    w("| Fecha | Capítulo | Evaluación | Nota | Resultado |")
    w("|---|---|---|---|---|")
    filas = sorted(((e.fecha, num, e) for num, c in p.capitulos.items() for e in c.evaluaciones),
                   key=lambda t: (t[0], t[1]))
    for f, num, e in filas:
        enlace = f"[{TIPO_EVAL[e.tipo]}]({e.archivo})" if e.archivo else TIPO_EVAL[e.tipo]
        if e.estado == "en_curso":
            nota, resultado = "—", "en curso"
        else:
            nota = f"{e.puntaje:g}/{e.total:g} ({e.porcentaje:g} %)"
            resultado = {True: "✅ aprobada", False: "❌ no aprobada", None: "sin nota de corte"}[e.aprobada]
        w(f"| {f} | {num} | {enlace} | {nota} | {resultado} |")
    w("")

    w("## Conceptos débiles")
    w("")
    w("Para el repaso espaciado.")
    w("")
    w("| Concepto | Capítulo | Detectado | Último repaso | Estado |")
    w("|---|---|---|---|---|")
    for c in p.conceptos_debiles:
        estado = "superado" if c.estado == "superado" else "en repaso"
        w(f"| {celda(c.concepto)} | {c.capitulo} | {c.detectado} | {fecha(c.ultimo_repaso)} | {estado} |")
    w("")

    w("## Labs completados")
    w("")
    w("| Lab | Fecha | `verify.sh` | Desafío |")
    w("|---|---|---|---|")
    for num, c in sorted(p.capitulos.items()):
        if c.lab.estado == "sin_crear":
            continue
        nombre = f"Cap. {num}" + (f". {caps[num].titulo}" if num in caps else "")
        w(f"| {celda(nombre)} | {fecha(c.lab.fecha_verificacion)} | {ESTADO_LAB[c.lab.estado]} "
          f"| {ESTADO_DESAFIO[c.desafio.estado]} |")
    w("")

    w("## Próximos pasos")
    w("")
    for i, paso in enumerate(p.proximos_pasos, 1):
        w(f"{i}. {' '.join(paso.split())}")
    w("")

    if p.lecturas:
        w("## Lecturas")
        w("")
        w("| Obra | Estado | Actualizado | Notas |")
        w("|---|---|---|---|")
        for l in p.lecturas:
            obra = obras.get(l.id)
            nombre = f"*{obra.titulo}*" if obra else l.id
            estado = {"pendiente": "pendiente", "leyendo": "leyendo", "leido": "leído"}[l.estado]
            w(f"| {celda(nombre)} | {estado} | {fecha(l.actualizado)} | {celda(l.notas)} |")
        w("")

    w("## Entorno verificado")
    w("")
    encabezado = f"Comprobado el {fecha(p.entorno.verificado)}."
    w(encabezado + (f" {p.entorno.notas}" if p.entorno.notas else ""))
    w("")
    w("| Componente | Estado |")
    w("|---|---|")
    for c in p.entorno.componentes:
        estado = ESTADO_COMPONENTE[c.estado] + (f" {c.nota}" if c.nota else "")
        w(f"| {celda(c.componente)} | {celda(estado)} |")
    w("")

    w("## Repositorio")
    w("")
    w("| Fecha | Cambio |")
    w("|---|---|")
    for c in p.repositorio:
        w(f"| {c.fecha} | {celda(c.cambio)} |")
    w("")

    w("## Registro de sesiones")
    w("")
    w("| Fecha | Qué se hizo |")
    w("|---|---|")
    for s in p.sesiones:
        rango = f"{s.inicio} a {s.fin}" if s.fin and s.fin != s.inicio else str(s.inicio)
        w(f"| {rango} | Sesión {s.numero}: {celda(s.resumen)} |")
    w("")

    w("## Temas consultados")
    w("")
    w("Preguntas fuera del programa.")
    w("")
    w("| Fecha | Tema | Capítulo relacionado |")
    w("|---|---|---|")
    for t in p.temas_consultados:
        cap = "—" if t.capitulo_relacionado is None else t.capitulo_relacionado
        w(f"| {t.fecha} | {celda(t.tema)} | {cap} |")
    return "\n".join(o) + "\n"


def main() -> int:
    try:
        texto = generar()
    except datos.ErrorDatos as e:
        print(f"❌ {e}", file=sys.stderr)
        return 1
    if "--check" in sys.argv[1:]:
        actual = rutas.PROGRESO_MD.read_text(encoding="utf-8") if rutas.PROGRESO_MD.exists() else ""
        if actual != texto:
            print("❌ PROGRESO.md no está al día con progreso.yaml: corré `make progreso-md`.")
            return 1
        print("✅ PROGRESO.md está al día con progreso.yaml")
        return 0
    rutas.PROGRESO_MD.write_text(texto, encoding="utf-8")
    print("✅ PROGRESO.md regenerado desde progreso.yaml")
    return 0


if __name__ == "__main__":
    sys.exit(main())
