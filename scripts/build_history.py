#!/usr/bin/env python3
"""Hall of Fame & League History: history/index.html. A permanent page that never resets.

Numbers: rebuilt from every season's data/<season>/ folder on each run (weekly, with the Action).
Hand-entered (data/history.json): champion, runner-up and final score per season, the optional Toilet Bowl result
("toilet_bowl": {"winner", "runner_up", "final_score", "note"}), optional award overrides, the volume story, and the result
of each bold prediction. Everything else is derived. Trophy art is mapped in scripts/trophies.py.
Run after build_managers.py:  python scripts/build_history.py"""
import glob, json, os, re, sys
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import build_site as bs
import shell as sh
import auto_data as ad
import seasons as ss
import trophies as tr
import medals as md
try:
    import pull_player_stats as pps   # only for norm(), the same name key the stats files use
except Exception:
    pps = None
from build_site import esc, av, jload, ROOT

R = "../"
NOTES = []
AWARDS = [("lombardi", "", "League Champion", "Won the league championship game."),
          ("silver_cup", "", "Silver Cup", "Runner-up: lost the championship game."),
          ("apex_predator", "", "Apex Predator", "Highest regular-season points scored (PF)."),
          ("best_manager", "", "Best Manager", "Highest lineup efficiency: points scored as a share of the best possible lineup."),
          ("toilet_bowl", "", "Toilet Bowl Champion", "Won the Toilet Bowl, the losers' bracket."),
          ("biggest_tank", "", "Biggest Tank", "Lowest MAXPF. The best possible lineup was the weakest, so the 1.01 is theirs."),
          ("waiver_mvp", "", "Waiver Wire MVP", "Most weekly Waiver Wire MVP nods from the desk."),
          ("best_draft_pick", "", "Best Draft Pick", "The highest-scoring player from the most recent draft, credited to the manager who picked him."),
          ("the_shark", "", "The Shark", "Trade of the year: the largest FantasyCalc value gain for one side of a trade."),
          ("punching_bag", "", "The Punching Bag", "Highest regular-season points against (PA)."),
          ("quote_of_year", "", "Quote of the Year", "The desk's pick from the weekly Quotes of the Week: the one that drew the biggest reaction."),
          ("bold_hit", '<img class="aw-b" src="{R}assets/badge-bold-prediction.webp" alt="" loading="lazy">'.replace("{R}", R), "Bold Prediction Hit", "The desk's boldest call that came true.")]

def ml(m):
    return f'<a class="ml" href="{R}managers/{esc(m.lower())}/">{esc(m)}</a>'

def who(m, size=36):
    return f'<span class="hf-who">{av(m, size, R)}{ml(m)}</span>'

def fmt(v):
    return f"{v:,.2f}"

# ------------------------------------------------------------------ data
def load_settings():
    st = jload("data/settings.json", {}) or {}
    return int(st.get("playoff_start", 15)), int(st.get("playoff_teams", 6))

def load_seasons():
    """Every season with finished weeks: {year, vol, status, weeks, tx, table, rank}."""
    reg, out = ss.load(), []
    ps, _ = load_settings()
    for y in sorted(reg):
        wk = []
        for f in sorted(glob.glob(os.path.join(ROOT, "data", y, "weeks", "week-*.json"))):
            w = bs.canon(json.load(open(f, encoding="utf-8")))
            if w.get("final"):
                wk.append(w)
        if not wk:
            continue
        tab = defaultdict(lambda: {"w": 0, "l": 0, "t": 0, "pf": 0.0, "pa": 0.0, "maxpf": 0.0})
        for w in wk:
            if w["week"] >= ps:
                continue
            for x in w["teams"]:
                r = tab[x["manager"]]
                r[{"W": "w", "L": "l", "T": "t"}.get(x["result"], "t")] += 1
                r["pf"] += x["points"]; r["pa"] += x["opponent_points"]; r["maxpf"] += x["maxpf"]
        rank = sorted(tab, key=lambda m: (-tab[m]["w"], -tab[m]["pf"]))
        out.append({"year": y, "vol": ss.volume(y, reg), "closed": ss.is_closed(reg[y]), "weeks": wk, "thru": max(w["week"] for w in wk),
                    "tx": jload(f"data/{y}/transactions.json", []) or [], "table": dict(tab), "rank": rank})
    return out

def issue_rows():
    return bs.manifest()

def all_issue_data():
    return [(y, n, bs.canon(json.load(open(f, encoding="utf-8")))) for y, n, f in bs.issue_files()]

