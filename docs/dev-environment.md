# Development environment

How to set up and use a local Odoo 19 development environment for `odoo-hr-portal-eg`. It reuses
the tools already installed for `odoo-real-estate-eg` on the same laptop, so most steps are checks,
not installs.

> Scope: Windows 11 with WSL2 **Ubuntu-24.04**. All commands run inside WSL unless a step says
> "Windows". The Makefile targets below are created by spec 001 (`specs/001-project-foundation/`);
> until spec 001 is implemented, they are the plan, not working commands.

## 1. Where things live

| What | Where |
|---|---|
| Repository (live copy) | `~/odoo_projects/odoo-hr-portal-eg` in WSL |
| GitHub | `MAbdallaDev/odoo-hr-portal-eg` (private for now) |
| Odoo 19 source | `odoo-src/odoo` inside the repository, cloned by `make setup` (ignored by git) |
| Python virtual environment | `venv/` inside the repository (ignored by git) |
| Local configuration | `odoo.conf` (ignored by git), copied from `odoo.conf.example` |
| Sister project with the same tooling | `~/odoo_projects/odoo-real-estate-eg` |

**Reusing the sister project.** Tooling files are copied from `odoo-real-estate-eg` and adapted
(spec 001 plan, tooling table). Its Odoo source can be reused too: copy it before the first
`make setup`, which then skips the download and keeps the exact commit the specs were verified on
(`64caf95d`):

```bash
mkdir -p odoo-src && cp -r ~/odoo_projects/odoo-real-estate-eg/odoo-src/odoo odoo-src/odoo
```

Do not copy or share `venv/` (it contains absolute paths); `make setup` creates a new one.

