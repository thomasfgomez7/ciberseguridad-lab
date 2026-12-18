"""Humo: todas las páginas responden con el progreso de prueba, enteras y como fragmento."""
import pytest

PAGINAS = ["/", "/programa", "/laboratorios", "/evaluaciones", "/evaluaciones?capitulo=0",
           "/evaluaciones?capitulo=x", "/bibliografia", "/bibliografia?categoria=redes&capitulo=2&tipo=libro&estado=pendiente&q=tcp",
           "/bibliografia?categoria=<script>", "/cheatsheets", "/cheatsheets?q=nft", "/temas",
           "/buscar", "/buscar?q=arp", "/buscar?q=" + "a" * 500]
PAGINAS += [f"/capitulo/{n}?seccion={s}" for n in (0, 1, 24)
            for s in ("objetivos", "teoria", "lab", "desafio", "evaluaciones", "cheatsheet", "bibliografia", "solucion", "inventada")]


@pytest.mark.parametrize("url", PAGINAS)
def test_pagina(cliente, url):
    r = cliente.get(url)
    assert r.status_code == 200, r.text[:500]
    assert "<script>" not in r.text.replace('<script src="/static/', "")


@pytest.mark.parametrize("url, objetivo, marca", [
    ("/capitulo/1?seccion=teoria", "panel", 'class="pestanias"'),
    ("/bibliografia?capitulo=1", "obras", 'class="obras"'),
    ("/buscar?q=arp", "resultados", "resultado(s)"),
    ("/cheatsheets?q=x", "cheats", ""),
])
def test_fragmentos_htmx(cliente, url, objetivo, marca):
    r = cliente.get(url, headers={"HX-Request": "true", "HX-Target": objetivo})
    assert r.status_code == 200 and "<html" not in r.text and marca in r.text
    # Restaurar historial pide la página entera.
    r = cliente.get(url, headers={"HX-Request": "true", "HX-Target": objetivo, "HX-History-Restore-Request": "true"})
    assert "<html" in r.text


def test_capitulo_inexistente(cliente):
    assert cliente.get("/capitulo/99").status_code == 404
    assert cliente.get("/capitulo/abc").status_code == 422


def test_inicio_muestra_estado_actual(cliente):
    html = cliente.get("/").text
    assert "Cap. 0." in html and "Examen diagnóstico" in html


def test_estaticos_versionados(cliente):
    assert cliente.get("/static/vendor/htmx-2.0.11.min.js").status_code == 200
    assert cliente.get("/static/vendor/mermaid-12.4.1.min.js").status_code == 200
    assert cliente.get("/static/css/app.css").status_code == 200


@pytest.mark.parametrize("valor", ["²", "١", "9" * 5000, "-1", " 1"])
def test_capitulo_en_filtros_no_rompe(cliente, valor):
    assert cliente.get("/evaluaciones", params={"capitulo": valor}).status_code == 200
    assert cliente.get("/bibliografia", params={"capitulo": valor}).status_code == 200


@pytest.mark.parametrize("q", ["foo ar", "lt amp", "mark ar", "<b> b"])
def test_resaltado_de_busqueda_bien_formado(cliente, q):
    import re
    html = cliente.get("/buscar", params={"q": q, }, headers={"HX-Request": "true", "HX-Target": "resultados"}).text
    for frag in re.findall(r'<p class="fragmento">(.*?)</p>', html, re.S):
        sin_mark = frag.replace("<mark>", "").replace("</mark>", "")
        assert "<" not in sin_mark and ">" not in sin_mark
        assert frag.count("<mark>") == frag.count("</mark>")
