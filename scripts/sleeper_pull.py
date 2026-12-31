#!/usr/bin/env python3
"""
Pull Dynastree league data from Sleeper's public API and write JSON for the site.

- Stdlib only (no pip install needed, works in GitHub Actions as-is).
- Finds the league by Sleeper username + league name, so no league ID needed.
- One folder per season: writes data/<season>/ (league, standings, efficiency, transactions, schedule, weeks/).
  Shared files (data/managers.json, data/seasons.json) stay in data/. See scripts/seasons.py.
- Pulls the ACTIVE season from data/seasons.json (the newest one that is not closed). A closed season is frozen and
  never touched again. Anything that happens in Sleeper after a season's "closed_at" is pulled into the NEXT season
  (week 0, "offseason"), so the volumes never overlap.

Usage:
    python scripts/sleeper_pull.py
    python scripts/sleeper_pull.py --season 2026 --force   # re-pull a closed season on purpose
    LEAGUE_ID=123456789 python scripts/sleeper_pull.py     # skip the lookup
"""
import argparse
import io
import re
import json
import os
import sys
import time
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone

try:
    from PIL import Image          # pip install pillow (avatars are skipped without it)
except ImportError:
    Image = None

API = "https://api.sleeper.app/v1"
USERNAME = "StealingGas"
LEAGUE_NAME = "Dynastree"

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import seasons as ss
import season_events as se
DATA = os.path.normpath(os.path.join(HERE, "..", "data"))
OUT = DATA                                   # main() points this at data/<season>/
CACHE = os.path.normpath(os.path.join(HERE, "..", ".cache"))

# MAXPF = Max PF = the points of each week's OPTIMAL lineup (the best legal lineup the
# roster could have started), summed over final REGULAR-SEASON weeks (playoff weeks never count). This is the same idea as Sleeper's
# built-in "Max PF" and it is what orders the next season's rookie draft (lowest MAXPF = 1.01).
#
# It is NOT starters + bench. That number is kept as `roster_points` for reference only.
#
# Sleeper only reports who is on IR TODAY, not who was on it in a past week. Dropping today's IR players would
# erase points they scored while still active, so they stay in. Taxi players are always excluded.
# (A player who was on IR in a given week normally scored 0 that week, so keeping him changes nothing.)
MAXPF_INCLUDE_RESERVE = True
MAXPF_DEFINITION = "optimal lineup points per regular-season week, summed (Sleeper Max PF)"

SLOT_ELIGIBLE = {
    "QB": {"QB"}, "RB": {"RB"}, "WR": {"WR"}, "TE": {"TE"}, "K": {"K"}, "DEF": {"DEF"},
    "FLEX": {"RB", "WR", "TE"},
    "WRRB_FLEX": {"RB", "WR"},
    "REC_FLEX": {"WR", "TE"},
    "SUPER_FLEX": {"QB", "RB", "WR", "TE"},
    "DL": {"DL"}, "LB": {"LB"}, "DB": {"DB"},
    "IDP_FLEX": {"DL", "LB", "DB"},
}

PLAYERS = {}


class NothingToPull(Exception):
    """Not an error: Sleeper has nothing for the active season yet (new league not created, or Sleeper unreachable)."""


def notice(msg):
    """Shows as a yellow warning on the GitHub Actions run summary, and the run still succeeds."""
    print(f"::warning title=Sleeper pull skipped::{msg}")


def get(path):
    url = f"{API}{path}"
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return json.load(r)
        except (urllib.error.URLError, TimeoutError):
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


def load_players():
    """Sleeper asks for /players/nfl at most once a day, so cache it locally."""
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, "players.json")
    if os.path.exists(path) and time.time() - os.path.getmtime(path) < 86400:
        with open(path) as f:
            return json.load(f)
    data = get("/players/nfl")
    with open(path, "w") as f:
        json.dump(data, f)
    return data