Work on the files inside WSL (`\\wsl$\Ubuntu-24.04\home\...` from Windows), not on a copy under
`C:\`. Files on `/mnt/c` are slow for Odoo and lose Linux permissions.

## 2. System packages (already installed, check only)

These are shared with `odoo-real-estate-eg` and were present on 2026-12-08:

| Package | Version found | Check command |
|---|---|---|
| Python | 3.12.3 | `python3 --version` |
| PostgreSQL server | 16.15 | `psql --version` and `systemctl status postgresql` |
| wkhtmltopdf (patched Qt) | 0.12.6.1 | `wkhtmltopdf --version` must print `(with patched qt)` |
| Arabic fonts | `fonts-noto-core` | `fc-list \| grep "Noto Naskh Arabic"` |
| Python build headers | `python3-dev`, `libpq-dev`, `libldap2-dev`, `libsasl2-dev` | `dpkg -l python3-dev libpq-dev` |

If a check fails, do not install anything yourself as an agent: report it to the author. The author
decides whether a package goes into WSL, into Windows, or both (the author's rule).

The patched-Qt wkhtmltopdf matters for PDF reports (time-off PDF, request PDF): without it headers
and footers are missing and Arabic text can render with wrong shaping.

## 3. Node.js and `rtlcss`

Odoo builds the RTL (Arabic) version of the SCSS bundles with the `rtlcss` command. Both are
installed in WSL under `~/.local/node/bin` (checked 2026-12-16: Node.js 22.23.5, `rtlcss` 4.4.0;
gap G-GEN-012, resolved). Check with `rtlcss --version`. Without `rtlcss`, Odoo logs a warning when
it builds a right-to-left bundle, and `make test` treats any warning as a failure.

## 4. PostgreSQL role and password

The project uses its own database role, separate from the real-estate role:

```bash
sudo -u postgres createuser --createdb --pwprompt odoo19_hr_portal
```

The password is stored only in `~/.pgpass` (never in `odoo.conf`, never in the repository, never in
a command line that ends up in the shell history):

```bash
read -rsp "Password for odoo19_hr_portal: " HRP_PW; echo
printf 'localhost:5432:*:odoo19_hr_portal:%s\n' "$HRP_PW" >> ~/.pgpass
unset HRP_PW
chmod 600 ~/.pgpass
```

Check without printing the password:

```bash
psql -h localhost -U odoo19_hr_portal -d postgres -c 'select current_user;'
```

Never `cat`, `grep` or `awk` the `~/.pgpass` file in a shared terminal, in CI logs or in an agent
session: the output contains the password.

## 5. Odoo configuration

`odoo.conf.example` (committed) and `odoo.conf` (local, ignored) follow the real-estate file, with
these project values:

```ini
[options]
addons_path = odoo-src/odoo/addons,odoo-src/odoo/odoo/addons,.
db_host = localhost
db_port = 5432
db_user = odoo19_hr_portal
; db_password is NOT set here: libpq reads ~/.pgpass
http_interface = 127.0.0.1
http_port = 8020
with_demo = False
list_db = True
log_level = info
```

- Port **8020** keeps this project next to the real-estate server (its own port) without a
  clash.
- `http_interface = 127.0.0.1` keeps the server unreachable from the local network. The real-phone
  test in section 9 needs a tunnel, not a wider interface.
- `with_demo = False`: Odoo 19 no longer installs demo data by default; the demo database is
  created explicitly by `make demo`.

## 6. Databases

| Database | Purpose | Created by |
|---|---|---|
| `hrp_dev` | Daily development, no demo data | `make run` (first start) |
| `hrp_test` | Throw-away database for `make test`, dropped and recreated each run | `make test` |
| `hrp_demo` | Demo personas of brief §13 with Arabic loaded, for manual testing and screenshots | `make demo` |

Demo passwords (`demo`) exist only in `hrp_demo`. Never restore a production dump into any of
these databases on this laptop; if a real database is needed for upgrade testing, that is gap
G-GEN-004.

## 7. Makefile targets (planned in spec 001)

Copied from `odoo-real-estate-eg` and adapted. `make help` lists them.

| Target | What it does |
|---|---|
| `make help` | Lists the targets with one line each |
| `make setup` | Creates `venv`, installs Odoo's Python requirements into it, clones Odoo 19.0 into `odoo-src/odoo` (shallow), copies `odoo.conf.example` to `odoo.conf` if missing, installs the pre-commit hooks |
| `make rtlcss` | Installs `rtlcss` locally with `npm` if it is missing |
| `make run` | Starts Odoo on `http://localhost:8020` with `hrp_dev` and `--dev=xml` (no auto-reload, G-L1-003) |
| `make demo` | Recreates `hrp_demo` with demo data, installs all addons of the current level, loads Arabic (`odoo-bin i18n loadlang -l ar`, which also loads the names of departments, jobs and contract types; `--load-language` does not) |
| `make test` | Recreates `hrp_test`, installs `ADDON` (default: all addons), runs tests filtered by `TEST_TAGS`, then runs `scripts/check_odoo_log.sh` which fails on `WARNING`, `ERROR`, `CRITICAL` or a traceback |
| `make coverage` | Same as `make test` under `coverage run`, prints the coverage report and fails below 90 % in total; `ADDON=<addon>` reports and checks that addon only |
| `make test-ci` / `make demo-ci` | The same steps inside the CI Docker image (Postgres 16 + official Odoo 19 image) |
| `make lint` | `pre-commit run --all-files` (OCA hooks, ruff, pylint-odoo, prettier for XML/JS) |
| `make shell` | `odoo-bin shell` on `hrp_dev` |
| `make release-apps` | Builds the `19.0` branch read by the Odoo Apps Store from `main` (see `docs/conventions.md`) |

Examples:

```bash
make test ADDON=hr_portal_eg_attendance TEST_TAGS=/hr_portal_eg_attendance
make test ADDON=hr_portal_eg TEST_TAGS=hpe_security
make coverage ADDON=hr_portal_eg_leave
```

From Windows PowerShell, run a target without opening a WSL shell:

