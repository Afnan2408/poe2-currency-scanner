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
MAX_FETCH = 26       # digests fetched per run
MIN_KEPT = 3         # hours that must pass the noise filter
MIN_RATIO = 20       # API ratios are whole numbers: below ~20 per 1 the rounding alone is over 5%
MIN_MARKET_VOL = 30      # Divine traded per hour a market needs before it can be one leg of an item route
MIN_HELD = 4             # hours (of the last WINDOW) an item must be dearer in the sell market than in the buy market
MIN_MARKET_VOL = 30  # Divine traded per hour a market needs to be one leg of an item route
MIN_HELD = 4         # hours of the last WINDOW the sell market must be dearer than the buy market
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
        rec = {"vw": vw, "va": va, "vb": vb}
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


def hour_rates(hours, t):
    """Divine / Exalted / Chaos in Divine for one hour, from that hour's own averages, or None."""
    a, b = hours.get("divine|exalted", {}).get(t), hours.get("chaos|divine", {}).get(t)
    if not a or not b or not a.get("vw") or not b.get("vw"):
        return None
    return {"divine": 1.0, "exalted": 1 / a["vw"], "chaos": b["vw"]}


def digest_items(hours, last, tracked, skip, pd):
    """Per-market prices for tracked non-base items, from the digest of the last WINDOW hours.

    mk[base]  = [average price in Divine, Divine traded per hour]  (for volume caps and the direction vote)
    ex[base]  = [units of base to pay per item when buying, units of base received per item when selling],
                taken from the band-filtered worst-side extremes, so a route is priced at what you can
                actually trade at, not at the average. Stored in base units so they never drift with rates.
    A market is used only if the item trades at least MIN_VALUE_VOL units an hour there.
    """
    win = [str(last - i * 3600) for i in range(WINDOW)]
    byit = {}
    for k, hrs in hours.items():
        a, b = k.split("|")
        if (a in pd) == (b in pd):
            continue
        bs, it, base_first = (a, b, True) if a in pd else (b, a, False)
        if it in skip or it not in tracked:
            continue
        for t in win:
            r = hrs.get(t)
            if not r or not r.get("vw"):
                continue
            vw = r["vw"]
            bpi = vw if base_first else 1 / vw                        # base units per 1 item
            units = r["vb"] if base_first else r["va"]
            pdiv = bpi / pd[bs]
            lo_ok = "lo" in r and BAND[0] * vw <= r["lo"] <= vw
            hi_ok = "hi" in r and vw <= r["hi"] <= BAND[1] * vw
            if base_first:
                buy, sell = (r["hi"] if hi_ok else None), (r["lo"] if lo_ok else None)
            else:
                buy, sell = (1 / r["lo"] if lo_ok else None), (1 / r["hi"] if hi_ok else None)
            ph = hour_rates(hours, t)
            if not ph:
                continue
            byit.setdefault(it, {}).setdefault(bs, {})[t] = (pdiv, units * pdiv, units, buy, sell, bpi, bpi / ph[bs])
    out = []
    for it, m in byit.items():
        use = {bs: v for bs, v in m.items()
               if len(v) >= MIN_KEPT and statistics.median(x[2] for x in v.values()) >= MIN_VALUE_VOL
               and statistics.median(x[1] for x in v.values()) >= MIN_MARKET_VOL}
        mk, ex = {}, {}
        for bs, v in use.items():
            buys = [x[3] for x in v.values() if x[3]]
            sells = [x[4] for x in v.values() if x[4]]
            if len(buys) >= MIN_KEPT and len(sells) >= MIN_KEPT:
                buy_p, sell_p = statistics.median(buys), statistics.median(sells)
            else:
                # Hourly lows and highs are whole-number ratios and fail the band for cheap items. Their
                # volume averages are exact, so price conservatively: pay the highest hourly average
                # in the window and receive the lowest.
                bp = [x[5] for x in v.values()]
                if len(bp) < MIN_KEPT:
                    continue
                buy_p, sell_p = max(bp), min(bp)
            mk[bs] = [sig(statistics.median(x[0] for x in v.values())), sig(statistics.median(x[1] for x in v.values()))]
            ex[bs] = [sig(buy_p), sig(sell_p)]
        if len(mk) >= 3:
            # an item's price should agree across markets; one that is far from the rest is a thin or
            # rounded market, not a real gap
            mid = statistics.median(v[0] for v in mk.values())
            mk = {b: v for b, v in mk.items() if abs(v[0] / mid - 1) <= 0.25}
            ex = {b: v for b, v in ex.items() if b in mk}
        if len(mk) < 2:
            continue
        ps = []        # buy>sell pairs where the sell market was dearer in at least MIN_HELD of the hours both traded
        for b in mk:
            for s_ in mk:
                if b == s_:
                    continue
                both = [t for t in win if t in use[b] and t in use[s_]]
                held = sum(1 for t in both if use[s_][t][6] > use[b][t][6])
                if len(both) >= MIN_HELD and held >= MIN_HELD and held >= 2 * len(both) / 3:
                    ps.append(f"{b}>{s_}")
        out.append({"id": it, "name": tracked[it]["name"], "mk": mk, "ex": ex, "ps": ps})
    return out


