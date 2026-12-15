# Installation and deployment

Looking Glass is one Python process that serves the admin portal (port 5000)
and the viewer portal (port 5100). It needs Python 3.12 or newer (3.14 is the
tested version), stores its data in SQLite and in image files, and needs no
other services.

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

To let DMs connect campaigns to Scrying Glass, list the Scrying Glass address in
`scrying_glass.connection_origins` and give the service an encryption key in an
environment file that only root can read:

```bash
sudo install -o root -g root -m 0600 /dev/null /etc/looking-glass/secrets.env
echo "LG_SECRET_KEY=$(openssl rand -base64 48)" | sudo tee /etc/looking-glass/secrets.env >/dev/null
sudo systemctl edit looking-glass.service     # add: [Service] EnvironmentFile=/etc/looking-glass/secrets.env
```

Keep a copy of the key with your backups: without it, stored campaign tokens
cannot be decrypted and every campaign must be connected again. For a
container, pass it with `--env-file` or a Podman secret.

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