# ------------------------------------------------------------------ records
def records(S, ps):
    best, worst, blow, mxp, faab, streak = [], [], [], [], [], []
    seq = defaultdict(list)
    for s in S:
        for w in s["weeks"]:
            for t in w["teams"]:
                loc = f'{s["year"]} &middot; Week {w["week"]}'
                opp = f'vs {esc(t["opponent"])} ({fmt(t["opponent_points"])})'
                best.append((t["points"], t["manager"], loc, opp))
                if w["week"] < ps:
                    worst.append((t["points"], t["manager"], loc, opp))
                if t["result"] == "W":
                    blow.append((t["points"] - t["opponent_points"], t["manager"], loc, f'{fmt(t["points"])} to {fmt(t["opponent_points"])} over {esc(t["opponent"])}'))
                seq[t["manager"]].append((s["year"], w["week"], t["result"]))
        for m, r in s["table"].items():
            tail = f'{s["year"]} season' if s["closed"] else f'{s["year"]} &middot; through Week {s["thru"]}'
            mxp.append((r["maxpf"], m, tail, "Best possible lineup, added up"))
        for x in s["tx"]:
            if x.get("type") == "waiver" and x.get("bid"):
                faab.append((x["bid"], x["manager"], f'{s["year"]} &middot; Week {x["week"]}', esc(x["added"]["name"])))
    latest = max((s["year"], s["thru"]) for s in S)
    for m, g in seq.items():
        g.sort(); run, start, top = 0, None, None
        for i, (y, wk, res) in enumerate(g):
            if res == "W":
                run += 1; start = start or (y, wk)
                if not top or run > top[0]:
                    live = (y, wk) == latest
                    top = (run, start, (y, wk), live)
            else:
                run, start = 0, None
        if top:
            a, b = top[1], top[2]
            span = f'{a[0]} Wk {a[1]}' + (f' to {b[0]} Wk {b[1]}' if a != b else "")
            streak.append((top[0], m, span, "Still active" if top[3] else "Snapped"))
    return best, worst, blow, mxp, streak, faab

OMA_SKIP_POS = ("DEF",)   # One-Man Army is about players; a team defense does not count (add "DEF" back by emptying this tuple)

def extra_records(S):
    """The four newer all-time records, as (value, manager, where, context) rows in the order the games were played:
    Peak Wealth Index (highest weekly total in data/<year>/wealth.json), Photo Finish (smallest winning margin), The Fleece God
    (biggest single-trade value gain ever) and One-Man Army (biggest single-player score in a week, starter or bench; each team's
    best starter is its week's `mvp` and its best bench player is `best_bench`, so the league-wide maximum is always one of those)."""
    wealth, photo, fleece, oma = [], [], [], []
    for s in S:
        y = s["year"]
        for w in s["weeks"]:
            loc = f'{y} &middot; Week {w["week"]}'
            for t in w["teams"]:
                if t["result"] == "W" and t["points"] - t["opponent_points"] > 0:
                    photo.append((round(t["points"] - t["opponent_points"], 2), t["manager"], loc,
                                  f'{fmt(t["points"])} to {fmt(t["opponent_points"])} over {esc(t["opponent"])}'))
                for key, where in (("mvp", "in the starting lineup"), ("best_bench", "on the bench")):
                    p = t.get(key)
                    if isinstance(p, dict) and p.get("pts") is not None and p.get("pos") not in OMA_SKIP_POS:
                        oma.append((p["pts"], t["manager"], loc, f'{esc(p["name"])} ({esc(p.get("pos", ""))}), {where}, against {esc(t["opponent"])}'))
        wk = (jload(f"data/{y}/wealth.json", {}) or {}).get("weeks") or {}
        for n in sorted(wk, key=lambda k: int(k) if str(k).isdigit() else 0):
            for m, r in (wk[n].get("teams") or {}).items():
                wealth.append((r["total"], m, f'{y} &middot; Week {n}', f'Roster {r["roster"]:,} + picks {r["picks"]:,}'))
        b = _trade_best(y)
        if b:
            fleece.append((b[0], b[1]["manager"], f'{y} &middot; Week {b[4].get("week", "?")}', esc(_trade_text(b))))
    return wealth, photo, fleece, oma

