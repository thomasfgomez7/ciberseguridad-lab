# Programa

Índice de los 24 capítulos (más el 0, de preparación), extraído de [CLAUDE.md](../CLAUDE.md). El orden es intencional: cada capítulo usa lo construido en los anteriores.

Un capítulo se marca como completado con 80 % o más en la evaluación teórica, el lab verificado y el desafío resuelto.

## Módulo 0 — Preparación

- [x] **Cap. 0. Entorno de laboratorio y diagnóstico inicial**
  - **Objetivos:** Instalación y verificación de Docker, Docker Compose, WSL2 (en Windows), Wireshark, git y un editor. Estructura del repositorio de labs. Examen diagnóstico de 30 preguntas que cubra todo el programa, para calibrar el ritmo y marcar los capítulos donde puedo ir más rápido. Fast-track no significa saltear: en esos capítulos igual hago la evaluación completa.

## Módulo 1 — Fundamentos de redes

- [ ] **Cap. 1. Modelos y capa de enlace**
  - **Objetivos:** OSI frente a TCP/IP, encapsulamiento, Ethernet, direcciones MAC, ARP, switching, dominios de broadcast y de colisión.
  - **Lab:** Dos contenedores en una red bridge; capturar ARP e ICMP con tcpdump; inspeccionar la tabla ARP y el bridge del host; provocar y observar ARP spoofing entre contenedores propios.

- [ ] **Cap. 2. Direccionamiento IP y routing**
  - **Objetivos:** IPv4, IPv6, subnetting, CIDR, VLSM, tabla de rutas, routing estático, gateway por defecto, MTU y fragmentación.
  - **Lab:** Tres redes Docker y un contenedor router con `ip_forward`; configurar rutas estáticas a mano hasta lograr conectividad extremo a extremo; ejercicios de subnetting cronometrados.

- [ ] **Cap. 3. Capa de transporte y análisis de tráfico**
  - **Objetivos:** TCP (handshake, estados, ventanas, retransmisiones), UDP, ICMP, puertos y sockets.
  - **Lab:** Capturar y analizar en Wireshark un handshake, una conexión rechazada (RST), un timeout y un escaneo; usar `ss`, `netstat`, `nc` y `curl -v`.

- [ ] **Cap. 4. Servicios de red**
  - **Objetivos:** DNS (resolución recursiva, tipos de registros, zonas), DHCP, HTTP/1.1, HTTP/2 y HTTP/3, SSH, NTP y correo (SMTP, SPF, DKIM, DMARC).
  - **Lab:** Levantar un DNS autoritativo y uno recursivo (BIND o CoreDNS + Unbound), un servidor DHCP y un servidor web; resolver nombres entre contenedores con mi propio DNS; depurar con `dig` y `tcpdump`.

- [ ] **Cap. 5. Routing dinámico y segmentación**
  - **Objetivos:** VLANs (802.1Q), trunking, OSPF, BGP y nociones de SD-WAN.
  - **Lab:** Topología multi-router con containerlab y FRRouting; levantar OSPF entre tres routers, luego BGP entre dos "sistemas autónomos"; simular la caída de un enlace y observar la convergencia.

- [ ] **Cap. 6. NAT, proxies y balanceo**
  - **Objetivos:** SNAT, DNAT, PAT, port forwarding, hairpin NAT, proxies forward y reverse, balanceadores L4 frente a L7.
  - **Lab:** Router Linux con reglas de SNAT y DNAT en nftables para que una red privada salga a internet y para publicar un servicio interno; reverse proxy con nginx y balanceo con HAProxy entre varias réplicas, con health checks.

## Módulo 2 — Seguridad de redes

- [ ] **Cap. 7. Firewalls**
  - **Objetivos:** Stateless frente a stateful, conntrack, cadenas y tablas de iptables/nftables, política por defecto deny, zonas, DMZ y microsegmentación.
  - **Lab:** Contenedor firewall con nftables que separa tres zonas (WAN, DMZ, LAN) y aplica una matriz de flujos permitidos que yo diseño; luego, OPNsense en VM con la misma política vía interfaz gráfica. Cada regla debe tener una prueba que demuestre que funciona y otra que demuestre que bloquea lo que debe.

