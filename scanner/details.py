"""Per-market prices (Exalted, Chaos, Divine) for the other exchange items, from poe.ninja details.

Feeds the My currency planner the same way the Currency data does. Runs after items.py, never blocks it.
"""
import json
import os
import sys
import time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch  # noqa: E402

MIN_ITEM_VOL = 2.0        # Div/hr over the item's markets; below this a route can never fill one unit
MIN_LEG_VOL = 2.0         # Div/hr a single market needs to be used
PRICE_BAND = 2.0          # a market price further than this factor from poe.ninja's overview price is dropped
DEADLINE = 8 * 60         # seconds; keep what we have and stop
BASES = ("divine", "exalted", "chaos")


def fresh_enough():
    mins = float(os.environ.get("SKIP_IF_FRESH_MIN") or 0)
    p = os.path.join(fetch.DATA, "details.json")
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
        print("skip: details are fresh")
        return
    t0 = time.time()
    dp = os.path.join(fetch.DATA, "items.json")
    mp = os.path.join(fetch.DATA, "itemmap.json")
    if not (os.path.exists(dp) and os.path.exists(mp)):
        print("skip: no items.json or itemmap.json")
        return
    it = json.load(open(dp, encoding="utf-8"))
    im = json.load(open(mp, encoding="utf-8"))
    latest = json.load(open(os.path.join(fetch.DATA, "latest.json"), encoding="utf-8"))
    if it.get("league") != im.get("league") or it.get("league") != latest.get("league"):
        print("skip: league mismatch")
        return
    league = it["league"]
    rates = latest["rates"]
    perdiv = {"divine": 1.0, **{k: float(v) for k, v in rates.items()}}
    have = {r["id"] for r in latest["items"]}
    mapped = {r["id"]: r for r in im["items"]}
    cands = []
    for rows in it["cats"].values():
        for r in rows:
            m = mapped.get(r["id"])
            if r["id"] in have or not m or not m.get("did") or r["vol"] < MIN_ITEM_VOL:
                continue
            cands.append((r, m))
    cands.sort(key=lambda x: -x[0]["vol"])
    out, icons, tried = [], {}, 0
    for r, m in cands:
        if time.time() - t0 > DEADLINE:
            break
        tried += 1
        try:
            d = fetch.get(f"{fetch.BASE}/exchange/current/details?league={urllib.parse.quote(league)}"
                          f"&type={m['type']}&id={urllib.parse.quote(m['did'])}")
        except RuntimeError:
            continue
        mk = {}
        for p in d.get("pairs", []):
            c, rate, v = p["id"], p.get("rate"), p.get("volumePrimaryValue") or 0
            if c not in perdiv or not rate or v < MIN_LEG_VOL:
                continue
            price = rate / perdiv[c]                       # price of one item, in Divine
            if not (r["price"] / PRICE_BAND <= price <= r["price"] * PRICE_BAND):
                continue
            mk[c] = [fetch.sig(price), fetch.sig(v)]
        if len(mk) < 2:
            continue
        out.append({"id": r["id"], "name": r["name"], "img": r.get("img"), "price": r["price"], "vol": r["vol"], "mk": mk})
        fetch.ensure_icon(r["id"], m.get("image"))
        for e in ("png", "webp"):
            if os.path.exists(os.path.join(fetch.ICONS, r["id"] + "." + e)):
                icons[r["id"]] = e
                break
    fetch.write("details.json", {"generatedAt": fetch.now().isoformat().replace("+00:00", "Z"), "league": league, "icons": icons, "items": out})
    print(f"ok details candidates={len(cands)} tried={tried} kept={len(out)} seconds={round(time.time() - t0)}")


if __name__ == "__main__":
    main()