def record_table(S, ps):
    """[(key, rows best-first, value formatter)] for all ten all-time records, in the order of medals.ORDER. A tie keeps the earlier
    holder (sorts are stable and rows are built in the order the games were played)."""
    best, worst, blow, mxp, streak, faab = records(S, ps)
    wealth, photo, fleece, oma = extra_records(S)
    spec = {"best_week": (sorted(best, key=lambda x: -x[0]), fmt),
            "worst_week": (sorted(worst, key=lambda x: x[0]), fmt),
            "blowout": (sorted(blow, key=lambda x: -x[0]), lambda v: "+" + fmt(v)),
            "maxpf": (sorted(mxp, key=lambda x: -x[0]), fmt),
            "streak": (sorted(streak, key=lambda x: -x[0]), lambda v: f"{v} wins"),
            "faab": (sorted(faab, key=lambda x: -x[0]), lambda v: f"${v}"),
            "wealth": (sorted(wealth, key=lambda x: -x[0]), lambda v: f"{v:,}"),
            "photo": (sorted(photo, key=lambda x: x[0]), lambda v: "+" + fmt(v)),
            "fleece": (sorted(fleece, key=lambda x: -x[0]), lambda v: f"+{v:,}"),
            "oma": (sorted(oma, key=lambda x: -x[0]), fmt)}
    return [(k, spec[k][0], spec[k][1]) for k in md.ORDER]

def medal_holders(S=None, ps=None):
    """Every all-time medal and who holds it right now: {manager: [{"key", "label", "value", "ctx", "loc"}]}.
    Used by the manager pages for their trophy case. Medals travel: the holder is simply whoever is first in each record today,
    so a broken record moves the medal on the next build with nothing to edit."""
    if S is None:
        S = load_seasons()
    if ps is None:
        ps = load_settings()[0]
    out = defaultdict(list)
    for key, rows, f in record_table(S, ps):
        if rows:
            v, m, loc, ctx = rows[0]
            out[m].append({"key": key, "label": md.label(key), "value": f(v), "ctx": ctx, "loc": loc})
    return dict(out)

def record_tiles(S, ps):
    out = []
    found = [k for k in md.ORDER if md.has_art(k)]
    print(f"  record medals: art found for {len(found)}/{len(md.ORDER)} in {os.path.join(md.ROOT, 'assets', 'medals')}" + ("" if len(found) == len(md.ORDER) else f" (missing: {', '.join(k for k in md.ORDER if k not in found)})"))
    for key, rows, f in record_table(S, ps):
        if not rows:
            continue
        v, m, loc, ctx = rows[0]
        nxt = next((r for r in rows[1:] if r[1] != m), None)
        chase = f'<p class="hf-next">Next: {esc(nxt[1])} &middot; {f(nxt[0])}</p>' if nxt else ""
        out.append(f'<div class="hf-rec hf-rec-m"><div class="hf-mstage">{md.img(key, R, cls="hf-medal")}</div><small>{md.label(key)}</small><b>{f(v)}</b>{who(m)}<p>{ctx}</p><p class="hf-loc">{loc}</p>{chase}</div>')
    return '<div class="hf-recs">' + "".join(out) + "</div>"

# ------------------------------------------------------------------ champions
def hist_season(H, y):
    """Hand-entered history for one season, with the champion, runner-up and final score filled in from
    data/<season>/result.json (written by the pull when Sleeper's bracket is decided) wherever the hand entry is blank."""
    h = dict((H.get("seasons") or {}).get(y) or {})
    r = jload(f"data/{y}/result.json", None) or {}
    for k in ("champion", "runner_up"):
        if not h.get(k) and r.get(k):
            h[k] = r[k]
    fs = h.get("final_score") or [None, None]
    if (fs[0] is None or fs[1] is None) and r.get("final_score"):
        h["final_score"] = r["final_score"]
    return h

def toilet_card(tb, label):
    """The Toilet Bowl (last-place bracket) result for one season, shown under that season's champion."""
    w, r = tb["winner"], tb.get("runner_up")
    fs = tb.get("final_score") or [None, None]
    score = f'<div class="hf-fs"><b>{fmt(fs[0])}</b><span>&ndash;</span><b class="lo">{fmt(fs[1])}</b></div>' if fs[0] is not None and fs[1] is not None else ""
    ru = "<p>Defeated " + ml(r) + " in the Toilet Bowl.</p>" if r else ""
    note = '<p class="hf-note">' + esc(tb["note"]) + "</p>" if tb.get("note") else ""
    return (f'<article class="hf-champ hf-toilet">{tr.img("toilet_bowl", R, cls="tro toilet", alt="Toilet Bowl Trophy")}'
            f'<div class="hf-cmain"><small>{label} Toilet Bowl</small><h3>{who(w, 56)}</h3>{ru}{note}</div>{score}</article>')

def check_champions(S, H):
    """The Champions wall is gone (the Award shelf carries the champion and the Toilet Bowl winner), but keep the reminder when a closed season has no champion on file."""
    for s in S:
        if s["closed"] and not hist_season(H, s["year"]).get("champion"):
            NOTES.append(f'history: {s["year"]} is closed but data/history.json has no champion for it')