- [ ] **Cap. 8. VPN y túneles**
  - **Objetivos:** IPsec (IKEv2), WireGuard, túneles SSH (local, remote y dynamic), GRE y split tunneling.
  - **Lab:** VPN site-to-site con WireGuard entre dos "sucursales" en Docker; el mismo escenario con strongSwan; pivoting con túneles SSH.

- [ ] **Cap. 9. Detección en red**
  - **Objetivos:** IDS frente a IPS, firmas frente a anomalías, NetFlow, análisis de PCAPs.
  - **Lab:** Suricata y Zeek observando el tráfico del laboratorio; escribir reglas propias de Suricata que detecten escaneos y tráfico sospechoso que yo mismo genero.

## Módulo 3 — Fundamentos de seguridad, criptografía e identidad

- [ ] **Cap. 10. Principios y modelado de amenazas**
  - **Objetivos:** Tríada CIA, defensa en profundidad, Zero Trust, superficie de ataque, STRIDE, árboles de ataque y gestión de riesgo.
  - **Lab:** Modelado de amenazas completo de la red construida en los capítulos 1 a 9, con diagrama de flujo de datos y plan de mitigaciones priorizado.

- [ ] **Cap. 11. Criptografía aplicada**
  - **Objetivos:** Hashing, HMAC, cifrado simétrico y asimétrico, intercambio de claves, firmas digitales, PKI, X.509, cadenas de confianza, TLS 1.2 frente a 1.3, mTLS y gestión de secretos.
  - **Lab:** Crear con OpenSSL o step-ca una CA raíz e intermedia propias; emitir certificados para mis servicios; configurar TLS y luego mTLS en nginx; analizar el handshake TLS en Wireshark; revocar un certificado.

- [ ] **Cap. 12. Hardening de sistemas**
  - **Objetivos:** Usuarios, grupos, permisos, SUID, sudoers, SSH seguro, servicios mínimos, CIS Benchmarks, auditd, SELinux/AppArmor (conceptos) y equivalentes en Windows.
  - **Lab:** Contenedor o VM "mal configurado" que yo debo auditar con Lynis y corregir hasta alcanzar un puntaje objetivo; endurecer un servidor SSH (solo claves, sin root, fail2ban).

- [ ] **Cap. 13. Identidad y mínimo privilegio**
  - **Objetivos:** AuthN frente a AuthZ, RBAC, ABAC, ReBAC, OAuth 2.0, OIDC, SAML, JWT, MFA, federación, cuentas de servicio, Just-In-Time access, separación de funciones y gestión de secretos.
  - **Lab (en varias partes):** (a) permisos de Linux y sudoers con mínimo privilegio para tres perfiles (dev, operador, auditor); (b) roles y grants en PostgreSQL para una aplicación que solo pueda hacer lo que necesita; (c) Keycloak como IdP con OIDC para una app de ejemplo, con roles y grupos; (d) Vault en modo dev con políticas y secretos dinámicos; (e) Kubernetes RBAC en kind con ServiceAccounts de mínimo privilegio, verificado con `kubectl auth can-i`; (f) políticas en OPA/Rego. En cada parte debo demostrar también qué ocurre cuando se otorgan permisos de más.

## Módulo 4 — Seguridad ofensiva y de aplicaciones (siempre en laboratorio propio)

- [ ] **Cap. 14. Reconocimiento y escaneo**
  - **Objetivos:** Metodologías (PTES, OSSTMM), OSINT (solo teoría y sobre objetivos ficticios), nmap a fondo, enumeración de servicios y gestión de vulnerabilidades (CVE, CVSS, EPSS).
  - **Lab:** Escanear mi propia red de laboratorio con nmap (todas las técnicas principales) y ver cómo lo detecta Suricata; escaneo de vulnerabilidades con OpenVAS/Greenbone Community.

- [ ] **Cap. 15. OWASP Top 10 (web)**
  - **Objetivos:** Cada categoría del OWASP Top 10 vigente: causa raíz, explotación, detección y corrección en código.
  - **Lab:** OWASP Juice Shop, DVWA y WebGoat con OWASP ZAP y Burp Community: inyección SQL, XSS (reflejado, almacenado y DOM), control de acceso roto/IDOR, SSRF, deserialización insegura, misconfiguration, componentes vulnerables. Para cada vulnerabilidad: explotar, luego corregir el código de una app vulnerable mínima en Python (Flask o FastAPI) que me des, y escribir un test que demuestre la corrección.

