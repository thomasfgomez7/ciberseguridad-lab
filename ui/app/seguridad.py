"""Controles de seguridad HTTP de la web.

- Solo clientes de loopback y Host 127.0.0.1/localhost (contra DNS rebinding: un sitio
  malicioso puede resolver su dominio a 127.0.0.1, pero el navegador manda su Host).
- Encabezados: CSP estricta, nosniff, Referrer-Policy, anti-framing.
- CSRF con doble envío firmado: cookie HttpOnly + SameSite=Strict y, en el formulario,
  HMAC(secreto del servidor, cookie); más comprobación de Origin y Sec-Fetch-Site.

Por qué firmado: las cookies no se aíslan por puerto. Un lab vulnerable publicado en
127.0.0.1:3000 (Juice Shop con XSS, por ejemplo) puede fijar la cookie mentor_csrf de
127.0.0.1 con un valor que conoce. Con doble envío simple le bastaría mandar ese mismo valor
en el formulario; firmado, no puede calcular el token sin el secreto.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets

from starlette.datastructures import Headers
from starlette.requests import cookie_parser
from starlette.responses import PlainTextResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

HOSTS_PERMITIDOS = {"127.0.0.1", "localhost"}
CLIENTES_PERMITIDOS = {"127.0.0.1", "::1"}
COOKIE_CSRF = "mentor_csrf"
CAMPO_CSRF = "csrf"
# Se regenera en cada arranque: reiniciar `make ui` invalida los formularios abiertos.
_SECRETO = secrets.token_bytes(32)


def token_para(cookie: str) -> str:
    """Token CSRF del formulario, ligado a la cookie del navegador."""
    return hmac.new(_SECRETO, cookie.encode(), hashlib.sha256).hexdigest()

# Mermaid inserta <style> dentro de los SVG que genera, por eso style-src necesita
# 'unsafe-inline'. Los scripts quedan restringidos a archivos propios ('self'): sin inline
# ni eval. Inyectar CSS es mucho menos grave que inyectar JS, y el HTML del Markdown pasa
# igual por nh3, que elimina los atributos style.
CSP = "; ".join([
    "default-src 'none'",
    "script-src 'self'",
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data:",
    "font-src 'self'",
    "connect-src 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
    "base-uri 'none'",
])
ENCABEZADOS = [
    (b"content-security-policy", CSP.encode()),
    (b"x-content-type-options", b"nosniff"),
    (b"referrer-policy", b"no-referrer"),
    (b"x-frame-options", b"DENY"),
    (b"cross-origin-opener-policy", b"same-origin"),
    (b"cross-origin-resource-policy", b"same-origin"),
    (b"permissions-policy", b"camera=(), microphone=(), geolocation=(), usb=(), payment=()"),
]


def _host_sin_puerto(valor: str) -> str:
    valor = valor.strip().lower()
    if valor.startswith("["):  # [::1]:8080
        return valor[1:valor.find("]")] if "]" in valor else valor
    return valor.rsplit(":", 1)[0] if valor.count(":") == 1 else valor


class Proteccion:
    """Middleware ASGI: valida cliente y Host, y agrega encabezados y cookie CSRF."""

    def __init__(self, app: ASGIApp, clientes_permitidos: set[str] | None = None):
        self.app = app
        self.clientes = CLIENTES_PERMITIDOS | (clientes_permitidos or set())

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = Headers(scope=scope)
        cliente = (scope.get("client") or ("", 0))[0]
        host = _host_sin_puerto(headers.get("host", ""))
        if cliente not in self.clientes or host not in HOSTS_PERMITIDOS:
            respuesta = PlainTextResponse("Solo se aceptan conexiones locales a 127.0.0.1.", status_code=403,
                                          headers={k.decode(): v.decode() for k, v in ENCABEZADOS})
            return await respuesta(scope, receive, send)

        # Mismo parser que request.cookies: si llegan dos cookies con el mismo nombre (otra app
        # en 127.0.0.1 puede fijar una con Path más específico), ambos lados eligen la misma.
        token = cookie_parser(headers.get("cookie", "")).get(COOKIE_CSRF)
        nuevo = None
        if not token:
            token = nuevo = secrets.token_urlsafe(32)
        scope.setdefault("state", {})["csrf"] = token_para(token)

        async def enviar(mensaje: Message):
            if mensaje["type"] == "http.response.start":
                lista = list(mensaje.get("headers", []))
                lista.extend(ENCABEZADOS)
                # El HTML refleja progreso.yaml en vivo y varía según HX-Request: sin caché.
                if not scope["path"].startswith("/static/"):
                    lista.append((b"cache-control", b"no-store"))
                if nuevo:
                    cookie = f"{COOKIE_CSRF}={nuevo}; Path=/; HttpOnly; SameSite=Strict"
                    lista.append((b"set-cookie", cookie.encode()))
                mensaje["headers"] = lista
            await send(mensaje)

        await self.app(scope, receive, enviar)


def verificar_csrf(request, token_formulario: str | None) -> str | None:
    """None si la petición es legítima; si no, el motivo del rechazo."""
    cookie = request.cookies.get(COOKIE_CSRF)
    if not cookie or not token_formulario or not hmac.compare_digest(token_para(cookie), token_formulario):
        return "token CSRF ausente o inválido"
    sitio = request.headers.get("sec-fetch-site")
    if sitio and sitio not in ("same-origin", "none"):
        return f"petición desde otro sitio (Sec-Fetch-Site: {sitio})"
    origen = request.headers.get("origin")
    if origen:
        esperado = f"{request.url.scheme}://{request.headers.get('host', '')}"
        if origen.lower() != esperado.lower():
            return "el Origin no coincide con el Host"
    return None