# ------------------------------------------------------------------ careers
def careers(S, H, ps, pt):
    t = defaultdict(lambda: {"w": 0, "l": 0, "t": 0, "pf": 0.0, "titles": 0, "po": 0, "seasons": 0, "pace": None})
    for s in S:
        hs = hist_season(H, s["year"])
        po = hs.get("playoffs") or (s["rank"][:pt] if s["closed"] else [])
        for m, r in s["table"].items():
            c = t[m]; c["w"] += r["w"]; c["l"] += r["l"]; c["t"] += r["t"]; c["pf"] += r["pf"]; c["seasons"] += 1
            c["po"] += m in po
            if hs.get("champion") == m: c["titles"] += 1
            if not s["closed"]: c["pace"] = m in s["rank"][:pt]
    mg = bs.managers()
    order = sorted(t, key=lambda m: (-t[m]["titles"], -t[m]["po"], -(t[m]["w"] / max(1, t[m]["w"] + t[m]["l"] + t[m]["t"])), -t[m]["pf"]))
    rows = []
    for i, m in enumerate(order, 1):
        c = t[m]; g = c["w"] + c["l"] + c["t"]
        rec = f'{c["w"]}-{c["l"]}' + (f'-{c["t"]}' if c["t"] else "")
        pace = "" if c["pace"] is None else ('<span class="hf-in">In</span>' if c["pace"] else '<span class="hf-out">Out</span>')
        alum = "" if mg.get(m, {}).get("active", True) else '<small class="hf-alum">Alumni</small>'
        rows.append(f'<tr><td class="n">{i}</td><td>{who(m, 28)}{alum}</td><td class="n hf-ti">{c["titles"] or "&ndash;"}</td><td class="n">{c["po"]}</td><td class="n">{pace}</td>'
                    f'<td class="n">{rec}</td><td class="n">{c["w"] / g * 100:.1f}%</td><td class="n">{fmt(c["pf"])}</td><td class="n">{c["seasons"]}</td></tr>')
    cur = next((x["year"] for x in sorted(S, key=lambda x: x["year"], reverse=True) if not x["closed"]), None)
    heads = ["#", "Manager", "Titles", "Playoffs", f"{cur} Pace" if cur else "Pace", "Record", "Win %", "Total PF", "Seasons"]
    head = "".join("<th" + ("" if i == 1 else ' class="n"') + ">" + h + "</th>" for i, h in enumerate(heads))
    return (f'<div class="sc"><table class="hf-tbl"><thead><tr>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
            f'<details class="legend hf-lg"><summary>How to read this table</summary><dl>'
            f'<div><dt>Titles</dt><dd><b>Championships won</b> across every volume.</dd></div>'
            f'<div><dt>Playoffs</dt><dd><b>Playoff trips.</b> Counts finished seasons only.</dd></div>'
            f'<div><dt>{cur or "Season"} Pace</dt><dd><b>Playoff spot right now</b> in the open season. <span class="hf-in">In</span> = inside the top {pt}, <span class="hf-out">Out</span> = outside.</dd></div>'
            f'<div><dt>Record</dt><dd><b>Regular-season W-L</b> across every volume (weeks before {ps}).</dd></div>'
            f'<div><dt>Win %</dt><dd><b>Share of games won</b> across every volume.</dd></div>'
            f'<div><dt>Total PF</dt><dd><b>Points for.</b> Regular-season points scored across every volume.</dd></div>'
            f'<div><dt>Seasons</dt><dd><b>Seasons played</b> in the league.</dd></div>'
            f'<div><dt>Sort order</dt><dd><b>Titles, then playoff trips, then win rate.</b></dd></div></dl></details>')

# ------------------------------------------------------------------ predictions and awards
def predictions(H):
    res, out = ad.merged_predictions(H), []
    for y, n, d in sorted(all_issue_data(), key=lambda x: (x[0], x[1])):
        for i, b in enumerate(d.get("bold") or []):
            k = f"{y}-{n}-{i}"
            r = res.get(k) or {}
            out.append({"key": k, "year": str(y), "no": n, "head": b[0], "result": r.get("result", "pending"), "note": r.get("note", ""), "star": bool(r.get("star"))})
    return out

