"""La única escritura: estado y notas de lectura, con CSRF y validación del esquema."""
import pytest
from ruamel.yaml import YAML

from app import datos
from app.esquema import NOTAS_MAX, Progreso
from app.seguridad import COOKIE_CSRF, token_para

OBRA = "cuckoos-egg"


def _token(cliente):
    return token_para(cliente.cookies[COOKIE_CSRF])


def _post(cliente, obra=OBRA, **campos):
    datos_form = {"estado": "leyendo", "notas": "", "csrf": _token(cliente)}
    datos_form.update(campos)
    headers = datos_form.pop("headers", {})
    return cliente.post(f"/bibliografia/{obra}", data=datos_form, headers=headers)


def test_guardado_valido(cliente, repo):
    antes = (repo / "progreso.yaml").read_text()
    r = _post(cliente, estado="leido", notas="El honeypot de Stoll.", headers={"HX-Request": "true"})
    assert r.status_code == 200 and "Guardado" in r.text
    despues = (repo / "progreso.yaml").read_text()
    assert despues.startswith("# Comentario que la escritura")  # conserva comentarios
    p = Progreso.model_validate(YAML(typ="safe").load(despues))
    assert p.lectura(OBRA).estado == "leido" and p.lectura(OBRA).notas == "El honeypot de Stoll."
    # Solo cambió la sección lecturas.
    viejo = YAML(typ="safe").load(antes); nuevo = YAML(typ="safe").load(despues)
    viejo.pop("lecturas"); nuevo.pop("lecturas")
    assert viejo == nuevo


def test_actualiza_sin_duplicar(cliente, repo):
    _post(cliente, estado="leyendo")
    _post(cliente, estado="leido", notas="listo")
    p = datos.progreso()
    assert [l.id for l in p.lecturas] == [OBRA] and p.lectura(OBRA).estado == "leido"


def test_sin_formulario_htmx_redirige(cliente):
    r = _post(cliente, estado="leyendo")
    assert r.status_code == 200  # TestClient sigue el 303 hasta /bibliografia
    assert r.url.path == "/bibliografia"


@pytest.mark.parametrize("campos, codigo", [
    ({"csrf": ""}, 403),
    ({"csrf": "token-inventado"}, 403),
    ({"headers": {"Origin": "http://evil.example"}}, 403),
    ({"headers": {"Origin": "http://localhost:8080"}}, 403),  # otro origen, aunque sea local
    ({"headers": {"Origin": "http://127.0.0.1:3000"}}, 403),  # un lab en otro puerto
    ({"headers": {"Origin": "null"}}, 403),                   # iframe sandbox o file://
    ({"headers": {"Sec-Fetch-Site": "cross-site"}}, 403),
    ({"headers": {"Sec-Fetch-Site": "same-site"}}, 403),
    ({"estado": "abandonado"}, 422),
    ({"notas": "x" * (NOTAS_MAX + 1)}, 422),
])
def test_rechazos_no_escriben(cliente, repo, campos, codigo):
    antes = (repo / "progreso.yaml").read_bytes()
    assert _post(cliente, **campos).status_code == codigo
    assert (repo / "progreso.yaml").read_bytes() == antes


def test_obra_inexistente(cliente, repo):
    antes = (repo / "progreso.yaml").read_bytes()
    assert _post(cliente, obra="no-existe").status_code == 404
    assert _post(cliente, obra="..%2F..%2Fetc").status_code in (404, 405)
    assert (repo / "progreso.yaml").read_bytes() == antes


def test_sin_cookie_rechaza(cliente, repo):
    token = _token(cliente)
    cliente.cookies.clear()
    r = cliente.post(f"/bibliografia/{OBRA}", data={"estado": "leido", "csrf": token})
    assert r.status_code == 403


def test_origen_correcto_acepta(cliente):
    r = _post(cliente, headers={"Origin": "http://127.0.0.1:8080", "Sec-Fetch-Site": "same-origin"})
    assert r.status_code == 200


def test_notas_se_escapan_al_mostrar(cliente):
    _post(cliente, notas="<script>alert(1)</script>")
    html = cliente.get("/bibliografia").text
    assert "<script>alert(1)</script>" not in html and "&lt;script&gt;alert(1)&lt;/script&gt;" in html


def test_get_no_escribe(cliente, repo):
    antes = (repo / "progreso.yaml").read_bytes()
    for url in ("/", "/bibliografia", "/bibliografia?estado=leido", f"/bibliografia/{OBRA}"):
        cliente.get(url)
    assert (repo / "progreso.yaml").read_bytes() == antes


def test_no_deja_temporales(cliente, repo):
    _post(cliente, estado="leido")
    assert not list(repo.glob(".progreso.*.tmp"))


def test_escritura_que_romperia_el_esquema_no_se_aplica(repo):
    # progreso.yaml inválido de antemano: guardar no debe "arreglarlo" a medias ni pisarlo.
    p = repo / "progreso.yaml"
    p.write_text(p.read_text().replace("version: 1", "version: 2"))
    antes = p.read_bytes()
    with pytest.raises(datos.ErrorDatos):
        datos.guardar_lectura(OBRA, "leido", "")
    assert p.read_bytes() == antes


def test_cookie_fijada_por_otro_puerto_no_alcanza(cliente, repo):
    """Cookie tossing: otra app en 127.0.0.1:<puerto> fija la cookie con un valor conocido
    y lo repite en el formulario. Con el token firmado no alcanza, aun sin Origin."""
    antes = (repo / "progreso.yaml").read_bytes()
    cliente.cookies.clear()
    cliente.cookies.set(COOKIE_CSRF, "valor-del-atacante")
    r = cliente.post(f"/bibliografia/{OBRA}", data={"estado": "leido", "csrf": "valor-del-atacante"})
    assert r.status_code == 403
    assert (repo / "progreso.yaml").read_bytes() == antes


def test_token_en_la_pagina_es_el_firmado(cliente):
    html = cliente.get("/bibliografia?capitulo=11").text
    assert f'value="{_token(cliente)}"' in html
    assert f'value="{cliente.cookies[COOKIE_CSRF]}"' not in html


def test_cookie_duplicada_usa_la_misma_en_ambos_lados(cliente):
    """Otra app en 127.0.0.1 agrega una cookie mentor_csrf con Path más específico: el token
    de la página y la verificación tienen que elegir la misma, o guardar falla siempre."""
    real = cliente.cookies[COOKIE_CSRF]
    cabecera = f"{COOKIE_CSRF}=intrusa; {COOKIE_CSRF}={real}"
    html = cliente.get("/bibliografia?capitulo=11", headers={"Cookie": cabecera}).text
    import re
    token = re.search(r'name="csrf" value="([0-9a-f]+)"', html)[1]
    r = cliente.post(f"/bibliografia/{OBRA}", data={"estado": "leido", "csrf": token}, headers={"Cookie": cabecera})
    assert r.status_code == 200


def test_permisos_se_conservan(cliente, repo):
    import os, stat
    p = repo / "progreso.yaml"
    os.chmod(p, 0o644)
    _post(cliente, estado="leido")
    assert stat.S_IMODE(p.stat().st_mode) == 0o644


@pytest.mark.parametrize("notas", ["línea\u2028separada", "control\x85siguiente", "tab\there", "comillas ' \" y: dos puntos", "# no es comentario"])
def test_notas_raras_sobreviven(cliente, notas):
    r = _post(cliente, estado="leido", notas=notas)
    assert r.status_code in (200, 422)
    if r.status_code == 200:
        assert datos.progreso().lectura(OBRA).notas == notas.strip()