```powershell
wsl -d Ubuntu-24.04 --cd ~/odoo_projects/odoo-hr-portal-eg -- make test ADDON=hr_portal_eg
```

## 8. Testing geolocation in the browser (desktop)

Browser geolocation works only on a **secure context**: `https://...` or `http://localhost`.
`http://localhost:8020` qualifies, so desktop testing needs nothing extra.

Chrome or Edge on Windows (the WSL server is reachable at `localhost:8020` from Windows):

1. Open `http://localhost:8020/web/login`, log in as `mona` / `demo` on `hrp_demo`.
2. Press F12, then the three-dot menu of DevTools > **More tools** > **Sensors**.
3. Under **Location**, choose **Other...** (or "Manage" to save presets) and enter the coordinates.
4. Keep DevTools open, go to `/my/ess/attendance` and press the check-in button. Allow the
   location permission once.

Presets that match the demo work locations of brief §13:

| Preset | Latitude | Longitude | Expected result for `mona` |
|---|---|---|---|
| Cairo HQ (inside) | 30.0712 | 31.0175 | Accepted, distance close to 0 m |
| Cairo HQ, about 300 m away | 30.0739 | 31.0175 | Rejected, outside (radius 150 m) |
| Alexandria Branch | 31.2001 | 29.9187 | Rejected for `mona` unless the branch is in her extra locations; accepted for `youssef` |
| Riyadh Office | 24.7136 | 46.6753 | Accepted only for `ahmed` (second company) |
| Minya Branch | 28.1099 | 30.7503 | Rejected for `mona`; accepted for `mostafa` (extra location, radius 5000 m, accuracy 500 m) |

DevTools reports an accuracy of 150 m by default for an overridden position on some Chrome
versions. If the check is rejected for "low accuracy" (maximum 50 m by default), lower the
accuracy in the Sensors panel if the field is offered, or raise `hpe_max_accuracy_m` on the
demo work location for the test only.

Location can always be faked by the user (DevTools, fake-GPS apps). The documentation and the UI
must say that the geofence is a deterrent with an audit trail, never a proof of presence.

## 9. Testing on a real phone (gap)

A real phone cannot open `http://localhost:8020` of the laptop, and plain `http://<laptop-ip>:8020`
is not a secure context, so the browser refuses geolocation. A real-phone test therefore needs an
**HTTPS tunnel** or a locally trusted certificate (for example a tunnel service, or a reverse proxy
with a certificate the phone trusts). Nothing of this is installed, and choosing and installing a
tool needs the author's approval, including whether it goes into WSL or Windows (gap G-GEN-006).

Until then, real-phone testing is out of scope for levels 1-3 acceptance; DevTools location
override plus the mobile device toolbar (Ctrl+Shift+M) covers layout and the server logic.

## 10. Outgoing email in development

Odoo tries to send mail (activity notifications, request updates) through the outgoing mail server.
On `hrp_dev` and `hrp_demo` no outgoing server is configured, so mails stay in the queue
(Settings > Technical > Emails) where they can be read. That is enough for levels 1-3. A local mail
catcher would show the rendered emails but is not installed (gap G-GEN-017).

## 11. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `fe_sendauth: no password supplied` | `~/.pgpass` missing, wrong host field or mode not 600 | Re-create the line (section 4), `chmod 600 ~/.pgpass` |
| `Address already in use` on 8020 | Another Odoo still running | `ss -ltnp \| grep 8020`, stop that process |
| Arabic PDF shows boxes | Noto Naskh Arabic missing | Check `fc-list` (section 2), report to the author |
| PDF without header/footer | wkhtmltopdf without patched Qt | Check `wkhtmltopdf --version` |
| "rtlcss not found" warning | `~/.local/node/bin` not on the `PATH` | Check section 3 |
| Check-in button does nothing | Page not on a secure context, or permission denied | Use `localhost`, reset the site permission in the browser |
