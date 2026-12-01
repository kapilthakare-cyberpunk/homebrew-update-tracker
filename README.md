<p align="center">
  <img src="assets/readme/hero.svg" alt="Homebrew Update Tracker - Track newly discovered formulae and casks" width="100%" />
</p>

# Homebrew Software Discovery Log

A macOS utility that records newly discovered Homebrew formulae and casks, then builds a searchable HTML table you can revisit later. It is designed for people who miss a package announcement during the day and want a simple history of new tools and apps to explore.

## What it does

- Once a day (09:00, LaunchAgent) downloads the full formulae.brew.sh catalog and diffs it against a saved `snapshot.json`.
- Because it diffs the catalog, it never misses items when another tool already ran `brew update` (the old approach parsed one-time `brew update` output).
- Appends new formulae and casks, with descriptions, to `homebrew-updates.json` and regenerates a searchable `index.html`.
- Missed days catch up automatically: the next run reports everything added since the last snapshot.

## Usage

```bash
python3 track_new.py                    # daily run (also what the LaunchAgent does)
python3 track_new.py --push             # also commit and push data + html
python3 track_new.py --baseline OLD.json  # first run only: seed from an older {"formulae":[],"casks":[]} snapshot
cp com.kapilthakare.homebrew-tracker.plist ~/Library/LaunchAgents/
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.kapilthakare.homebrew-tracker.plist
open index.html
```

Entries marked "backfill" were found in bulk against an older baseline, so their date is the discovery run, not the true release date.