def draft_star(y):
    """Best Draft Pick: the highest-scoring player (the league's own scoring, season y) from the most recent draft held in year y or earlier.
    Needs data/stats/<y>.json (pull_player_stats.py). Returns (drafting manager, text) or None."""
    if pps is None:
        return None
    yrs = sorted(os.path.basename(os.path.dirname(f)) for f in glob.glob(os.path.join(ROOT, "data", "*", "draft.json")))
    yrs = [d for d in yrs if d.isdigit() and d <= str(y)]
    st = jload(f"data/stats/{y}.json", None)
    if not yrs or not st:
        return None
    best = None
    for p in jload(f"data/{yrs[-1]}/draft.json", []) or []:
        rec = (st.get("players") or {}).get(f'{pps.norm(p["name"])}|{p["pos"]}')
        if rec and rec.get("pts", 0) > 0 and (best is None or rec["pts"] > best[0]["pts"]):
            best = (rec, p)
    if not best:
        return None
    rec, p = best
    tail = "" if st.get("final") else f' through Week {st.get("through_week")}'
    return (p["m"], f'{p["name"]} ({p["pos"]}, {p["team"]}): {rec["pts"]:.1f} pts{tail}, taken in round {p["r"]}, pick {p["s"]} of the {yrs[-1]} draft')

def _trade_best(y):
    """The trade of season y with the biggest FantasyCalc value gain for one side, measured on the day of the deal
    (data/market/ledger_values.json, the same numbers as the Ledger's "At the trade" card). Returns (gap, winning side, losing side,
    values by manager, transaction) or None. The Shark uses one season's best; The Fleece God takes the best of every season."""
    lv = (jload("data/market/ledger_values.json", {}) or {}).get("trades") or {}
    best = None
    for tx in jload(f"data/{y}/transactions.json", []) or []:
        if tx.get("type") != "trade" or len(tx.get("sides", [])) != 2:
            continue
        tv = lv.get(str(tx.get("id")))
        if not tv:
            continue
        vs = {x["manager"]: x for x in tv.get("sides", [])}
        a, b = bs.canon(tx)["sides"]
        if a["manager"] not in vs or b["manager"] not in vs:
            continue
        d = vs[a["manager"]]["then"] - vs[b["manager"]]["then"]
        if abs(d) < 1:
            continue
        w_, l_ = (a, b) if d > 0 else (b, a)
        if best is None or abs(d) > best[0]:
            best = (abs(d), w_, l_, vs, tx)
    return best

def _trade_text(best):
    gap, w_, l_, vs, tx = best
    parts = [p["name"] for p in w_.get("receives_players", [])]
    n = len(w_.get("receives_picks", []))
    if n:
        parts.append(f'{n} pick{"" if n == 1 else "s"}')
    got = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1] if parts else "the better end of the deal"
    now = vs[w_["manager"]]["now"] - vs[l_["manager"]]["now"]
    return f'Took {got} from {l_["manager"]} in Week {tx.get("week", "?")}: +{gap:,} in FantasyCalc value on the day, {now:+,} in the latest pull'

def shark(y):
    """The Shark: the trade of the season with the biggest FantasyCalc value gain for one side. Returns (winning manager, text) or None."""
    best = _trade_best(y)
    return (best[1]["manager"], _trade_text(best)) if best else None

