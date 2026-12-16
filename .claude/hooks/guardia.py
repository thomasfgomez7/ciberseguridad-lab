#!/usr/bin/env python3
"""Hook PreToolUse: controles que las reglas de permisos no pueden expresar.

Las reglas de .claude/settings.json comparan texto y no resuelven rutas. Este hook sí:
  1. Bloquea "rm" recursivo sobre rutas fuera del repo (o sobre el repo entero).
  2. Bloquea leer archivos .env fuera del repo.
  3. Bloquea usar ~/.ssh, ~/.aws, ~/.config/gcloud y ~/.kube desde Bash, incluido
     montarlas (a ellas o a una carpeta que las contenga) en un contenedor.
Si una ruta no se puede resolver (variables, xargs), pide confirmación.

Reduce errores, no es un sandbox: un script o un programa puede hacer lo mismo sin que
el comando lo muestre.
"""
import json
import os
import re
import shlex
import sys

REPO = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
HOME = os.path.expanduser("~")
SENSIBLES = [os.path.realpath(os.path.join(HOME, p)) for p in (".ssh", ".aws", ".config/gcloud", ".kube")]
SEPARADORES = set("();|&\n")
# Palabras que pueden ir antes del comando real
PREFIJOS = {"sudo", "command", "builtin", "nohup", "time", "nice", "env", "exec", "timeout", "xargs",
            "do", "then", "else", "elif", "if", "while", "until", "!", "{"}


class Decision(Exception):
    def __init__(self, tipo, motivo):
        super().__init__(motivo)
        self.tipo, self.motivo = tipo, motivo


def dentro(hija, padre):
    return hija == padre or hija.startswith(padre.rstrip("/") + "/")


def resolver(texto, cwd):
    """Ruta absoluta real, o None si depende de algo que solo conoce el shell."""
    texto = re.sub(r"\$\{?HOME\}?(?![A-Za-z0-9_])", lambda _: HOME, texto)
    texto = re.sub(r"\$\{?CLAUDE_PROJECT_DIR\}?(?![A-Za-z0-9_])", lambda _: REPO, texto)
    if cwd:
        texto = re.sub(r"\$\{?PWD\}?(?![A-Za-z0-9_])|\$\(pwd\)", lambda _: cwd, texto)
    texto = os.path.expanduser(texto)
    if "$" in texto or "`" in texto or (cwd is None and not texto.startswith("/")):
        return None
    return os.path.realpath(os.path.join(cwd or "/", texto))


def es_env(ruta):
    nombre = os.path.basename(ruta)
    return bool(re.match(r"\.env($|[.*?\[])", nombre)) and not re.search(r"\.(example|sample|template)$", nombre)


def revisar_lectura(ruta):
    if ruta and es_env(ruta) and not dentro(ruta, REPO):
        raise Decision("deny", f"Lectura de un archivo .env fuera del repo: {ruta}")


def revisar_borrado(objetivo, cwd):
    comodin = re.search(r"[*?\[]", objetivo)
    if "{" in objetivo or (comodin and ".." in objetivo[comodin.start():]):
        raise Decision("ask", f"No puedo determinar qué borra 'rm' recursivo con '{objetivo}'")
    base = objetivo[:comodin.start()] if comodin else objetivo
    # "*" y "./*" borran todo; "*.tmp" no
    todo_el_contenido = comodin and re.fullmatch(r"\*+/?", objetivo[comodin.start():]) and base[-1:] in ("", "/")
    if comodin:
        base = os.path.dirname(base) or "."
    ruta = resolver(base, cwd)
    if ruta is None:
        raise Decision("ask", f"No puedo determinar qué borra 'rm' recursivo con '{objetivo}'")
    if not dentro(ruta, REPO):
        raise Decision("deny", f"'rm' recursivo fuera del repo: {objetivo} -> {ruta}")
    if ruta == REPO and (not comodin or todo_el_contenido):
        raise Decision("deny", f"'rm' recursivo sobre todo el repo: {objetivo}")


def revisar_rm(args, cwd, por_xargs):
    objetivos, recursivo, solo_rutas = [], False, False
    for a in args:
        if solo_rutas or not a.startswith("-") or a == "-":
            objetivos.append(a)
        elif a == "--":
            solo_rutas = True
        elif a == "--recursive" or (not a.startswith("--") and re.search(r"[rR]", a)):
            recursivo = True
    if not recursivo:
        return
    if por_xargs:
        raise Decision("ask", "'rm' recursivo recibe las rutas por xargs y no puedo verificarlas")
    for o in objetivos:
        revisar_borrado(o, cwd)


def revisar_montajes(args, cwd):
    for i, a in enumerate(args):
        origen = None
        if a in ("-v", "--volume") and i + 1 < len(args):
            origen = args[i + 1].split(":")[0]
        elif a.startswith("--volume="):
            origen = a.split("=", 1)[1].split(":")[0]
        elif re.match(r"-v[/~.$]", a):
            origen = a[2:].split(":")[0]
        elif a == "--mount" and i + 1 < len(args) or a.startswith("--mount="):
            m = re.search(r"(?:^|,)(?:source|src)=([^,]+)", args[i + 1] if a == "--mount" else a.split("=", 1)[1])
            origen = m and m[1]
        if not origen or origen[0] not in "/~.$":
            continue  # volumen con nombre
        ruta = resolver(origen, cwd)
        if ruta and any(dentro(ruta, s) or dentro(s, ruta) for s in SENSIBLES):
            raise Decision("deny", f"El contenedor tendría acceso a carpetas con credenciales: {origen}")


