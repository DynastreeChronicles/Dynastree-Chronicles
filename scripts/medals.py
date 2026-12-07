#!/usr/bin/env python3
"""The medal registry: one place that says which medal means which all-time record.

Medals are TRAVELING. Each all-time record on the History page has exactly one medal, and it sits in the trophy case of whoever
holds the record right now. When a record is broken, the medal leaves the old holder's case and joins the new holder's. (Single-season
trophies are different: they are kept forever. See trophies.py.) A tie never moves a medal: the first manager to reach the mark keeps it
until someone strictly beats it.

Files live in assets/medals/<file>.webp (full size, about 300 px tall) and <file>-sm.webp (220 px tall, what the tiles use).
To show a medal anywhere new, call medals.img(key, root) rather than writing the <img> by hand. Until both files exist, img() falls
back to the old emoji so a missing file never breaks a page.
"""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEDALS = {
    # key:      (file,  label,  fallback emoji,  what it is for,  full (w, h),  small (w, h))
    "best_week": ("best-week", "Best single week", "&#128293;", "Highest score in a single week.", (284, 331), (189, 220)),
    "worst_week": ("worst-week", "Worst week", "&#129398;", "Lowest score in a regular-season week.", (286, 331), (190, 220)),
    "blowout": ("biggest-blowout", "Biggest blowout", "&#128165;", "Largest margin of victory.", (285, 331), (189, 220)),
    "maxpf": ("best-maxpf-season", "Best MAXPF season", "&#128208;", "Most maximum season points scored.", (285, 327), (192, 220)),
    "streak": ("longest-win-streak", "Longest win streak", "&#9889;", "Most consecutive wins.", (287, 327), (193, 220)),
    "faab": ("most-faab-one-player", "Most FAAB on one player", "&#128176;", "Highest amount spent on one player.", (293, 300), (215, 220)),
    "wealth": ("peak-wealth-index", "Peak Wealth Index", "&#128200;", "Highest market evaluation achieved: the top weekly Wealth Index total.", (291, 301), (213, 220)),
    "photo": ("photo-finish", "Photo Finish", "&#127937;", "Smallest margin of victory.", (291, 300), (213, 220)),
    "fleece": ("fleece-god", "The Fleece God", "&#128260;", "Largest single-trade FantasyCalc net value gain ever recorded.", (305, 300), (224, 220)),
    "oma": ("one-man-army", "One-Man Army", "&#127944;", "Largest single-player score in a week, starter or bench.", (304, 300), (223, 220)),
}
# Page order: two rows of five. Row 1 = scores and streaks, row 2 = money, margins and trades.
ORDER = ("best_week", "worst_week", "blowout", "maxpf", "streak", "faab", "wealth", "photo", "fleece", "oma")


def label(key):
    return MEDALS[key][1]


def rule(key):
    return MEDALS[key][3]


def src(key, root, small=False):
    return f"{root}assets/medals/{MEDALS[key][0]}{'-sm' if small else ''}.webp"


def has_art(key):
    f = MEDALS[key][0]
    return all(os.path.exists(os.path.join(ROOT, "assets", "medals", f + sfx + ".webp")) for sfx in ("", "-sm"))


def img(key, root, cls="", small=True, alt=None, lazy=True):
    """The <img> tag for one medal (the emoji if its art is missing). root is the relative path back to the site root."""
    f, lab, ico, _, full, sm = MEDALS[key]
    if not has_art(key):
        return f'<i aria-hidden="true" class="{cls}">{ico}</i>'
    w, h = sm if small else full
    c = f' class="{cls}"' if cls else ""
    lz = ' loading="lazy"' if lazy else ""
    a = f"{lab} medal" if alt is None else alt
    return f'<img{c} src="{src(key, root, small)}" alt="{a}" width="{w}" height="{h}"{lz}>'