def base_rates(hours, last):
    """Divine / Exalted / Chaos rates straight from the digest's volume-weighted averages.

    Not run through clean(): ratios near 1:6 are whole numbers in the API, so lo/hi are useless, but
    the volume totals give an exact average. r is "first per second" (chaos|divine = Chaos per Divine).
    lo/hi are the lowest and highest hourly average over the window. vol is Divine traded per hour.
    The three pairs must agree with each other (Chaos per Exalted against the route through Divine)
    within 20%, otherwise none is published.
    """
    if not last:
        return {}
    win = [str(last - i * 3600) for i in range(WINDOW - 1, -1, -1)]
    got = {}
    for k in ("chaos|divine", "chaos|exalted", "divine|exalted"):
        hrs = hours.get(k) or {}
        ser = [hrs[t] for t in win if t in hrs and hrs[t].get("vw")]
        if len(ser) < 3 or str(last) not in hrs or not hrs[str(last)].get("vw"):
            return {}
        got[k] = (hrs[str(last)]["vw"], ser)
    epd = 1 / got["divine|exalted"][0]            # Exalted per Divine
    cpd = got["chaos|divine"][0]                  # Chaos per Divine
    if abs(cpd / epd / got["chaos|exalted"][0] - 1) > 0.2:
        return {}
    per = {"divine": 1.0, "exalted": epd, "chaos": cpd}
    out = {}
    for k, (rt, ser) in got.items():
        a, b = k.split("|")
        vws = [x["vw"] for x in ser]
        vol = statistics.median(min(x["va"] / per[a], x["vb"] / per[b]) for x in ser)
        out[k] = {"r": sig(rt, 5), "lo": sig(min(vws), 5), "hi": sig(max(vws), 5), "vol": sig(vol, 3), "n": len(ser)}
    return out


MIN_HOUR_VALUE = 0.5      # an item pair-hour under 0.5 Divine traded is noise and is not stored


def prune(hours):
    """Drop item pair-hours worth under MIN_HOUR_VALUE Divine. Base pairs are kept whole."""
    ex, ch = hours.get("divine|exalted", {}), hours.get("chaos|divine", {})
    out = {}
    for k, hrs in hours.items():
        a, b = k.split("|")
        if (a in BASE_META) and (b in BASE_META):
            out[k] = hrs
            continue
        if (a in BASE_META) == (b in BASE_META):      # neither side is a base currency
            continue
        bs, side = (a, "va") if a in BASE_META else (b, "vb")
        keep = {}
        for t, r in hrs.items():
            e, c = ex.get(t), ch.get(t)
            if not (e and c and e.get("vw") and c.get("vw")):
                continue
            per = {"divine": 1.0, "exalted": 1 / e["vw"], "chaos": c["vw"]}[bs]
            if r[side] / per >= MIN_HOUR_VALUE:
                keep[t] = r
        if keep:
            out[k] = keep
    return out


