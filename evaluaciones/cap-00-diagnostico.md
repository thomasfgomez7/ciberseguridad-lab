# Capítulo 0. Examen diagnóstico

- **Fecha de inicio:** 2026-12-16
- **Estado:** en curso

## Reglas

- Son 30 preguntas en 3 bloques de 10. Sin buscar en internet ni usar IA: el examen no se aprueba ni se desaprueba, sirve para calibrar el ritmo.
- "No sé" es una respuesta válida. Adivinar sin avisar arruina el diagnóstico.
- Agregá tu confianza en cada respuesta: **A** (alta), **M** (media) o **B** (baja). Un error con confianza alta es lo más valioso que podemos encontrar.
- De 1 a 4 líneas por respuesta alcanzan.

## Puntaje

| Resultado | Puntos |
|---|---|
| Correcta y precisa | 1 |
| Parcial | 0,5 |
| Incorrecta o "no sé" | 0 |

Un capítulo queda marcado como *fast-track* si todas sus preguntas suman 1 punto con confianza A o M. Aun así, se hace su evaluación completa.

---

## Bloque A. Redes (capítulos 1 a 7)

**1. (Cap. 1)** El host A (`10.0.1.10/24`) le hace ping al host B (`10.0.2.20/24`) a través de un router. Cuando la trama sale de A, ¿a quién pertenecen la MAC de destino y la IP de destino? ¿Cuáles de esas dos direcciones cambian cuando el router reenvía el paquete hacia B?

> Respuesta: 
> Confianza:

**2. (Cap. 1)** Verdadero o falso, con justificación: "Un atacante en internet puede hacer ARP spoofing contra los equipos de mi LAN".

> Respuesta:
> Confianza:

**3. (Cap. 2)** Para la dirección `10.20.30.77/27`, calculá a mano la dirección de red, la de broadcast y la cantidad de hosts utilizables.

> Respuesta:
> Confianza:

**4. (Cap. 2)** Un router tiene esta tabla:

```
default        via 10.0.0.1
10.1.0.0/16    via 10.0.0.2
10.1.5.0/24    via 10.0.0.3
```

¿Por qué next hop sale un paquete hacia `10.1.5.200`? ¿Y uno hacia `10.1.6.1`? ¿Qué regla aplica el router para decidir?

> Respuesta:
> Confianza:

**5. (Cap. 3)** Probás dos puertos TCP de un servidor. En el primero recibís "connection refused" al instante. El segundo queda colgado hasta el timeout. ¿Qué paquete recibiste, o no, en cada caso? ¿Qué te sugiere sobre lo que hay del otro lado?

> Respuesta:
> Confianza:

**6. (Cap. 3)** Un servidor acumula miles de sockets en estado `CLOSE_WAIT`. ¿Cuál es la causa más probable? Justificá.

- a) El cliente nunca envió el FIN.
- b) La aplicación del servidor no cierra el socket después de que el cliente cerró su lado.
- c) Es el comportamiento normal tras cerrar una conexión; se limpia solo después de un tiempo fijo.
- d) Un firewall está descartando los SYN.

> Respuesta:
> Confianza:

**7. (Cap. 4)** Tu laptop pide `www.ejemplo.com` a su resolver recursivo, que tiene la caché vacía. ¿A qué servidores consulta el resolver, en qué orden, y qué le responde cada uno?

> Respuesta:
> Confianza:

**8. (Cap. 5)** Dos hosts están conectados al mismo switch: uno en la VLAN 10 con `192.168.1.10/24` y otro en la VLAN 20 con `192.168.1.20/24`. ¿Se pueden hacer ping? ¿Qué pasa exactamente con el primer paquete que intenta enviar A?

> Respuesta:
> Confianza:

**9. (Cap. 6)** Tenés una red privada detrás de un router Linux. Querés (1) que salga a internet y (2) publicar un servidor web interno. ¿Qué tipo de NAT usás en cada caso, qué dirección se reescribe y en qué hook de netfilter se aplica (`prerouting` o `postrouting`)? ¿Por qué tiene que ser en ese hook?

> Respuesta:
> Confianza:

**10. (Cap. 7)** En un firewall stateless (como las Network ACL de AWS) permitís solo la salida a TCP 443, pero ninguna conexión HTTPS funciona. Con la misma regla en un firewall stateful, sí. ¿Por qué? ¿Qué regla concreta falta en el primero?

> Respuesta:
> Confianza:

---

## Bloque B. VPN, detección, criptografía, identidad y reconocimiento (capítulos 8 a 14)

**11. (Cap. 8)** En un cliente WireGuard, ¿qué efecto tiene `AllowedIPs = 0.0.0.0/0` en el peer? ¿Qué cambiarías para enviar por el túnel solo el tráfico hacia `10.8.0.0/16`, y cómo se llama esa configuración?

> Respuesta:
> Confianza:

**12. (Cap. 9)** ¿Qué diferencia hay entre un IDS y un IPS en cuanto a su ubicación en la red y a la consecuencia de un falso positivo? ¿Qué puede ver cualquiera de los dos en una conexión TLS que no descifra?

> Respuesta:
> Confianza:

**13. (Cap. 10)** Asigná la categoría principal de STRIDE a cada caso y justificá en una línea:

- a) Un usuario niega haber aprobado una transferencia y no existe ningún registro que lo demuestre.
- b) Un bucket público expone datos de clientes.
- c) Un usuario común modifica su rol en una cookie y obtiene acceso de administrador.

