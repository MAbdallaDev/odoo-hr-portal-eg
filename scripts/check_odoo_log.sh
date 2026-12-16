#!/bin/sh
# Fail an Odoo run whose log is not clean.
# Usage: scripts/check_odoo_log.sh <logfile> --no-tests
#        scripts/check_odoo_log.sh <logfile> <addon> [<addon> ...]
#   - any WARNING, ERROR or CRITICAL line, or a traceback, fails the run;
#   - a named addon with no log line from its tests fails the run (guards against
#     "0 tests, green"). --no-tests is for runs without tests, e.g. `make demo`.
set -u

if [ "$#" -lt 2 ]; then
    echo "usage: check_odoo_log.sh <logfile> --no-tests | <addon> [<addon> ...]" >&2
    exit 2
fi

log="$1"
shift
if [ ! -f "$log" ]; then
    echo "check_odoo_log: log file not found: '$log'" >&2
    exit 2
fi

status=0

# Odoo 19 logs a warning when the test tags match nothing. That is expected only
# for a run that has no tests (--no-tests); any other line still fails.
allowed='^$'
if [ "$1" = "--no-tests" ]; then
    allowed=' WARNING [^ ]+ odoo\.tests\.result: 0 failed, 0 error\(s\) of 0 tests '
fi

if grep -E ' (WARNING|ERROR|CRITICAL) |^Traceback ' "$log" | grep -Ev "$allowed"; then
    echo "check_odoo_log: FAIL - WARNING/ERROR/CRITICAL lines above" >&2
    status=1
fi

tested=""
if [ "$1" != "--no-tests" ]; then
    for addon in "$@"; do
        # The dot after the name keeps hr_portal_eg apart from hr_portal_eg_leave
        if grep -q "odoo\.addons\.$addon\.tests\." "$log"; then
            tested="$tested $addon"
        else
            echo "check_odoo_log: FAIL - no $addon test ran" >&2
            status=1
        fi
    done
fi

if [ "$status" -eq 0 ]; then
    if [ -z "$tested" ]; then
        echo "check_odoo_log: OK - clean log"
    else
        echo "check_odoo_log: OK - clean log, tests ran:$tested"
    fi
fi
exit "$status"
