#!/bin/bash
# DRY_RUN guard of scripts/release_apps.sh (G-L1-127): any value other than empty,
# 0 or 1 must stop the script before its first git command.
# A fake "git" stands first in PATH, so no real git command, and no push, can run.
set -u
script="${1:-$(dirname "$0")/../release_apps.sh}"
fake=$(mktemp -d)
trap 'rm -rf "$fake"' EXIT
printf '#!/bin/sh\necho called >> "%s/calls"\nexit 9\n' "$fake" > "$fake/git"
chmod +x "$fake/git"
failed=0

check() { # value, expected: git called (yes/no)
    : > "$fake/calls"
    DRY_RUN="$1" PATH="$fake:$PATH" sh "$script" > "$fake/out" 2>&1
    status=$?
    called=no
    [ -s "$fake/calls" ] && called=yes
    if [ "$called" != "$2" ] || { [ "$2" = no ] && [ "$status" -ne 2 ]; }; then
        echo "FAIL: DRY_RUN='$1': exit $status, git called: $called"
        failed=1
    else
        echo "ok: DRY_RUN='$1'"
    fi
}

for value in "" 0 1; do check "$value" yes; done
for value in true yes TRUE 2 01 " 1" "1 "; do check "$value" no; done
exit "$failed"