def revisar_comando(tokens, cwd):
    """Revisa un comando simple y devuelve el directorio de trabajo que deja."""
    i, por_xargs = 0, False
    while i < len(tokens) and (tokens[i] in PREFIJOS or re.match(r"[A-Za-z_]\w*=", tokens[i])
                               or (i and (tokens[i].startswith("-") or re.fullmatch(r"[\d.]+[smhd]?", tokens[i])))):
        por_xargs = por_xargs or tokens[i] == "xargs"
        i += 1
    if i == len(tokens):
        return cwd
    comando, args = os.path.basename(tokens[i]), tokens[i + 1:]

    for t in tokens:
        for parte in re.split(r"[=:,@]", t):
            if not parte or re.search(r"\s", parte):
                continue
            ruta = resolver(parte, cwd)
            revisar_lectura(ruta)
            if ruta and any(dentro(ruta, s) for s in SENSIBLES):
                raise Decision("deny", f"Acceso a una carpeta con credenciales: {parte}")

    if comando == "cd":
        destino = next((a for a in args if not a.startswith("-")), "~")
        return resolver(destino, cwd)
    if comando == "rm":
        revisar_rm(args, cwd, por_xargs)
    elif comando == "find" and ("-delete" in args or any(os.path.basename(a) == "rm" for a in args)):
        for a in args:
            if a.startswith("-"):
                break
            ruta = resolver(a, cwd)
            if ruta is None:
                raise Decision("ask", f"No puedo determinar dónde borra 'find' con '{a}'")
            if not dentro(ruta, REPO):
                raise Decision("deny", f"'find' borraría fuera del repo: {a}")
    elif comando in ("docker", "podman"):
        revisar_montajes(args, cwd)
        return cwd  # lo que sigue corre dentro del contenedor
    elif comando in ("bash", "sh", "zsh"):
        for j, a in enumerate(args[:-1]):
            if re.fullmatch(r"-[a-z]*c", a):
                revisar_bash(args[j + 1], cwd)
                break
    elif comando == "eval":
        revisar_bash(" ".join(args), cwd)

    for t in tokens:  # sustituciones dentro de comillas dobles
        for interno in re.findall(r"\$\((.+)\)|`([^`]+)`", t, re.S):
            revisar_bash(interno[0] or interno[1], cwd)
    return cwd


def revisar_bash(texto, cwd):
    # El contenido de un heredoc son datos, no comandos.
    texto = re.sub(r"<<-?[ \t]*(['\"]?)(\w+)\1([^\n]*)\n.*?^[ \t]*\2[ \t]*$", r"\3", texto, flags=re.S | re.M)
    texto = texto.replace("\\\n", " ")
    lexer = shlex.shlex(texto, posix=True, punctuation_chars="();<>|&\n")
    lexer.whitespace, lexer.whitespace_split, lexer.commenters = " \t\r", True, ""
    try:
        tokens = list(lexer)
    except ValueError:  # comillas sin cerrar, por ejemplo en un comentario
        if re.search(r"\brm\s+-\S*[rR]", texto):
            raise Decision("ask", "El comando incluye 'rm' recursivo y no pude analizarlo")
        return
    actual, saltar = [], False
    for t in tokens + ["\n"]:
        if t and set(t) <= set("<>&") and set(t) & set("<>"):
            # El destino de una redirección no es un argumento, pero sí puede ser un .env
            saltar = True
        elif t and set(t) <= SEPARADORES | set("<>"):
            if actual:
                cwd = revisar_comando(actual, cwd)
            actual, saltar = [], False
        elif saltar:
            saltar = False
            revisar_comando(["cat", t], cwd)
        else:
            actual.append(t)


def main():
    entrada = json.load(sys.stdin)
    herramienta, datos = entrada.get("tool_name"), entrada.get("tool_input") or {}
    cwd = entrada.get("cwd") or REPO
    if herramienta == "Bash":
        revisar_bash(datos.get("command", ""), cwd)
    elif herramienta == "Read":
        revisar_lectura(resolver(datos.get("file_path", ""), cwd))
    elif herramienta in ("Grep", "Glob"):
        base = resolver(datos.get("path") or ".", cwd)
        revisar_lectura(base)
        patron = datos.get("glob") if herramienta == "Grep" else datos.get("pattern")
        if patron and base:
            revisar_lectura(os.path.join(base, patron))


if __name__ == "__main__":
    try:
        main()
        sys.exit(0)  # sin salida: sigue el flujo normal de permisos
    except Decision as d:
        tipo, motivo = d.tipo, d.motivo
    except Exception as e:  # ante un error propio, que decida la persona
        tipo, motivo = "ask", f"guardia.py falló al analizar la acción ({type(e).__name__}: {e})"
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": tipo,
        "permissionDecisionReason": f"[guardia] {motivo}",
    }}, ensure_ascii=False))