def award_values(S, H, preds):
    IS = all_issue_data()
    mvp = defaultdict(lambda: defaultdict(list))
    for y, n, d in IS:
        for x in (d.get("wire") or {}).get("waivers", []):
            if isinstance(x, dict) and x.get("flag") == "mvp":
                mvp[str(y)][x["mgr"]].append(x["player"])
    out = {}
    for s in S:
        y, a = s["year"], {}
        eff = {m: (r["pf"] / r["maxpf"] * 100) if r["maxpf"] else 0 for m, r in s["table"].items()}
        def _wr(r):
            g = r["w"] + r["l"] + r["t"]
            return (r["w"] + 0.5 * r["t"]) / g if g else 0
        _gp = max((r["w"] + r["l"] + r["t"] for r in s["table"].values()), default=0)
        _ok = {m: v for m, v in eff.items() if _gp < 5 or _wr(s["table"][m]) >= 0.44}
        if _ok:
            bm = max(_ok, key=_ok.get); a["best_manager"] = (bm, f"{_ok[bm]:.1f}% efficiency")
        ap = max(s["table"], key=lambda m: s["table"][m]["pf"]); a["apex_predator"] = (ap, f'{fmt(s["table"][ap]["pf"])} PF')
        hs_ = hist_season(H, y)
        if hs_.get("champion"):
            a["lombardi"] = (hs_["champion"], "Won the championship" + (f' over {hs_["runner_up"]}' if hs_.get("runner_up") else ""))
        if hs_.get("runner_up"):
            a["silver_cup"] = (hs_["runner_up"], "Lost the championship" + (f' to {hs_["champion"]}' if hs_.get("champion") else ""))
        tb_ = hs_.get("toilet_bowl") or {}
        if tb_.get("winner"):
            a["toilet_bowl"] = (tb_["winner"], tb_.get("note") or "Won the Toilet Bowl")
        tk = min(s["table"], key=lambda m: s["table"][m]["maxpf"]); a["biggest_tank"] = (tk, f'{fmt(s["table"][tk]["maxpf"])} MAXPF')
        mv = mvp.get(y) or {}
        if mv:
            top = max(len(v) for v in mv.values()); lead = [m for m, v in mv.items() if len(v) == top]
            a["waiver_mvp"] = (lead[0], f'{top} MVP nod{"s" if top > 1 else ""}: ' + ", ".join(mv[lead[0]]) + (" (tied with " + ", ".join(lead[1:]) + ")" if len(lead) > 1 else ""))
        pb = max(s["table"], key=lambda m: s["table"][m]["pa"]); a["punching_bag"] = (pb, f'{fmt(s["table"][pb]["pa"])} PA')
        ds = draft_star(y)
        if ds:
            a["best_draft_pick"] = ds
        sk = shark(y)
        if sk:
            a["the_shark"] = sk
        hits = [p for p in preds if p["year"] == y and p["result"] == "hit"]
        pick = next((p for p in hits if p["star"]), hits[-1] if hits else None)
        if pick:
            a["bold_hit"] = (None, pick["head"] + f' (Issue {pick["no"]})')
        aw = dict(hist_season(H, y).get("awards") or {})
        qo = aw.get("quote_of_year") or {}
        if qo.get("issue"):   # shorthand: {"issue": 12} names that issue's Quote of the Week the winner
            qd = next((d for yy, n, d in IS if str(yy) == str(y) and n == qo["issue"]), None)
            q = (qd or {}).get("quote") or {}
            if q.get("by"):
                aw["quote_of_year"] = {"winner": q["by"], "note": qo.get("note") or f'\u201c{q.get("text", "")}\u201d (Issue {qo["issue"]})'}
        for k, v in aw.items():
            a[k] = (v.get("winner"), v.get("note") or (a.get(k) or ("", ""))[1])
        out[y] = a
    return out

def award_shelf(S, H, preds, ps, pt):
    vals, out = award_values(S, H, preds), []
    meta = {k: (ico, title, rule) for k, ico, title, rule in AWARDS}
    for i, s in enumerate(sorted(S, key=lambda s: s["year"], reverse=True)):
        y, cards = s["year"], []
        live = "" if s["closed"] else f'<em class="hf-live">Live &middot; Week {s["thru"]}</em>'
        prog = ""
        if not s["closed"]:   # the season is still being played: show how far along the regular season is
            reg_total = ps - 1; done = min(s["thru"], reg_total)
            prog = (f'<div class="hf-prog" role="img" aria-label="Week {done} of {reg_total}"><i style="width:{done / reg_total * 100:.0f}%"></i></div>'
                    f'<p class="hf-pt">Regular season: Week {done} of {reg_total}.</p>')
        for key in tr.SHELF_ORDER:
            ico, title, rule = meta[key]
            v = vals[y].get(key)
            body = (who(v[0], 40) if v[0] else '<span class="hf-who hf-desk">The Desk</span>') + '<p class="hf-av">' + esc(v[1]) + "</p>" if v else '<p class="hf-av">No winner yet.</p>'
            if key in tr.TROPHIES:   # every shelf award except the bold prediction has its own reserved trophy
                stage = f'<div class="hf-stage">{tr.img(key, R, cls="hf-awt", alt=title + " trophy")}</div>'
                head = f"<small>{title}</small>"
            else:   # Bold Prediction Hit: its badge gets the same large stage as the trophies, text below
                stage = f'<div class="hf-stage">{ico.replace("aw-b", "hf-awt hf-awb")}</div>'
                head = f"<small>{title}</small>"
            cards.append(f'<div class="hf-aw{" has-tro" if stage else ""}">{stage}{head}{body}<p class="hf-rule">{rule}</p></div>')
        out.append(f'<details class="yr hf-aws-vol"{" open" if i == 0 or not s["closed"] else ""}><summary>Volume {s["vol"]} &middot; {y} {live}</summary>{prog}<div class="hf-aws">{"".join(cards)}</div></details>')
    return "".join(out)

