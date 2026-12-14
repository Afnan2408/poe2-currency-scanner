"""Read GGG's public hourly Currency Exchange digests and write docs/data/spreads.json.

Runs as its own step after fetch.py, so a failure here never touches the poe.ninja data.
Ratios from the API are whole numbers of market_pair[0] per market_pair[1]; every value is
computed by currency key, never by the label (lowest/highest), and stored as "first per second".
"""
import datetime as dt
import json
import os
import statistics
import sys
import time
import urllib.error
import urllib.request

CX = "https://web.poecdn.com/api/currency-exchange/poe2/{}"
UA = "poe2-currency-scanner (+https://github.com/Afnan2408/poe2-currency-scanner)"
DATA = os.path.join("docs", "data")
BASE_META = {
    "divine": "Metadata/Items/Currency/CurrencyModValues",
    "exalted": "Metadata/Items/Currency/CurrencyAddModToRare",
    "chaos": "Metadata/Items/Currency/CurrencyRerollRare",
}
KEEP_HOURS = 24      # hours stored per pair
WINDOW = 6           # hours used for the clean range
MAX_FETCH = 12       # digests fetched per run
MIN_KEPT = 3         # hours that must pass the noise filter
MIN_RATIO = 20       # API ratios are whole numbers: below ~20 per 1 the rounding alone is over 5%
MIN_VALUE_VOL = 10   # hourly units traded of the more valuable side, median over the window
BAND = (0.8, 1.25)   # a low/high is kept only within this band around that hour's average
DELAY = 1.5


