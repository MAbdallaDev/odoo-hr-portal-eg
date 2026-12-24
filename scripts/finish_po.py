#!/usr/bin/env python3
"""Finish the ar.po that `odoo-bin i18n export` wrote. Called by `make i18n`.

Usage: scripts/finish_po.py <new ar.po> [<ar.po before the export>]

Odoo writes no Language and no Plural-Forms header, and leaves msgstr empty when the
translation equals the English text ("PDF", "GPS"). This script sets the two headers and
takes such a text back from the file as it was before the export.
"""

import sys
from pathlib import Path

import polib

ARABIC_PLURALS = (
    "nplurals=6; plural=(n==0 ? 0 : n==1 ? 1 : n==2 ? 2 : "
    "n%100>=3 && n%100<=10 ? 3 : n%100>=11 ? 4 : 5);"
)


def main(new_path, old_path=None):
    # The width Odoo writes with, so that the file stays the same when nothing changed.
    catalog = polib.pofile(new_path, wrapwidth=78)
    catalog.metadata["Language"] = "ar"
    catalog.metadata["Plural-Forms"] = ARABIC_PLURALS
    if old_path and Path(old_path).exists():
        same = {
            entry.msgid
            for entry in polib.pofile(old_path)
            if entry.msgstr == entry.msgid
        }
        for entry in catalog:
            if not entry.msgstr and entry.msgid in same:
                entry.msgstr = entry.msgid
    catalog.save(new_path)
    empty = len(catalog.untranslated_entries())
    sys.stdout.write(
        f"finish_po: {new_path}: {len(catalog)} entries, {empty} without Arabic\n"
    )


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    main(*sys.argv[1:])
