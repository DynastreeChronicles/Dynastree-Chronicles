#!/usr/bin/env python3
"""Draft & Trade Ledger: ledger/index.html. Run after build_history.py:  python scripts/build_ledger.py

Automatic: every draft pick (data/<season>/draft.json) and every trade (data/<season>/transactions.json),
plus the desk's grades and takes from each issue's wire.trades.
Hand-entered (data/ledger.json): pick verdicts (hit / mid / bust, entered years later) and trade obituaries."""
import datetime, glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import build_site as bs
import shell as sh
import seasons as ss
import pick_grades as pg
from build_site import esc, av, jload, ROOT
R = "../"
GR = {"hit": ("Hit", "v-hit"), "mid": ("Mid-tier", "v-mid"), "bust": ("Bust", "v-bust")}
NOTES = []
STATS = {}
LV = {}   # data/market/ledger_values.json: FantasyCalc values for trades and picks (scripts/ledger_values.py)

def norm(n):
    return " ".join(re.sub(r"\b(jr|sr|ii|iii|iv|v)\b", "", re.sub(r"[^a-z ]", "", n.lower().replace("-", " "))).split())

TODAY = datetime.date.today()

def grade_pick(y, p, L):
    """Automatic verdict for one pick from FantasyCalc market value (see scripts/pick_grades.py): the value at the time of the pick against
    the value at the end of each season. The 2026 startup draft gets one season-long evaluation; rookie drafts get 1, 2 and 3 season evaluations."""
    n = 1 if startup(y, L) else None
    return pg.grade_pick_value(p, L.get("grading", {}), (LV.get("picks") or {}).get(f'{y}:{p["r"]}.{p["s"]:02d}'), n)

def tilde(how):
    return '' if how in (None, "snapshot") else ' <abbr title="Estimated: FantasyCalc keeps no history, so this uses the nearest value on file or its 30-day trend">~</abbr>'

def startup(y, L):
    return bool(((L.get("drafts") or {}).get(str(y)) or {}).get("startup"))

def pct_html(pct, live=False):
    if pct is None:
        return '<span class="chg flat">&mdash;</span>'
    return f'<span class="chg {"dn" if pct < 0 else "up" if pct > 0 else "flat"}">{pct:+d}%</span>'

def value_cells(au, su):
    """Table cells for one pick. Startup draft: value at the pick, value at the end of the season, percent change (three cells).
    Rookie drafts: value at the pick, then one cell per season-end review (value over percent). An unfinished season shows the live value in grey."""
    dash = '<span class="chg flat">&mdash;</span>'
    at = f'{au["at"]:,}' if au["at"] is not None else dash
    cps = {cp["k"]: cp for cp in au["cps"]}
    if su:
        cp = cps.get(1)
        if not cp:
            return f'<td class="num">{at}</td><td class="num">{dash}</td><td class="num">{dash}</td>'
        live = ' live' if cp["state"] != "graded" else ""
        return (f'<td class="num">{at}</td><td class="num{live}" title="{"Live value until the season ends" if live else ""}">{cp["value"]:,}</td>'
                f'<td class="num">{pct_html(cp["pct"])}</td>')
    out = f'<td class="num">{at}</td>'
    for k in (1, 2, 3):
        cp = cps.get(k)
        if not cp:
            out += f'<td class="num">{dash}</td>'
        else:
            live = ' live' if cp["state"] != "graded" else ""
            out += f'<td class="num{live}"><b>{cp["value"]:,}</b>{pct_html(cp["pct"])}</td>'
    return out

def ml(m):
    return f'<a class="ml" href="{R}managers/{esc(m.lower())}/">{esc(m)}</a>'

# ------------------------------------------------------------------ drafts
def drafts(L):
    out = []
    for y in sorted(ss.load()):
        d = jload(f"data/{y}/draft.json", None)
        if d:
            out.append((y, (L.get("drafts", {}).get(y) or {}).get("label", f"{y} Draft"), [bs.canon(p) for p in d]))
    return out

