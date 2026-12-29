# civ4-maps

Civ4: Beyond the Sword map scripts, developed outside the game and deployed into the Wine prefix for testing.

## Workflow

- Source of truth is `maps/`, mirroring the game's `PublicMaps` one-to-one by filename.
- `./check.sh` syntax-checks `maps/` with Python 2 in a container (the game embeds Python 2.4; Fedora has no python2 package).
- `./deploy.sh` runs the check, then rsyncs `maps/` into the game's `PublicMaps` without `--delete`. Target defaults to the Wine prefix; override with `CIV4_PUBLICMAPS=/path/to/PublicMaps`. Finish every build or prototype with a deploy — the game can only test what is in `PublicMaps`, so an undeployed change cannot be verified.
- In-game verification: `~/.local/mybin/civ.sh` launches BTS with the AdvCiv mod; the custom-game map list reads the base `PublicMaps` even with the mod loaded. See `docs/game-environment.md` for verified facts about the game's Python, the bonus-gate XML paths (base install vs `CustomAssets`), and how to verify claims about it. After each in-game generation run `tools/gamelog.py` — it scans the game's Python logs since its last check, because a script the game cannot compile loads as nothing (no custom-option dropdown, bland map).
- `./preview.sh --size standard --players 6 --check` runs `tools/preview.py` locally (python:2.7 container, stubbed Civ4 interface): ASCII map plus Isles invariant checks, no game launch. `--size` takes duel/tiny/small/standard/large/huge; `--teams` defaults to `--players`. `tools/battery.sh` runs the whole invariant matrix (all sizes, seeds, team mixes) with one verdict — prefer it over ad-hoc preview loops before declaring a design change done. A new resource or placement pass follows the checklist in `docs/resource-passes.md`. In-game verification is still the gate before declaring a design done.
- After each user-visible change, append two entries: session journal `LOG.md` (time, request, what was done, commit; date section headers from `date +%F`) and, when there are knobs or verification numbers, `docs/engineering-log.md` (knobs old→new, numbers, bugs).

## Agent skills

### Issue tracker

Issues are tracked in GitHub Issues at `apnea/civ4-maps` (uses the `gh` CLI). See `docs/agents/issue-tracker.md`.

### Triage labels

The five canonical triage roles under their default names. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.
