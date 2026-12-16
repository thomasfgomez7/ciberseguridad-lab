# mentor/toolbox:1.0 — cliente, router o firewall genérico para los labs.
# Construcción: make toolbox
#
# USUARIO Y PRIVILEGIOS
# La imagen corre como "alumno" (sin root) por least privilege: alcanza para ping, curl,
# dig, nc, openssl o nmap con escaneo de tipo connect (-sT).
#
# Algunas tareas necesitan más permisos: capturar tráfico (tcpdump, tshark), cambiar rutas
# o interfaces (ip), filtrar paquetes (nftables, iptables) o hacer escaneos SYN (nmap -sS).
# Solo en el servicio que lo necesite, agregá en el docker-compose.yml:
#
#     user: root
#     cap_add: [NET_ADMIN, NET_RAW]
#
#   - NET_ADMIN: administrar interfaces, rutas y reglas de firewall.
#   - NET_RAW:   abrir sockets raw, para capturar y fabricar paquetes.
#   - user: root: las capabilities de cap_add no llegan a los procesos de un usuario
#     común, así que sin root no tienen efecto.
#
# Estos permisos valen dentro del network namespace del contenedor, no en el host, y son
# mucho más acotados que "privileged: true". El riesgo es que un contenedor comprometido
# puede hacer ARP spoofing o sniffing en las redes a las que está conectado.
#
# Para que un contenedor reenvíe paquetes (router o firewall) también hace falta:
#     sysctls:
#       net.ipv4.ip_forward: "1"

FROM debian:13.8-slim

# "noninteractive" evita que tshark pregunte si los usuarios sin root pueden capturar.
# mtr-tiny es mtr sin la interfaz gráfica. bind9-dnsutils es el nombre actual de dnsutils.
RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      bind9-dnsutils \
      ca-certificates \
      conntrack \
      curl \
      iproute2 \
      iptables \
      iputils-ping \
      jq \
      less \
      mtr-tiny \
      netcat-openbsd \
      nftables \
      nmap \
      openssh-client \
      openssl \
      python3 \
      socat \
      tcpdump \
      traceroute \
      tshark \
      vim-tiny \
      wget \
 && rm -rf /var/lib/apt/lists/* \
 && useradd --create-home --uid 1000 --shell /bin/bash alumno

USER alumno
WORKDIR /home/alumno

# Queda en espera para poder entrar con "make shell". Usar con "init: true".
CMD ["sleep", "infinity"]