def pinfo(pid):
    p = PLAYERS.get(str(pid)) or {}
    name = f"{p.get('first_name', '')} {p.get('last_name', '')}".strip() or str(pid)
    return name, p.get("position", "UNK"), p.get("team")


def find_league(season, entry=None, required=True):
    """Sleeper makes a NEW league id each season. Use the id in data/seasons.json when we have it, otherwise look the
    league up by name for that season. required=False returns None when Sleeper has no such league yet."""
    if os.environ.get("LEAGUE_ID"):
        return get(f"/league/{os.environ['LEAGUE_ID']}")
    if (entry or {}).get("league_id"):
        return {"league_id": entry["league_id"]}
    user = get(f"/user/{USERNAME}")
    leagues = get(f"/user/{user['user_id']}/leagues/nfl/{season}") or []
    want = LEAGUE_NAME.lower()
    hits = [l for l in leagues if l["name"].strip().lower() == want]
    hits = hits or [l for l in leagues if want in l["name"].lower()]
    if not hits:
        if not required:
            return None
        names = ", ".join(l["name"] for l in leagues) or "(none)"
        raise NothingToPull(f"No league matching {LEAGUE_NAME!r} for {season} yet. Found: {names}")
    return hits[0]


def positions(pid):
    """Every position Sleeper lets this player start at (some have two, or one that differs from their listed position)."""
    p = PLAYERS.get(str(pid)) or {}
    return set(p.get("fantasy_positions") or [p.get("position", "UNK")])


def optimal_lineup(slots, pool):
    """pool: list of (pid, pts). Fill least-flexible slots first, best player each time."""
    order = sorted((s for s in slots if s in SLOT_ELIGIBLE), key=lambda s: len(SLOT_ELIGIBLE[s]))
    ranked = sorted(pool, key=lambda x: -x[1])
    used, total = set(), 0.0
    for s in order:
        for pid, pts in ranked:
            if pid not in used and positions(pid) & SLOT_ELIGIBLE[s]:
                used.add(pid)
                total += pts
                break
    return total


def best_of(pids, pp):
    if not pids:
        return None
    pid = max(pids, key=lambda p: pp.get(p, 0))
    name, pos, team = pinfo(pid)
    return {"name": name, "pos": pos, "pts": round(pp.get(pid, 0), 2)}


def process_week(lid, week, rmeta, slots, final):
    ms = get(f"/league/{lid}/matchups/{week}")
    if not ms or all((m.get("points") or 0) == 0 for m in ms):
        return None

    pairs = defaultdict(list)
    for m in ms:
        if m.get("matchup_id") is not None:
            pairs[m["matchup_id"]].append(m["roster_id"])
    opp = {}
    for ids in pairs.values():
        if len(ids) == 2:
            opp[ids[0]], opp[ids[1]] = ids[1], ids[0]
    pts_by_rid = {m["roster_id"]: m.get("points") or 0 for m in ms}

    teams = []
    for m in ms:
        rid = m["roster_id"]
        pp = m.get("players_points") or {}
        starters = [s for s in (m.get("starters") or []) if s and s != "0"]
        players = list(m.get("players") or [])
        blocked = rmeta[rid]["taxi"] | (set() if MAXPF_INCLUDE_RESERVE else rmeta[rid]["reserve"])
        startable = (set(players) - blocked) | set(starters)
        bench = [p for p in players if p not in set(starters)]

        for p in set(players) - startable:        # shows in the Action log, to explain any gap with Sleeper's Max PF
            if pp.get(p, 0):
                print(f"  MAXPF left out: week {week}, {rmeta[rid]['manager']}, {pinfo(p)[0]} (taxi), {pp[p]} points")

        points = m.get("points") or 0
        pool = list(startable)
        roster_pts = sum(pp.get(p, 0) for p in pool)       # starters + bench, reference only
        bench_pts = sum(pp.get(p, 0) for p in bench if p in startable)
        opt = optimal_lineup(slots, [(p, pp.get(p, 0)) for p in pool])
        opt = max(opt, points)  # never report optimal below actual
        maxpf = opt             # MAXPF is the optimal lineup, not the roster total

        o = opp.get(rid)
        result = None
        if o is not None:
            result = "W" if points > pts_by_rid[o] else "L" if points < pts_by_rid[o] else "T"

        teams.append({
            "roster_id": rid,
            "manager": rmeta[rid]["manager"],
            "points": round(points, 2),
            "maxpf": round(maxpf, 2),
            "roster_points": round(roster_pts, 2),
            "bench_points": round(bench_pts, 2),
            "optimal": round(opt, 2),
            "left_on_bench": round(opt - points, 2),
            "efficiency": round(100 * points / opt, 1) if opt else None,
            "mvp": best_of(starters, pp),
            "best_bench": best_of([p for p in bench if p in startable], pp),
            "opponent": rmeta[opp[rid]]["manager"] if rid in opp else None,
            "opponent_points": round(pts_by_rid[opp[rid]], 2) if rid in opp else None,
            "result": result,
        })
    return {"week": week, "final": final, "league_id": str(lid), "teams": teams}