> Respuesta:
> Confianza:

**14. (Cap. 11)** Una aplicación guarda las contraseñas como `SHA-256(salt + contraseña)`, con un salt aleatorio por usuario. ¿Qué problema resuelve el salt y qué problema sigue abierto? ¿Qué usarías en su lugar?

> Respuesta:
> Confianza:

**15. (Cap. 11)** Un atacante graba hoy el tráfico TLS 1.3 de tu servidor (handshake completo con certificado, sin PSK) y dentro de un año roba la clave privada del certificado. ¿Puede descifrar lo que grabó? ¿Por qué? ¿Cómo se llama esta propiedad?

> Respuesta:
> Confianza:

**16. (Cap. 12)** En una auditoría encontrás este archivo. ¿Qué significa la `s`, y por qué es un riesgo si el programa ejecuta `tar` sin ruta absoluta?

```
-rwsr-xr-x 1 root root 16784 backup
```

> Respuesta:
> Confianza:

**17. (Cap. 13)** Una aplicación recibe un *access token* de OAuth 2.0 y lo toma como prueba de quién es el usuario que inició sesión. ¿Por qué es un error? ¿Qué agrega OIDC para resolverlo?

> Respuesta:
> Confianza:

**18. (Cap. 13)** Verdadero o falso, con justificación: "Como mi JWT está firmado con RS256, puedo guardar datos sensibles en el payload sin que el usuario los lea".

> Respuesta:
> Confianza:

**19. (Cap. 14)** Un escaneo `nmap -sS` informa tres puertos: uno `open`, uno `closed` y uno `filtered`. ¿Qué respuesta recibió nmap en cada caso?

> Respuesta:
> Confianza:

**20. (Cap. 14)** Tenés dos vulnerabilidades para corregir y solo podés atender una hoy:

- X: CVSS 9.8, EPSS 0,1 %, en un servidor interno aislado.
- Y: CVSS 7.5, EPSS 92 %, en un servidor expuesto a internet.

¿Cuál corregís primero? ¿Qué mide cada métrica?

> Respuesta:
> Confianza:

---

## Bloque C. Aplicaciones, defensa, DevSecOps y gobierno (capítulos 15 a 23)

**21. (Cap. 15)** ¿Qué vulnerabilidad tiene este código? Escribí un valor de `usuario` que la demuestre y la versión corregida de la consulta.

```python
cur.execute(f"SELECT id, email FROM usuarios WHERE nombre = '{usuario}'")
```

> Respuesta:
> Confianza:

**22. (Cap. 15)** Una aplicación descarga la imagen de perfil desde una URL que escribe el usuario. ¿Qué vulnerabilidad habilita? ¿Por qué suele ser más grave si corre en una VM cloud? Proponé dos mitigaciones en capas distintas.

> Respuesta:
> Confianza:

**23. (Cap. 16)** Tu WAF con OWASP CRS bloquea un formulario legítimo porque el campo "comentario" contiene texto parecido a SQL. ¿Qué hacés? Justificá por qué descartás las otras opciones.

- a) Desactivar la regla en todo el sitio.
- b) Pasar el WAF a modo detección de forma permanente.
- c) Excluir ese parámetro de esa regla, solo en esa ruta.
- d) Subir el paranoia level.

> Respuesta:
> Confianza:

**24. (Cap. 17)** Autenticado como el cliente 1234, cambiás `GET /api/cuentas/1234` por `GET /api/cuentas/1235` y ves la cuenta de otra persona. ¿Cómo se llama la falla? ¿Qué control exacto falta, y por qué usar UUID en lugar de números consecutivos no la corrige?

> Respuesta:
> Confianza:

**25. (Cap. 18)** En tu laboratorio conseguís una shell como `www-data` en un servidor Linux. Nombrá tres cosas que revisarías para escalar a root y qué buscarías en cada una.

> Respuesta:
> Confianza:

**26. (Cap. 19)** Un contenedor no es `privileged` y corre sin capabilities adicionales, pero su proceso es root y tiene montado `/var/run/docker.sock`. ¿Puede tomar control del host? Explicá cómo o por qué no.

> Respuesta:
> Confianza:

**27. (Cap. 20)** En los logs aparecen 200 intentos fallidos de SSH en 3 minutos desde una misma IP, y después uno exitoso. Describí la lógica de una regla que lo detecte, un posible falso positivo y la táctica o técnica de MITRE ATT&CK a la que corresponde.

> Respuesta:
> Confianza:

**28. (Cap. 21)** Confirmás que un servidor está comprometido y que el atacante sigue conectado. Un compañero propone apagarlo ya mismo. ¿Qué evidencia se perdería? ¿Qué harías en su lugar, y en qué orden?

> Respuesta:
> Confianza:

**29. (Cap. 22)** Un desarrollador subió una clave de API a un repositorio y la borró en el commit siguiente. ¿Está resuelto? Ordená las acciones que tomarías y proponé un control para que no se repita.

> Respuesta:
> Confianza:

**30. (Cap. 23)** Un riesgo se puede tratar de cuatro formas. Nombralas y da un ejemplo de cada una para este caso: "una aplicación crítica corre sobre un sistema operativo sin soporte".

> Respuesta:
> Confianza:

---

## Corrección

Pendiente.