def item_prices(hours, last, ids):
    """GGG price for every catalogued item that trades against a base currency.

    Price is the median hourly average in Divine over the last WINDOW hours in the market where the most
    units trade; volume is the Divine traded per hour summed over all markets. Every hour is converted
    with that same hour's Divine/Exalted/Chaos averages. change is the median of the last 3 hours over the
    first 3 hours kept (about 24 h). No prices come from anywhere but the digest.
    """
    if not last:
        return {}
    win = {str(last - i * 3600) for i in range(WINDOW)}

    def per(t):
        return hour_rates(hours, t)

    mk = {}
    for k, hrs in hours.items():
        a, b = k.split("|")
        if (a in BASE_META) == (b in BASE_META):
            continue
        bs, it, base_first = (a, b, True) if a in BASE_META else (b, a, False)
        if it not in ids:
            continue
        ser = []
        for t, r in hrs.items():
            p = per(t)
            if not p or not r.get("vw"):
                continue
            bpi = r["vw"] if base_first else 1 / r["vw"]
            units = r["vb"] if base_first else r["va"]
            if units <= 0:
                continue
            pdiv = bpi / p[bs]
            ser.append((int(t), pdiv, units * pdiv))
        ser.sort()
        rec = [x for x in ser if str(x[0]) in win]
        if len(rec) < MIN_KEPT or statistics.median(x[2] for x in rec) < 0.5:       # under 0.5 Divine an hour is too thin
            continue
        mk.setdefault(it, []).append({"p": statistics.median(x[1] for x in rec), "v": statistics.median(x[2] for x in rec), "s": ser})
    out = {}
    for it, ms in mk.items():
        best = max(ms, key=lambda m: m["v"] / m["p"])   # most units: a few lopsided Divine trades must not set the price
        ch = None
        if len(best["s"]) >= 12 and best["s"][-1][0] - best["s"][0][0] >= 20 * 3600:     # labelled 24 h, so it needs about a day of hours
            ch = statistics.median(x[1] for x in best["s"][-3:]) / statistics.median(x[1] for x in best["s"][:3]) - 1
        out[it] = {"p": sig(best["p"]), "v": sig(sum(m["v"] for m in ms), 3), "c": None if ch is None else sig(ch, 3)}
    return out


def watch_items(hours, last, allr, pd):
    """Pairs whose hourly volume-weighted price swung by 8% or more over the last hours.

    VWAP is backed by real trades and is not rounded, unlike the hourly lows and highs. The order
    prices are the second-lowest and second-highest hourly VWAP, so they sit inside the range.
    """
    win = [str(last - i * 3600) for i in range(WINDOW - 1, -1, -1)]     # oldest first
    out = []
    for k, hrs in hours.items():
        a, b = k.split("|")
        if (a in BASE_META) == (b in BASE_META):
            continue
        bs, it, base_first = (a, b, True) if a in BASE_META else (b, a, False)
        if it not in allr:
            continue
        ser, units, bunits = [], [], []
        for t in win:
            r = hrs.get(t)
            if not r or not r.get("vw"):
                continue
            ser.append(r["vw"] if base_first else 1 / r["vw"])
            units.append(r["vb"] if base_first else r["va"])
            bunits.append(r["va"] if base_first else r["vb"])
        # both sides must trade: a side with only a few units an hour makes the average jump on rounding alone
        if len(ser) < 4 or statistics.median(units) < MIN_VALUE_VOL or statistics.median(bunits) < MIN_VALUE_VOL:
            continue
        rng = max(ser) / min(ser) - 1
        if rng < 0.08 or abs(ser[-1] / ser[0] - 1) >= 0.7 * rng:
            continue
        o = sorted(ser)
        gran = statistics.median(1 / u + 1 / v for u, v in zip(units, bunits))     # rounding error of one hourly average
        if gran > (o[-2] / o[1] - 1) / 3:
            continue
        # Fast-fill prices: the buy price is one the hourly average was at or below in at least 3 hours,
        # the sell price one it was at or above in at least 3 hours, so both were reached repeatedly
        fb, fs = (o[2], o[-3]) if len(o) >= 5 else (None, None)
        dv = statistics.median(u * p / pd[bs] for u, p in zip(units, ser))      # Divine traded an hour
        out.append({"id": it, "name": allr[it]["name"], "b": bs, "lo": sig(o[1]), "hi": sig(o[-2]),
                    "fb": sig(fb) if fb else None, "fs": sig(fs) if fs else None, "dv": sig(dv, 3),
                    "mid": sig(statistics.median(ser)), "rng": sig(rng), "vol": sig(statistics.median(units), 3), "seen": len(ser)})
    out.sort(key=lambda w: -w["vol"])
    return out[:80]


