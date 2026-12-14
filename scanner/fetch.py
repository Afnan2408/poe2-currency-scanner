#!/usr/bin/env python3
"""Fetch PoE2 currency prices from poe.ninja and write docs/data/*.json.

Standard library only. Runs hourly in GitHub Actions (PoE2 data refreshes about hourly).
Never overwrites good data with a failed fetch.
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request

BASE = "https://poe.ninja/poe2/api/economy"
UA = "poe2-currency-scanner (+https://github.com/Afnan2408/poe2-currency-scanner)"
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DATA = os.path.join(ROOT, "docs", "data")
DETAIL_COUNT = 20          # details requests per run (2 base legs + top by volume)
DELAY = 1.5                # seconds between requests
HISTORY_MAX = 168          # hourly points kept (7 days)
BASES = ("exalted", "chaos")   # currencies the markets are quoted in, besides divine


def now():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


_last = [0.0]


def get(url, tries=3):
    err = None
    for i in range(tries):
        wait = DELAY - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=25) as r:
                body = r.read().decode("utf-8")
            if body.lstrip().startswith("<"):
                raise RuntimeError("got HTML instead of JSON (probably blocked by Cloudflare)")
            return json.loads(body)
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(3 * (i + 1))
    raise RuntimeError(f"{url} failed: {err}")


ICONS = os.path.join(ROOT, "docs", "assets", "icons")
CDN = "https://web.poecdn.com"      # GGG's image server, same files the game sites use


def ensure_icon(cid, image_path):
    """Download a currency icon once (PNG or WebP); never re-download. Failure is not fatal."""
    if not image_path or any(os.path.exists(os.path.join(ICONS, cid + e)) for e in (".png", ".webp")):
        return
    _last_wait()
    try:
        url = image_path if image_path.startswith("http") else CDN + image_path
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=25) as r:
            body = r.read(200_000)
        if body.startswith(b"\x89PNG"):
            ext = ".png"
        elif body[:4] == b"RIFF" and body[8:12] == b"WEBP":
            ext = ".webp"
        else:
            return
        os.makedirs(ICONS, exist_ok=True)
        with open(os.path.join(ICONS, cid + ext), "wb") as f:
            f.write(body)
    except Exception:  # noqa: BLE001
        return


def _last_wait():
    wait = DELAY - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    _last[0] = time.time()


def sig(x, n=4):
    if x is None or x == 0:
        return x
    from math import floor, log10
    return round(x, n - 1 - int(floor(log10(abs(x)))))


def ts(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def trend(pairs, perdiv):
    """7-day price change and 7-day average hourly volume from the busiest pair."""
    best = max(pairs, key=lambda p: p.get("volumePrimaryValue") or 0)
    hist = sorted(best.get("history") or [], key=lambda h: ts(h["timestamp"]), reverse=True)
    if len(hist) < 2:
        return None, None
    t0 = ts(hist[0]["timestamp"])
    target = t0 - dt.timedelta(days=7)
    old = min(hist, key=lambda h: abs((ts(h["timestamp"]) - target).total_seconds()))
    chg = None
    if abs((ts(old["timestamp"]) - target).total_seconds()) <= 36 * 3600 and old["rate"]:
        chg = hist[0]["rate"] / old["rate"] - 1
    vols = [h.get("volumePrimaryValue") or 0 for h in hist[:7]]
    return chg, sum(vols) / len(vols)


def fresh_enough():
    """Skip a scheduled run when the data is already newer than SKIP_IF_FRESH_MIN minutes."""
    try:
        mins = float(os.environ.get("SKIP_IF_FRESH_MIN") or 0)
        if not mins:
            return False
        with open(os.path.join("docs", "data", "latest.json"), encoding="utf-8") as f:
            t = json.load(f)["generatedAt"]
        age = (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(t.replace("Z", "+00:00"))).total_seconds() / 60
        return age < mins
    except Exception:
        return False


def main():
    if fresh_enough():
        print("skip: data is fresh")
        return
    os.makedirs(DATA, exist_ok=True)
    leagues = get(f"{BASE}/leagues")
    cands = [l["id"] for l in leagues]
    if "Standard" not in cands:
        cands.append("Standard")
    league = overview = None
    for c in cands:
        try:
            ov = get(f"{BASE}/exchange/current/overview?league={urllib.parse.quote(c)}&type=Currency")
        except RuntimeError:
            continue
        if len(ov.get("lines", [])) >= 10:
            league, overview = c, ov
            break
    if not overview:
        raise RuntimeError("no league returned currency data")

    meta = {i["id"]: i for i in overview["items"]}
    rates = overview["core"]["rates"]            # units per 1 Divine
    perdiv = {"divine": 1.0, **{k: float(v) for k, v in rates.items()}}
    lines = sorted(overview["lines"], key=lambda l: l.get("volumePrimaryValue") or 0, reverse=True)
    others = [l["id"] for l in lines if l["id"] not in BASES and l["id"] != "divine" and l["id"] in meta]
    targets = list(BASES) + others[: DETAIL_COUNT - len(BASES)]
    ov_by_id = {l["id"]: l for l in lines}

    items, skipped, det = [], [], {}
    for cid in targets:
        m = meta.get(cid)
        if not m:
            skipped.append(cid)
            continue
        try:
            d = get(f"{BASE}/exchange/current/details?league={urllib.parse.quote(league)}&type=Currency&id={urllib.parse.quote(m['detailsId'])}")
        except RuntimeError:
            skipped.append(cid)
            continue
        det[cid] = d
        prices, vols = {}, {}
        for p in d.get("pairs", []):
            c = p["id"]
            if c in perdiv and p.get("rate"):
                prices[c] = p["rate"] / perdiv[c]      # price of 1 item, in Divines
                vols[c] = p.get("volumePrimaryValue") or 0
        if not prices:
            skipped.append(cid)
            continue
        chg7, vol7 = trend(d["pairs"], perdiv)
        rec = {
            "id": cid, "name": m["name"],
            "img": os.path.splitext(os.path.basename((meta.get(cid) or {}).get("image") or ""))[0].lower() or None,
            "price": sig(ov_by_id[cid]["primaryValue"]) if cid in ov_by_id else None,
            "vol": sig(ov_by_id[cid].get("volumePrimaryValue")) if cid in ov_by_id else None,
            "chg7": sig(chg7) if chg7 is not None else None,
            "vol7": sig(vol7) if vol7 is not None else None,
            "mk": {c: [sig(prices[c]), sig(vols[c])] for c in prices},   # per market: price in Div, volume (Div/hr)
        }
        if len(prices) >= 2:
            lo = min(prices, key=prices.get)
            hi = max(prices, key=prices.get)
            rec["gap"] = sig(prices[hi] / prices[lo] - 1)
            rec["buy"], rec["sell"] = lo, hi
            rec["effVol"] = sig(min(vols[lo], vols[hi]))
        items.append(rec)

    if len(items) < len(targets) // 2:
        raise RuntimeError(f"only {len(items)} of {len(targets)} currencies fetched")

    for cid in ["divine"] + [r["id"] for r in items]:
        if cid in meta:
            ensure_icon(cid, meta[cid].get("image"))
    icons = {}
    for cid in ["divine"] + [r["id"] for r in items]:
        for e in ("png", "webp"):
            if os.path.exists(os.path.join(ICONS, cid + "." + e)):
                icons[cid] = e
                break

    # Triangle Div -> Exalted -> Chaos -> Div, using the direct market in each leg.
    tri = None
    try:
        ex = {p["id"]: p for p in det["exalted"]["pairs"]}
        ch = {p["id"]: p for p in det["chaos"]["pairs"]}
        p_ed, p_ec, p_cd = ex["divine"]["rate"], ex["chaos"]["rate"], ch["divine"]["rate"]
        fwd = p_ec * p_cd / p_ed
        legs = [ex["divine"]["volumePrimaryValue"],
                min(ex["chaos"]["volumePrimaryValue"], ch["exalted"]["volumePrimaryValue"]),
                ch["divine"]["volumePrimaryValue"]]
        if fwd >= 1:
            tri = {"route": "Divine > Exalted > Chaos > Divine", "gain": sig(fwd - 1)}
        else:
            tri = {"route": "Divine > Chaos > Exalted > Divine", "gain": sig(1 / fwd - 1)}
        tri["effVol"] = sig(min(legs))
    except (KeyError, ZeroDivisionError):
        tri = None

    t = now().isoformat().replace("+00:00", "Z")
    latest = {"generatedAt": t, "league": league, "icons": icons, "source": "poe.ninja", "rates": rates,
              "triangle": tri, "items": items, "skipped": skipped}
    write("latest.json", latest)

    hp = os.path.join(DATA, "history.json")
    hist = json.load(open(hp)) if os.path.exists(hp) else []
    hist.append({"t": t, "league": league, "rates": rates, "tri": tri["gain"] if tri else None,
                 "i": {r["id"]: [r["price"], r.get("gap"), r.get("effVol")] for r in items}})
    write("history.json", hist[-HISTORY_MAX:])
    write("status.json", {"lastAttempt": t, "ok": True, "league": league, "error": None, "skipped": skipped})
    print(f"ok league={league} items={len(items)} skipped={skipped}")


def write(name, obj):
    p = os.path.join(DATA, name)
    with open(p + ".tmp", "w") as f:
        json.dump(obj, f, separators=(",", ":"))
    os.replace(p + ".tmp", p)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # noqa: BLE001
        os.makedirs(DATA, exist_ok=True)
        old = {}
        sp = os.path.join(DATA, "status.json")
        if os.path.exists(sp):
            old = json.load(open(sp))
        write("status.json", {"lastAttempt": now().isoformat().replace("+00:00", "Z"), "ok": False,
                              "league": old.get("league"), "error": str(e)[:300], "skipped": []})
        print("FAILED:", e, file=sys.stderr)
        sys.exit(1)
