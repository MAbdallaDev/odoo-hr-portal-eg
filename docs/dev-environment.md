# Development environment

How to run and test the addons on your own computer. Written for **Ubuntu 24.04** (also in WSL2 on
Windows); another Linux works with the same packages.

## 1. What you need

| Package | Version used | Check |
|---|---|---|
| Python, with headers (`python3-dev`, `python3-venv`) | 3.12 | `python3 --version` |
| PostgreSQL server | 16 | `psql --version` |
| Build headers | `libpq-dev`, `libldap2-dev`, `libsasl2-dev` | `dpkg -l libpq-dev` |
| Node.js with `npm` (for `rtlcss`, the Arabic CSS) | 22 | `node --version` |
| wkhtmltopdf with patched Qt (for PDF files) | 0.12.6.1 | `wkhtmltopdf --version` prints `(with patched qt)` |

The Arabic contract PDF brings its own font (Cairo). Without the patched wkhtmltopdf the text of a PDF
can have wrong shapes.

## 2. First setup

```bash
git clone https://github.com/MAbdallaDev/odoo-hr-portal-eg.git
cd odoo-hr-portal-eg
```

Create the database role. The password is stored only in `~/.pgpass`, never in `odoo.conf` or in the
repository:

```bash
sudo -u postgres createuser --createdb --pwprompt odoo19_hr_portal
read -rsp "Password for odoo19_hr_portal: " HRP_PW; echo
printf 'localhost:5432:*:odoo19_hr_portal:%s\n' "$HRP_PW" >> ~/.pgpass
unset HRP_PW
chmod 600 ~/.pgpass
```

Then:

```bash
make setup
make demo
make run DB=hrp_demo
```

`make setup` clones Odoo 19.0 into `odoo-src/odoo`, makes the virtual environment `venv/`, installs
the requirements, `rtlcss` and the git hook, and copies `odoo.conf.example` to `odoo.conf`. All of
these are ignored by git. The documents were checked on the Odoo commit `64caf95d` of the branch
`19.0`.

On Windows, keep the files inside WSL (`\\wsl$\Ubuntu-24.04\home\...`), not on `C:\`: files on `/mnt/c`
are slow for Odoo and lose their Linux permissions.

## 3. Databases

| Database | Purpose | Created by |
|---|---|---|
| `hrp_dev` | Daily development, no demo data | `make run` (first start) |
| `hrp_test` | For the tests, dropped and made again in each run | `make test` |
| `hrp_demo` | The sample people of brief §13, with Arabic, for trying the pages | `make demo` |

The server is at `http://localhost:8020` and is not reachable from the network
(`http_interface = 127.0.0.1`). The sample people have the password `demo`, in the demo database only.
Do not restore a copy of real data into these databases.

## 4. Commands

`make help` lists them.

| Command | What it does |
|---|---|
| `make setup` | The first setup (section 2) |
| `make rtlcss` | Installs `rtlcss` in `.tools/` if it is missing |
| `make run` | Starts Odoo with `hrp_dev` and `--dev=xml`. `DB=` takes another database, `ARGS="..."` more options |
| `make demo` | Makes `hrp_demo` again: all addons, demo data, Arabic. Fails on a warning in the log |
| `make test` | Makes `hrp_test` again, installs the addons, runs their tests and fails on any `WARNING`, `ERROR`, `CRITICAL` or traceback. `ADDON=<addon>` and `TEST_TAGS=<tags>` narrow it |
| `make demo-test` | The tests of the demo data on a fresh database |
| `make coverage` | `make test` with a coverage report; fails below 90 % |
| `make test-ci` / `make demo-ci` | The same steps in the Docker image of the CI |
| `make lint` | Every pre-commit check on all files |
| `make i18n` | Writes the `.pot` and `ar.po` files again ([conventions.md](conventions.md) §9) |
| `make reinstall-check` | Installs, uninstalls and installs again; fails when something is left behind |
| `make shell` | The Odoo Python shell on `hrp_dev` |
| `make release-apps` | Builds the `19.0` branch for the Odoo Apps Store. With `DRY_RUN=1` it pushes nothing |

Examples:

```bash
make test ADDON=hr_portal_eg_attendance
make test ADDON=hr_portal_eg TEST_TAGS=hpe_security
make coverage ADDON=hr_portal_eg_leave
```

The attendance and time off addons have tests that need both. Without `ADDON`, all of them run.

## 5. Odoo configuration

`odoo.conf.example` is in git, `odoo.conf` is yours:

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

`with_demo = False`: Odoo 19 does not install demo data by default; `make demo` asks for it.

## 6. Dates and hours while testing

The demo data has dates around the day of the installation. Make the demo database again when they are
too old.

## 7. Outgoing email

`hrp_dev` and `hrp_demo` have no mail server: emails stay in the queue (Settings > Technical > Emails),
where they can be read (gap G-GEN-017).

## 8. Testing the location in the browser

The browser gives the position only on `https://...` or `http://localhost`, so
`http://localhost:8020` works.

In Chrome or Edge:

1. Open `http://localhost:8020/web/login` and sign in as `mona` / `demo` on `hrp_demo`.
2. Press F12, then the menu with three dots > **More tools** > **Sensors**.
3. Under **Location** choose **Other...** and type the coordinates and an accuracy of 10.
4. Keep the tools open, go to `/my/ess/attendance` and press the button. Allow the location once.

| Place | Latitude | Longitude | A check-in of `mona` |
|---|---|---|---|
| Cairo HQ | 30.0712 | 31.0175 | Accepted, close to 0 m |
| About 300 m from Cairo HQ | 30.0739 | 31.0175 | Refused, outside (radius 150 m) |
| Alexandria Branch | 31.2001 | 29.9187 | Refused; accepted for `youssef` |
| Riyadh Office | 24.7136 | 46.6753 | Refused; accepted only for `ahmed` (second company) |
| Minya | 28.1099 | 30.7503 | Refused; accepted for `mostafa` (extra location, radius 5000 m) |

A check-out from another place is accepted and marked "Off-site check-out". The Sensors panel keeps the
time at which the point was typed: after two minutes the position is too old, so type it again.

The position can always be faked. The geofence is a deterrent with a trail for HR, never a proof of
presence.

## 9. Testing on a real phone

A phone cannot open the `localhost` of a computer, and plain `http://<address>` gives no position. It
needs an HTTPS address: a tunnel or a staging server (gap G-GEN-006). The device toolbar of the browser
(Ctrl+Shift+M) shows the layout, but draws lists and pickers as a computer does.

## 10. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `fe_sendauth: no password supplied` | `~/.pgpass` missing, wrong host or mode not 600 | Write the line again (section 2), `chmod 600 ~/.pgpass` |
| `Address already in use` on 8020 | Another Odoo is running | `ss -ltnp \| grep 8020`, stop that process |
| PDF without header or footer | wkhtmltopdf without patched Qt | `wkhtmltopdf --version` |
| "rtlcss not found" | Node.js missing | Install Node.js, then `make rtlcss` |
| The check-in button gives no position | The page is not on `localhost` or HTTPS, or the permission was denied | Reset the permission of the site in the browser |
