#!/bin/sh
# Install the addons, uninstall them, install them again: every log must be clean and the
# uninstall must leave nothing behind. Called by `make reinstall-check`.
# Usage: scripts/check_reinstall.sh [database]     default: hrp_reinstall
#        ADDONS="a b" scripts/check_reinstall.sh   default: the addons of release 1.0
# The database is dropped before and after the run, so only a name that begins with
# hrp_reinstall is accepted: hrp_dev, hrp_demo and all others are refused.
set -eu

db="${1:-hrp_reinstall}"
# In the order of installation: an addon stands after the ones it depends on
addons="${ADDONS:-hr_portal_eg hr_portal_eg_attendance hr_portal_eg_leave hr_portal_eg_suite}"
odoo="venv/bin/python odoo-src/odoo/odoo-bin"
# odoo-reinstall-1.log to -3.log; another database has its own three logs
log="odoo-${db#hrp_}"

fail() {
    echo "check_reinstall: FAIL - $1" >&2
    exit 1
}

case "$db" in
    hrp_reinstall*) ;;
    *) fail "refused: '$db' does not begin with hrp_reinstall" ;;
esac
[ -f odoo.conf ] || fail "run it from the repository root, with an odoo.conf"

# Connection from odoo.conf, as DROPDB in the Makefile (password: ~/.pgpass)
conf() { sed -n "s/^$1 *= *//p" odoo.conf; }
drop_db() {
    dropdb -w -h "$(conf db_host)" -p "$(conf db_port)" -U "$(conf db_user)" \
        --if-exists --force "$db"
}
trap drop_db EXIT

# check <step> <log>: the command before it ended well, and its log is clean
check() {
    scripts/check_odoo_log.sh "$2" --no-tests || fail "$1: the log $2 is not clean"
    [ "$status" -eq 0 ] || fail "$1: exit code $status (see $2)"
}

install() {
    echo "check_reinstall: $1 of $addons in $db ..."
    status=0
    $odoo -c odoo.conf -d "$db" -i "$(echo "$addons" | tr ' ' ',')" --stop-after-init \
        > "$2" 2>&1 || status=$?
    check "$1" "$2"
}

drop_db
install "first install" "$log-1.log"

echo "check_reinstall: uninstall ..."
status=0
ADDONS="$addons" $odoo shell -c odoo.conf -d "$db" --no-http \
    > "$log-2.log" 2>&1 <<'PYTHON' || status=$?
import os

addons = os.environ["ADDONS"].split()


def rows_of_the_addons():
    """What an addon puts in the database: its XML ids and its hpe_ tables and columns."""
    env.cr.execute(
        "SELECT module || '.' || name FROM ir_model_data WHERE module = ANY(%s)", [addons]
    )
    found = [row[0] for row in env.cr.fetchall()]
    env.cr.execute(
        """
        SELECT table_name || '.' || column_name
          FROM information_schema.columns
         WHERE table_schema = 'public'
           AND (column_name LIKE 'hpe\\_%%' OR table_name LIKE 'hpe\\_%%')
        """
    )
    return found, [row[0] for row in env.cr.fetchall()]


for found in rows_of_the_addons():
    if not found:
        raise SystemExit("nothing found before the uninstall: this check proves nothing")
for addon in reversed(addons):  # dependants first
    module = env["ir.module.module"].search([("name", "=", addon)])
    module.button_immediate_uninstall()
    if module.state != "uninstalled":
        raise SystemExit("%s is %r after the uninstall" % (addon, module.state))
ids, columns = rows_of_the_addons()
if ids or columns:
    raise SystemExit("left after the uninstall: %s" % ", ".join(ids + columns))
print("uninstalled, nothing left")
PYTHON
grep -E '^(left after|nothing found|hr_portal_eg.* is )' "$log-2.log" >&2 || true
check "uninstall" "$log-2.log"
grep -q '^uninstalled, nothing left$' "$log-2.log" ||
    fail "uninstall: the shell did not reach its end (see $log-2.log)"

install "second install" "$log-3.log"

echo "check_reinstall: OK"
