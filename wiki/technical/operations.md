# Operations and maintenance

## Command line

```bash
python python/main.py [--config PATH] [COMMAND]
```

| Command | Effect |
|---|---|
| `serve` (default) | Run the admin and viewer portals |
| `create-user NAME [--role superadmin\|admin\|viewer] [--display-name TEXT]` | Create a user (asks for the password) |
| `reset-password NAME` | Set a new password, reactivate the account and end its sessions |
| `list-users` | List the users |

Always pass the installation's configuration to maintenance commands, otherwise
they open the development database:

```bash
cd /opt/looking-glass
sudo -u lookingglass .venv/bin/python python/main.py \
  --config /etc/looking-glass/config.yaml list-users
```

Configuration errors are printed as one line, without a traceback.

## Logs

For the systemd service:

```bash
sudo journalctl -u looking-glass.service -b --no-pager   # this boot
sudo journalctl -u looking-glass.service -f              # follow
```

For a container: `podman logs looking-glass`. Successful HTTP requests are not
logged unless `server.access_log_success` is on.

Each line has the time, the level, the source and the message, for example
`2026-12-04 10:20:02,012 INFO    uvicorn: Started server process [640]`. The
sources are `looking_glass` (the application), `uvicorn` (the web server's
start-up, shutdown and connection messages, once per portal) and
`uvicorn.access` (HTTP requests). Problems are logged at WARNING or ERROR.

## Starting, stopping, restarting

```bash
sudo systemctl restart looking-glass.service
sudo systemctl stop looking-glass.service
sudo systemctl start looking-glass.service
```

A change to `config.yaml` takes effect after a restart. Run
`systemctl daemon-reload` only after changing the unit file or a drop-in.

`GET /healthz` on either port returns `{"ok": true, "entry": "admin"|"viewer",
"version": "..."}` and can be used for monitoring.

## Backups

All state is in the data directory (`/var/lib/looking-glass` in the production
layout):

- `looking_glass.db`: the SQLite database, including users, campaigns, walls,
  fog, notes, passages, checkpoints and saved wall sources,
- `maps/`: map artwork and alternate artwork,
- `cache/`: rendered images, which can be regenerated.
- the encryption key for Scrying Glass campaign tokens (`LG_SECRET_KEY` by
  default), which is not in the data directory; store it separately and safely,
- `recovery/`: recovery backups made before campaign restores. They are not
  removed automatically and contain full campaign content; delete old ones by hand.

A consistent full backup:

1. Stop the service.
2. Copy the data directory and `/etc/looking-glass/config.yaml` (include any
   SQLite `-wal`/`-shm` files).
3. Store the copy outside the application directory.
4. Start the service.

For an online backup, use SQLite's backup command for the database and copy
`maps/` as well; the database alone is not a complete backup. Clear the cache
only while the service is stopped.

[Campaign backups](../user/campaign-tools.md#backup-and-restore) made in the admin
portal are portable copies of one campaign; they do not contain users,
checkpoints or other campaigns and do not replace a full backup.

## Upgrades

1. Stop the service.
2. Make a full backup.
3. Update the checkout to the intended revision.
4. Update the virtual environment: `.venv/bin/pip install -r requirements.txt`.
5. Compare your configuration and unit with the examples in `docs/examples/`.
6. `systemctl daemon-reload` if the unit changed.
7. Start the service and check the log.
8. Reload open DM and player tabs so they load the current scripts and styles.

The database schema is upgraded automatically at start-up. Each step runs in
its own transaction; if one fails, the database stays at the last completed
step and the server does not start. Going back to an older version means
restoring the backup taken with that version. Never change `schema_version` by
hand, and never run two versions against the same database.

For containers: rebuild the image, stop and remove the old container and run
the new one with the same mounts.

## Moving a native installation to the production layout

If an installation keeps its data inside the checkout (for example
`/opt/looking-glass/data`), stop it, back it up, then:

```bash
sudo install -d -o root -g lookingglass -m 0750 /etc/looking-glass
sudo install -o root -g lookingglass -m 0640 \
  /opt/looking-glass/config.yaml /etc/looking-glass/config.yaml   # only if not present yet
sudo install -d -o lookingglass -g lookingglass -m 0750 /var/lib/looking-glass
sudo cp -a /opt/looking-glass/data/. /var/lib/looking-glass/
sudo chown -R lookingglass:lookingglass /var/lib/looking-glass
sudoedit /etc/looking-glass/config.yaml   # storage.data_dir: /var/lib/looking-glass
```

Install the unit, then check access and start:

```bash
sudo -u lookingglass test -r /etc/looking-glass/config.yaml
sudo -u lookingglass test -w /var/lib/looking-glass
sudo systemctl daemon-reload
sudo systemctl start looking-glass.service
```

If the log announces a new initial superadmin, the service opened an empty
database at the wrong path: stop it and check the paths and any `LG_DATA_DIR` or
`LG_CONFIG` overrides.

## Retired artwork

Deleting a map or campaign, restoring a campaign backup, replacing map or
alternate artwork and replacing or removing a campaign background do not
delete the old image files at once. The files are
registered as retired, so requests that are still reading them keep working.
They are removed by an explicit offline collection:

1. Stop every server and any other program reading the data directory.
2. Make a full backup.
3. Run, with the installation's Python and configuration:

```bash
PYTHONPATH=python python -m looking_glass.services.image_retirement \
  -c /etc/looking-glass/config.yaml --confirm-stopped
```

The command reports removed, missing, still-referenced and blocked files. Files
that are referenced again, unsafe paths and failed deletions stay queued; exit
status 1 means some files were blocked. Then start the server again.

On POSIX systems the server holds a shared lock (`maps/.image-retirement.lock`)
while it runs and the collector needs an exclusive one, so collection refuses to
run while a normal `serve` process is active, and the server refuses to start
during collection. Programs that open the data without the CLI (direct ASGI
launchers, scripts) do not take that lock, so stop them yourself. Use a local
filesystem with working `flock`; without `fcntl` (Windows) collection refuses
to run. Only registered files are considered: untracked files in `maps/` are
never touched. Disk use grows until collection runs.

## Render cache

Player images, DM fog overlays and arrow images are rendered on demand and
stored in `cache/`, keyed by map, image identity and wall and fog versions.
Stale entries are removed when a map changes. The cache can be deleted while
the server is stopped.