- [ ] **Cap. 16. WAF y protección de aplicaciones**
  - **Objetivos:** WAF en modo detección frente a bloqueo, OWASP Core Rule Set, paranoia levels, anomaly scoring, falsos positivos, rate limiting y protección de bots.
  - **Lab:** Nginx con ModSecurity y OWASP CRS delante de Juice Shop; repetir los ataques del capítulo 15 y ver qué se bloquea; ajustar el paranoia level; escribir exclusiones para falsos positivos y reglas propias.

- [ ] **Cap. 17. Seguridad de APIs**
  - **Objetivos:** OWASP API Security Top 10, BOLA, BFLA, mass assignment, ataques a JWT, rate limiting y validación de esquemas.
  - **Lab:** Atacar y luego asegurar una API vulnerable (crAPI o una API de ejemplo en FastAPI que me des).

- [ ] **Cap. 18. Explotación y escalada de privilegios**
  - **Objetivos:** Ciclo de explotación, Metasploit Framework, escalada de privilegios en Linux y Windows (conceptos), movimiento lateral y persistencia.
  - **Lab:** Metasploitable 2/3 y máquinas de VulnHub en red host-only; escalada en Linux usando las malas configuraciones que corregí en el capítulo 12; informe de pentest con hallazgos, evidencia, CVSS y recomendaciones.

## Módulo 5 — Defensa, operaciones y DevSecOps

- [ ] **Cap. 19. Contenedores y Kubernetes**
  - **Objetivos:** Seguridad de imágenes, escaneo de vulnerabilidades, rootless, capabilities, seccomp, NetworkPolicies, Pod Security Standards, admission control y seguridad en runtime.
  - **Lab:** Escanear imágenes con Trivy; ejecutar Docker Bench for Security; en kind, aplicar NetworkPolicies default-deny y Pod Security Standards; detectar una shell dentro de un pod con Falco.

- [ ] **Cap. 20. Monitoreo y SIEM**
  - **Objetivos:** Logging centralizado, syslog, normalización, correlación, reglas de detección (Sigma), MITRE ATT&CK, métricas del SOC.
  - **Lab:** Desplegar Wazuh (o OpenSearch + Fluent Bit) recibiendo logs de todo el laboratorio; escribir reglas que detecten los ataques de los capítulos 14 a 18; mapear cada detección a ATT&CK.

- [ ] **Cap. 21. Respuesta a incidentes y forense**
  - **Objetivos:** Ciclo NIST SP 800-61, triage, contención, cadena de custodia, forense de memoria y disco, líneas de tiempo y postmortem.
  - **Lab:** Te pido un incidente simulado; me das un escenario con artefactos (logs, PCAP, volcado de memoria de prueba) y debo investigarlo con Wireshark, Zeek y Volatility y entregar un informe.

- [ ] **Cap. 22. DevSecOps y cadena de suministro**
  - **Objetivos:** SAST, DAST, SCA, detección de secretos, escaneo de IaC, SBOM, firma de artefactos, SLSA y policy as code.
  - **Lab:** Pipeline local con GitHub Actions ejecutado con `act` (o un Makefile) que corra Semgrep, gitleaks, Trivy, Checkov sobre Terraform y ZAP baseline; generar el SBOM con Syft y firmar la imagen con cosign; hacer fallar el pipeline a propósito y corregirlo.

## Módulo 6 — Gobierno e integración

- [ ] **Cap. 23. Gobierno, riesgo y cumplimiento**
  - **Objetivos:** NIST CSF 2.0, ISO 27001, CIS Controls, PCI DSS y lineamientos regulatorios del sector financiero, gestión de riesgos, políticas, BCP/DRP y comunicación con el negocio.
  - **Lab:** Análisis de brechas (gap analysis) de mi laboratorio contra CIS Controls y un plan de remediación priorizado por riesgo.

- [ ] **Cap. 24. Proyecto final: red empresarial segura, Red Team frente a Blue Team**
  - **Objetivos:** Diseñar y construir desde cero, con docker compose o containerlab, una empresa ficticia: DMZ con app web detrás de WAF y reverse proxy, LAN interna, VPN site-to-site, IdP con SSO, firewall con microsegmentación, SIEM, IDS y pipeline DevSecOps. Documentar la arquitectura y el modelo de amenazas. Después, ataco mi propia red como Red Team y la defiendo como Blue Team, y entrego un informe ejecutivo y uno técnico. La evaluación es con una rúbrica de nivel profesional.