def draft_panel(L):
    D, V = drafts(L), L.get("verdicts", {})
    if not D:
        return '<p class="lg-empty">No drafts on record yet.</p>'
    reg = ss.load(); tally, html = {}, ""
    for i, (y, label, picks) in enumerate(reversed(D)):
        su = startup(y, L); rows, cur = "", None
        ncol = 7 if su else 8; est = False
        for p in sorted(picks, key=lambda p: (p["r"], p["s"])):
            if p["r"] != cur:
                cur = p["r"]; rows += f'<tr class="rh"><td colspan="{ncol}">Round {cur}</td></tr>'
            v = V.get(f'{y}:{p["r"]}.{p["s"]:02d}') or {}
            au = grade_pick(y, p, L)
            g = v.get("grade") if v.get("grade") in GR else au["grade"]
            lab, cls = GR.get(g, ("Too early", "v-pend"))
            if g and not v.get("grade"): lab += " (final)" if au["final"] else " (so far)"
            vals = value_cells(au, su); est = est or (au["at_how"] not in (None, "snapshot"))
            t = tally.setdefault(p["m"], {"hit": 0, "mid": 0, "bust": 0})
            if g: t[g] += 1
            note = f'<p class="tl-note">{esc(v["note"])}</p>' if v.get("note") else ""
            auto = " <small>(auto-pick)</small>" if p.get("auto") else ""
            rows += (f'<tr class="pk {cls}" data-v="{cls}" data-r="{p["r"]}" data-m="{esc(p["m"].lower())}" data-p="{esc(p["name"].lower())}"><td>{p["r"]}.{p["s"]:02d}</td>'
                     f'<td><b>{esc(p["name"])}</b> <small>{esc(p["pos"])} &middot; {esc(p["team"])}{auto}</small>{note}</td>'
                     f'<td>{ml(p["m"])}</td><td><span class="dot {cls}"></span>{lab}</td>{vals}</tr>')
        heads = ('<th class="num">Value at pick</th>' + f'<th class="num">End of {y}</th><th class="num">Change</th>') if su else ('<th class="num">Value at pick</th>' + "".join(f'<th class="num">End of {int(y) + k}</th>' for k in range(3)))
        vol = ss.volume(y, reg) if y in reg else None
        if su:
            nxt = f"Volume {vol + 1}, Issue 1" if vol else "the next volume's Issue 1"
            ev = f"Startup draft: one season-long verdict, comparing each pick's FantasyCalc value at the time of the pick with its value when the season ends, filed in {nxt}."
        else:
            ev = "Rookie draft: three verdicts, one per season. Each compares the pick's FantasyCalc value at the time of the pick with its value when that season ended. Each new volume's Issue 1 reviews the last three drafts."
        html += (f'<details class="yr dr-sec"{" open" if i == 0 else ""}><summary>{esc(label)} <small>{len(picks)} picks</small></summary><p class="lg-eval">{esc(ev + (' Values at the pick from before the first FantasyCalc snapshot are estimates.' if est else ''))}</p>'
                 f'<div class="lg-wrap"><table class="lg-tbl"><thead><tr><th>Pick</th><th>Player</th><th>Drafted by</th><th>Verdict</th>{heads}</tr></thead><tbody>{rows}</tbody></table></div></details>')
    graded = {m: t for m, t in tally.items() if sum(t.values())}
    board = ""
    if graded:
        r = sorted(graded.items(), key=lambda kv: (-kv[1]["hit"] / sum(kv[1].values()), kv[0]))
        board = ('<h3 class="sub">Hit rate by manager</h3><div class="lg-wrap"><table class="lg-tbl"><thead><tr><th>Manager</th><th>Hits</th><th>Mid</th><th>Busts</th><th>Hit rate</th></tr></thead><tbody>'
                 + "".join(f'<tr><td>{ml(m)}</td><td>{t["hit"]}</td><td>{t["mid"]}</td><td>{t["bust"]}</td><td>{100 * t["hit"] // sum(t.values())}%</td></tr>' for m, t in r) + '</tbody></table></div>')
    mgrs = sorted({p["m"] for _, _, ps in D for p in ps}, key=str.lower)
    opts = "".join(f'<option value="{esc(m.lower())}">{esc(m)}</option>' for m in mgrs)
    legend = ('<div class="lg-legend"><span><span class="dot v-hit"></span>Hit</span><span><span class="dot v-mid"></span>Mid-tier</span><span><span class="dot v-bust"></span>Bust</span>'
              '<span><span class="dot v-pend"></span>Too early to call</span></div>'
              '<div class="lg-filter" role="group" aria-label="Filter picks"><button data-f="all" aria-pressed="true">All</button><button data-f="v-hit" aria-pressed="false">Hits</button>'
              '<button data-f="v-mid" aria-pressed="false">Mid-tier</button><button data-f="v-bust" aria-pressed="false">Busts</button><button data-f="v-pend" aria-pressed="false">Ungraded</button></div>'
              f'<div class="lg-ctl"><select id="dgm" aria-label="Manager"><option value="">All managers</option>{opts}</select>'
              '<input id="dgq" type="search" placeholder="Search player" aria-label="Search player"></div><p id="dgn" class="meta"></p>')
    return legend + html + board

