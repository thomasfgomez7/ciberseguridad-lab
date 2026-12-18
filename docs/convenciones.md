# Convenciones del laboratorio

Se aplican a todos los labs. `scripts/nuevo-lab.sh` genera la estructura ya adaptada, `scripts/check-lab-seguro.sh` valida la parte automática y el subagente `revisor-labs` revisa el resto.

## Direccionamiento

Cada capítulo usa su propio rango, para que dos labs nunca choquen: `10.<cap>.<red>.0/24`, con el número de capítulo sin ceros adelante.

| Ejemplo (cap. 7) | Subred |
|---|---|
| WAN | `10.7.1.0/24` |
| DMZ | `10.7.2.0/24` |
| LAN | `10.7.3.0/24` |

- `.1` queda reservada: Docker la asigna al gateway del bridge.
- `.254` es la dirección habitual de los contenedores que hacen de router o firewall.
- La subred se declara siempre de forma explícita en `ipam`. Si no, Docker elige una.
- El capítulo 99 está reservado para pruebas del repositorio.

Rangos que no se usan:

| Rango | Motivo |
|---|---|
| `172.17.0.0/16` | Bridge por defecto de Docker |
| `172.18.0.0/16` a `172.31.0.0/16` | Redes que Docker asigna automáticamente |
| `192.168.65.0/24` | Red interna de Docker Desktop |

**Posibles choques con `10.0.0.0/8`:** muchas VPN corporativas y VPC usan este rango. Si un lab no conecta o perdés acceso a un recurso del trabajo, buscá rutas superpuestas con `netstat -rn -f inet | grep '^10'` y desconectá la VPN mientras practicás. El Kubernetes integrado de Docker Desktop también usa rangos `10.x`, así que conviene dejarlo apagado: los labs de Kubernetes usan kind.

## Nombres

| Recurso | Formato | Ejemplo |
|---|---|---|
| Carpeta | `labs/cap-XX-nombre` | `labs/cap-07-firewalls` |
| Proyecto de compose | `cap-XX` | `cap-07` |
| Red | `cap-XX-<zona>` | `cap-07-dmz` |
| Contenedor | `cap-XX-<rol>` | `cap-07-firewall` |

`XX` lleva siempre dos dígitos. `make` y `limpiar-todo.sh` dependen del nombre del proyecto para encontrar los recursos.

## Exposición

- Todo puerto publicado se ata a `127.0.0.1`: `"127.0.0.1:8080:80"`. Con `"8080:80"`, Docker escucha en todas las interfaces y el servicio queda visible en tu red local.
- Las redes que no necesitan internet usan `internal: true`.
- No se monta `/var/run/docker.sock`: equivale a dar control total de Docker.
- Tampoco se aceptan `cap_add: ALL`, `network_mode: host`, `pid: host` ni `ipc: host`.
- `privileged: true` solo se acepta con un comentario `# justificación:` en la línea anterior. Antes hay que evaluar si alcanza con `cap_add`.

## Imágenes

- Siempre con versión fija. Nunca `latest` ni sin tag.
- Con variante `linux/arm64`: se comprueba con `scripts/check-arch.sh <imagen>`.
- `mentor/toolbox:1.0` es local. Los servicios que la usan declaran `pull_policy: never`, para que Docker no busque ese nombre en Docker Hub, donde podría publicarlo un tercero.

## Recursos

- Cada servicio declara `mem_limit`.
- El README de cada lab indica el consumo total estimado.
- Los contenedores que solo esperan usan `init: true`, para que se detengan al instante.

## Verificación

`verify.sh`:

- sale con código `0` si todo está bien, y con otro código si algo falla;
- imprime ✅ o ❌ por cada check;
- explica **qué** falló, sin revelar **cómo** se arregla. Bien: "el cliente no llega al servidor web". Mal: "falta la regla `accept` para el puerto 80".

## Destrucción

Todo lab se elimina por completo con `docker compose down -v`, sin dejar contenedores, redes ni volúmenes. `make clean` agrega `--rmi local`, que borra también las imágenes construidas por el lab. Para que funcione, los servicios con `build:` no declaran `image:`.

## Apuntes de teoría

La web (`make ui`) arma la cheat sheet de cada capítulo a partir de `teoria/cap-XX-nombre.md`, así que:

- los comandos para la cheat sheet van en una sección `## Cheat sheet` (también se reconoce `## Comandos clave`), que termina en el siguiente encabezado `##`;
- dentro de esa sección, los comandos van en bloques de código con lenguaje (`bash`, `yaml`, `python`, etc.) y un comentario corto por línea, para que el filtro por línea de la web sea útil;
- usá `##` y `###` para las secciones: son las que aparecen en el índice lateral;
- los diagramas van en bloques ` ```mermaid `, que la web dibuja sin conexión.

La página general de cheat sheets solo muestra los capítulos aprobados en `progreso.yaml`.
