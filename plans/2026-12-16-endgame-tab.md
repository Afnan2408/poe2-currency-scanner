# Endgame Tab Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the Endgame placeholder with a "Path to Tier 15" ladder and a "Which mechanic first" table whose reward column comes from live poe.ninja prices.

**Architecture:** Static, researched content (ladder steps, mechanic difficulty) lives in constants in `docs/index.html`. A small pure function turns `data/items.json` into per-mechanic reward stats and a second pure function orders the mechanics. `endgame()` renders both sections with Campaign's existing `secTabs` and `tipHTML`.

**Tech Stack:** Single-file HTML/JS (`docs/index.html`), no build, no dependency. Checks run in the browser pane (`preview_start` name `scanner`, port 8766) with `javascript_tool`.

**Spec:** `specs/2026-12-16-endgame-tab-design.md`

## Global Constraints

- One file, `docs/index.html`. No new dependency, no new CI step, no new data file.
- A fact goes on the page only with two agreeing sources or the 1.0 patch notes. Nothing invented about Tier 15.
- Never the words "income", "per hour earned" or "profit" for category volume. Use "traded".
- No notes on the page about checking, versions or sources. Cards are a title and one paragraph, like Campaign.
- Missing price shows "no price", never 0 and never a blank number.
- Commit code and `specs/`, `plans/` only; never generated data files. Commit messages end with `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.
- Run `git pull --rebase` before editing. Never force-push.
- Phone width 375 px: no horizontal overflow.

## Review Focus

1. `items.json` fails to load or is for another league: Endgame still renders; reward cells say "no price".
2. A category is missing or empty in `items.json`: that row shows "no price" and sorts after priced rows in its band.
3. Two mechanics tie on difficulty and reward: order stays stable (the order written in `MECHANICS`).
4. A mechanic with "Sources disagree" difficulty: it must not be sorted as Easy; it goes after Medium and before Hard, and shows both views.
5. Opening `#endgame` directly, then switching Campaign and back: section tab and content still correct.

---

### Task 1: Research gate (facts file)

**Files:**
- Create: `specs/endgame-facts.md`

**Interfaces:**
- Produces: a table of facts, each with two source URLs (or the patch-notes URL), the tier band it applies to, and a verdict `keep` or `drop`. Task 2 reads only `keep` rows.

- [ ] **Step 1: Collect ladder facts.** Search current 1.0 guides and the 1.0 patch notes (poe2db `Version_1.0.0`, poe-vault patch-notes page, Maxroll, Mobalytics) for: waystone tier to area level bands; how a tier-15 waystone is obtained; what map boss and powerful-boss tablets do; what to avoid per band (resistances, mechanics); how to keep waystones in stock.
- [ ] **Step 2: Collect mechanic facts.** For Abyss, Expedition, Ritual, Breach and Delirium: difficulty rating, what it drops, and the tier at which guides say to start it.
- [ ] **Step 3: Mark each fact.** `keep` only with two agreeing sources or a patch-notes line. Disagreement becomes one row with both views and verdict `disputed`.
- [ ] **Step 4: Decide.** Count `keep` ladder facts. Expected: enough to fill at least three tier bands. If fewer, stop and report to Afnan with the count; do not continue to Task 2.
- [ ] **Step 5: Commit** `specs/endgame-facts.md`.

### Task 2: Static content and rendering

**Files:**
- Modify: `docs/index.html` (new constants after `GENERAL_SECTIONS`; `other()` returns `endgame()` for `"endgame"`; `render()` uses `state.sec` for the Endgame tab)

**Interfaces:**
- Produces: `const ENDGAME_SECTIONS=[{tab:"Path to Tier 15",items:[{t,d}]},{tab:"Which mechanic first",items:null}]` (the second tab is rendered by Task 3).
- Produces: `const MECHANICS=[{id,name,cat,diff,diffNote,from,drops}]` where `diff` is `"easy"|"medium"|"hard"|"disputed"`, `cat` is the poe.ninja category name, `from` is the tier band text where the ladder starts it, `drops` is a sentence naming unpriced drops.
- Produces: `function endgame(): string` returning the Endgame page HTML (header, `secTabs(ENDGAME_SECTIONS)`, the active section). It clamps the shared `state.sec` to `ENDGAME_SECTIONS.length-1` (reset to 0 when out of range), because Campaign's Final boss tab is index 3.
- Consumes: `secTabs(secs)`, `tipHTML(x)`, `state.sec`, `esc`.