# ------------------------------------------------------------------ trades
def issue_takes():
    """{(frozenset(pair)): [(match, grade_a, grade_b, desk, a, b, issue_no)]} from every issue's wire.trades."""
    out = {}
    for y, n, f in bs.issue_files():
        d = bs.canon(json.load(open(f, encoding="utf-8")))
        for t in (d.get("wire") or {}).get("trades") or []:
            out.setdefault(frozenset((t["a"], t["b"])), []).append((t.get("match", ""), t, y, n))
    return out

def assets(side):
    a = [f'{p["name"]} ({p["pos"]}, {p["team"]})' for p in side.get("receives_players", [])]
    a += [f'{k["season"]} round {k["round"]} pick (from {k["original_owner"]})' for k in side.get("receives_picks", [])]
    if side.get("receives_faab"): a.append(f'${side["receives_faab"]} FAAB')
    return a

def score(tx, S):
    pv = S.get("pick_value", {}); n = 0
    for sd in tx["sides"]:
        n += len(sd.get("receives_players", [])) * S.get("player_value", 25)
        n += sum(pv.get(str(k["round"]), 0) for k in sd.get("receives_picks", []))
        n += (sd.get("receives_faab") or 0) // 10
    return n

def value_note():
    if not LV:
        return ""
    return (f'<details class="legend wide"><summary>How trade values are measured</summary><p>Values are <a href="https://www.fantasycalc.com">FantasyCalc</a> dynasty trade values '
            f'(superflex, 12 teams, full PPR). <b>At the trade</b> is the value of what each side received on the day of the deal; <b>Latest</b> is the same assets in the newest pull '
            f'({esc(LV.get("latest_snapshot", ""))}). FantasyCalc keeps no history, so the site has saved a snapshot on every update since {esc(LV.get("first_snapshot", ""))}. '
            f'An older trade shows a <abbr title="Estimated">~</abbr>: it uses the nearest value on file, or FantasyCalc\'s own 30-day trend to estimate the value just before the first snapshot. '
            f'Picks use the tier (early, mid or late) of the original owner\'s draft slot. FAAB has no value here.</p></details>')

def edge(tv, a, b):
    """Who came out ahead at the time of the trade and who is ahead now, from the FantasyCalc values, as two small cards."""
    vs = {x["manager"]: x for x in (tv or {}).get("sides", [])}
    if a["manager"] not in vs or b["manager"] not in vs:
        return ""
    def lead(k):
        d = vs[a["manager"]][k] - vs[b["manager"]][k]
        return (None, 0) if abs(d) < 1 else ((a if d > 0 else b)["manager"], abs(d))
    t, n = lead("then"), lead("now")
    card = lambda lab, w: (f'<div class="ec"><small>{lab}</small>' + (f'<b>{esc(w[0])}</b><em>+{w[1]:,}</em>' if w[0] else '<b class="even">Even</b>') + '</div>')
    flip = '<span class="flip">Flipped</span>' if t[0] and n[0] and t[0] != n[0] else ""
    return f'<div class="edge2"><span class="eh">Value edge</span>{card("At the trade", t)}<span class="ear" aria-hidden="true">&rarr;</span>{card("Latest", n)}{flip}</div>'

