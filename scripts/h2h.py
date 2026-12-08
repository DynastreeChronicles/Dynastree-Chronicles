#!/usr/bin/env python3
"""Head-to-head rivalry data and the manager-page block (the "Head-to-head" section on every manager page).

compute() turns every finished week into, for each manager, a record against each other manager: games, W-L-T, points for and
against, average margin in each side's wins, the highest-scoring shootout, and every trade the two made together.
block() draws the section: a picker, a static matrix of all rivals (works without JavaScript), and the data embedded as JSON for
js/h2h.js, which fills the panel when you pick a rival. Regular season only (weeks before the playoffs start), the same games that make
up the league record; flip INCLUDE_PLAYOFFS to count bracket games too.
"""
import json
try:
    from build_site import esc
except Exception:                       # tests without the site modules
    esc = lambda x: str(x).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")

INCLUDE_PLAYOFFS = False


def compute(S, ps, trades):
    """S: build_history.load_seasons() rows. ps: first playoff week. trades: [{"year", "week", "sides": [{"manager", "got": [asset names]}, x2],
    "then": {manager: FantasyCalc value on the day}}]. Returns {manager: {rival: {...}}}."""
    out = {}
    for s in S:
        y = s["year"]
        for w in s["weeks"]:
            if not INCLUDE_PLAYOFFS and w["week"] >= ps:
                continue
            for t in w["teams"]:
                m, o = t.get("manager"), t.get("opponent")
                if not m or not o or m == o or t.get("opponent_points") is None:
                    continue
                d = out.setdefault(m, {}).setdefault(o, {"games": [], "tr": []})
                d["games"].append([int(y) if str(y).isdigit() else y, w["week"], round(t["points"], 2), round(t["opponent_points"], 2)])
    for tr in sorted(trades, key=lambda x: (str(x["year"]), x["week"])):
        a, b = tr["sides"]
        for me, other in ((a, b), (b, a)):
            d = out.setdefault(me["manager"], {}).setdefault(other["manager"], {"games": [], "tr": []})
            then = tr.get("then") or {}
            gain = (then[me["manager"]] - then[other["manager"]]) if then.get(me["manager"]) is not None and then.get(other["manager"]) is not None else None
            d["tr"].append({"y": tr["year"], "w": tr["week"], "got": list(me["got"]), "sent": list(other["got"]), "gain": gain})
    for m, opps in out.items():
        for o, d in opps.items():
            g = d["games"]
            wins = [x for x in g if x[2] > x[3]]
            loss = [x for x in g if x[2] < x[3]]
            d.update(w=len(wins), l=len(loss), t=len(g) - len(wins) - len(loss))
            d["pf"] = round(sum(x[2] for x in g), 2)
            d["pa"] = round(sum(x[3] for x in g), 2)
            d["avg_w"] = round(sum(x[2] - x[3] for x in wins) / len(wins), 2) if wins else None
            d["avg_l"] = round(sum(x[3] - x[2] for x in loss) / len(loss), 2) if loss else None
            d["avg"] = round((d["pf"] - d["pa"]) / len(g), 2) if g else None
            if g:
                s_ = max(g, key=lambda x: x[2] + x[3])      # first one wins a tie
                d["shootout"] = {"y": s_[0], "w": s_[1], "me": s_[2], "opp": s_[3]}
            else:
                d["shootout"] = None
    return out


def block(m, opps, av_html, r):
    """The section HTML for manager m. opps = compute(...)[m]; av_html(rival) returns that rival's avatar <img>."""
    if not opps:
        return ""
    names = sorted(opps, key=lambda o: (-len(opps[o]["games"]), o.lower()))
    payload = {"me": m, "order": names, "opps": {o: {**opps[o], "av": av_html(o)} for o in names}, "meav": av_html(m)}
    blob = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
    options = "".join(f'<option value="{esc(o)}">{esc(o)}</option>' for o in sorted(names, key=str.lower))
    rows = []
    for o in names:
        d = opps[o]
        rec = f'{d["w"]}-{d["l"]}' + (f'-{d["t"]}' if d["t"] else "")
        avg = "n/a" if d["avg"] is None else f'{d["avg"]:+.2f}'
        cls = "w" if d["w"] > d["l"] else "l" if d["w"] < d["l"] else "e"
        n = len(d["tr"])
        rows.append(f'<tr><td><button type="button" class="h2h-row" data-opp="{esc(o)}">{av_html(o)}<span>{esc(o)}</span></button></td>'
                    f'<td class="n res {cls}">{rec}</td><td class="n">{len(d["games"])}</td><td class="n">{avg}</td><td class="n">{n}</td></tr>')
    return (f'<h2 class="sec" id="rivals">Head-to-head</h2><section class="h2h" id="h2h" data-me="{esc(m)}">'
            f'<p class="key">Regular-season games only, every season on file. Pick a rival for the full story, or tap a row below.</p>'
            f'<label class="h2h-pick"><span>Pick a rival</span><select id="h2h-sel"><option value="">Choose a manager&hellip;</option>{options}</select></label>'
            f'<div id="h2h-out" class="h2h-out" aria-live="polite"></div>'
            f'<div class="h2h-mx"><table><caption>All rivals at a glance</caption><thead><tr><th>Rival</th><th class="n">Record</th><th class="n">Games</th>'
            f'<th class="n">Avg margin</th><th class="n">Trades</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div></section>'
            f'<script type="application/json" id="h2h-data">{blob}</script><script src="{r}js/h2h.js" defer></script>')
