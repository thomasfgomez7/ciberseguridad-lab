"""Path traversal, secretos y archivos fuera de las carpetas permitidas."""
import pytest

from app import archivos
from app.archivos import NoPermitido

PROHIBIDAS = [
    "../etc/passwd",
    "teoria/../../etc/passwd",
    "teoria/../progreso.yaml",
    "/etc/passwd",
    "teoria\\..\\progreso.yaml",
    "teoria/cap-01-modelos.md\x00.txt",
    ".git/config",
    "labs/cap-01-enlace/.env",
    "labs/cap-01-enlace/configs/server.key",
    "labs/cap-01-enlace/configs/privatekey",
    "labs/cap-01-enlace/configs/id_ed25519",
    "progreso.yaml",          # solo se lee procesado, nunca crudo
    "Makefile",
    "CLAUDE.md",
    "ui/app/main.py",         # carpeta no permitida
    "teoria/fuera.md",        # symlink fuera del repo
    "teoria/atajo.md",        # symlink a una solución bloqueada
    "docs/secreto-git.md",    # symlink a .git
    "teoria/no-existe.md",
    "teoria",                 # directorio
    "",
]


@pytest.mark.parametrize("ruta", PROHIBIDAS)
def test_resolver_rechaza(repo, ruta):
    with pytest.raises(NoPermitido):
        archivos.resolver(ruta)


@pytest.mark.parametrize("ruta", [
    "README.md", "teoria/cap-01-modelos.md", "labs/cap-01-enlace/docker-compose.yml",
    "labs/cap-01-enlace/configs/router.conf", "labs/cap-01-enlace/configs/id_ed25519.pub",
    "evaluaciones/cap-00-diagnostico.md", "docs/programa.md",
])
def test_resolver_permite(repo, ruta):
    a = archivos.resolver(ruta)
    assert a.ruta.is_relative_to(repo)


@pytest.mark.parametrize("url", [
    "/archivo/..%2Fprogreso.yaml",
    "/archivo/teoria/..%2F..%2Fetc%2Fpasswd",
    "/archivo/%2Fetc%2Fpasswd",
    "/archivo/teoria%2F..%2F..%2F..%2Fetc%2Fhosts",
    "/archivo/teoria/%2e%2e/progreso.yaml",
    "/archivo/labs/cap-01-enlace/.env",
    "/archivo/labs/cap-01-enlace/configs/server.key",
    "/archivo/teoria/fuera.md",
    "/archivo/teoria/atajo.md",
    "/archivo/.git/config",
    "/static/../progreso.yaml",
    "/static/%2e%2e/%2e%2e/progreso.yaml",
])
def test_http_no_sirve_fuera_de_lo_permitido(cliente, url):
    r = cliente.get(url)
    assert r.status_code == 404
    for secreto in ("SECRETO", "SOLUCION_SECRETA", "[core]", "localhost", "capitulos:"):
        assert secreto not in r.text


def test_http_sirve_permitidos(cliente):
    r = cliente.get("/archivo/labs/cap-01-enlace/configs/router.conf")
    assert r.status_code == 200 and "ip_forward" in r.text
    r = cliente.get("/archivo/teoria/cap-01-modelos.md")
    assert r.status_code == 200 and "Cheat sheet" in r.text


def test_lab_no_lista_secretos(cliente):
    html = cliente.get("/capitulo/1?seccion=lab").text
    assert "router.conf" in html
    for secreto in ("SECRETO_ENV", "SECRETO_KEY", "SECRETO_WG", "SECRETO_SSH", "server.key", ".env"):
        assert secreto not in html


def test_busqueda_no_encuentra_secretos(cliente):
    for termino in ("SECRETO_ENV", "SECRETO_KEY", "SECRETO_WG", "SECRETO_SSH", "[core]"):
        html = cliente.get("/buscar", params={"q": termino}).text
        assert "0 resultado(s)" in html, termino


@pytest.mark.parametrize("nombre, contenido", [
    ("wg0.conf", "[Interface]\nPrivateKey = aGFja2Vy\nAddress = 10.8.0.1/24\n"),
    ("tls.conf", "-----BEGIN PRIVATE KEY-----\nMIIE\n-----END PRIVATE KEY-----\n"),
    ("cuenta.json", '{"type": "service_account", "private_key": "x"}'),
    ("db.env", "PASSWORD=x\n"),
    ("ipsec.secrets", ": PSK x\n"),
    ("id_rsa.bak", "x\n"),
    ("service-account-key.json", "{}\n"),
    ("api.token", "x\n"),
    ("terraform.tfstate", "{}\n"),
])
def test_secretos_por_nombre_o_contenido(cliente, repo, nombre, contenido):
    (repo / "labs" / "cap-01-enlace" / "configs" / nombre).write_text(contenido)
    assert cliente.get(f"/archivo/labs/cap-01-enlace/configs/{nombre}").status_code == 404
    html = cliente.get("/capitulo/1?seccion=lab").text
    assert "aGFja2Vy" not in html and "BEGIN PRIVATE KEY" not in html and "PSK x" not in html
    busqueda = cliente.get("/buscar", params={"q": contenido.split()[0]}).text
    assert f"configs/{nombre}" not in busqueda


def test_listado_omite_binarios(repo):
    (repo / "labs" / "cap-01-enlace" / "configs" / "captura.pcap").write_bytes(b"\xd4\xc3\xb2\xa1\x00")
    nombres = [a.relativa for a in archivos.listar(repo / "labs")]
    assert not any(n.endswith(".pcap") for n in nombres)
