#!/usr/bin/env python3
"""Look + contrast floors for pages/pricing/index.html.

The pricing page follows the site standard (STANDARD.md): it carries no colours of its
own and links the shared stylesheet, so its tokens are the ones in pages/cinematic/style.css.
This suite fails if the page grows a private palette again, drops the shared styles, or if
a token moves below WCAG AA on the page where money changes hands.

Stdlib only, exit 0/1 — same contract as tests/test_payments_pipeline.py.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "frontend" / "src" / "pages" / "pricing" / "index.html"
STYLE = ROOT / "frontend" / "src" / "pages" / "cinematic" / "style.css"

AA = 4.5


def rel_lum(hex_colour):
    h = hex_colour.lstrip("#")
    parts = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    parts = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
    return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]


def contrast(a, b):
    hi, lo = sorted((rel_lum(a), rel_lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def main():
    for path in (PAGE, STYLE):
        if not path.is_file():
            print(f"FAIL  missing {path.relative_to(ROOT)}")
            return 1

    html = PAGE.read_text(encoding="utf-8")
    root = re.search(r":root\{(.*?)\}", STYLE.read_text(encoding="utf-8"), re.S).group(1)
    css = dict(re.findall(r"--([a-z-]+)\s*:\s*(#[0-9a-fA-F]{6})", root))
    failures = []

    # 1. No private palette, no remote fonts; both shared stylesheets are linked.
    if "<style" in html:
        failures.append("pricing page has its own <style> block again; use the shared tokens")
    if "fonts.googleapis.com" in html:
        failures.append("pricing page requests fonts from Google")
    for sheet in ("/cinematic/style.css", "/cinematic/content.css"):
        if sheet not in html:
            failures.append(f"pricing page does not link {sheet}")

    # 2. Every pair the page paints, against the AA floor. "card-top" is the lightest
    #    point of the card gradient.
    css["card-top"] = "#0e1f45"
    for fg, bg in [
        ("ink", "canvas"), ("body", "canvas"), ("muted", "canvas"), ("glow", "canvas"),
        ("ink", "card-top"), ("body", "card-top"), ("muted", "card-top"),
        ("glow", "card-top"), ("accent", "card-top"), ("btn-label", "accent"), ("btn-label", "glow"),
    ]:
        ratio = contrast(css[fg], css[bg])
        print(f"{'ok  ' if ratio >= AA else 'FAIL'}  {fg + ' on ' + bg:24} {ratio:5.2f}:1")
        if ratio < AA:
            failures.append(f"{fg} on {bg} is {ratio:.2f}:1, below {AA}")

    if failures:
        print("\n" + "\n".join("FAIL  " + f for f in failures))
        return 1
    print("\nOK    pricing follows the site standard and clears WCAG AA")
    return 0


if __name__ == "__main__":
    sys.exit(main())
