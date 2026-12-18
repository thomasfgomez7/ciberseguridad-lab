"""Gráfico SVG de puntajes en el tiempo, generado en el servidor (sin librerías de JS)."""
from __future__ import annotations

import html
from datetime import date

ANCHO, ALTO = 640, 220
M_IZQ, M_DER, M_SUP, M_INF = 40, 16, 14, 30


def puntajes_svg(puntos: list[tuple[date, float, str]]) -> str:
    """puntos: (fecha, porcentaje 0-100, etiqueta). Devuelve un <svg> o "" si no hay datos."""
    if not puntos:
        return ""
    puntos = sorted(puntos, key=lambda p: p[0])
    w, h = ANCHO - M_IZQ - M_DER, ALTO - M_SUP - M_INF
    n = len(puntos)
    x = lambda i: M_IZQ + (w * i / (n - 1) if n > 1 else w / 2)  # noqa: E731
    y = lambda v: M_SUP + h * (1 - max(0.0, min(100.0, v)) / 100)  # noqa: E731

    partes = [f'<svg class="grafico" viewBox="0 0 {ANCHO} {ALTO}" role="img" '
              f'aria-label="Puntajes de las evaluaciones en el tiempo" xmlns="http://www.w3.org/2000/svg">']
    for v in (0, 50, 80, 100):
        clase = "umbral" if v == 80 else "guia"
        partes.append(f'<line class="{clase}" x1="{M_IZQ}" x2="{ANCHO - M_DER}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>')
        partes.append(f'<text class="eje" x="{M_IZQ - 6}" y="{y(v) + 4:.1f}" text-anchor="end">{v}</text>')
    if n > 1:
        trazo = " ".join(f"{x(i):.1f},{y(p[1]):.1f}" for i, p in enumerate(puntos))
        partes.append(f'<polyline class="serie" points="{trazo}"/>')
    for i, (f, v, etiqueta) in enumerate(puntos):
        clase = "punto ok" if v >= 80 else "punto"
        titulo = html.escape(f"{f.isoformat()} · {etiqueta} · {v:g} %")
        partes.append(f'<circle class="{clase}" cx="{x(i):.1f}" cy="{y(v):.1f}" r="5"><title>{titulo}</title></circle>')
    for i in sorted({0, n - 1}):
        partes.append(f'<text class="eje" x="{x(i):.1f}" y="{ALTO - 8}" text-anchor="middle">'
                      f'{puntos[i][0].strftime("%d/%m")}</text>')
    partes.append("</svg>")
    return "".join(partes)
