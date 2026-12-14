# PoE2 currency scanner

A scheduled job (GitHub may run it less often than planned) reads Path of Exile 2 currency prices from poe.ninja and writes them to `docs/data/`.
`docs/index.html` is a phone-friendly page that shows price gaps between the Divine, Exalted and Chaos markets.

- `scanner/fetch.py` fetches and scores the prices (Python standard library only).
- `.github/workflows/scan.yml` runs it every hour and commits the data.
- `docs/` is served by GitHub Pages.

The gaps are signals from average market prices, not guaranteed profit.
