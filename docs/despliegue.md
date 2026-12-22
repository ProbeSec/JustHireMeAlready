# Despliegue en el VPS (Ubuntu 24.04)

La app queda accesible **solo desde tu red de Tailscale**. No se modifican `ufw` ni `/etc/ufw/after.rules`.

> **La app no tiene inicio de sesión.** Cualquiera que llegue al puerto 8000 puede leer, cambiar y borrar candidaturas. La única protección es la red: la IP de Tailscale y la ACL (paso 5).

Los comandos son para el VPS salvo que se indique otra cosa. Todos los comandos `docker` llevan `sudo`: el usuario no está en el grupo `docker` a propósito, porque pertenecer a él equivale a ser root.

Comprobado en el VPS el 22/12/2026.

## 1. Comprobaciones previas

```bash
sudo docker version && sudo docker compose version
tailscale ip -4                  # la IP que usarás
free -h                          # hacen falta unos 256 MB libres además de Wazuh
sudo ss -ltnp 'sport = :8000'    # no debe salir nada
```

Comprueba que el UID/GID 10642 está libre. **Los cuatro comandos no deben mostrar nada:**

```bash
getent passwd 10642
getent group 10642
ps -eo uid,gid,cmd | awk '$1==10642 || $2==10642'
sudo docker ps -aq | xargs -r sudo docker inspect --format '{{.Name}} {{.Config.User}}' | grep 10642
```

Si está ocupado, elige otro número alto y ponlo en `JHMA_UID` (paso 3).

Guarda el estado actual del cortafuegos para comprobar al final que no ha cambiado:

```bash
sudo sha256sum /etc/ufw/after.rules > ~/antes-after.rules.sha256
sudo iptables -S DOCKER-USER > ~/antes-docker-user.txt
```

## 2. Llevar el código

En tu PC, haz commit y push de los cambios (sin eso, el VPS clonaría la versión antigua). Después, en el VPS:

```bash
git clone -b con-claude https://github.com/ProbeSec/JustHireMeAlready.git
cd JustHireMeAlready
```

Si ya has fusionado la rama en `main`, quita `-b con-claude`. Todos los comandos `sudo docker compose` se ejecutan desde esta carpeta.

## 3. Configurar

```bash
cp .env.example .env
sed -i "s/^JHMA_TAILSCALE_IP=.*/JHMA_TAILSCALE_IP=$(tailscale ip -4)/" .env
chmod 600 .env
cat .env
```

`JHMA_TAILSCALE_IP` debe ser una dirección `100.x.y.z`. **Nunca pongas `0.0.0.0` ni la IP pública**: Docker publica los puertos saltándose las reglas normales de `ufw`.

### Arranque tras un reinicio

Al arrancar el VPS, Docker puede iniciarse antes de que exista la IP de Tailscale; el contenedor fallaría y no se reintentaría. Este ajuste del kernel permite reservar una IP que todavía no está:

```bash
sysctl net.ipv4.ip_nonlocal_bind      # anota el valor actual (normalmente 0)
echo 'net.ipv4.ip_nonlocal_bind=1' | sudo tee /etc/sysctl.d/99-jhma.conf
sudo sysctl -p /etc/sysctl.d/99-jhma.conf
```

`-p` carga solo ese archivo; `sysctl --system` recargaría los ajustes de todo el servidor.

El ajuste en sí afecta a todo el servidor (cualquier proceso podrá reservar IPs que aún no tiene), pero no abre ningún puerto.

## 4. Levantar y verificar

```bash
sudo docker compose up -d --build
sudo docker compose ps
sudo docker compose logs --tail 20 app
sudo docker inspect "$(sudo docker compose ps -q app)" --format 'user={{.Config.User}} capdrop={{.HostConfig.CapDrop}} mem={{.HostConfig.Memory}} restart={{.HostConfig.RestartPolicy.Name}}'
```

Debe mostrar `user=10642:10642 capdrop=[ALL] mem=268435456 restart=unless-stopped`.

Desde otro equipo del tailnet, abre `http://<IP-de-Tailscale>:8000/`.

**Si no carga desde el tailnet**, puede que tus reglas `DOCKER-USER` estén cortando el tráfico. Míralas sin cambiar nada:

```bash
sudo iptables -L DOCKER-USER -n -v --line-numbers
```

La regla que haría falta, **antes de cualquier `DROP`**, sería esta:

```
-A DOCKER-USER -i tailscale0 -p tcp -m conntrack --ctorigdst <IP-de-Tailscale> --ctorigdstport 8000 -j RETURN
```

