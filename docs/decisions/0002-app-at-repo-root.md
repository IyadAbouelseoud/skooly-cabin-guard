# 0002: App Lab app at the repository root

**Status:** accepted · **Date:** 2026-12-20

**Context.** The master spec suggests the App Lab files at the root next to docs and tests. App Lab apps live in
`/home/arduino/ArduinoApps/<name>` with `app.yaml`, `python/main.py` and `sketch/` at their top level.

**Decision.** Keep `app.yaml`, `python/`, `sketch/` and `assets/` at the repo root so `git clone` into
`ArduinoApps/cabinguard` is the whole deployment. Docs, tests, scripts and media sit beside them.
The engine is one package (`python/cabinguard/`) rather than the spec's suggested sub-packages, to keep the
hackathon codebase small.

**Consequences.** App Lab may copy extra folders into the app bundle; keep large media out of the repo.
