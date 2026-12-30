# DYNASTREE CHRONICLES: STATE (changes every issue)

**Last updated:** after Issue 17. **Next issue:** Volume 1, Issue 18 (championship review and awards). Issue 19 is the last: full season review player by player plus Volume 2 preview. Set `season_final: true` on Issue 19, not 18 (user's plan).

> Weekly memory only. The rules live in `DYNASTREE_ISSUE_GUIDE.md`; how the site and scripts work lives in `DYNASTREE_REFERENCE.md`. Section numbers are shared across the three files, so "section 9" always means the same thing.

|Section|Lives in|
|-|-|
|1, 4, 5, 6, 6b-weekly, 9, 10, 11, 14|`DYNASTREE_ISSUE_GUIDE.md` (stable; read every issue)|
|7, 8, 12, 13|`DYNASTREE_STATE.md` (changes every issue; returned every issue)|
|2, 3, 3b, 6b, 6c, 6d, 6e, 6f, 14b, 15, 16|`DYNASTREE_REFERENCE.md` (site, scripts, pages; read only when changing them)|

---

## 7. POWER RANKINGS BASELINE (Issue 7 MOV "from")

Desk order after Issue 4 (Issues 5 through 15 carried no separate power-rankings table, so this is still the latest on record): 1 Zygon, 2 Hades9mm, 3 C33DeezNutzz, 4 Johnny4Skins, 5 YesChef23, 6 Darkspaces, 7 fumbduckdumbfuck, 8 CMac91, 9 Snipe58, 10 StealingGas, 11 Sarge71, 12 Painty69. **Final regular-season standings (Week 14):** 1 Zygon 13-1, 2 Hades9mm 10-4, 3 StealingGas 9-5, 4 C33DeezNutzz 8-6 (PF 1861.48), 5 CMac91 8-6 (1761.92), 6 fumbduckdumbfuck 8-6 (1699.74), 7 Johnny4Skins 6-8 (1717.5), 8 YesChef23 6-8 (1582.28), 9 Snipe58 6-8 (1511.34), 10 Darkspaces 5-9, 11 Painty69 3-11, 12 Sarge71 2-12. Week 15 is a playoff week; seeds stay as set after Week 14. Power rankings are desk judgment and should differ from the standings. (The web page does not yet render a power-rankings table; if used, put it in `bottom.paras`.)

## 8. ACTIVE BITS (voice continuity)

* **StealingGas:** open tank and laboratory; finally scored 140 (140.14) in Week 15 and lost by 1.7. The 140 chase is over; the monkey's-paw angle is new. **Zygon:** IR Predictor, "AI still be taunting me" about Nico Collins trades. **Darkspaces:** commissioner, Chiefs despair, won the "shit bowl" over Painty69. **Hades9mm:** "Sleeper puss", no picks, all on now. **fumbduckdumbfuck:** 55.4 to 141.84. **Painty69:** 73.58 left out. **Sarge71:** 1.01.
* Issue 16: all six losers had a winning lineup available. Hero fumbduckdumbfuck 141.84, Zero Painty69 99.88. Quote: StealingGas "I never deserved to be in contention ...".
* Rest in Issue 17: "monkey's paw", "Shit Bowl", "on IR" as a nemesis line, "out of the title race", "best lineup would have won". Older overused lines stay at most once per issue.
* Chat standing instruction: print raw, skip no content, lean into humor and dark humor. Bracketed editor notes are never mentioned in print.

## 12. OPEN THREADS (update after every issue)

* **Format (from the user):** Issue 18 = championship review and awards. Issue 19 (a week later) = season review, player by player, and Volume 2 (starts in the offseason). Check `ready_for_new_issue` for 19, since it adds no new week.
* **Week 17:** Zygon vs fumbduckdumbfuck (title, Match of the Week); Hades9mm vs C33DeezNutzz (third place); StealingGas vs YesChef23; Johnny4Skins vs CMac91.
* **Rookie order (user's ruling, replaces all earlier ones):** Sleeper's Max PF, REGULAR SEASON ONLY (Weeks 1-14). No playoff weeks. Fixed in scripts/sleeper_pull.py; quote MAXPF and draft slots only from a brief pulled after that file is uploaded (check: Sarge71 MAXPF should be below 1839.68).
* FAAB: Darkspaces $0, StealingGas $94, Hades9mm $159, Snipe58 $400, YesChef23 $448, Zygon $493; the other six $500.
* Chat showed moves missing from the Week 15 feed (Zygon Jets DEF and Rattler adds, Bateman drop; Darkspaces Virgil, Estime, Tremble adds; Hades9mm Flournoy drop). Left out of print; they may appear in the next feed. Older: Carson Beck and Deshaun Watson moves still unprinted.
* Issue 15 predictions ruled: 0 miss, 1 hit.
* Issue 16 bold (rule in Issue 17, deadline Week 16 final): 0 "Zygon beats C33DeezNutzz by double digits"; 1 "fumbduckdumbfuck finishes within 10 points of Hades9mm or beats him".
* Receipts: new Darkspaces shit bowl (aged_well), Darkspaces "crazy foundation" (pending), Hades9mm ACL prayer now aged_badly. Earlier pending receipts otherwise unchanged.
* Projections: average points through Week 15 (Zygon 151, StealingGas 137, Hades9mm 134, C33DeezNutzz 133, CMac91 125, fumbduckdumbfuck 123, Johnny4Skins 122, YesChef23 113, Darkspaces 112, Painty69 109, Snipe58 108, Sarge71 103); win odds 50 plus 0.7 per point, capped 20 to 80.

* Issue 16 bold ruled: 0 hit, 1 hit. Issue 17 bold: 0 Zygon wins the title and goes 16-1; 1 Hades9mm vs C33DeezNutzz within 20.
* Projections now use average through Week 16. Zygon's Chiefs DEF add was in chat, not yet in the feed.

* **Standing changes:** no weekly bios (season intros and end-of-season breakdowns only; Issue 19 carries the breakdowns). Hypothetical trades have no lead-in: `trades.note` is "".

## 13. POLL MEMORY

Polls are voted in the league's Sleeper chat; the page only shows the question. Each issue from 5 on carries last issue's results in `prev_poll` (counts from the chat log) plus a fresh `poll`. Issue 5: which block player moves first? Swift 2, Collins 0, Pickens 1, Nobody 1. Issue 6: who holds the 1.01 after Week 6? Darkspaces 2, Snipe58 2, YesChef23 0, Someone else 1. Issue 7: who takes the Week 7 high score? StealingGas 2, Zygon 0, Hades9mm 1, Someone else 1. Issue 8: Match of the Week: Darkspaces by double digits 1, Darkspaces in a squeaker 0, Hades9mm in a squeaker 1, Hades9mm by double digits 2 (Hades9mm won by 56.56). Issue 9: who holds the 1.01 after Week 9? Snipe58 1, Sarge71 3, Darkspaces 0, Someone else 0. Issue 10: who leaves the most points on the bench in Week 10? Painty69 3, C33DeezNutzz 0, CMac91 0, Someone else 1. Issue 11: Johnny4Skins vs fumbduckdumbfuck: Johnny4Skins by double digits 1, in a squeaker 2, fumbduckdumbfuck in a squeaker 1, by double digits 0 (fumbduckdumbfuck won by 57.02). Issue 12: Hades9mm vs CMac91: Hades9mm by double digits 3, in a squeaker 1, CMac91 0 and 0 (Hades9mm won by 5.2). Issue 13: StealingGas vs CMac91: StealingGas by double digits 2, in a squeaker 2, CMac91 0 and 0 (CMac91 won by 44.16). Issue 14: Snipe58 vs Johnny4Skins: Snipe58 by double digits 0, Snipe58 in a squeaker 1, Johnny4Skins in a squeaker 1, Johnny4Skins by double digits 1 (Snipe58 won by 10.38, the option with no votes). Issue 15: who wins C33DeezNutzz vs CMac91 in Week 15? (C33DeezNutzz by double digits / C33DeezNutzz in a squeaker / CMac91 in a squeaker / CMac91 by double digits.) Its results go in Issue 16's `prev_poll` if the chat log shows the votes. Issue 15 result: [1, 3, 0, 0], C33DeezNutzz won by 19.94. Issue 16: who wins Hades9mm vs fumbduckdumbfuck in Week 16? (Hades9mm by double digits / squeaker / fumbduckdumbfuck squeaker / by double digits.) Issue 16 result: [0, 3, 0, 0], fumbduckdumbfuck won by 65.08. Issue 17: who wins the championship, Zygon vs fumbduckdumbfuck? (Zygon by double digits / squeaker / fumbduckdumbfuck squeaker / by double digits.)
