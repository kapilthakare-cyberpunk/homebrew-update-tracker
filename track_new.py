#!/usr/bin/env python3
"""Daily Homebrew discovery log.

Diffs the full formulae.brew.sh catalog against a saved snapshot, so results do
not depend on who ran `brew update` first. New items are appended to
homebrew-updates.json and index.html is regenerated.

Usage:
  track_new.py                       # normal daily run
  track_new.py --baseline OLD.json   # first run: treat OLD.json ({"formulae":[..],"casks":[..]}) as the snapshot
  track_new.py --push                # also git commit + push data/html
"""
import argparse
import json
import subprocess
import sys
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "homebrew-updates.json"
SNAP = ROOT / "snapshot.json"
HTML = ROOT / "index.html"
API = "https://formulae.brew.sh/api/{}.json"


def fetch(kind):
    req = urllib.request.Request(API.format(kind), headers={"User-Agent": "homebrew-update-tracker"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def catalog():
    items = {"formula": {}, "cask": {}}
    for f in fetch("formula"):
        items["formula"][f["name"]] = {"desc": f.get("desc") or "", "homepage": f.get("homepage") or ""}
    for c in fetch("cask"):
        label = (c.get("name") or [c["token"]])[0]
        desc = c.get("desc") or ""
        items["cask"][c["token"]] = {"desc": desc or label, "homepage": c.get("homepage") or ""}
    return items


def load_snapshot(baseline):
    path = Path(baseline) if baseline else SNAP
    if not path.exists():
        return None
    d = json.loads(path.read_text())
    return {"formula": set(d["formulae"]), "cask": set(d["casks"])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline")
    ap.add_argument("--push", action="store_true")
    args = ap.parse_args()

    cat = catalog()
    if len(cat["formula"]) < 5000 or len(cat["cask"]) < 4000:
        sys.exit("Catalog looks truncated; aborting without changes.")

    old = load_snapshot(args.baseline)
    entries = json.loads(DATA.read_text()) if DATA.exists() else []
    today = date.today().isoformat()
    added = 0
    if old is None:
        print("No snapshot yet: saving today's catalog as the baseline.")
    else:
        backfill = bool(args.baseline)
        seen = {(e.get("kind", "formula"), e["name"]) for e in entries}
        for kind in ("formula", "cask"):
            for name in sorted(set(cat[kind]) - old[kind]):
                if (kind, name) in seen:
                    continue
                info = cat[kind][name]
                entries.append({"date": today, "kind": kind, "name": name, "desc": info["desc"],
                                "homepage": info["homepage"], **({"backfill": True} if backfill else {})})
                added += 1
    DATA.write_text(json.dumps(entries, indent=2, ensure_ascii=False) + "\n")
    tmp = SNAP.with_suffix(".tmp")
    tmp.write_text(json.dumps({"updated": today, "formulae": sorted(cat["formula"]),
                               "casks": sorted(cat["cask"])}, ensure_ascii=False))
    tmp.replace(SNAP)
    subprocess.run([sys.executable, str(ROOT / "generate-homebrew-html.py"), str(DATA), str(HTML)], check=True)
    print(f"{today}: {added} new item(s); {len(entries)} total tracked.")

    if args.push:
        subprocess.run(["git", "-C", str(ROOT), "add", "homebrew-updates.json", "snapshot.json", "index.html"], check=True)
        if subprocess.run(["git", "-C", str(ROOT), "diff", "--cached", "--quiet"]).returncode:
            subprocess.run(["git", "-C", str(ROOT), "commit", "-m", f"Homebrew discoveries {today}: {added} new"], check=True)
            subprocess.run(["git", "-C", str(ROOT), "push"], check=True)


if __name__ == "__main__":
    main()