def build_transactions(lid, weeks, rmeta, after=None, force_week=None):
    """after: only transactions created after this epoch-ms (the previous season's cap). force_week: file them all
    under that week (0 = offseason, carried in from the previous volume)."""
    out = []
    mgr = lambda rid: rmeta[rid]["manager"] if rid in rmeta else f"roster {rid}"
    for w in weeks:
        try:
            feed = get(f"/league/{lid}/transactions/{w}") or []
        except Exception as ex:   # an unused round must never break the pull
            print(f"transactions: round {w} of {lid} skipped ({ex})")
            continue
        for tx in feed:
            if tx.get("status") != "complete":
                continue
            if after is not None and (tx.get("created") or 0) <= after:
                continue
            adds = tx.get("adds") or {}
            drops = tx.get("drops") or {}
            base = {"week": w if force_week is None else force_week, "type": tx["type"], "created": tx.get("created"),
                    "id": tx.get("transaction_id")}
            if tx["type"] == "trade":
                picks = tx.get("draft_picks") or []
                faab = tx.get("waiver_budget") or []
                sides = []
                for rid in tx.get("roster_ids", []):
                    sides.append({
                        "manager": mgr(rid),
                        "receives_players": [dict(zip(("name", "pos", "team"), pinfo(p)))
                                             for p, r in adds.items() if r == rid],
                        "receives_picks": [
                            {"season": p["season"], "round": p["round"],
                             "original_owner": mgr(p["roster_id"])}
                            for p in picks if p["owner_id"] == rid],
                        "receives_faab": sum(f["amount"] for f in faab if f["receiver"] == rid),
                    })
                out.append({**base, "sides": sides})
            else:  # waiver / free_agent
                for pid, rid in adds.items():
                    dropped = [pinfo(p)[0] for p, r in drops.items() if r == rid]
                    out.append({
                        **base, "manager": mgr(rid),
                        "added": dict(zip(("name", "pos", "team"), pinfo(pid))),
                        "dropped": dropped,
                        "bid": (tx.get("settings") or {}).get("waiver_bid", 0)
                        if tx["type"] == "waiver" else 0,
                    })
    return out


# Sleeper's own final regular-season Max PF, copied from the app. Keyed by league id, which changes every season,
# so these can never carry into a later year. They replace our calculation once the whole regular season is in.
OFFICIAL_MAXPF = {
    "1389008727859806208": {   # 2026
        "Sarge71": 1710.18, "Snipe58": 1785.08, "Darkspaces": 1790.34, "YesChef23": 1899.92,
        "Johnny4Skins": 2001.12, "fumbduckdumbfuck": 2071.56, "StealingGas": 2147.08, "C33DeezNutzz": 2153.84,
        "CMac91": 2164.30, "Hades9mm": 2252.04, "Painty69": 2334.68, "Zygon": 2471.08,
    },
}


