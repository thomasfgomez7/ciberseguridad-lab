"""soluciones/ solo se muestra si progreso.yaml marca el capítulo como desbloqueado."""


def test_solucion_bloqueada_no_se_sirve(cliente):
    r = cliente.get("/archivo/soluciones/cap-02-ip.md")
    assert r.status_code == 404
    assert "SOLUCION_SECRETA_2" not in r.text


def test_solucion_desbloqueada_se_sirve(cliente):
    r = cliente.get("/archivo/soluciones/cap-01-modelos.md")
    assert r.status_code == 200 and "SOLUCION_LIBRE_1" in r.text


def test_archivos_sueltos_de_soluciones_bloqueados(cliente):
    # Un archivo que no es de un capítulo no tiene a quién pedirle permiso: bloqueado.
    assert cliente.get("/archivo/soluciones/README.md").status_code == 404


def test_pestania_solucion(cliente):
    bloqueada = cliente.get("/capitulo/2?seccion=solucion").text
    assert "Solución bloqueada" in bloqueada and "cap-02-ip.md" not in bloqueada
    libre = cliente.get("/capitulo/1?seccion=solucion").text
    assert "soluciones/cap-01-modelos.md" in libre


def test_busqueda_respeta_bloqueo(cliente):
    assert "0 resultado(s)" in cliente.get("/buscar", params={"q": "SOLUCION_SECRETA_2"}).text
    assert "0 resultado(s)" in cliente.get("/buscar", params={"q": "SOLUCION_SECRETA_README"}).text
    assert "soluciones/cap-01-modelos.md" in cliente.get("/buscar", params={"q": "SOLUCION_LIBRE_1"}).text


def test_ninguna_pagina_filtra_una_solucion_bloqueada(cliente):
    paginas = ["/", "/programa", "/laboratorios", "/evaluaciones", "/bibliografia", "/cheatsheets",
               "/temas", "/buscar?q=solucion", "/buscar?q=cap-02"]
    paginas += [f"/capitulo/2?seccion={s}" for s in ("objetivos", "teoria", "lab", "desafio",
                                                      "evaluaciones", "cheatsheet", "bibliografia", "solucion")]
    for url in paginas:
        r = cliente.get(url)
        assert r.status_code == 200, url
        assert "SOLUCION_SECRETA" not in r.text and "soluciones/cap-02" not in r.text, url


def test_progreso_invalido_bloquea_todo(cliente, repo):
    (repo / "progreso.yaml").write_text("version: 1\nactual: [roto\n")
    assert cliente.get("/archivo/soluciones/cap-01-modelos.md").status_code == 404
    assert cliente.get("/").status_code == 500


def test_bloquear_de_nuevo_se_respeta_sin_reiniciar(cliente, repo):
    assert cliente.get("/archivo/soluciones/cap-01-modelos.md").status_code == 200
    p = repo / "progreso.yaml"
    texto = p.read_text().replace("solucion_desbloqueada: true", "solucion_desbloqueada: false")
    p.write_text(texto)
    assert cliente.get("/archivo/soluciones/cap-01-modelos.md").status_code == 404