def trophy_wins(S=None, H=None):
    """Every trophy that has actually been decided, by manager: {manager: [{"key", "year", "note"}]}.
    Used by the manager pages for their trophy case. Only decided results count:
    champion and Toilet Bowl come from data/history.json; an award counts once its season is closed
    or data/history.json names its winner by hand. A live season's current leader does not get the trophy early."""
    H = (jload("data/history.json", {}) or {}) if H is None else H
    S = load_seasons() if S is None else S
    vals = award_values(S, H, [])
    al = bs.alias()
    who_ = lambda m: al.get(m, m)
    out = defaultdict(list)
    for s in S:
        y, hs = s["year"], hist_season(H, s["year"])
        if hs.get("champion"):
            out[who_(hs["champion"])].append({"key": "lombardi", "year": y, "note": ""})
        if hs.get("runner_up"):
            out[who_(hs["runner_up"])].append({"key": "silver_cup", "year": y, "note": ""})
        tb = hs.get("toilet_bowl") or {}
        if tb.get("winner"):
            out[who_(tb["winner"])].append({"key": "toilet_bowl", "year": y, "note": tb.get("note", "")})
        manual = hs.get("awards") or {}
        for key in tr.AWARD_KEYS:
            v = (vals.get(y) or {}).get(key)
            if v and v[0] and (s["closed"] or key in manual):
                out[who_(v[0])].append({"key": key, "year": y, "note": v[1]})
    return out

def ledger(preds):
    if not preds:
        return ""
    done = [p for p in preds if p["result"] in ("hit", "miss")]
    hits = sum(p["result"] == "hit" for p in done)
    pill = {"hit": "Hit", "miss": "Miss", "pending": "Pending"}
    def row(p):
        star = ' <span class="hf-star">&#9733; Hit of the year</span>' if p["star"] else ""
        note = "<small>" + esc(p["note"]) + "</small>" if p["note"] else ""
        return (f'<tr><td class="n">{p["year"]} &middot; Issue {p["no"]}</td><td>{esc(p["head"])}{star}{note}</td>'
                f'<td><span class="hf-pill {p["result"]}">{pill[p["result"]]}</span></td></tr>')
    rows = "".join(row(p) for p in preds)
    rate = f'{hits} of {len(done)} called ({hits / len(done) * 100:.0f}%)' if done else "No calls scored yet"
    return (f'<details class="hf-led"><summary>Prediction ledger<span>{rate}</span></summary><div class="sc"><table class="hf-tbl"><thead><tr><th>Issue</th><th>Call</th><th>Result</th></tr></thead><tbody>{rows}</tbody></table></div>'
            f'<p class="key">Every bold prediction the desk makes lands here automatically as Pending. Results are entered in data/history.json.</p></details>')

# ------------------------------------------------------------------ timeline
NOTRADES = '<p class="key">No trades yet.</p>'

def gets(sd):
    items = [p["name"] for p in sd["receives_players"]] + [f'{p["season"]} round {p["round"]} pick' for p in sd["receives_picks"]] + ([f'${sd["receives_faab"]} FAAB'] if sd.get("receives_faab") else [])
    return f'{esc(sd["manager"])} gets {esc(", ".join(items) or "nothing")}'