def trade_panel(L):
    S, T, takes, reg = L.get("settings", {}), L.get("trades", {}), issue_takes(), ss.load()
    by = {}
    for y in sorted(reg):
        for tx in jload(f"data/{y}/transactions.json", []) or []:
            if tx.get("type") == "trade" and len(tx.get("sides", [])) == 2:
                c = bs.canon(tx); by.setdefault(y, []).append((score(c, S), c))
    if not by:
        return '<p class="lg-empty">No trades on record yet.</p>'
    def card_parts(sc, tx):
        a, b = tx["sides"]; meta = T.get(str(tx["id"])) or {}
        txt = " ".join(assets(a) + assets(b))
        take = next((t for m, t, ty, n in takes.get(frozenset((a["manager"], b["manager"])), []) if not m or m in txt), None)
        date = datetime.datetime.fromtimestamp(tx.get("created", 0) / 1000, datetime.timezone.utc).strftime("%b %d, %Y")
        big = sc >= S.get("blockbuster_min", 60); obit = ""
        if meta.get("status") == "deceased":
            obit = (f'<div class="obit"><small>In loving memory &middot; {esc(date)}</small><h3>{esc(meta.get("headline", "A trade that did not survive"))}</h3>'
                    f'<p>{ml(a["manager"])} and {ml(b["manager"])} announce the passing of this deal.</p>'
                    f'<p><b>Cause of death:</b> {esc(meta.get("cause", "Unspecified"))}</p><p>{esc(meta.get("obituary", ""))}</p>'
                    + (f'<p><b>Survived by:</b> {esc(meta["survived_by"])}</p>' if meta.get("survived_by") else "") + '</div>')
        grade, desk = "", ""
        if take:
            if take.get("ga") and take.get("gb"): grade = f' &middot; Grades: {esc(a["manager"])} {esc(take["ga"])}, {esc(b["manager"])} {esc(take["gb"])}'
            desk = f'<p class="desk">The desk: {esc(take["desk"])}</p>' if take.get("desk") else ""
        status = {"alive": "Still standing", "pending": "Verdict pending"}.get(meta.get("status"), "Verdict pending")
        tv = (LV.get("trades") or {}).get(str(tx["id"])) or {}
        vs = {x["manager"]: x for x in tv.get("sides", [])}
        def vline(s):
            x = vs.get(s["manager"])
            if not x: return ""
            ch = f' <em class="{"dn" if x["now"] < x["then"] else "up"}">{(x["now"] / x["then"] - 1) * 100:+.0f}%</em>' if x["then"] else ""
            det = " &middot; ".join(f'{esc(a["label"])} {a["then"]:,} &rarr; {a["now"]:,}' for a in x["assets"])
            return (f'<p class="val">At the trade: <b>{x["then"]:,}</b>{tilde(tv.get("how"))} &middot; Latest: <b>{x["now"]:,}</b>{ch}</p>'
                    + (f'<details class="valdet"><summary>Asset values</summary><small>{det}</small></details>' if det else ""))
        side = lambda s, o: f'<div><b>{ml(s["manager"])} gets</b><p>{esc("; ".join(assets(s)) or "nothing")}</p>{vline(s)}</div>'
        card = (f'<article class="tx-card{" big" if big else ""}"><h3>{"<span class=\"tag\">Blockbuster</span>" if big else ""}{esc(a["manager"])} &harr; {esc(b["manager"])}</h3>'
                f'<p class="meta">{esc(date)} &middot; Week {tx.get("week", "?")} &middot; Blockbuster score {sc} &middot; {status}{grade}</p>'
                f'<div class="sides">{side(a, b)}{side(b, a)}</div>{edge(tv, a, b)}{desk}</article>')
        return card, obit
    def year_block(y, inner, n, noun, first):
        vol = ss.volume(y, reg)
        return f'<details class="yr"{" open" if first else ""}><summary>{"Volume " + str(vol) + " &middot; " if vol else ""}{esc(y)} <small>{n} {noun}</small></summary><div class="lg-cards">{inner}</div></details>'
    trades, obits, first_t, first_o = "", "", True, True
    for y in sorted(by, reverse=True):
        items = sorted(by[y], key=lambda i: (-i[0], i[1].get("created", 0)))
        cards, ob = [], []
        for sc, tx in items:
            c, o = card_parts(sc, tx); cards.append(c)
            if o: ob.append(o)
        trades += year_block(y, "".join(cards), len(cards), "trade" + ("" if len(cards) == 1 else "s"), first_t); first_t = False
        if ob:
            obits += year_block(y, "".join(ob), len(ob), "obituar" + ("y" if len(ob) == 1 else "ies"), first_o); first_o = False
    cem = obits or '<p class="lg-empty">The cemetery is empty. For now. Obituaries get filed once a trade has clearly gone wrong.</p>'
    return (value_note() + '<h3 class="sub">Every trade, biggest first</h3>' + trades + '<h3 class="sub">Obituaries</h3>' + cem)

