"""Encabezados, Host, cliente local, Docker de solo lectura y Markdown sanitizado."""
import re
import subprocess

import pytest
from fastapi.testclient import TestClient

from app import contenido, markdown
from app.main import crear_app


def test_encabezados(cliente):
    r = cliente.get("/")
    csp = r.headers["content-security-policy"]
    assert "default-src 'none'" in csp and "script-src 'self'" in csp
    assert "unsafe-eval" not in csp and "frame-ancestors 'none'" in csp
    assert "'unsafe-inline'" not in csp.split("script-src")[1].split(";")[0]
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["referrer-policy"] == "no-referrer"
    assert r.headers["cache-control"] == "no-store"
    cookie = r.headers.get("set-cookie", "") or cliente.cookies.get("mentor_csrf")
    assert cookie


def test_cookie_csrf_es_estricta(repo):
    with TestClient(crear_app(clientes_permitidos={"testclient"}), base_url="http://127.0.0.1:8080") as c:
        sc = c.get("/").headers["set-cookie"]
    assert "HttpOnly" in sc and "SameSite=Strict" in sc


def test_errores_tambien_llevan_encabezados(cliente):
    r = cliente.get("/no-existe")
    assert r.status_code == 404 and "content-security-policy" in r.headers


@pytest.mark.parametrize("host", ["evil.example", "evil.example:8080", "127.0.0.1.nip.io", "0.0.0.0:8080", "[::1]:8080x"])
def test_host_ajeno_rechazado(cliente, host):
    # Protección contra DNS rebinding.
    assert cliente.get("/", headers={"Host": host}).status_code == 403


@pytest.mark.parametrize("host", ["127.0.0.1:8080", "localhost:8080", "localhost"])
def test_host_local_aceptado(cliente, host):
    assert cliente.get("/", headers={"Host": host}).status_code == 200


def test_cliente_no_local_rechazado(repo):
    with TestClient(crear_app(), base_url="http://127.0.0.1:8080") as c:  # cliente "testclient"
        assert c.get("/").status_code == 403


def test_sin_documentacion_automatica(cliente):
    for url in ("/docs", "/redoc", "/openapi.json"):
        assert cliente.get(url).status_code == 404


def test_metodos_de_escritura_no_existen(cliente):
    assert cliente.put("/bibliografia/cuckoos-egg").status_code == 405
    assert cliente.delete("/bibliografia/cuckoos-egg").status_code == 405
    assert cliente.post("/archivo/teoria/cap-01-modelos.md").status_code == 405


def test_docker_argumentos_fijos(repo, monkeypatch):
    llamadas = []

    def falso_run(args, **kw):
        llamadas.append((args, kw))
        salida = "cap-01\tcap-01-a-1\trunning\tUp 2 minutes\tx:1\nproyecto-ajeno\tz\trunning\tUp\ty\n"
        return subprocess.CompletedProcess(args, 0, stdout=salida, stderr="")

    monkeypatch.setattr(contenido.shutil, "which", lambda _: "/usr/local/bin/docker")
    monkeypatch.setattr(contenido.subprocess, "run", falso_run)
    estado = contenido.estado_docker(ttl=0)
    assert estado.disponible and list(estado.proyectos) == ["cap-01"]
    args, kw = llamadas[0]
    assert isinstance(args, list) and args[1:3] == ["ps", "--all"]
    assert kw.get("shell") is False and kw.get("timeout")
    lab = contenido.lab(1, estado.proyectos)
    assert lab.estado == "en_ejecucion" and lab.memoria_mb == 640


def test_docker_ausente_no_rompe(cliente):
    r = cliente.get("/laboratorios")
    assert r.status_code == 200 and "No se encontró el comando docker" in r.text


def test_estado_lab_desde_verify(repo):
    lab = contenido.lab(1)
    assert lab.estado == "verificacion_fallida" and lab.verify["resumen"] == "1 de 2"
    assert contenido.lab(5).estado == "sin_crear"


# --- Markdown ------------------------------------------------------------------------

ATAQUES = [
    "<script>alert(1)</script>",
    "<img src=x onerror=alert(1)>",
    "[x](javascript:alert(1))",
    "[x](data:text/html;base64,PHNjcmlwdD4=)",
    "<iframe src='https://evil.example'></iframe>",
    '<a href="https://x.org" style="position:fixed" onclick="x()">x</a>',
    "<svg><script>alert(1)</script></svg>",
    "<form action=https://evil.example><input name=csrf></form>",
]
_ETIQUETA_PELIGROSA = re.compile(
    r"<(script|iframe|svg|form|input|object|embed|style|link|meta)\b"   # etiquetas reales
    r"|<[a-z][^>]*\s(on\w+|style)\s*="                                # atributos en una etiqueta real
    r'|(href|src)="\s*(javascript|data|vbscript):', re.I)


@pytest.mark.parametrize("fuente", ATAQUES)
def test_markdown_sanitizado(fuente):
    # Con HTML deshabilitado, markdown-it lo escapa: queda como texto, nunca como etiqueta.
    assert not _ETIQUETA_PELIGROSA.search(markdown.renderizar(fuente).html)


@pytest.mark.parametrize("fuente", ATAQUES)
def test_sanitizar_html_crudo(fuente):
    # Segunda barrera: aunque llegue HTML crudo (un plugin, un cambio de configuración),
    # nh3 lo limpia.
    assert not _ETIQUETA_PELIGROSA.search(markdown.sanitizar(fuente))


def test_markdown_mermaid_y_codigo():
    doc = markdown.renderizar("```mermaid\ngraph LR; A-->B\n```\n\n```bash\nls -la\n```\n")
    assert '<pre class="mermaid">graph LR; A--&gt;B' in doc.html
    assert '<pre class="highlight"><code>' in doc.html


def test_markdown_enlaces_relativos():
    doc = markdown.renderizar("[a](../labs/x/README.md#paso) [b](../../../etc/passwd) [c](https://ok.org)", base="teoria")
    assert 'href="/archivo/labs/x/README.md#paso"' in doc.html
    assert "etc/passwd" not in doc.html
    assert 'href="https://ok.org"' in doc.html and 'rel="noopener noreferrer"' in doc.html


def test_toc_y_cheatsheet(cliente):
    html = cliente.get("/capitulo/1?seccion=teoria").text
    assert 'href="#cheat-sheet"' in html and "&lt;script&gt;" in html
    assert "<script>alert" not in html
    assert "neigh" in cliente.get("/capitulo/1?seccion=cheatsheet").text
    # El cap. 1 no está aprobado: su cheat sheet no aparece en la página general.
    assert "neigh" not in cliente.get("/cheatsheets").text
