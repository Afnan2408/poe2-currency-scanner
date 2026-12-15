#!/usr/bin/env python3
"""Fetch the other exchange categories (essences, runes, soul cores, gems, fragments...) from
poe.ninja and write docs/data/items.json.

Overview requests only (one per category), so no per-item details calls. Runs as its own
workflow step after fetch.py; a failure here never touches the currency data.
"""
import json
import os
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch  # noqa: E402  (shares the rate limiter, icon download and writer)

# poe.ninja category -> label shown on the page. A category that returns no lines is skipped.
TYPES = {
    "Currency": "Other currency",
    "Fragments": "Fragments",
    "Essences": "Essences",
    "SoulCores": "Soul cores",
    "Runes": "Runes",
    "UncutGems": "Uncut gems",
    "LineageSupportGems": "Lineage supports",
    "Idols": "Idols",
    "Abyss": "Abyss",
    "Breach": "Breach",
    "Delirium": "Delirium",
    "Ritual": "Ritual",
    "Expedition": "Expedition",
}
MIN_VOL = 0.5      # Divine traded per hour; below this a price is too thin to trust
TOP = 50           # most-traded items kept per category


def fresh_enough():
    mins = float(os.environ.get("SKIP_IF_FRESH_MIN") or 0)
    p = os.path.join(fetch.DATA, "items.json")
    if not mins or not os.path.exists(p):
        return False
    try:
        t = json.load(open(p, encoding="utf-8"))["generatedAt"]
        age = (fetch.dt.datetime.now(fetch.dt.timezone.utc) - fetch.dt.datetime.fromisoformat(t.replace("Z", "+00:00"))).total_seconds() / 60
        return age < mins
    except Exception:  # noqa: BLE001
        return False


def main():
    if fresh_enough():
        print("skip: data is fresh")
        return 0
    latest = json.load(open(os.path.join(fetch.DATA, "latest.json"), encoding="utf-8"))
    league = latest["league"]
    cats, icons, got, imap = {}, {}, 0, {}
    for t, label in TYPES.items():
        try:
            ov = fetch.get(f"{fetch.BASE}/exchange/current/overview?league={urllib.parse.quote(league)}&type={t}")
        except RuntimeError as e:
            print(f"skip {t}: {e}")
            continue
        meta = {i["id"]: i for i in ov.get("items", [])}
        rows = []
        for l in ov.get("lines", []):
            m0 = meta.get(l["id"])
            if m0 and l.get("primaryValue") and l["id"] not in ("divine", "exalted", "chaos"):
                imap[l["id"]] = {"id": l["id"], "name": m0["name"], "cat": label,                                  "img": os.path.splitext(os.path.basename(m0.get("image") or ""))[0].lower() or None,
                                 "image": m0.get("image"), "type": t, "did": m0.get("detailsId")}
            m, v, p = meta.get(l["id"]), l.get("volumePrimaryValue") or 0, l.get("primaryValue")
            if not m or not p or v < MIN_VOL or l["id"] in ("divine", "exalted", "chaos"):
                continue
            ch = (l.get("sparkline") or {}).get("totalChange")
            rows.append({
                "id": l["id"], "name": m["name"],
                "img": os.path.splitext(os.path.basename(m.get("image") or ""))[0].lower() or None,
                "price": fetch.sig(p), "vol": fetch.sig(v),
                "chg7": fetch.sig(ch / 100) if ch is not None else None,
                "_image": m.get("image"),
            })
        rows.sort(key=lambda r: -r["vol"])
        rows = rows[:TOP]
        if not rows:
            continue
        for r in rows:
            fetch.ensure_icon(r["id"], r.pop("_image"))
            for e in ("png", "webp"):
                if os.path.exists(os.path.join(fetch.ICONS, r["id"] + "." + e)):
                    icons[r["id"]] = e
                    break
        cats[label] = rows
        got += len(rows)
    if not cats:
        print("no categories returned data; keeping the old file")
        return 1
    new_map = {"league": league, "items": sorted(imap.values(), key=lambda r: r["id"])}
    mp = os.path.join(fetch.DATA, "itemmap.json")
    try:
        same = json.load(open(mp, encoding="utf-8")) == new_map
    except (OSError, ValueError):
        same = False
    if not same:                    # no price in it, so it only changes when the item list changes
        fetch.write("itemmap.json", new_map)
    fetch.write("items.json", {"generatedAt": fetch.now().isoformat().replace("+00:00", "Z"),
                               "league": league, "icons": icons, "cats": cats})
    print("ok", league, {k: len(v) for k, v in cats.items()}, "items", got)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001
        print("items failed:", e)
        sys.exit(1)