def build_standings(weeks, info, playoff_start=None):
    """weeks: FINAL weeks only. info: {roster_id: {"manager", "faab_remaining"}}.
    Rank = wins (ties count half), then points for. Movement compares with the previous final week."""
    playoff_start = playoff_start or playoff_week({})   # other scripts call this without it

    def agg(ws):
        a = defaultdict(lambda: defaultdict(float))
        for wk in ws:
            for t in wk["teams"]:
                x = a[t["roster_id"]]
                x["pf"] += t["points"]; x["pa"] += t["opponent_points"] or 0
                x["maxpf"] += t["maxpf"] if wk["week"] < playoff_start else 0   # draft order: regular season only
                x["w"] += t["result"] == "W"; x["l"] += t["result"] == "L"; x["t"] += t["result"] == "T"
        return a

    def ranks(a):
        order = sorted(a, key=lambda r: (-(a[r]["w"] + 0.5 * a[r]["t"]), -a[r]["pf"]))
        return {r: i + 1 for i, r in enumerate(order)}

    cur = agg(weeks)
    rk = ranks(cur)
    pk = ranks(agg(weeks[:-1])) if len(weeks) > 1 else rk
    official = {}
    if weeks and max(w["week"] for w in weeks) >= playoff_start - 1:
        official = OFFICIAL_MAXPF.get(str(weeks[-1].get("league_id")), {})
    for rid, a in cur.items():
        if info[rid]["manager"] in official:
            a["maxpf"] = official[info[rid]["manager"]]
    rows = []
    for rid, a in cur.items():
        rows.append({
            "roster_id": rid, "manager": info[rid]["manager"],
            "record": f"{int(a['w'])}-{int(a['l'])}" + (f"-{int(a['t'])}" if a["t"] else ""),
            "wins": int(a["w"]), "losses": int(a["l"]), "ties": int(a["t"]),
            "pf": round(a["pf"], 2), "pa": round(a["pa"], 2), "maxpf": round(a["maxpf"], 2),
            "faab_remaining": info[rid]["faab_remaining"],
            "sleeper_maxpf": info[rid].get("sleeper_maxpf"),
            "rank": rk[rid], "prev_rank": pk[rid], "move": pk[rid] - rk[rid],
        })
    rows.sort(key=lambda r: r["rank"])
    by_maxpf = sorted(rows, key=lambda r: r["maxpf"])
    low = by_maxpf[0]["maxpf"] if by_maxpf else 0
    for pick, r in enumerate(by_maxpf, 1):  # lowest MAXPF = 1.01
        r["draft_pick"] = pick
        r["maxpf_gap_to_1_01"] = round(r["maxpf"] - low, 2)
    return rows


def check_against_sleeper(rows, final_weeks, state):
    """Compare our MAXPF with Sleeper's own Max PF. Sleeper may already include a week we do not
    treat as final yet, so a gap is a warning to look at, never a reason to stop the build."""
    bad = [r for r in rows if r.get("sleeper_maxpf") is not None and abs(r["sleeper_maxpf"] - r["maxpf"]) > 0.05]
    if not rows or all(r.get("sleeper_maxpf") is None for r in rows):
        print("MAXPF check: Sleeper returned no potential-points figure, nothing to compare")
        return
    if not bad:
        print("MAXPF check: matches Sleeper's Max PF for every manager")
        return
    print("MAXPF check: our number and Sleeper's differ (check the 1.01 order before publishing):")
    for r in sorted(bad, key=lambda r: r["draft_pick"]):
        print(f"  1.{r['draft_pick']:02d} {r['manager']:<18} ours {r['maxpf']:>8.2f}  sleeper {r['sleeper_maxpf']:>8.2f}  diff {r['sleeper_maxpf'] - r['maxpf']:+.2f}")


