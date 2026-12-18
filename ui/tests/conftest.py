"""Fixtures: cada test trabaja sobre una copia mínima del repo en un directorio temporal.

Así nunca se toca el progreso.yaml real, y se pueden armar casos hostiles (symlinks,
secretos, soluciones bloqueadas) sin ensuciar el repo.
"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

import pytest
from ruamel.yaml import YAML

UI = Path(__file__).resolve().parents[1]
REPO_REAL = UI.parent
sys.path.insert(0, str(UI))

from app import contenido, rutas  # noqa: E402
from app.main import crear_app  # noqa: E402

TEORIA_CAP1 = """# Cap. 1. Modelos y capa de enlace

## Historia

Texto con [un enlace](../labs/cap-01-enlace/README.md) y <script>alert('xss')</script>.

```mermaid
graph LR; A-->B
```

## Cheat sheet

```bash
ip neigh show
tcpdump -ni eth0 arp
```

## Otra sección

Fin.
"""

COMENTARIO = "# Comentario que la escritura tiene que conservar\n"


def _progreso(destino: Path) -> None:
    y = YAML()
    # La plantilla versionada, no el progreso real: ese no está en el repo (es personal).
    datos = y.load((REPO_REAL / "templates" / "progreso.yaml").read_text(encoding="utf-8"))
    datos["lecturas"] = []
    caps = datos["capitulos"]
    caps[1] = {"estado": "pendiente", "solucion_desbloqueada": True}
    caps[2] = {"estado": "pendiente", "solucion_desbloqueada": False}
    with open(destino, "w", encoding="utf-8") as f:
        f.write(COMENTARIO)
        y.dump(datos, f)


@pytest.fixture
def repo(tmp_path, monkeypatch) -> Path:
    r = tmp_path / "repo"
    (r / "docs").mkdir(parents=True)
    for nombre in ("programa.md", "bibliografia.yaml"):
        shutil.copy(REPO_REAL / "docs" / nombre, r / "docs" / nombre)
    _progreso(r / "progreso.yaml")
    (r / "README.md").write_text("# Repo de prueba\n")
    (r / "Makefile").write_text("x:\n\techo no\n")
    (r / "CLAUDE.md").write_text("instrucciones\n")
    (r / ".git").mkdir()
    (r / ".git" / "config").write_text("[core]\n")

    (r / "teoria").mkdir()
    (r / "teoria" / "cap-01-modelos.md").write_text(TEORIA_CAP1)
    (r / "evaluaciones").mkdir()
    (r / "evaluaciones" / "cap-00-diagnostico.md").write_text("# Diagnóstico\n\nPregunta 1\n")

    sol = r / "soluciones"
    sol.mkdir()
    (sol / "cap-01-modelos.md").write_text("# Solución 1\n\nSOLUCION_LIBRE_1\n")
    (sol / "cap-02-ip.md").write_text("# Solución 2\n\nSOLUCION_SECRETA_2\n")
    (sol / "README.md").write_text("SOLUCION_SECRETA_README\n")

    lab = r / "labs" / "cap-01-enlace"
    (lab / "configs").mkdir(parents=True)
    (lab / "README.md").write_text("# Lab 1\n\nPasos.\n")
    (lab / "desafio.md").write_text("# Desafío 1\n")
    (lab / "docker-compose.yml").write_text(
        "services:\n  a:\n    image: x\n    mem_limit: 128m\n  b:\n    image: y\n    mem_limit: 0.5g\n")
    (lab / "verify.sh").write_text("#!/bin/sh\necho ok\n")
    (lab / "configs" / "router.conf").write_text("net.ipv4.ip_forward=1\n")
    (lab / ".env").write_text("PASSWORD=SECRETO_ENV\n")
    (lab / "configs" / "server.key").write_text("SECRETO_KEY\n")
    (lab / "configs" / "privatekey").write_text("SECRETO_WG\n")
    (lab / "configs" / "id_ed25519").write_text("SECRETO_SSH\n")
    (lab / "configs" / "id_ed25519.pub").write_text("ssh-ed25519 AAAA publica\n")
    (lab / "evidencias").mkdir()
    (lab / "evidencias" / "verify-ultimo.json").write_text(
        '{"lab": "cap-01-enlace", "fecha": "2026-12-18T10:00:00", "codigo_salida": 1, "ok": ["a"],'
        ' "fallidos": [{"check": "b", "sintoma": "c"}], "resumen": "1 de 2"}')

    # Symlinks hostiles: uno a una solución bloqueada y otro fuera del repo.
    (r / "teoria" / "atajo.md").symlink_to(sol / "cap-02-ip.md")
    (r / "teoria" / "fuera.md").symlink_to("/etc/hosts")
    (r / "docs" / "secreto-git.md").symlink_to(r / ".git" / "config")

    r = r.resolve()  # en macOS /var es un symlink a /private/var
    raiz_real = rutas.RAIZ
    for nombre in ("PROGRESO_YAML", "PROGRESO_MD", "BIBLIOGRAFIA_YAML", "PROGRAMA_MD",
                   "TEORIA", "LABS", "EVALUACIONES", "SOLUCIONES", "DOCS"):
        monkeypatch.setattr(rutas, nombre, r / getattr(rutas, nombre).relative_to(raiz_real))
    monkeypatch.setattr(rutas, "RAIZ", r)
    monkeypatch.setattr(contenido, "_docker_cache", None)
    # Docker "no disponible" salvo que un test lo simule: los tests no dependen del host.
    monkeypatch.setattr(contenido.shutil, "which", lambda _: None)
    return r


@pytest.fixture
def cliente(repo):
    from fastapi.testclient import TestClient
    # El TestClient se presenta como cliente "testclient": se agrega solo en los tests.
    with TestClient(crear_app(clientes_permitidos={"testclient"}), base_url="http://127.0.0.1:8080") as c:
        c.get("/")  # obtiene la cookie CSRF
        yield c