Permite únicamente lo que entra por Tailscale hacia esa IP y ese puerto. **No la añadas todavía:** el sitio correcto depende de tus reglas actuales, así que revísalas antes (o pásame la salida y lo vemos).

## 5. Regla ACL en Tailscale

En la consola de administración → **Access controls**. **Guarda una copia de la política actual** y añade estas entradas a las que ya tengas, sin sustituir el archivo. El origen son tus equipos y el destino, la etiqueta del servidor:

```jsonc
{
  "hosts": {
    "mi-pc":    "100.a.b.c",          // IP de Tailscale de cada equipo desde el que entras
    "mi-movil": "100.d.e.f",
  },
  "tagOwners": {
    "tag:lab-server": ["autogroup:admin"],
  },
  "acls": [
    {"action": "accept", "src": ["mi-pc", "mi-movil"], "dst": ["tag:lab-server:8000"]},
  ],
  "tests": [
    {"src": "mi-pc", "accept": ["tag:lab-server:8000"]},
    {"src": "mi-movil", "accept": ["tag:lab-server:8000"]},
  ],
}
```

Si tu política usa `grants` en lugar de `acls`, el equivalente es:

```jsonc
"grants": [
  {"src": ["mi-pc", "mi-movil"], "dst": ["tag:lab-server"], "ip": ["tcp:8000"]},
],
```

El VPS tiene que llevar la etiqueta `tag:lab-server` (**Machines** → el servidor → **Edit ACL tags**). Al etiquetarlo deja de pertenecer a tu usuario, así que las reglas que lo alcanzaban por usuario dejan de aplicarse: revisa antes las de SSH y demás.

Las reglas solo **permiten**. Mientras exista una regla que lo permita todo (`"src": ["*"]` hacia `"*:*"`), esta no restringe nada. Antes de quitar esa regla general, añade reglas para todo lo demás que usas por Tailscale (SSH, el panel de Wazuh, los agentes en 1514/1515…) o **podrías quedarte sin acceso al VPS**. Ten a mano la consola web de tu proveedor.

## 6. Comprobar que no es accesible desde internet

**En el VPS**, el puerto solo debe escuchar en la IP de Tailscale:

```bash
sudo ss -ltn 'sport = :8000'   # solo 100.x.y.z:8000; ni 0.0.0.0, ni [::], ni la IP pública
sudo docker compose port app 8000
```

**Desde fuera**, con un equipo sin Tailscale (o con Tailscale desconectado), por ejemplo un móvil con datos:

```bash
curl -v --connect-timeout 5 http://<IP-publica>:8000/
curl -v --connect-timeout 5 -g 'http://[<IPv6-publica>]:8000/'   # si el VPS tiene IPv6
nmap -Pn -p 8000 <IP-publica>                                    # "filtered" o "closed"
```

Los `curl` deben **fallar**. Abrir `http://<IP-de-Tailscale>:8000/` sin Tailscale también debe fallar.

**Control: desde la red normal de Docker.** Hazlo antes que la prueba de Cowrie:

```bash
sudo docker run --rm python:3.13-slim \
  python -c "import urllib.request; urllib.request.urlopen('http://$(tailscale ip -4):8000/', timeout=5); print('ACCESIBLE')"
```

Debe decir `ACCESIBLE`. Si falla, la prueba siguiente no vale: un error podría deberse a la imagen, al comando o a la app parada, y no al aislamiento. Ten en cuenta que esto significa que los contenedores de esa red llegan a la app.

**Desde la red de Cowrie**, porque un honeypot comprometido no debe llegar a la app:

```bash
sudo docker ps --format '{{.Names}}'                     # busca el contenedor de Cowrie
sudo docker inspect <contenedor-cowrie> --format '{{range $red, $v := .NetworkSettings.Networks}}{{$red}} {{end}}'
sudo docker run --rm --network <red-de-cowrie> python:3.13-slim \
  python -c "import urllib.request; urllib.request.urlopen('http://$(tailscale ip -4):8000/', timeout=5); print('ACCESIBLE')"
```

Debe terminar en error. Si imprime `ACCESIBLE`, o si Cowrie usa la red `host`, para la app (`sudo docker compose stop`) y revisemos el aislamiento antes de seguir.

Por último, el cortafuegos debe seguir igual. **Ninguno de los dos comandos debe mostrar diferencias:**

```bash
sudo sha256sum -c ~/antes-after.rules.sha256
sudo iptables -S DOCKER-USER | diff ~/antes-docker-user.txt -
```

## 7. Probar un reinicio

Reinicia **todo el servidor**, también Wazuh y Cowrie: elige un buen momento, haz antes una copia (paso 8) y ten a mano la consola web de tu proveedor.