def build_schedule(lid, rmeta):
    """Every regular-season matchup Sleeper has, including weeks nobody has scored in yet.
    process_week() skips unplayed weeks, so without this the pre-game matchups would not be in data/."""
    out = {}
    for w in range(1, 19):
        try:
            ms = get(f"/league/{lid}/matchups/{w}")
        except Exception as ex:   # a missing week must never break the pull
            print(f"schedule: week {w} skipped ({ex})")
            continue
        pairs = defaultdict(list)
        for m in ms or []:
            if m.get("matchup_id") is not None:
                pairs[m["matchup_id"]].append(m["roster_id"])
        games = [[rmeta[a]["manager"], rmeta[b]["manager"]] for a, b in (sorted(ids) for ids in pairs.values() if len(ids) == 2)]
        if games:
            out[str(w)] = games
    return out


def dump(name, obj, base=None):
    path = os.path.join(base or OUT, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=2)


ROOT = os.path.normpath(os.path.join(HERE, ".."))


def add_pick_owners(rows, draft_id, rid_name):
    """Adds "orig" (whose pick the slot originally was) to each row, so trade trees can follow a traded pick to its player."""
    try:
        slots = (get(f"/draft/{draft_id}") or {}).get("slot_to_roster_id") or {}
        orig = {}
        for p in get(f"/draft/{draft_id}/picks") or []:
            md = p.get("metadata") or {}
            name = f"{md.get('first_name', '')} {md.get('last_name', '')}".strip().lower()
            rid = slots.get(str(p.get("draft_slot")))
            if rid is not None:
                orig[(p.get("round"), name)] = rid_name.get(int(rid))
        for row in rows:
            who = orig.get((row.get("r"), str(row.get("name", "")).strip().lower()))
            if who:
                row["orig"] = who
    except Exception as ex:
        print(f"  note: draft pick owners not recorded ({ex})")


def pull_draft(lid, rid_name):
    """Record the league's finished draft. draft_meta.json (draft date, type) is refreshed every run. draft.json (one row per
    pick) is written only when it does not exist yet, so a hand-made one (the startup draft, with its auto-pick flags) is never
    overwritten. Problems here are warnings and never fail the run."""
    try:
        done = [d for d in (get(f"/league/{lid}/drafts") or []) if d.get("status") == "complete"]
        if not done:
            return
        d = max(done, key=lambda x: x.get("last_picked") or 0)
        dump("draft_meta.json", se.draft_meta(d))
        if not os.path.exists(os.path.join(OUT, "draft.json")):
            rows = se.draft_records(get(f"/draft/{d['draft_id']}/picks"), rid_name)
            add_pick_owners(rows, d["draft_id"], rid_name)
            if rows:
                dump("draft.json", rows)
                print(f"Draft: wrote draft.json ({len(rows)} picks, {d.get('type')} draft finished {se.draft_meta(d)['completed_at']})")
    except Exception as ex:
        print(f"::warning::draft pull skipped ({ex})")


def playoff_week(src):
    """First playoff week: Sleeper's setting, else data/settings.json, else 15."""
    start = (src.get("settings") or {}).get("playoff_week_start")
    if not start:
        try:
            with open(os.path.join(ROOT, "data", "settings.json"), encoding="utf-8") as f:
                start = json.load(f).get("playoff_start")
        except Exception:
            start = None
    return int(start or 15)


def detect_result(lid, src, weeks, rid_name):
    """Champion, runner-up and final score from Sleeper's winners bracket plus our own week files, or None until decided."""
    start = (src.get("settings") or {}).get("playoff_week_start")
    if not start:
        try:
            start = json.load(open(os.path.join(ROOT, "data", "settings.json"), encoding="utf-8")).get("playoff_start")
        except Exception:
            start = None
    if not start:
        return None
    return se.championship(get(f"/league/{lid}/winners_bracket"), weeks, start, rid_name)


AV_DIR = os.path.join(ROOT, "assets", "avatars")
AV_SIZE = 96


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "manager"