def timeline(S, H, ps):
    issues, out = issue_rows(), []
    for i, s in enumerate(sorted(S, key=lambda s: s["year"], reverse=True)):
        y, hs = s["year"], hist_season(H, s["year"])
        games = [t for w in s["weeks"] for t in w["teams"]]
        trades = [x for x in s["tx"] if x.get("type") == "trade"]
        faab = sum(x.get("bid") or 0 for x in s["tx"] if x.get("type") == "waiver")
        tiles = [("Games", str(len(games) // 2)), ("Avg score", f'{sum(t["points"] for t in games) / len(games):.1f}'), ("High", fmt(max(t["points"] for t in games))),
                 ("Low", fmt(min(t["points"] for t in games))), ("Trades", str(len(trades))), ("FAAB spent", f"${faab}")]
        stats = '<div class="hf-vs">' + "".join(f"<div><small>{a}</small><b>{b}</b></div>" for a, b in tiles) + "</div>"
        lead = s["rank"][0]; r = s["table"][lead]
        auto = f'{"Final" if s["closed"] else "Through Week " + str(s["thru"]) + ","} standings leader: {lead} at {r["w"]}-{r["l"]}.'
        story = f'<p class="hf-story">{esc(hs.get("story") or "")}</p><p class="hf-auto">{esc(auto)}</p>'
        tr = "".join(f'<div class="tx trade"><span class="tg trade">&#129309; TRADE &middot; WEEK {x["week"]}</span><div class="tb"><b>{" &harr; ".join(esc(sd["manager"]) for sd in x["sides"])}</b><small>{" &middot; ".join(gets(sd) for sd in x["sides"])}</small></div></div>' for x in sorted(trades, key=lambda x: x["created"]))
        its = [x for x in issues if str(x["year"]) == y]
        rows = "".join(bs.archive_row(x, R) for x in its)   # identical to the home page archive
        status = "Complete" if s["closed"] else "In progress"
        out.append(f'<details class="yr hf-vol"{" open" if i == 0 else ""}><summary>Volume {s["vol"]} &middot; {y} <small>{status} &middot; {len(its)} issues</small></summary>'
                   f'{story}{stats}<h3 class="sub">Key trades</h3><div class="txl">{tr or NOTRADES}</div><h3 class="sub">Issue index</h3><div class="arch">{rows}</div></details>')
    return "".join(out)

# ------------------------------------------------------------------ page
def shell(body, sub):
    fonts = '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Oswald:wght@500;600;700&display=swap" rel="stylesheet">'
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Hall of Fame &amp; League History | Dynastree Chronicles</title><meta name="description" content="Champions, records, careers, awards and every volume of the Dynastree dynasty league. It never resets."><meta name="robots" content="noindex">
{bs.og_block("Hall of Fame & League History | Dynastree Chronicles", "Champions, records, careers, awards and every volume of the Dynastree dynasty league. It never resets.", "history/")}
{fonts}<link rel="stylesheet" href="{R}css/dynastree.css"><link rel="stylesheet" href="{R}css/history.css"><link rel="stylesheet" href="{R}css/medals.css">
<link rel="icon" type="image/png" sizes="32x32" href="{R}assets/favicon-32.png"><link rel="apple-touch-icon" href="{R}assets/apple-touch-icon.png"></head><body>
<a class="skip" href="#main">Skip to main content</a>
<header class="mast"><div class="wrap"><img src="{R}assets/crest-mark.webp" alt="Dynastree Chronicles crest" width="79" height="96"><div><h1><a href="{R}">Dynastree <span>Chronicles</span></a></h1><p>{esc(sub)}</p></div></div></header>
{sh.nav(R)}
<main class="wrap" id="main" tabindex="-1">{body}</main>
<footer><div class="wrap"><img class="tree wm" src="{R}assets/logo-dynastree-chronicles.webp" alt="Dynastree Chronicles" width="180" height="69" loading="lazy"><p>Time heals all wounds, but screenshots last forever.</p></div></footer>
<script src="{R}js/site.js"></script><script src="{R}js/nav.js"></script></body></html>'''

def build():
    H = jload("data/history.json", {}) or {}
    ps, pt = load_settings()
    S = load_seasons()
    if not S:
        print("history: no finished weeks yet, page not built"); return
    preds = predictions(H)
    games = sum(len(w["teams"]) // 2 for s in S for w in s["weeks"])
    trades = sum(1 for s in S for x in s["tx"] if x.get("type") == "trade")
    faab = sum(x.get("bid") or 0 for s in S for x in s["tx"] if x.get("type") == "waiver")
    titles = sum(1 for s in S if hist_season(H, s["year"]).get("champion"))
    chips = [(str(len(S)), "Volumes"), (str(len(issue_rows())), "Issues"), (str(games), "Games played"), (str(trades), "Trades"), (f"${faab}", "FAAB spent"), (str(titles), "Titles awarded")]
    hero = ('<section class="hf-hero"><small>The permanent record</small><h2>Hall of Fame <i>&amp;</i> League History</h2>'
            '<p>This page never resets. Every volume stays on the wall, every record keeps counting, and each offseason adds a new crown.</p>'
            '<div class="hf-stats">' + "".join(f"<div><b>{a}</b><small>{b}</small></div>" for a, b in chips) + '</div>'
            '<p class="hf-jump"><a href="#awards">Awards</a><a href="#careers">Careers</a><a href="#records">Records</a><a href="#timeline">Timeline</a></p></section>')
    check_champions(S, H)
    body = (hero +
            '<h2 class="sec" id="awards">Award shelf</h2>' + award_shelf(S, H, preds, ps, pt) + ledger(preds) +
            '<h2 class="sec" id="careers">Manager careers</h2>' + careers(S, H, ps, pt) +
            '<h2 class="sec" id="records">All-time records</h2>' + record_tiles(S, ps) +
            '<h2 class="sec" id="timeline">Season by season</h2>' + timeline(S, H, ps))
    p = os.path.join(ROOT, "history", "index.html"); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(shell(body, "Hall of Fame & League History"))
    for n in NOTES: print("  note (" + n + ")")
    print(f"built history page ({len(S)} volume{'s' if len(S) != 1 else ''}, {len(preds)} predictions tracked)")

if __name__ == "__main__":
    build()
