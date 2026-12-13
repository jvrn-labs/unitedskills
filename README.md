# Unitedskills

<p><img src="brand/unitedskills-wordmark.svg" alt="Unitedskills" height="36"></p>

A local browser for your Claude skills. It lists every skill installed on your machine, groups them by category, lets you search by name **or by the task you want to do**, and shows the GitHub star count of the repo each skill came from. New and removed skills show up automatically.

Available as a web page and as a macOS app.

## Run it

**Web (any OS with Python 3):**

```bash
python3 server.py          # http://127.0.0.1:8765
python3 server.py 9000     # custom port
```

**macOS app:**

```bash
cd app && ./build.sh       # builds and installs /Applications/Unitedskills.app
```

Needs Xcode Command Line Tools (`swiftc`). The app bundles `server.py` and `index.html`, starts the server on a free port, and stops it when you quit. Re-run `build.sh` after editing either file.

## What it scans

| Source | Location |
| --- | --- |
| global | `~/.claude/skills` (symlinks followed) |
| project | `../.claude/skills` relative to this folder |
| plugin | `~/.claude/plugins/cache` |

The folder is rescanned on every request, and the page polls every 4 seconds.

## How stars work

Stars are per **repository**, not per skill, so all skills from one repo share a number. A skill's repo is found from:

1. `~/.agents/.skill-lock.json` (written by the `skills` installer),
2. `extra_sources.json` (skills copied in by hand: `{"owner/repo": ["skill-name", ...]}`),
3. the plugin marketplace it came from (`~/.claude/plugins/known_marketplaces.json`).

Skills with no known repo show "—". Counts are fetched in the background with `gh` (falls back to the public GitHub API) and cached for 24 hours in `stars_cache.json` (the app keeps its cache in `~/Library/Application Support/Unitedskills`).

## Brand

Vector logo files live in `brand/` (wordmark in black/white, orange lockup, square and rounded icon). They were traced from the original design screenshots, so treat them as a clean redraw: replace them with the master files from the design source when available. Brand orange is `#EC6638`. The macOS app icon is `app/icon-1024.png`.

## Files

- `server.py` — stdlib-only server: scanner, categorizer, star cache, `/api/skills`
- `index.html` — the whole UI (single file, no build step)
- `extra_sources.json` — manual skill → repo mappings
- `app/` — macOS wrapper (`main.swift`, `icon.swift`, `build.sh`)

## Ideas / next steps

- Bundle a Python runtime (or port the server to Swift) so the app doesn't depend on `/usr/bin/python3`
- Universal (arm64 + x86_64) build, Developer ID signing and notarization for distribution
- Better categorization (the keyword lists are at the top of `server.py`)