def fetch_avatar(key, size=AV_SIZE):
    """Download one avatar (Sleeper id or full URL), centre-crop square, shrink, return WebP bytes."""
    url = key if key.startswith("http") else f"https://sleepercdn.com/avatars/{key}"
    req = urllib.request.Request(url, headers={"User-Agent": "dynastree-site"})
    with urllib.request.urlopen(req, timeout=60) as r:
        im = Image.open(io.BytesIO(r.read())).convert("RGBA")
    side = min(im.size)
    left, top = (im.width - side) // 2, (im.height - side) // 2
    im = im.crop((left, top, left + side, top + side)).resize((size, size), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=82, method=6)
    return buf.getvalue()


def sync_avatars(rmeta):
    """Write data/managers.json and assets/avatars/<manager>.webp.

    managers.json is the league's permanent roll call, shared by every season:
      * everyone currently in the league is "active": true;
      * someone who is no longer in the league stays in the file as "active": false (their page and links live on);
      * a Sleeper rename is detected by the stable Sleeper user id: the old handle is added to "former_names";
      * hand-added fields (like former_names) are never wiped.
    An image is only re-downloaded when the avatar id changes; managers with no avatar get initials on the site."""
    path = os.path.join(DATA, "managers.json")      # shared across seasons
    old = json.load(open(path)) if os.path.exists(path) else {}
    by_uid = {e["user_id"]: n for n, e in old.items() if e.get("user_id")}
    now = {m["manager"] for m in rmeta.values()}
    out, consumed = {}, set()
    for m in rmeta.values():
        name, key, uid = m["manager"], m.get("team_avatar") or m.get("avatar"), m.get("user_id")
        prev, former = old.get(name), []
        if prev is None and uid and by_uid.get(uid) not in (None, name) and by_uid[uid] not in now:
            former = [by_uid[uid]]                      # same person, new handle
            prev = old[by_uid[uid]]; consumed.add(by_uid[uid])
            print(f"  rename detected: {former[0]} is now {name} (Sleeper user {uid})")
        prev = prev or {}
        rel = f"assets/avatars/{slug(name)}.webp"
        have = os.path.exists(os.path.join(ROOT, rel))
        entry = dict(prev)                              # keeps hand-added fields
        entry.update({"team_name": m.get("team_name"), "avatar_id": key, "avatar": None, "active": True})
        if uid: entry["user_id"] = uid
        fn = sorted(set(prev.get("former_names") or []) | set(former))
        if fn: entry["former_names"] = fn
        if key and prev.get("avatar_id") == key and have:
            entry["avatar"] = rel                                  # unchanged: skip the download
        elif key and Image is not None:
            try:
                os.makedirs(AV_DIR, exist_ok=True)
                with open(os.path.join(ROOT, rel), "wb") as f:
                    f.write(fetch_avatar(key))
                entry["avatar"] = rel
            except Exception as ex:
                print(f"  avatar for {name} failed ({ex}); will retry next run")
                entry["avatar_id"] = prev.get("avatar_id")        # forces a retry
                entry["avatar"] = rel if have else None
        elif key:
            print("  Pillow not installed, so avatars were skipped (pip install pillow)")
        out[name] = entry
    left = []
    for name, e in old.items():                          # nobody is ever deleted: leavers are kept, flagged inactive
        if name in out or name in consumed or re.fullmatch(r"roster \d+", name):
            continue
        out[name] = {**e, "active": False}
        if e.get("active", True): left.append(name)
    if left:
        print(f"  no longer in the league: {', '.join(left)} (their pages stay, marked as alumni)")
    dump("managers.json", out, DATA)
    print(f"Avatars: {sum(1 for e in out.values() if e['avatar'] and e.get('active'))}/{sum(1 for e in out.values() if e.get('active'))} active managers have an image")