# ------------------------------------------------------------------ page
def tree_key(x):
    """One identity per asset: a player by name, a pick by season, round and original owner."""
    return ("k", str(x["season"]), int(x["round"]), x.get("original_owner")) if "round" in x else ("p", norm(x["name"]))


def received(side):
    return (side.get("receives_players") or []) + (side.get("receives_picks") or [])


def asset_name(x):
    if "round" in x:
        return f'{x["season"]} {bs.ordinal(int(x["round"]))} ({x.get("original_owner") or "?"})'
    return x["name"]


def tree_panel():
    """Each trade where something received was later traded again, followed branch by branch."""
    moves = sorted((bs.canon(t) for y in sorted(ss.load()) for t in jload(f"data/{y}/transactions.json", []) or []),
                   key=lambda t: t.get("created", 0))
    trades = [t for t in moves if t.get("type") == "trade"]

    def next_trade(k, holder, after):
        for t in trades:
            if t.get("created", 0) <= after:
                continue
            sides = t.get("sides") or []
            if any(s["manager"] == holder for s in sides) and any(s["manager"] != holder and k in map(tree_key, received(s)) for s in sides):
                return t
        return None

    def ending(x, holder, after):
        k = tree_key(x)
        for t in moves:
            if t.get("created", 0) > after and t.get("type") != "trade" and t.get("manager") == holder and k[0] == "p":
                if k[1] in [norm(d["name"] if isinstance(d, dict) else d) for d in t.get("dropped") or []]:
                    return "later dropped"
        if k[0] == "p":
            return "not traded again"
        d = jload(f"data/{k[1]}/draft.json", None)
        if not d:
            return "pick not used yet"
        for q in d if isinstance(d, list) else d.get("picks", []):     # "orig" = the pick slot's original owner, when the pull records it
            if q.get("r") == k[2] and q.get("orig") == k[3]:
                return f'became {q["name"]}'
        return "pick used (player not linked)"

    def branches(items, holder, after):
        flips, rows = {}, []
        for x in items:
            t = next_trade(tree_key(x), holder, after)
            if t:
                flips.setdefault(t["id"], (t, []))[1].append(x)
            else:
                rows.append(f'<li>{esc(asset_name(x))} <small>{esc(ending(x, holder, after))}</small></li>')
        for t, sent in flips.values():
            back = next(s for s in t["sides"] if s["manager"] == holder)
            others = sum(len(received(s)) for s in t["sides"] if s["manager"] != holder)
            part = f' <small>(part of a package of {others} assets)</small>' if others > len(sent) else ""
            got = branches(received(back), holder, t.get("created", 0)) or "<li><small>nothing but FAAB</small></li>"
            rows.append(f'<li><details open><summary>{esc(", ".join(map(asset_name, sent)))} traded, Week {t["week"]}{part}</summary>'
                        f'<small>{esc(holder)} got back:</small><ul>{got}</ul></details></li>')
        return "".join(rows)

    out = []
    for t in reversed(trades):
        c = t.get("created", 0)
        if not any(next_trade(tree_key(x), s["manager"], c) for s in t["sides"] for x in received(s)):
            continue
        sides = "".join(f'<li><b>{esc(s["manager"])} received</b><ul>{branches(received(s), s["manager"], c)}</ul></li>' for s in t["sides"])
        title = " &harr; ".join(esc(s["manager"]) for s in t["sides"])
        out.append(f'<details class="tt"><summary>Week {t["week"]}: {title}</summary><ul>{sides}</ul></details>')
    return "".join(out) or '<p class="lg-empty">No traded assets have been flipped yet.</p>'