- [ ] **Step 1: Write the check.** In the browser pane: after `#endgame` loads, `document.querySelectorAll('.subtabs button').length===2` and the first section shows one `.tip` per `keep` ladder row from Task 1.
- [ ] **Step 2: Run it; expect FAIL** (placeholder shows "Nothing here yet").
- [ ] **Step 3: Implement** `ENDGAME_SECTIONS` from the `keep` rows (title = band name such as "Tier 1 to 5", paragraph = run / avoid / stock / ready-to-move-up sign, plain words), `MECHANICS`, and `endgame()`. Wire `render()`.
- [ ] **Step 4: Run the check; expect PASS.** Also: set `state.sec=3` on Campaign, click the Endgame tab, and confirm it shows section 0 with no error; switching to Campaign and back keeps tabs working (Review Focus 5).
- [ ] **Step 5: Commit** `docs/index.html`.

### Task 3: Live reward column and ordering

**Files:**
- Modify: `docs/index.html`

**Interfaces:**
- Produces: `function rewardStats(cats: object, cat: string): {total:number, top:{name:string,price:number,vol:number}}|null` — `total` is the sum of `vol` over `cats[cat]`; `top` is the row with the highest `vol`; `null` when the category is missing or empty.
- Produces: `function orderMechanics(list: Array<{diff:string,stats:object|null}>): Array` — band order easy, medium, disputed, hard; within a band descending `stats.total`; `stats===null` last in its band; stable ties.
- Produces: `async function loadEndgamePrices(): Promise<object|null>` — fetches `data/items.json?t=<10-minute bucket>`, returns its `cats` only when its `league` equals the `data/latest.json` league, else `null`.
- Join: inside `endgame()`, each `MECHANICS` entry becomes `{...m, stats:rewardStats(cats,m.cat)}` before `orderMechanics`.
- Consumes: `MECHANICS`, `endgame()`, `num`-style number formatting already in the page.

- [ ] **Step 1: Write the checks** (run in the browser with the live data):
  - `rewardStats({X:[{name:"a",price:1,vol:5},{name:"b",price:2,vol:7}]},"X")` equals `{total:12,top:{name:"b",price:2,vol:7}}`.
  - `rewardStats({},"X")===null` and `rewardStats({X:[]},"X")===null`.
  - Two mechanics with the same difficulty and total keep their `MECHANICS` order.
  - `orderMechanics` on `[{diff:"hard",stats:{total:9}},{diff:"easy",stats:{total:1}},{diff:"easy",stats:{total:3}},{diff:"disputed",stats:null}]` returns the order easy(3), easy(1), disputed, hard.
- [ ] **Step 2: Run them; expect FAIL** (functions undefined).
- [ ] **Step 3: Implement** the three functions. Render each mechanic as a card: name, difficulty word with reason, "Starts at" band, "Traded: N Div/hr · most traded drop: X at P Divine" or "no price", then `drops`. Re-render when prices arrive only if `state.tab==='endgame'`, so a late fetch never redraws over another tab.
- [ ] **Step 4: Run the checks; expect PASS.** Then block the file (`fetch` override or offline) and confirm Endgame renders with "no price" rows and no console error (Review Focus 1, 2).
- [ ] **Step 5: Commit** `docs/index.html`.

### Task 4: Verify and ship

**Files:** none new.

- [ ] **Step 1:** At 375 px: no horizontal scroll, no console errors, both sections readable; screenshot both.
- [ ] **Step 2:** Confirm the four wording rules in Global Constraints with `get_page_text` (no "income" or "profit").
- [ ] **Step 3:** `git pull --rebase`, push, then load the live Pages URL with `?v=N` and confirm Endgame shows the new content.
- [ ] **Step 4:** Update the memory note `poe2-companion-progress.md` with the Endgame decisions.