**Antes**, comprueba y apunta:

```bash
systemctl is-enabled docker tailscaled        # los dos: enabled
sysctl net.ipv4.ip_nonlocal_bind              # 1
sudo docker compose ps                        # app en marcha
sudo docker ps --format '{{.Names}}' | sort > ~/antes-contenedores.txt
curl -s http://$(tailscale ip -4):8000/candidaturas | python3 -c "import json,sys; print(len(json.load(sys.stdin)))"   # número de candidaturas
sudo reboot
```

**Después**, vuelve a entrar y, **sin arrancar nada a mano**:

```bash
uptime -s                                     # confirma que se ha reiniciado
cd JustHireMeAlready
sysctl net.ipv4.ip_nonlocal_bind              # sigue en 1
sudo docker compose ps                        # app en marcha
sudo ss -ltn 'sport = :8000'                  # solo la IP de Tailscale
sudo docker ps --format '{{.Names}}' | sort | diff ~/antes-contenedores.txt -   # sin diferencias
curl -s http://$(tailscale ip -4):8000/candidaturas | python3 -c "import json,sys; print(len(json.load(sys.stdin)))"   # el mismo número
sudo sha256sum -c ~/antes-after.rules.sha256
sudo iptables -S DOCKER-USER | diff ~/antes-docker-user.txt -
```

Abre también la app desde otro equipo del tailnet.

## 8. Copia y restauración de la base de datos

### Copia (con la app en marcha)

```bash
mkdir -p ~/copias && chmod 700 ~/copias
(umask 077; sudo docker compose exec -T app python -c "import sqlite3,sys; o=sqlite3.connect('file:/app/data/candidaturas.db?mode=ro',uri=True); m=sqlite3.connect(':memory:'); o.backup(m); sys.stdout.buffer.write(m.serialize())" > ~/copias/candidaturas-$(date +%F-%H%M).db)
ls -l ~/copias
```

Comprueba que la copia está sana (debe decir `ok`):

```bash
python3 -c "import sqlite3,sys; print(sqlite3.connect(sys.argv[1]).execute('PRAGMA integrity_check').fetchone()[0])" ~/copias/<archivo>.db
```

Guarda alguna copia **fuera del VPS**. Desde tu PC: `scp usuario@<IP-de-Tailscale>:copias/<archivo>.db .`

### Restauración

Sustituye todos los datos actuales por los de la copia. Haz antes una copia del estado actual.

```bash
sudo docker compose stop app
sudo docker compose run --rm -T --no-deps app sh -c 'rm -f /app/data/candidaturas.db-journal && cat > /app/data/candidaturas.db' < ~/copias/<archivo>.db
sudo docker compose start app
```

El mismo procedimiento sirve para subir la base de datos que tienes en tu PC (cópiala al VPS con `scp`, con la app local parada).

## 9. Actualizar

Haz una copia (paso 8), apunta la versión actual y después actualiza:

```bash
git rev-parse HEAD | tee ~/version-anterior.txt
git pull
sudo docker compose up -d --build
```

### Volver a la versión anterior

```bash
git checkout "$(cat ~/version-anterior.txt)"
sudo docker compose up -d --build
```

Los datos siguen en el volumen. Si la versión nueva cambió el esquema de la base de datos, restaura además la copia (paso 8).

Git queda en modo *detached HEAD*. Antes de volver a actualizar, regresa a la rama con `git switch con-claude` (o `main`, si ya la has fusionado).

## 10. Deshacer el despliegue

1. Haz una copia (paso 8) y llévala fuera del VPS.
2. Para y elimina el contenedor y la red. **Los datos se conservan** en el volumen:
   ```bash
   sudo docker compose down
   ```
3. Solo si quieres borrar también los datos, **sin vuelta atrás**:
   ```bash
   sudo docker compose down -v
   sudo docker image rm justhiremealready:local
   ```
4. Quita el ajuste del kernel (usa el valor que anotaste en el paso 3):
   ```bash
   sudo rm /etc/sysctl.d/99-jhma.conf
   sudo sysctl -w net.ipv4.ip_nonlocal_bind=0
   ```
5. En Tailscale, quita las entradas que añadiste en el paso 5 (o restaura la copia de la política).
6. Si añadiste alguna regla en `DOCKER-USER`, retírala.
7. Borra la carpeta del repo y, cuando ya no las necesites, `~/copias`.

No uses `docker system prune`: también borraría cosas paradas o sin uso de Wazuh y Cowrie.

## Usar Claude contra el VPS

En la configuración del servidor MCP (ver `README.md`), pon `JHMA_API_URL=http://<IP-de-Tailscale>:8000`.