JS = '''<script>(function(){var t=document.querySelectorAll('.lg-tabs button'),p=document.querySelectorAll('.lg-panel');
function show(id){t.forEach(function(b){b.setAttribute('aria-selected',b.dataset.t===id)});p.forEach(function(x){x.hidden=x.id!==id})}
t.forEach(function(b){b.onclick=function(){show(b.dataset.t);history.replaceState(null,'','#'+b.dataset.t)}});
show(location.hash==='#drafts'?'drafts':location.hash==='#trees'?'trees':'trades');
var K='all',R=[].slice.call(document.querySelectorAll('tr.pk')),m=document.getElementById('dgm'),q=document.getElementById('dgq'),n=document.getElementById('dgn');
function go(){if(!m)return;var s=q.value.toLowerCase().trim(),v=0,f=K!=='all'||m.value||s;
R.forEach(function(r){var ok=(K==='all'||r.dataset.v===K)&&(!m.value||r.dataset.m===m.value)&&(!s||r.dataset.p.indexOf(s)>-1);r.hidden=!ok;if(ok)v++});
document.querySelectorAll('tr.rh').forEach(function(h){var x=h.nextElementSibling,any=false;while(x&&!x.classList.contains('rh')){if(!x.hidden)any=true;x=x.nextElementSibling}h.hidden=!any});
document.querySelectorAll('.dr-sec').forEach(function(d){var c=d.querySelectorAll('tr.pk:not([hidden])').length;d.hidden=!c;if(f)d.open=!!c});
n.textContent=v+' of '+R.length+' picks'}
document.querySelectorAll('.lg-filter button').forEach(function(b){b.onclick=function(){K=b.dataset.f;document.querySelectorAll('.lg-filter button').forEach(function(x){x.setAttribute('aria-pressed',x===b)});go()}});
if(m){m.onchange=go;q.oninput=go}go()})();</script>'''

def shell(body):
    fonts = '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Oswald:wght@500;600;700&display=swap" rel="stylesheet">'
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Draft &amp; Trade Ledger | Dynastree Chronicles</title><meta name="description" content="Every draft pick graded and every blockbuster trade on record in the Dynastree dynasty league."><meta name="robots" content="noindex">
{bs.og_block("Draft & Trade Ledger | Dynastree Chronicles", "Every draft pick graded and every blockbuster trade on record in the Dynastree dynasty league.", "ledger/")}
{fonts}<link rel="stylesheet" href="{R}css/dynastree.css"><link rel="stylesheet" href="{R}css/history.css"><link rel="stylesheet" href="{R}css/ledger.css">
<link rel="icon" type="image/png" sizes="32x32" href="{R}assets/favicon-32.png"><link rel="apple-touch-icon" href="{R}assets/apple-touch-icon.png"></head><body>
<a class="skip" href="#main">Skip to main content</a>
<header class="mast"><div class="wrap"><img src="{R}assets/crest-mark.webp" alt="Dynastree Chronicles crest" width="79" height="96"><div><h1><a href="{R}">Dynastree <span>Chronicles</span></a></h1><p>Draft &amp; Trade Ledger</p></div></div></header>
{sh.nav(R)}
<main class="wrap" id="main" tabindex="-1">{body}</main>
<footer><div class="wrap"><img class="tree wm" src="{R}assets/logo-dynastree-chronicles.webp" alt="Dynastree Chronicles" width="180" height="69" loading="lazy"><p>Time heals all wounds, but screenshots last forever.</p></div></footer>
<script src="{R}js/site.js"></script><script src="{R}js/nav.js"></script>{JS}</body></html>'''

def build():
    L = jload("data/ledger.json", {}) or {}
    for f in glob.glob(os.path.join(ROOT, "data", "stats", "*.json")):
        STATS[os.path.basename(f)[:-5]] = json.load(open(f, encoding="utf-8"))
    LV.update(jload("data/market/ledger_values.json", {}) or {})
    hero = ('<section class="hf-hero"><small>Receipts on file</small><h2>Draft <i>&amp;</i> Trade Ledger</h2>'
            '<p>In dynasty, draft capital is everything. See how every pick aged and which trades deserve a eulogy.</p></section>')
    body = (hero + '<div class="lg-tabs" role="tablist"><button data-t="trades" role="tab">The Blockbuster Registry</button><button data-t="drafts" role="tab">All-Time Draft History</button><button data-t="trees" role="tab">Trade Trees</button></div>'
            f'<section class="lg-panel" id="drafts" hidden>{draft_panel(L)}</section><section class="lg-panel" id="trades">{trade_panel(L)}</section><section class="lg-panel" id="trees" hidden>{tree_panel()}</section>')
    p = os.path.join(ROOT, "ledger", "index.html"); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(shell(body))
    print(f'built ledger page ({len(L.get("verdicts", {}))} verdicts, {len(L.get("trades", {}))} trade notes)')

if __name__ == "__main__":
    build()
