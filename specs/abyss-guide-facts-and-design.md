# Abyss guide: facts and short design (2026-12-16)

Sources read in full: MA = Mobalytics Abyss guide (Lolcohol, updated 12 Dec 2026) https://mobalytics.gg/poe-2/guides/abyss ; CR = Conquest Capped Abyss rewards (12 Dec 2026) https://conquestcapped.com/guides/path-of-exile-2/abyss-rewards/ ; MP = Mobalytics endgame progression (Asmodeus, 10 Dec) ; OL, CC, GG as in endgame-facts.md. Keep = two sources agree.

## Facts
| Fact | Sources | Verdict |
|---|---|---|
| Abyss shows as cracks in the ground that spawn monsters; clear enough and a final wave spawns from the pit, with a chance of an Abyss chest | MA, CR (troves) | keep |
| Abysses appear in maps and can be added with Abyss Precursor Tablets | MA, MP, and poe2db game data (Abyss Tablet: 'Adds Abysses to a Map') | keep (poe2db is an independent third source) |
| Abyssal monsters drop general currency; bones (desecration) and omens are the signature drops | MP, CR, MA | keep |
| Bones add a hidden Desecrated modifier, revealed at the Well of Souls | MA, CR (different sites) | keep |
| Bone tiers: Gnawed (campaign, item level up to 64), Preserved (maps, any item), Ancient (Vessel of Kulemak kills, rarely in maps) | CR; MA names bones only | drop tiers detail except Ancient from Vessel (MA, CR) |
| After clearing an Abyss, an Abyssal Depths can open; chests at its end | MA, CR | keep |
| Dying in a Depths blocks re-entry | MA only | drop |
| Special Depths with a boss: Tasgul (Lightless Void) and Vandroth (Dark Domain) drop Kulemak's Invitation | MA, CR | keep |
| Invitation opens the Vessel of Kulemak, the Abyss pinnacle boss; every kill drops an Ancient bone and an Abyss unique (Grip of Kulemak) | MA, CR | keep |
| Pinnacle bosses give 3 points in their own Atlas tree | OL, GG, CR | keep |
| Three factions: Kurgal, Ulaman, Amanamu | MA, CR | keep |
| Amanamu: a rare with Amanamu's Void (smoke cloud) gives the better omens (Light, Abyssal Echoes) when killed outside the cloud | MA, CR | keep (the can't-be-hurt-in-the-cloud rule is MA only, dropped) |
| Ulaman gives more currency chests and general currency | MA, CR | keep |
| Omens of Light and Abyssal Echoes come from Abyss rares (value shown by live prices, no claim) | MA, CR | keep (no 'most valuable' claim) |
| Rogue Exile that spawns next to an Abyss becomes Lichborn and drops Heart of the Well | MA, CR | keep |
| Atlas quest: the Well of Souls hub, east of the Ziggurat Refuge | MA, CC, OL | keep |
| 35 Abyss Atlas points | MA only | drop |
| Selecting a faction needs a specific Atlas node | MA only | drop |
| Keep/use/sell advice | CR only | drop |

## Short design
- Intent: a full guide for Abyss, the first mechanic Afnan picks, as the template for the other four.
- Shape: in "Which mechanic first", the Abyss card gets a "Read the Abyss guide" button. It opens the guide with a back button and four section tabs: Start, How to run it, Rewards, Boss and Atlas. Mechanics without a guide keep their plain card.
- Start: where it appears, the Atlas hub, how Abysses get into maps (tablets). How to run it: the pit and final wave, chests, the Depths, factions (Amanamu cloud rule, Ulaman currency), Rogue Exile interaction. Rewards: what Abyss gives in words plus a live table (price in Divine, traded per hour) of a named list, looked up by name across `items.json` categories, skipping any that are missing: every item in the Abyss category; from Ritual the omens both pages name for Abyss (Light, Abyssal Echoes, Sinistral Necromancy, Dextral Necromancy, Putrefaction, the Liege, the Blackblooded, the Sovereign); from Fragments Kulemak's Invitation. Sorted by traded volume. poe.ninja files those omens under Ritual, so the table says 'priced items from Abyss' and makes no drop-rate claim. Boss and Atlas: Tasgul and Vandroth, Kulemak's Invitation, the Vessel, three points.
- Rules unchanged: two-source facts only, no notes on the page, "traded" not "income", missing price shows "no price".
- Non-goals: the other four guides, boss phase walkthrough (no two-source detail yet), crafting steps at the Well, build advice.
- Approach chosen by Afnan: Abyss first as template.

