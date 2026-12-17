# Installation and deployment

Looking Glass is one Python process that serves the admin portal (port 5000)
and the viewer portal (port 5100). It needs Python 3.14 or newer, stores its
data in SQLite and in image files, and needs no other services.

Run exactly one server process per data directory. Never run two installations
(for example a native one and a container) against the same data.

## Quick start (development or a single machine)

The launcher scripts create `.venv`, install `requirements.txt` when it changed,
and start the server:

```bash
./run.sh            # Linux / macOS
run.bat             # Windows (cmd)
./run.ps1           # Windows (PowerShell)
```

`--install` forces a dependency install, `--no-install` skips it (for offline
use); other arguments are passed to the CLI. `LG_PYTHON` selects the Python
executable.

Manually:

```bash
python3.14 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp config.example.yaml config.yaml    # optional
.venv/bin/python python/main.py
```

Without `--config` or `LG_CONFIG`, the server reads `config.yaml` in the
repository root if it exists and stores data in `data/` there. The initial
superadmin password is printed in the log on the first start
([Getting started](../user/getting-started.md#first-sign-in)).

## Native installation with systemd (RHEL, Rocky Linux)

The production layout keeps code, configuration and data apart:

| Purpose | Location |
|---|---|
| Application and virtual environment | `/opt/looking-glass` |
| Configuration | `/etc/looking-glass/config.yaml` |
| Data (database, artwork, cache) | `/var/lib/looking-glass` |

### Install

```bash
sudo dnf install git python3.14
sudo useradd --system --user-group --home-dir /opt/looking-glass \
  --no-create-home lookingglass
sudo git clone https://github.com/dajomas/Looking-Glass.git /opt/looking-glass
cd /opt/looking-glass
# check out the branch, tag or commit to deploy
sudo python3.14 -m venv .venv
sudo .venv/bin/pip install -r requirements.txt
```

The service account needs read access to the checkout and the virtual
environment, not write access.

### Configure

```bash
sudo install -d -o root -g lookingglass -m 0750 /etc/looking-glass
sudo install -o root -g lookingglass -m 0640 \
  docs/examples/config.production.yaml /etc/looking-glass/config.yaml
sudoedit /etc/looking-glass/config.yaml
```

Do not repeat the copy on an existing installation; it would overwrite the
configuration. The example sets:

```yaml
server:
  host: 0.0.0.0          # 127.0.0.1 when only a local reverse proxy connects
  admin_port: 5000
  viewer_port: 5100
storage:
  data_dir: /var/lib/looking-glass
  database: looking_glass.db
security:
  secure_cookies: false  # true when served over HTTPS
```

The server does not look in `/etc` by itself: pass `--config` or set
`LG_CONFIG`. See [Configuration](configuration.md) for all keys.

To let DMs connect campaigns to Scrying Glass, see
[Scrying Glass connections](#scrying-glass-connections) after the installation.

### Run as a service

```bash
sudo install -d -m 0750 -o lookingglass -g lookingglass /var/lib/looking-glass
sudo install -m 0644 docs/examples/looking-glass.service \
  /etc/systemd/system/looking-glass.service
sudo systemctl daemon-reload
sudo systemctl enable --now looking-glass.service
sudo systemctl status looking-glass.service --no-pager
```

The unit (`docs/examples/looking-glass.service`) runs
`/opt/looking-glass/.venv/bin/python python/main.py --config /etc/looking-glass/config.yaml serve`
as `lookingglass`, with `ProtectSystem=strict` and write access only to
`/var/lib/looking-glass`. If the data directory or database lives elsewhere,
adjust `ReadWritePaths` and the ownership. If the checkout moves, adjust
`WorkingDirectory` and `ExecStart`.

Find the initial credentials with:

```bash
sudo journalctl -u looking-glass.service --no-pager | grep -A3 "initial superadmin"
```

## Podman

The `Containerfile` builds an image based on `python:3.14-slim` that runs as an
unprivileged user, keeps data in `/app/data` (`LG_DATA_DIR=/app/data`), exposes
5000 and 5100 and has a health check on `/healthz`.

```bash
sudo install -d -o root -g "$(id -g)" -m 0750 /etc/looking-glass
sudo install -o root -g "$(id -g)" -m 0640 \
  docs/examples/config.production.yaml /etc/looking-glass/config.yaml
sudo install -d -o "$(id -u)" -g "$(id -g)" -m 0750 /var/lib/looking-glass

podman build -t looking-glass -f Containerfile .
podman run -d --name looking-glass \
  --userns=keep-id --user "$(id -u):$(id -g)" \
  -e LG_CONFIG=/etc/looking-glass/config.yaml \
  -e LG_DATA_DIR=/app/data \
  -p 5000:5000 -p 5100:5100 \
  -v /etc/looking-glass/config.yaml:/etc/looking-glass/config.yaml:ro,Z \
  -v /var/lib/looking-glass:/app/data:Z \
  looking-glass
podman logs looking-glass
```

`LG_DATA_DIR` overrides `storage.data_dir` from the file, so the container always
uses its mount. Behind a reverse proxy on the same host, publish
`-p 127.0.0.1:5000:5000 -p 127.0.0.1:5100:5100` instead. For start at boot, use a
Podman Quadlet unit; the supplied systemd unit is for the native installation.

## Scrying Glass connections

DMs can connect a campaign to Scrying Glass with a campaign token
([Campaigns and maps](../user/campaigns-and-maps.md#scrying-glass-connection)).
Looking Glass stores those tokens encrypted. Two things are needed, and the
campaign page explains which one is missing until both are in place.

### 1. Allow the Scrying Glass address

In `config.yaml`, list the Scrying Glass **admin origin**: scheme, host and port,
without a path. Use the address exactly as the Looking Glass server reaches
Scrying Glass; list several if it is reachable under several names.

```yaml
scrying_glass:
  connection_origins:
    - "http://192.168.1.20:3000"
```

### 2. Provide the encryption key

The key is a random secret of at least 32 characters, passed to the server in
the environment variable `LG_SECRET_KEY` (another name can be set with
`scrying_glass.secret_key_env`). It is never written to `config.yaml` or the
database. Generate one with either command:

```bash
openssl rand -base64 48
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

Then give it to the server in the way that matches how you run it.

**systemd service** (after [Run as a service](#run-as-a-service)): put the key in
a file only root can read, and point the service at it with a drop-in.

```bash
sudo install -o root -g root -m 0600 /dev/null /etc/looking-glass/secrets.env
echo "LG_SECRET_KEY=$(openssl rand -base64 48)" | sudo tee /etc/looking-glass/secrets.env >/dev/null
sudo mkdir -p /etc/systemd/system/looking-glass.service.d
printf '[Service]\nEnvironmentFile=/etc/looking-glass/secrets.env\n' | \
  sudo tee /etc/systemd/system/looking-glass.service.d/secrets.conf >/dev/null
sudo systemctl daemon-reload
sudo systemctl restart looking-glass.service
```

systemd reads the file as root before starting the service, so the
`lookingglass` account does not need access to it.

**`run.sh` or `python python/main.py` (Linux, macOS)**: export the variable in the
shell that starts the server, or put it on the same line.

```bash
export LG_SECRET_KEY='paste-the-generated-key-here'
./run.sh
```

To keep it between sessions without typing it, store it in a file outside the
repository that only you can read, and load it before starting:

```bash
(umask 077; openssl rand -base64 48 | sed 's/^/LG_SECRET_KEY=/' > ~/.looking-glass.env)
set -a; . ~/.looking-glass.env; set +a; ./run.sh
```

**Windows**: in PowerShell, `$env:LG_SECRET_KEY = 'paste-the-generated-key-here'`
before `.\run.ps1`; in cmd, `set LG_SECRET_KEY=paste-the-generated-key-here`
before `run.bat`. For a permanent setting use **System Properties → Environment
Variables** (a user variable of the account that runs Looking Glass).

**Podman**: pass it from a file with `--env-file`, or as a Podman secret.

```bash
podman run … --env-file /etc/looking-glass/secrets.env …
# or
openssl rand -base64 48 | tr -d '\n' | podman secret create lg_secret_key -
podman run … --secret lg_secret_key,type=env,target=LG_SECRET_KEY …
```

Use one key per installation and keep using the same one: every way above must
give the server exactly the same value (no extra spaces or line breaks), or
stored tokens can no longer be decrypted.

### Check and keep it

- Look at the start-up log. With `connection_origins` set, it shows either
  `Scrying Glass campaign connections: available for …` or a warning with the
  reason. The server reads its environment only when it starts: after setting
  or changing the key, restart it from a shell (or service) that has the
  variable. `export` matters: a plain `LG_SECRET_KEY=…` line without `export`
  is not passed on to the server.
- Open a campaign page, **Settings → Scrying Glass connection**. It shows the
  connect form when both settings are in place; otherwise it says what is
  missing (no allowed address, no key, or a key that is too short).
- Keep a copy of the key with your backups, separately from the data
  directory. If the key is lost or changed, stored tokens cannot be decrypted:
  each connected campaign shows an error and must be connected again with a new
  token.
- Never put the key in `config.yaml`, the repository, or a campaign backup.

## Networking

### Direct access on the LAN

Open the admin port only to trusted DM devices and the viewer port to the
player devices. With firewalld:

```bash
sudo firewall-cmd --permanent --add-port=5000/tcp --add-port=5100/tcp
sudo firewall-cmd --reload
```

### Reverse proxy (nginx)

Give each portal its own host name (or port) and terminate TLS in the proxy.
The viewer needs WebSocket forwarding for `/ws/`.

```nginx
map $http_upgrade $connection_upgrade {
    default upgrade;
    ''      close;
}

server {
    listen 443 ssl;
    server_name dm.example.lan;
    ssl_certificate     /path/to/fullchain.pem;
    ssl_certificate_key /path/to/privkey.pem;
    client_max_body_size 200m;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $http_host;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}

server {
    listen 443 ssl;
    server_name table.example.lan;
    ssl_certificate     /path/to/fullchain.pem;
    ssl_certificate_key /path/to/privkey.pem;

    location / {
        proxy_pass http://127.0.0.1:5100;
        proxy_set_header Host $http_host;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection $connection_upgrade;
        proxy_read_timeout 1h;
    }
}
```

With HTTPS, set `security.secure_cookies: true` and open only the proxy
(`firewall-cmd --permanent --add-service=https`). Keep `client_max_body_size`
above `storage.max_upload_mb`. On SELinux hosts nginx may need
`setsebool -P httpd_can_network_connect 1`.

Things the proxy must preserve:

- **Host**: `$http_host` keeps the external host and port. The login check
  compares the browser's origin with the request URL the application sees.
- **Origin and Referer** headers: sign-in requires a same-origin request
  ([Security](security.md#sign-in)); do not strip or rewrite them.
- **Forwarded scheme**: the launcher enables Uvicorn's proxy header handling,
  which trusts `X-Forwarded-*` only from the addresses in the
  `FORWARDED_ALLOW_IPS` environment variable (default `127.0.0.1`). For a proxy
  on another host or in a container network, list exactly its addresses there.
  Never use `*`.

With separate host names, players should bookmark the viewer host name: admin
links to the player screen assume the viewer runs on the viewer port of the same
host.

### Checking a proxied deployment

1. `nginx -t`, reload, and sign in through each external address in a fresh
   browser; check that cookies are marked Secure under HTTPS.
2. If sign-in reports "Login requires a same-origin request", compare the
   external scheme, host and port with what reaches the application (Host
   header, proxy trust, stripped Origin).
3. Check that the player screen's live connection (the dot in its HUD) stays lit.

## After installation

See [Operations and maintenance](operations.md) for logs, backups, upgrades and
the CLI.
