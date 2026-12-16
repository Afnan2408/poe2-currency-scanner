# Endgame tab: path to Tier 15, and which mechanic first

Status: draft for Afnan's approval. Not built. Outside `docs/` so GitHub Pages does not serve it.

## Intent and why
Afnan opens Endgame mid-session and must not be overwhelmed or crushed by mobs. His first need is the way up to a Tier 15 waystone, then which mechanics to run first, judged by reward against difficulty. Later rounds (not this one): farm strategies and links to buy waystones and tablets.

## Goals
1. A step-by-step ladder from the first waystone (Tier 1) to Tier 15. Each step says: what to run, what to avoid, how waystones are kept in stock, and the sign you are ready to move up.
2. A mechanic table (Abyss, Expedition, Ritual, Breach, Delirium, plus others sources agree on) with a plain difficulty rating and a live reward value in Divine.
3. Same look as Campaign: section tabs and tip cards (title and one paragraph; Campaign shows no kind tags or source notes on the page, so Endgame doesn't either). Mobile first.

## Non-goals
Farm strategies, buy links, pinnacle boss guides, Atlas tree builds, build advice. No income-per-hour claims.

## Anti-goals
A confident but invented Tier 15 section. A reward ranking that looks like data but is a guess. Notes about checking or versions on the page.

## Approaches
- A. Written guide only. Simple; the reward ranking is guesswork.
- B. Written guide plus live prices (chosen by Afnan 2026-12-16). Rewards come from poe.ninja prices the scanner already fetches; stays current without edits.
- C. Throwaway spike of the ladder first. Declined for now.

## Decisions
- Layout: Endgame has two sections as tabs, "Path to Tier 15" and "Which mechanic first". Reuse Campaign's tab and card styling.
- Prices: no new CI step or fetch script. `data/items.json` (top 50 per category: price, Div/hr volume, 7 day change) is loaded by the scanner only when its tab opens, so Endgame needs its own small fetch of that file (or one shared loader). Mechanics map to poe.ninja categories: Breach, Abyss, Delirium, Expedition, Ritual. Fragments (pinnacle keys) are shown separately.
- Reward measure: the total Div/hr traded in the mechanic's category (what the whole market is moving), plus its most traded drop with price. Chosen over "most valuable drop", which rewards rare jackpots (Ritual's 7.57 Div Omen of Light) that an early character rarely sees. Today: Ritual about 23,000, Abyss about 4,600, Delirium about 4,000, Expedition about 1,800, Breach about 1,500. Trade volume is not drop rate, so the page never says "income". Drops not priced on poe.ninja (rare belts from Breach) are named in words and marked "not priced".
- "Which first" order: easy before hard; within one difficulty band, higher reward first; each mechanic is tied to the tier band where the ladder starts it, so the list reads as a sequence, not a ranking.
- Difficulty: Easy, Medium or Hard, shown only where two sources agree; otherwise "Sources disagree" with the two views. Reason line in plain words.
- Tier 15 (evidence is thin): the 1.0 patch notes found so far say nothing on waystone tiers; sources found so far say a map boss drops a waystone one tier higher, powerful-boss tablets add those bosses, and Doryani sells low tiers as an emergency floor. Nothing found on what changes at Tier 15 itself; that line is left out. Do not invent it.
- Content rule: a fact enters the page only if two sources agree, or it is in the 1.0 patch notes. This follows what Afnan did to Campaign.

## Gate before building
Research first: count the ladder steps that have two-source or patch-note support. If few survive, the ladder shrinks and this design is revised, not stretched.

## Left to the builder
The exact tier bands per step; which mechanics beyond the five make the table; wording of difficulty reasons; handling a category missing from `items.json` (show "no price" and hide the row's value, never zero).

## Constraints
Single file `docs/index.html`, no new dependency, no new CI step. Prices are poe.ninja averages, so values are leads, not guarantees. Gold fees not included.