def main():
    global PLAYERS, OUT
    ap = argparse.ArgumentParser()
    ap.add_argument("--season")
    ap.add_argument("--force", action="store_true", help="re-pull a season that is marked closed")
    args = ap.parse_args()

    ss.migrate()                                   # one-time move of the old flat data/ into data/2026/ (no-op afterwards)
    reg = ss.load()
    season = args.season or ss.active(reg, persist=True)
    if season and ss.is_closed(reg.get(season)) and not args.force:   # frozen: decided before any network call
        print(f"Season {season} (Volume {reg[season].get('volume')}) is closed, so it is frozen and nothing was pulled.")
        return
    state = get("/state/nfl")
    season = season or str(state["season"])
    entry = reg.setdefault(season, {"volume": len(reg) + 1, "status": "active"})
    OUT = ss.sdir(season)

    # What this season inherits from the one before it: anything that happened in Sleeper AFTER that season's last issue.
    carry = entry.get("carry_from")
    prev = reg.get(carry) if carry else None
    cap = ss.to_ms((prev or {}).get("closed_at"))
    prev_lid = (prev or {}).get("league_id")
    if carry and cap is None:
        print(f"WARNING: season {carry} has no closed_at in data/seasons.json, so nothing can be carried into {season}.")

    league = find_league(season, entry, required=not (carry and prev_lid))
    if league:
        lid = league["league_id"]
        league = get(f"/league/{lid}")             # full record (roster_positions, settings)
        entry["league_id"] = lid
        src_lid, src = lid, league
        print(f"League: {league['name']} ({lid}), season {season}, volume {entry.get('volume')}")
    else:
        lid, src_lid = None, prev_lid
        src = get(f"/league/{src_lid}")
        print(f"Season {season}: Sleeper has not created its league yet. Offseason mode: pulling {carry}'s league "
              f"({src_lid}) for moves made after the cap.")

    users = {u["user_id"]: u for u in get(f"/league/{src_lid}/users")}
    rosters = get(f"/league/{src_lid}/rosters")
    PLAYERS = load_players()

    rmeta = {}
    for r in rosters:
        u = users.get(r.get("owner_id"), {})
        rmeta[r["roster_id"]] = {
            "manager": u.get("display_name", f"roster {r['roster_id']}"),
            "user_id": r.get("owner_id"),
            "team_name": (u.get("metadata") or {}).get("team_name"),
            "avatar": u.get("avatar"),                                   # Sleeper avatar id
            "team_avatar": (u.get("metadata") or {}).get("avatar"),      # custom team avatar URL, if set
            "reserve": set(r.get("reserve") or []),
            "taxi": set(r.get("taxi") or []),
            "roster": r,
        }
        st = r.get("settings") or {}
        if "ppts" in st:   # Sleeper's own season "potential points" (Max PF)
            rmeta[r["roster_id"]]["sleeper_ppts"] = round(st["ppts"] + st.get("ppts_decimal", 0) / 100, 2)

    sync_avatars(rmeta)
    rid_name = {rid: m["manager"] for rid, m in rmeta.items()}
    if league:
        pull_draft(lid, rid_name)

    slots = [x for x in src["roster_positions"] if x != "BN"]
    cur_week = state.get("week", 1)
    in_season = state.get("season_type") == "regular"

    weeks = []
    for w in (range(1, 19) if league else []):
        final = (w < cur_week) or not in_season
        data = process_week(lid, w, rmeta, slots, final)
        if data is None:
            continue
        weeks.append(data)
        dump(f"weeks/week-{w:02d}.json", data)
    played = [x["week"] for x in weeks]
    print(f"Weeks with scores: {played}")

    # Season rollups: only FINAL weeks count (an in-progress week must not show up as a loss)
    final_weeks = [w for w in weeks if w["final"]]
    agg = defaultdict(lambda: defaultdict(float))
    for wk in final_weeks:
        for t in wk["teams"]:
            a = agg[t["roster_id"]]
            a["pf"] += t["points"]
            a["optimal"] += t["optimal"]
            a["bench_points"] += t["bench_points"]
            a["left_on_bench"] += t["left_on_bench"]

    budget = (src.get("settings") or {}).get("waiver_budget", 0)
    info = {rid: {"manager": rmeta[rid]["manager"],
                  "sleeper_maxpf": rmeta[rid].get("sleeper_ppts"),
                  "faab_remaining": budget - (rmeta[rid]["roster"].get("settings") or {}).get("waiver_budget_used", 0)}
            for rid in rmeta}
    rows = build_standings(final_weeks, info, playoff_week(src))
    dump("standings.json", rows)
    check_against_sleeper(rows, final_weeks, state)

    eff = []
    for rid, a in agg.items():
        eff.append({
            "manager": rmeta[rid]["manager"],
            "points": round(a["pf"], 2),
            "optimal": round(a["optimal"], 2),
            "efficiency": round(100 * a["pf"] / a["optimal"], 1) if a["optimal"] else None,
            "left_on_bench": round(a["left_on_bench"], 2),
            "bench_points": round(a["bench_points"], 2),
        })
    eff.sort(key=lambda r: -(r["efficiency"] or 0))
    dump("efficiency.json", eff)

    dump("schedule.json", build_schedule(lid, rmeta) if league else {})
    tx = build_transactions(lid, range(1, (max(played) if played else cur_week) + 1), rmeta) if league else []
    if carry and cap is not None and prev_lid:
        # The fresh pool: everything the previous league logged after its last issue, filed as week 0 of this season.
        carried = build_transactions(prev_lid, range(0, 19), rmeta, after=cap, force_week=0)
        have = {t.get("id") for t in tx if t.get("id")}
        carried = [t for t in carried if t.get("id") not in have]
        print(f"Carried {len(carried)} offseason transaction(s) from {carry} (after {prev.get('closed_at')})")
        tx = carried + tx
    dump("transactions.json", tx)

    dump("league.json", {
        "league_id": lid, "name": src["name"], "season": season, "volume": entry.get("volume"),
        "roster_positions": src["roster_positions"],
        "weeks_with_scores": played,
        "phase": "offseason" if not league else ("regular" if in_season else "post"),
        "carried_from": carry, "carry_after_ms": cap,
        "maxpf_includes_reserve": MAXPF_INCLUDE_RESERVE,
        "maxpf_definition": MAXPF_DEFINITION,
        "waiver_budget": budget,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    # Season close: once Sleeper's bracket has a champion, record it (data/<season>/result.json). When the season-review issue
    # ("season_final": true in data/issues.json) also exists, close the season so the next volume opens on its own.
    result = None
    if league:
        try:
            result = detect_result(lid, src, weeks, rid_name)
        except Exception as ex:
            print(f"::warning::champion check skipped ({ex})")
    if result:
        prev_r = {}
        try:
            prev_r = json.load(open(os.path.join(OUT, "result.json"), encoding="utf-8"))
        except Exception:
            pass
        now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")
        dump("result.json", {"season": season, **result, "decided_at": prev_r.get("decided_at") or now_iso})
        print(f"Champion: {result['champion']} over {result['runner_up']} ({result['final_score'][0]} to {result['final_score'][1]})")
        if not ss.is_closed(entry) and ss.final_issue(season):
            entry["status"] = "closed"
            entry["closed_at"] = now_iso
            print(f"Season {season} closed: the champion is decided and the season-review issue is published. The next pull opens Volume {(entry.get('volume') or 0) + 1}.")
    ss.save(reg)
    print(f"Wrote JSON to {OUT}")


def run():
    """The Action must not go red because there is nothing to pull. Expected situations (no league yet for the new
    season, Sleeper unreachable after retries) end with a warning and exit 0, leaving data/ untouched so the build
    steps still run on what is already there. Real bugs (anything else) still fail the run."""
    try:
        main()
    except NothingToPull as ex:
        notice(str(ex))
    except (urllib.error.URLError, TimeoutError) as ex:
        notice(f"Sleeper did not answer ({ex}). Nothing was changed; the next run will try again.")


if __name__ == "__main__":
    run()
