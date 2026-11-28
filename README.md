# brsanch.github.io

Source of <https://brsanch.github.io>: one page per finished result, each stating the result, how it was checked, what was not machine-checked, and how to check it.

- `data/results.json` is the only file edited by hand.
- `python3 build.py` regenerates every page, `results.json`, `llms.txt` and `sitemap.xml`.
- `python3 check.py` is the gate: it fails if a result lacks a "not machine-checked" section or check commands, if a committed page differs from what the generator produces, or if an internal link is broken.

A result is added here only when its repository contains what a reader needs to verify it.
