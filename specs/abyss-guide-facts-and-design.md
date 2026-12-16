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