def main():
    latest = json.load(open(os.path.join(DATA, "latest.json"), encoding="utf-8"))
    league = latest["league"]
    tracked, extra = list(latest["items"]), []
    mp = os.path.join(DATA, "itemmap.json")
    if os.path.exists(mp):
        try:
            im = json.load(open(mp, encoding="utf-8"))
            if im.get("league") == league:
                extra = im["items"]
        except (ValueError, KeyError):
            pass
    ip = os.path.join(DATA, "items.json")
    if os.path.exists(ip):
        try:
            it = json.load(open(ip, encoding="utf-8"))
            if it.get("league") == league:
                tracked += [r for rows in it["cats"].values() for r in rows]
        except (ValueError, KeyError):
            pass
    m, by_img, ambiguous = idmap(tracked + extra)
    mm = os.path.join(DATA, "metamap.json")      # GGG metadata id -> our id, built once from poe2db item pages
    mapver = ""
    if os.path.exists(mm):
        try:
            mj = json.load(open(mm, encoding="utf-8"))
            m.update(mj["meta"])
            m.update({meta: cid for cid, meta in BASE_META.items()})      # the three base currencies are never remapped
            mapver = f'{mj.get("built", "")}:{len(mj["meta"])}'
        except (ValueError, KeyError):
            pass
    if not by_img:
        print("skip: latest.json has no image names yet")
        return 0
    path = os.path.join(DATA, "spreads-hours.json")
    old = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    same = old.get("league") == league and old.get("map", "") == mapver     # a new id map means the stored hours missed items: read them again
    store = old.get("hours", {}) if same else {}   # pair -> {hour: rec}
    last = old.get("lastHour") if same else None
    now_h = int(time.time()) // 3600 * 3600
    start = (last + 3600) if last else now_h - (KEEP_HOURS - 1) * 3600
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
    sp = os.path.join(DATA, "spreads.json")
    have_items = False
    if os.path.exists(sp):
        try:
            have_items = json.load(open(sp, encoding="utf-8")).get("v") == 7
        except ValueError:
            pass
    if fetched == 0 and have_items:
        print("up to date" if store else "nothing fetched")
        return 0
    cutoff = (last or now_h) - (KEEP_HOURS - 1) * 3600
    out_pairs, kept_hours = {}, {}
    for k, hrs in prune({k: {t: r for t, r in v.items() if int(t) >= cutoff} for k, v in store.items()}).items():
        if not hrs:
            continue
        kept_hours[k] = hrs
        series = sorted(((int(t), r) for t, r in hrs.items()))
        c = clean(series)
        if c:
            out_pairs[k] = c
    base = base_rates(kept_hours, last)
    pd = {"divine": 1.0, "exalted": 1 / base["divine|exalted"]["r"], "chaos": base["chaos|divine"]["r"]} if base else None
    skip = set(BASE_META)      # every other item, the main currencies included, is priced from the digest
    tr = {r["id"]: r for r in tracked if r["id"] not in skip}
    allr = {r["id"]: r for r in tracked + extra if r["id"] not in BASE_META}
    ditems = digest_items(kept_hours, last, tr, skip, pd) if pd else []
    watch = watch_items(kept_hours, last, allr, pd) if pd else []
    prices = item_prices(kept_hours, last, set(allr)) if pd else {}
    icons = {}
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import fetch
        for w in watch:
            fetch.ensure_icon(w["id"], (allr.get(w["id"]) or {}).get("image"))
            for e in ("png", "webp"):
                if os.path.exists(os.path.join(fetch.ICONS, w["id"] + "." + e)):
                    icons[w["id"]] = e
                    break
    except Exception as e:  # noqa: BLE001
        print("icons skipped:", e)
    result = {"generatedAt": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
              "league": league, "lastHour": last, "unmapped": unmapped, "ambiguous": ambiguous, "pairs": out_pairs, "items": ditems, "watch": watch, "base": base, "prices": prices, "icons": icons, "v": 7}
    with open(os.path.join(DATA, "spreads.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, separators=(",", ":"))
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"league": league, "lastHour": last, "map": mapver,
                   "hours": {k: {t: {a: sig(b, 5) for a, b in r.items()} for t, r in v.items()} for k, v in kept_hours.items()}},
                  f, separators=(",", ":"))
    print(f"ok league={league} fetched={fetched} lastHour={last} pairs={len(out_pairs)} items={len(ditems)} watch={len(watch)} prices={len(prices)} base={len(base)} unmapped={unmapped}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001
        print("spreads failed:", e)
        sys.exit(1)
