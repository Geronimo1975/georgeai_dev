#!/usr/bin/env python3
"""Put the lead-capture widget and the AI avatar on every generated page.

The free-visibility-check button is the only thing on the site that turns an
anonymous visitor into a name. It used to be injected into the homepage only,
so a warm visitor who reached /pricing/ or a service page and decided not to
buy today left no trace at all.

Runs last in deploy.sh, after apply_seo has generated the service and blog
pages and apply_pages has copied the static ones. Idempotent: a script
that a page already references is not added again.

Usage: inject_widget.py SITE_DIR   ->  prints the number of pages changed
"""

from __future__ import annotations

import pathlib
import re
import sys

TAGS = {name: f'<script src="/{name}" defer></script>' for name in ("audit.js", "avatar.js")}


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        sys.stderr.write(__doc__)
        return 2
    root = pathlib.Path(argv[1])
    if not root.is_dir():
        sys.stderr.write(f"not a directory: {root}\n")
        return 1

    changed = 0
    for page in sorted(root.rglob("index.html")):
        # The authenticated console shell (dist/console/index.html) is a private
        # app, not a marketing page — never inject the anonymous lead widget into it.
        if "console" in page.relative_to(root).parts:
            continue
        html = page.read_text(encoding="utf-8")
        # avatar.js only where the file itself was shipped (backend/assets/, copied by apply_assets)
        tags = "".join(t for n, t in TAGS.items() if f"/{n}" not in html and (n == "audit.js" or (root / n).is_file()))
        if not tags:
            continue
        if re.search(r"</body>", html, re.I):
            html = re.sub(r"</body>", tags + "</body>", html, count=1, flags=re.I)
        else:
            html = html + "\n" + tags + "\n"
        page.write_text(html, encoding="utf-8")
        changed += 1

    print(changed)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