## Source check (2026-12-16)
poe2db.tw/Abyss (game data) lists the same omens, bones, Abyssal Eyes, bosses (Vessel of Kulemak, Tasgul, Vandroth) and uniques as the guides. It also lists a boss, Igrulog the Incubator Queen, that no guide covered: left out. No Maxroll PoE2 Abyss guide exists (the Maxroll result was the PoE1 one). poe2wiki.net blocked the fetch with a bot check; not bypassed. How-to-run facts rest on MA and CR only; poe2db confirms names, not behaviour.

## Farming tab facts (2026-12-16)
Sources read: CC farming + encounters (12 Dec), IC = instant-carry 1.0 farming guide, MX = Maxroll 200% Delirium Abyss (11 Dec), MB = Mobalytics progression (10 Dec). timesaver.gg is the 0.5 league, not used. epoe.io would not load, not used.
| Fact | Sources | Verdict |
|---|---|---|
| Four setups: troves, Amanamu omens, Ulaman currency chests, Depths and bosses; troves first on a fresh character | CC, IC | keep |
| Troves: From Below, Dark Depths, Sprawling Rupture; tablets that add Abysses | CC, IC | keep |
| Omens: Balance of Power on Amanamu, Vile Treasures on Omens, Lord of the Pit per-pit effectiveness | CC, IC (MX: first two) | keep |
| Effectiveness option only once the build handles tougher rares | IC; CC "for rare and omen farms" | keep, worded as IC |
| Ulaman chests: Balance of Power on Ulaman plus Strange Aversions | CC, IC | keep |
| Depths: Close to the Surface carries Waystone modifiers into the Depths | CC, IC | keep |
| Depths are for crafting bases, Abyssal Eyes, Lineage Supports, boss access | CC, IC | keep |
| Waystone mod "Abysses lead to an Abyssal Boss" for Kulemak's Invitation | CC, IC (IC: "guarantee an Abyssal boss") | keep |
| Item quantity helps omen drops | CC, IC | keep |
| Cheap tablets with one or two good modifiers | CC, IC | keep |
| Rare-monster and effectiveness tablet mods help the omen farm | MX, IC ("rare density"), CC ("monster effectiveness") | keep, loosely |
| Atlas order: Balance of Power and Vile Treasures first, then pit notables | CC, IC ("pick the reward first") | keep |
| Abyssal Wound objectives unlock locked notables | CC, IC | keep |
| Loot filter must show Omen of Light and Abyssal Echoes | CC, IC | keep |
| Waystone "Area is overrun by the Abyssal" | CC only | dropped (told Afnan) |
| Large Abyss Ravine maps always hold an Abyss, cost no tablet | CC only | dropped |
| Tier 15 six-mod Vaal-corrupted Waystone, Unforeseen Consequences tablet, Hilda Ancient Inscriptions, 100% rarity, city biomes | MX only (rated Extreme, extremely high investment) | dropped, offered to Afnan |
| Skip Abyss tablets while doing the Abyss quest | MB only | dropped |
| No guide names one best map | CC, IC, MX, MB | stated on page as "no single map" |
Sweep result (2026-12-16, advisor-directed): guides-factory (updated 1.0, relays poe2db) is the second source for Unforeseen Consequences (single use, 14 to 18 Abysses), Close to the Surface, tablet suffixes (pits twice as likely to hold rewards, higher Depths chance) and the 10-use Abyss tablet (also Mobalytics via search snippet, page not read). Overrun and Unforeseen Consequences now on the page worded as what they do. Large Ravine and the Maxroll high-end setup stay off. Farming tab uses grouped sections with a sticky jump row.

Correction after advisor verdict and poe2db check: poe2db confirms Unforeseen Consequences (1 use, 14 to 18 Abysses, "Map is overrun by the Abyssal") and Abyss tablet 10 uses; it does not explain what Overrun does, so the Waystone Overrun sentence is cut (CC only). New two-source rows now on page: Tier 15 six-mod Vaal-corrupted Waystone (MX, GF), city maps take a fourth tablet (MX, GF), Master tablet-effect node (Hilda Ancient Inscriptions MX, Jado Partial Translations GF), additional random modifiers for omen setup (MX, GF). Dropped: Jado vs Hilda as THE Abyss master (MX says Hilda, GF says Jado), duplicate-tablet penalty (MX), 40% rarity figure (GF only), Arkk's 100-map test (GF only), "an expensive tablet costs more than it returns" (GF test only; CC and IC say start cheap).

Advanced group (2026-12-16): Maxroll high-end setup added at Afnan's request, single source (MX), labelled Advanced with its difficulty and cost. Wording drops MX's Delirium Fog detail.