def get(hour):
    """Digest for one closed hour, or None when GGG has not published it yet (404 / empty)."""
    req = urllib.request.Request(CX.format(hour), headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            d = json.loads(r.read())
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    return d if d.get("markets") else None


def idmap(items):
    """metadata id -> our id, for the base currencies and every item we track.

    Icon names can be shared by several items (gem levels, rune tiers). Such a name is
    ambiguous, so it is dropped rather than letting the last item win.
    """
    m = {meta: cid for cid, meta in BASE_META.items()}
    seen = {}
    for r in items:
        if r.get("img"):
            seen.setdefault(r["img"], set()).add(r["id"])
    by_img = {k: next(iter(v)) for k, v in seen.items() if len(v) == 1}
    return m, by_img, sum(1 for v in seen.values() if len(v) > 1)


def meta_to_id(meta, m, by_img):
    if meta in m:
        return m[meta]
    return by_img.get(meta.rsplit("/", 1)[-1].lower())


def one_hour(d, league, m, by_img):
    out = {}
    unmapped = 0
    for mk in d.get("markets", []):
        if mk.get("league") != league:
            continue
        pair = mk.get("market_pair") or []
        if len(pair) != 2:
            continue
        ids = [meta_to_id(x, m, by_img) for x in pair]
        if None in ids:
            unmapped += 1
            continue
        if not (set(ids) & set(BASE_META)):       # keep only pairs with a base currency
            continue
        # canonical order by our id, ratio = first per second
        (ia, ma), (ib, mb) = sorted(zip(ids, pair))
        va, vb = mk["volume_traded"].get(ma, 0), mk["volume_traded"].get(mb, 0)
        if not va or not vb:
            continue
        vw = va / vb
        rec = {"vw": vw, "va": va, "vb": vb, "sa": mk["lowest_stock"].get(ma, 0)}
        rr = []
        for f in ("lowest_ratio", "highest_ratio"):
            ra, rb = mk[f].get(ma, 0), mk[f].get(mb, 0)
            if ra and rb:
                rr.append(ra / rb)
        if len(rr) == 2:
            rec["lo"], rec["hi"] = min(rr), max(rr)
        out[f"{ia}|{ib}"] = rec
    return out, unmapped


def sig(x, n=4):
    from math import floor, log10
    return 0 if not x else round(x, n - 1 - int(floor(log10(abs(x)))))


def clean(hours):
    """hours: list of (t, rec) oldest first. Returns the cleaned summary or None."""
    win = hours[-WINDOW:]
    los, his, vws = [], [], []
    for t, r in win:
        vws.append(r["vw"])
        if "lo" in r and BAND[0] * r["vw"] <= r["lo"] <= r["vw"]:
            los.append(r["lo"])
        if "hi" in r and r["vw"] <= r["hi"] <= BAND[1] * r["vw"]:
            his.append(r["hi"])
    if len(los) < MIN_KEPT or len(his) < MIN_KEPT:
        return None
    lo, hi, vw = statistics.median(los), statistics.median(his), statistics.median(vws)
    if not lo < vw < hi or max(vw, 1 / vw) < MIN_RATIO:
        return None
    value_vol = statistics.median([r["vb"] if r["vw"] >= 1 else r["va"] for _, r in win])
    if value_vol < MIN_VALUE_VOL:
        return None
    trend = vws[-1] / vws[0] - 1 if len(vws) > 1 else 0.0
    spread = hi / lo - 1
    return {"lo": sig(lo), "hi": sig(hi), "vw": sig(vw), "spread": sig(spread),
            "seenLo": len(los), "seenHi": len(his), "of": len(win),
            "trend": sig(trend), "moving": abs(trend) >= 0.7 * spread,
            "volA": sig(statistics.median([r["va"] for _, r in win]), 3),
            "volB": sig(statistics.median([r["vb"] for _, r in win]), 3)}


def main():
    latest = json.load(open(os.path.join(DATA, "latest.json"), encoding="utf-8"))
    league = latest["league"]
    tracked = list(latest["items"])
    ip = os.path.join(DATA, "items.json")
    if os.path.exists(ip):
        try:
            it = json.load(open(ip, encoding="utf-8"))
            if it.get("league") == league:
                tracked += [r for rows in it["cats"].values() for r in rows]
        except (ValueError, KeyError):
            pass
    m, by_img, ambiguous = idmap(tracked)
    if not by_img:
        print("skip: latest.json has no image names yet")
        return 0
    path = os.path.join(DATA, "spreads-hours.json")
    old = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    store = old.get("hours", {}) if old.get("league") == league else {}   # pair -> {hour: rec}
    last = old.get("lastHour") if old.get("league") == league else None
    now_h = int(time.time()) // 3600 * 3600
    start = (last + 3600) if last else now_h - 8 * 3600
    start = max(start, now_h - KEEP_HOURS * 3600)
    fetched, unmapped, h = 0, 0, start
    # Only hours that closed at least 20 minutes ago: an unpublished hour answers 404 with a
    # one-year cache header, so asking too early could lock in a 404 for that URL.
    newest = (int(time.time()) - 1200 - 3600) // 3600 * 3600   # hour h is closed once now >= h + 3600 + 20 min
    while h <= newest and fetched < MAX_FETCH:
        d = get(h)
        if d is None:
            if h <= newest - 2 * 3600:      # long past: treat as lost, do not get stuck on it
                print(f"hour {h} missing, skipping")
                last = h
                h += 3600
                fetched += 1
                time.sleep(DELAY)
                continue
            print(f"hour {h} not published yet; stopping")
            break
        fetched += 1
        pairs, un = one_hour(d, league, m, by_img)
        unmapped = un
        for k, rec in pairs.items():
            store.setdefault(k, {})[str(h)] = rec
        last = h
        nxt = d.get("next_change_id")
        if not nxt or nxt <= h:
            break
        h = nxt
        time.sleep(DELAY)
    if fetched == 0:
        print("up to date" if store else "nothing fetched")
        return 0
    cutoff = (last or now_h) - (KEEP_HOURS - 1) * 3600
    out_pairs, kept_hours = {}, {}
    for k, hrs in store.items():
        hrs = {t: r for t, r in hrs.items() if int(t) >= cutoff}
        if not hrs:
            continue
        kept_hours[k] = hrs
        series = sorted(((int(t), r) for t, r in hrs.items()))
        c = clean(series)
        if c:
            out_pairs[k] = c
    result = {"generatedAt": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
              "league": league, "lastHour": last, "unmapped": unmapped, "ambiguous": ambiguous, "pairs": out_pairs}
    with open(os.path.join(DATA, "spreads.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, separators=(",", ":"))
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"league": league, "lastHour": last,
                   "hours": {k: {t: {a: sig(b, 5) for a, b in r.items()} for t, r in v.items()} for k, v in kept_hours.items()}},
                  f, separators=(",", ":"))
    print(f"ok league={league} fetched={fetched} lastHour={last} pairs={len(out_pairs)} unmapped={unmapped}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001
        print("spreads failed:", e)
        sys.exit(1)
