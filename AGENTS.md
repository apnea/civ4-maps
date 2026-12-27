# civ4-maps

Civ4: Beyond the Sword map scripts, developed outside the game and deployed into the Wine prefix for testing.

## Workflow

- Source of truth is `maps/`, mirroring the game's `PublicMaps` one-to-one by filename.
- `./check.sh` syntax-checks `maps/` with Python 2 in a container (the game embeds Python 2.4; Fedora has no python2 package).
- `./deploy.sh` runs the check, then rsyncs `maps/` into the game's `PublicMaps` without `--delete`.
- In-game verification: `~/.local/mybin/civ.sh` launches BTS with the AdvCiv mod; the custom-game map list reads the base `PublicMaps` even with the mod loaded. See `docs/game-environment.md` for verified facts about the game's Python and how to verify claims about it.
- `./preview.sh --size standard --players 6 --check` runs `tools/preview.py` locally (python:2.7 container, stubbed Civ4 interface): ASCII map plus Isles invariant checks, no game launch. `--size` takes duel/tiny/small/standard/large/huge; `--teams` defaults to `--players`. In-game verification is still the gate before declaring a design done.
- After each user-visible change, append an entry to `LOG.md` (newest first): what changed, every knob old→new, and the verification numbers.

## Agent skills

### Issue tracker

Issues are tracked in GitHub Issues at `apnea/civ4-maps` (uses the `gh` CLI). See `docs/agents/issue-tracker.md`.

### Triage labels

The five canonical triage roles under their default names. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.
