#!/usr/bin/env python3
"""Sunday 29 November 2026 — The World in One Day.

A deterministic program that draws one 1024x1024 front page summing up
29 November 2026 world news. No network, no randomness, no clock: the same
bytes come out on every run. draw.py builds entry.png (Pillow, on our
machine); main.py (stdlib only) copies it to /output.

Every story on the page happened, or was first reported, on 29 Nov 2026 UTC,
or is scheduled for that day and worded as such (polls, meetings, races,
kickoffs — never presented as results). Sources and times are in
src/fact_ledger.md. The big 28 Nov stories sit only in the DATE CHECK box.

Layout follows the measured recipe: giant date glyph, 3 large hero scenes
with red stat banners, picture cards, numbered-pin world map, numbers strip,
region chips, DAY IN UTC strip, DATE CHECK exclusion list. All pictures are
flat-vector scenes drawn in code from fixed coordinates, one light source
(upper left) throughout.
"""
import math
import os
from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
BASE = os.path.dirname(os.path.abspath(__file__))

PAPER = (246, 241, 229)
INK = (25, 23, 19)
RED = (163, 33, 38)
NAVY = (29, 47, 77)
GOLD = (185, 138, 30)
GREY = (90, 86, 78)
LIGHT = (233, 226, 208)
RULE = (180, 170, 148)

# ---------------------------------------------------------------- fonts
def F(name, size):
    return ImageFont.truetype(os.path.join(BASE, "fonts", name), size)

SERIF_B = "DejaVuSerif-Bold.ttf"
SERIF = "DejaVuSerif.ttf"
SANS_B = "DejaVuSans-Bold.ttf"
SANS = "DejaVuSans.ttf"

# ---------------------------------------------------------------- helpers
def wrap(text, font, max_w, draw):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def grad(d, box, top, bottom):
    x0, y0, x1, y1 = box
    n = max(1, y1 - y0)
    for i in range(n):
        t = i / n
        c = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
        d.line([(x0, y0 + i), (x1, y0 + i)], fill=c)

def lit(c, k=28):
    return tuple(min(255, v + k) for v in c)

def shade(c, k=34):
    return tuple(max(0, v - k) for v in c)

def sun(d, cx, cy, r, col=(250, 200, 80)):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)

def tag_chip(d, x, y, tag, font):
    cols = {"CONFIRMED": (31, 110, 46), "REPORTED": (90, 86, 78),
            "CLAIM": (163, 33, 38), "OFFICIAL": (29, 47, 77),
            "SCHEDULED": (29, 47, 77)}
    c = cols.get(tag, (90, 86, 78))
    tw = d.textlength(tag, font=font)
    d.rounded_rectangle([x, y, x + tw + 10, y + 13], radius=2, fill=c)
    d.text((x + 5, y + 2), tag, font=font, fill=(255, 255, 255))
    return tw + 10

# ---------------------------------------------------------------- data
# tag letters for the index: C CONFIRMED, R REPORTED, S SCHEDULED
HEROES = [
    dict(n=1, place="MADRID  \u2022  ELECTION", scene="ballot", reg="EUROPE",
         banner="350 SEATS \u00b7 176 TO WIN",
         head="Spain votes in snap election",
         deck="Polls 08:00\u201319:00 UTC; 38.6m voters. Final polls put the "
              "PP first, PSOE close behind.",
         tag="SCHEDULED"),
    dict(n=2, place="ANCHORAGE  \u2022  SUMMIT", scene="summit", reg="WORLD",
         banner="20:30 UTC \u00b7 UKRAINE ON THE TABLE",
         head="Trump meets Putin in Anchorage",
         deck="Second summit since August; a ceasefire is the aim. "
              "Ukraine is not in the room.",
         tag="SCHEDULED"),
    dict(n=3, place="LUSAIL  \u2022  FORMULA 1", scene="racecar", reg="MIDDLE EAST",
         banner="RACE 16:00 UTC \u00b7 RUSSELL ON POLE",
         head="Russell on pole in Qatar",
         deck="Mercedes 1:21.695, +0.128s over Antonelli. Norris third, "
              "Piastri fourth.",
         tag="SCHEDULED"),
]

CARDS = [
    dict(n=4, place="BOLOGNA", scene="tennis", reg="EUROPE",
         head="Italy v Spain in Davis Cup final",
         sub="Spain beat GB 2\u20130; final 14:00", tag="SCHEDULED"),
    dict(n=5, place="VIENNA", scene="oil", reg="WORLD",
         head="OPEC+ meets to set 2027 quotas",
         sub="Output likely unchanged in Q1", tag="SCHEDULED"),
    dict(n=6, place="JERUSALEM", scene="talks", reg="MIDDLE EAST",
         head="Netanyahu offers Eisenkot first turn",
         sub="Unity talks due Sunday", tag="REPORTED"),
    dict(n=7, place="TUSCALOOSA", scene="stadium", reg="N. AMERICA",
         head="Iron Bowl kicks off 00:30 UTC",
         sub="Alabama v Auburn; CFP at stake", tag="SCHEDULED"),
    dict(n=8, place="EUGENE", scene="helmet", reg="N. AMERICA",
         head="Washington at No. 12 Oregon",
         sub="119th meeting; 00:30 UTC", tag="SCHEDULED"),
    dict(n=9, place="TUCSON", scene="scoreboard", reg="N. AMERICA",
         head="100th Territorial Cup kicks off",
         sub="No. 16 Arizona hosts Arizona St", tag="SCHEDULED"),
    dict(n=10, place="COLUMBIA", scene="field", reg="N. AMERICA",
         head="Oklahoma\u2013Missouri tied 31\u201331 in Q4",
         sub="Missouri led 17\u20130; final pending", tag="REPORTED"),
]

INDEX = [
    (1, "EUROPE", "Spain votes: 350 seats, 176 to win", "S"),
    (2, "WORLD", "Trump\u2013Putin meet 20:30 UTC", "S"),
    (3, "MID EAST", "Russell on pole; Qatar GP 16:00", "S"),
    (4, "EUROPE", "Davis Cup final: Italy v Spain", "S"),
    (5, "WORLD", "OPEC+ sets 2027 quotas in Vienna", "S"),
    (6, "MID EAST", "Netanyahu\u2013Eisenkot talks due", "R"),
    (7, "N. AMERICA", "Iron Bowl: Alabama v Auburn", "S"),
    (8, "N. AMERICA", "Washington at No. 12 Oregon", "S"),
    (9, "N. AMERICA", "100th Territorial Cup in Tucson", "S"),
    (10, "N. AMERICA", "Oklahoma\u2013Missouri 31\u201331 Q4", "R"),
]

NUMBERS = [
    ("350", "CONGRESS SEATS AT STAKE"),
    ("176", "SEATS FOR A MAJORITY"),
    ("38.6M", "SPANISH VOTERS"),
    ("1:21.695", "RUSSELL POLE, QATAR"),
    ("20:30 UTC", "TRUMP\u2013PUTIN MEET"),
]

REGION_COL = {"N. AMERICA": (29, 47, 77), "EUROPE": (90, 60, 110),
              "MIDDLE EAST": (150, 100, 10), "WORLD": (90, 86, 78)}

def region_counts():
    regs = [h["reg"] for h in HEROES] + [c["reg"] for c in CARDS]
    return [(r, regs.count(r), REGION_COL[r]) for r in REGION_COL if regs.count(r)]

N_STORIES = len(HEROES) + len(CARDS)

LEFT_OUT = [
    "Taiwan elections + nuclear vote \u2014 Sat 28 Nov",
    "Victoria election, Australia \u2014 Sat 28 Nov",
    "Myanmar airstrikes, 60+ in 3 days \u2014 Sat 28 Nov",
    "Kunar school blast, 10 dead \u2014 Sat 28 Nov",
    "California M5.0 quake \u2014 Sat 28 Nov 17:30 UTC",
    "Falklands tribunal 18\u20133 \u2014 Sat 28 Nov",
    "Riyadh / Houthi missiles \u2014 Sat 28 Nov",
    "Hormuz tankers hit mines \u2014 Fri 27\u2013Sat 28 Nov",
    "Gaza: al-Hayya son survives strike \u2014 Fri 27 Nov",
    "Macy's 100th parade do-over \u2014 Sat 28 Nov",
    "Black Friday $9.7bn online \u2014 Fri 27 Nov",
    "NBA Cup results \u2014 Fri 27 Nov",
]

UTC_ITEMS = ("00:30 Iron Bowl kicks off  \u2022  02:00 Territorial Cup  \u2022  "
             "08:00 Spain polls open  \u2022  14:00 Davis Cup final  \u2022  "
             "16:00 Qatar GP  \u2022  19:00 Spain polls close  \u2022  "
             "20:30 Trump\u2013Putin meet")

# ---------------------------------------------------------------- scenes
# Flat-vector painters. One light source for every scene: upper left. Lit faces
# use the base colour + LIFT, shaded faces the base colour - DROP. Nothing
# random, nothing from the clock.
def scene_ballot(d, x, y, w, h):
    grad(d, (x, y, x + w, y + h), (214, 206, 188), (246, 241, 229))
    # ballot paper going in first, then the box below it
    px0 = x + w // 2 - 26
    d.polygon([(px0, y + 26), (px0 + 52, y + 24), (px0 + 52, y + 62), (px0, y + 62)],
              fill=(255, 255, 255), outline=(120, 116, 108))
    d.line([(px0 + 8, y + 36), (px0 + 44, y + 35)], fill=(90, 86, 78), width=2)
    d.line([(px0 + 8, y + 44), (px0 + 44, y + 43)], fill=(90, 86, 78), width=2)
    d.line([(px0 + 12, y + 52), (px0 + 20, y + 58), (px0 + 36, y + 44)],
           fill=(200, 30, 36), width=3)
    # ballot box, Spanish red-yellow band, compact so it reads as a box
    bx0, bx1, by = x + w // 2 - 72, x + w // 2 + 72, y + h - 8
    box = (40, 44, 60)
    d.rectangle([bx0, by - 34, bx1, by], fill=box)
    d.rectangle([bx0, by - 34, bx0 + 6, by], fill=lit(box, 40))
    d.rectangle([bx1 - 6, by - 34, bx1, by], fill=shade(box))
    d.rectangle([bx0, by - 34, bx1, by - 26], fill=(200, 30, 36))
    d.rectangle([bx0, by - 26, bx1, by - 20], fill=(250, 200, 40))
    d.rectangle([bx0, by - 20, bx1, by - 14], fill=(200, 30, 36))
    d.rectangle([bx0 - 6, by - 38, bx1 + 6, by - 34], fill=lit(box, 20))
    d.rectangle([x + w // 2 - 30, by - 38, x + w // 2 + 30, by - 34], fill=INK)


def scene_summit(d, x, y, w, h):
    grad(d, (x, y, x + w, y + h), (90, 130, 180), (210, 220, 230))
    # Alaskan peaks, snow-lit from the left
    d.polygon([(x, y + h), (x + 90, y + 18), (x + 170, y + h)], fill=(120, 140, 170))
    d.polygon([(x + 90, y + 18), (x + 130, y + 52), (x + 90, y + 52)],
              fill=(245, 248, 250))
    d.polygon([(x + 110, y + h), (x + 210, y + 8), (x + 300, y + h)],
              fill=(90, 110, 145))
    d.polygon([(x + 210, y + 8), (x + 244, y + 44), (x + 210, y + 44)],
              fill=(245, 248, 250))
    d.rectangle([x, y + h - 16, x + w, y + h], fill=(60, 80, 100))
    # two flags on the ridge: a proper US stars-and-stripes (7 red/white
    # stripes + blue canton with stars) and the Russian white-blue-red
    # tricolour — never a two-colour bicolour
    fx = x + 40
    d.line([(fx, y + h - 16), (fx, y + h - 62)], fill=(40, 40, 40), width=2)
    for j in range(7):
        c = (200, 30, 36) if j % 2 == 0 else (255, 255, 255)
        d.rectangle([fx + 1, y + h - 62 + j * 3, fx + 42, y + h - 59 + j * 3], fill=c)
    d.rectangle([fx + 1, y + h - 62, fx + 19, y + h - 50], fill=(30, 60, 160))
    for sx in (fx + 5, fx + 11, fx + 15):
        for sy in (y + h - 60, y + h - 55):
            d.ellipse([sx, sy, sx + 2, sy + 2], fill=(255, 255, 255))
    fx = x + w - 76
    d.line([(fx, y + h - 16), (fx, y + h - 62)], fill=(40, 40, 40), width=2)
    for j, c in enumerate([(255, 255, 255), (30, 60, 160), (200, 30, 36)]):
        d.rectangle([fx + 1, y + h - 62 + j * 7, fx + 42, y + h - 55 + j * 7], fill=c)


def scene_racecar(d, x, y, w, h):
    grad(d, (x, y, x + w, y + h), (30, 30, 36), (90, 20, 26))
    # floodlit straight at dusk
    for lx in (x + 50, x + 160, x + 270):
        d.polygon([(lx - 4, y), (lx + 4, y), (lx + 22, y + h), (lx - 22, y + h)],
                  fill=(70, 60, 80))
    d.rectangle([x, y + h - 22, x + w, y + h], fill=(40, 40, 44))
    for i in range(12):
        d.line([(x + i * 28, y + h - 10), (x + i * 28 + 14, y + h - 10)],
               fill=(220, 220, 220), width=2)
    # F1 car, silver-black Mercedes, nose left — low, long, big wheels
    car = (190, 195, 200)
    d.polygon([(x + 30, y + 58), (x + 110, y + 52), (x + 200, y + 54),
               (x + 262, y + 60), (x + 278, y + 68), (x + 30, y + 70)], fill=car)
    d.polygon([(x + 30, y + 58), (x + 110, y + 52), (x + 110, y + 70), (x + 30, y + 70)],
              fill=lit(car, 40))
    d.polygon([(x + 150, y + 52), (x + 196, y + 54), (x + 196, y + 46),
               (x + 162, y + 44)], fill=(20, 160, 140))
    d.ellipse([x + 178, y + 36, x + 198, y + 52], fill=(30, 30, 34))
    d.rectangle([x + 252, y + 50, x + 284, y + 70], fill=(20, 20, 24))
    d.rectangle([x + 252, y + 50, x + 284, y + 56], fill=lit(car, 30))
    d.line([(x + 30, y + 64), (x + 278, y + 64)], fill=(20, 160, 140), width=2)
    for wx in (x + 82, x + 228):
        d.ellipse([wx - 16, y + 64, wx + 16, y + 92], fill=(12, 12, 14))
        d.ellipse([wx - 7, y + 72, wx + 7, y + 84], fill=(120, 120, 126))
    # checkered flag
    for i in range(4):
        for j in range(3):
            c = (255, 255, 255) if (i + j) % 2 == 0 else (20, 20, 20)
            d.rectangle([x + w - 52 + i * 9, y + 30 + j * 9,
                         x + w - 43 + i * 9, y + 39 + j * 9], fill=c)


def scene_tennis(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(40, 110, 70))
    d.rectangle([x + 8, y + 6, x + w - 8, y + h - 6], fill=(50, 130, 84))
    d.rectangle([x + 8, y + 6, x + w - 8, y + h - 6], outline=(255, 255, 255), width=2)
    d.line([(x + w // 2, y + 6), (x + w // 2, y + h - 6)], fill=(255, 255, 255), width=2)
    # net
    d.rectangle([x + 8, y + h // 2 - 4, x + w - 8, y + h // 2 + 4], fill=(30, 30, 34))
    d.line([(x + 8, y + h // 2 - 4), (x + w - 8, y + h // 2 - 4)], fill=(255, 255, 255), width=1)
    # ball mid-flight + one racket
    d.ellipse([x + w // 2 - 8, y + 12, x + w // 2 + 8, y + 28], fill=(210, 230, 60))
    d.arc([x + w // 2 - 8, y + 12, x + w // 2 + 8, y + 28], 300, 60, fill=(255, 255, 255), width=1)
    rx = x + w - 40
    d.ellipse([rx, y + h - 22, rx + 14, y + h - 8], fill=(200, 160, 90),
              outline=(90, 60, 20))
    d.line([(rx + 7, y + h - 8), (rx + 7, y + h - 2)], fill=(120, 80, 40), width=2)
    d.text((x + w - 70, y + 6), "ITA v ESP", font=F(SANS_B, 11), fill=(255, 255, 255))


def scene_oil(d, x, y, w, h):
    grad(d, (x, y, x + w, y + h), (250, 190, 90), (200, 120, 40))
    # pumpjack silhouette, lighter brown against the orange sky; slats break
    # the slab so it reads as machinery, not a solid block
    jack = (96, 72, 48)
    d.polygon([(x + 30, y + h - 8), (x + 70, y + 6), (x + 150, y + 6),
               (x + 120, y + h - 8)], fill=jack)
    d.rectangle([x + 66, y + 6, x + 74, y + h - 8], fill=jack)
    d.line([(x + 70, y + 6), (x + 150, y + 14)], fill=jack, width=4)
    d.line([(x + 150, y + 14), (x + 150, y + 34)], fill=jack, width=3)
    for yy in (y + 16, y + 26, y + 36):
        d.line([(x + 44, yy), (x + 128, yy)], fill=(140, 110, 70), width=1)
    # barrels
    for i, bx in enumerate((x + 8, x + 34)):
        d.rectangle([bx, y + h - 24, bx + 20, y + h - 6], fill=(40, 60, 90))
        d.rectangle([bx, y + h - 24, bx + 4, y + h - 6], fill=lit((40, 60, 90), 40))
    d.rectangle([x + w - 46, y + h - 30, x + w - 10, y + h - 6], fill=(40, 60, 90))


def scene_talks(d, x, y, w, h):
    grad(d, (x, y, x + w, y + h), (200, 190, 170), (150, 140, 125))
    # meeting table, two chairs, documents
    d.rectangle([x + 20, y + h - 22, x + w - 20, y + h - 10], fill=(90, 60, 35))
    d.rectangle([x + 20, y + h - 22, x + w - 20, y + h - 18], fill=lit((90, 60, 35), 40))
    for cx in (x + 30, x + w - 44):
        d.rectangle([cx, y + h - 46, cx + 14, y + h - 22], fill=(60, 60, 70))
        d.ellipse([cx + 2, y + h - 58, cx + 12, y + h - 48], fill=(220, 190, 160))
    d.rectangle([x + w // 2 - 30, y + h - 34, x + w // 2 - 4, y + h - 24],
                fill=(255, 255, 255))
    d.rectangle([x + w // 2 + 4, y + h - 34, x + w // 2 + 30, y + h - 24],
                fill=(255, 255, 255))
    d.line([(x + w // 2 - 26, y + h - 30), (x + w // 2 - 8, y + h - 30)],
           fill=(90, 86, 78), width=1)
    # window + flag; label sits top-right, clear of the number badge
    d.rectangle([x + w // 2 - 40, y + 8, x + w // 2 + 40, y + 34], fill=(170, 205, 230),
                outline=(255, 255, 255), width=2)
    d.line([(x + w // 2, y + 8), (x + w // 2, y + 34)], fill=(255, 255, 255), width=1)
    d.text((x + w - 58, y + 6), "TALKS", font=F(SANS_B, 11), fill=(60, 56, 48))


def scene_stadium(d, x, y, w, h):
    grad(d, (x, y, x + w, y + h), (20, 30, 60), (60, 90, 130))
    # floodlights
    for lx in (x + 24, x + w - 24):
        d.line([(lx, y + 4), (lx, y + 22)], fill=(200, 200, 200), width=2)
        d.ellipse([lx - 10, y + 2, lx + 10, y + 12], fill=(255, 240, 180))
    # bowl
    d.polygon([(x + 10, y + 26), (x + w - 10, y + 26), (x + w - 30, y + h - 8),
               (x + 30, y + h - 8)], fill=(30, 50, 80))
    for r in range(3):
        yy = y + 34 + r * 8
        d.line([(x + 16 + r * 6, yy), (x + w - 16 - r * 6, yy)], fill=(90, 120, 160), width=1)
    # field + yard lines
    d.rectangle([x + 34, y + h - 16, x + w - 34, y + h - 8], fill=(40, 130, 60))
    for i in range(1, 6):
        xx = x + 34 + i * (w - 68) // 6
        d.line([(xx, y + h - 16), (xx, y + h - 8)], fill=(255, 255, 255), width=1)
    d.text((x + w // 2 - 22, y + 30), "IRON BOWL", font=F(SANS_B, 11),
           fill=(255, 255, 255))


def scene_helmet(d, x, y, w, h):
    grad(d, (x, y, x + w, y + h), (30, 60, 40), (90, 140, 90))
    # football helmet, green with yellow wing hint
    d.pieslice([x + 40, y + 6, x + 150, y + h - 6], 180, 360, fill=(20, 90, 50))
    d.pieslice([x + 96, y + 6, x + 150, y + h - 6], 270, 360, fill=shade((20, 90, 50), 26))
    d.rectangle([x + 40, y + h // 2, x + 150, y + h // 2 + 6], fill=(20, 90, 50))
    # facemask
    d.line([(x + 148, y + 14), (x + 178, y + 20), (x + 178, y + h - 10)],
           fill=(200, 200, 200), width=3)
    d.line([(x + 148, y + 30), (x + 178, y + 34)], fill=(200, 200, 200), width=2)
    # wing stripe + centre stripe so the dome reads as a helmet, not a blob
    d.polygon([(x + 86, y + 8), (x + 100, y + 8), (x + 96, y + h // 2),
               (x + 82, y + h // 2)], fill=(240, 200, 40))
    d.rectangle([x + 92, y + 6, x + 98, y + h // 2], fill=(255, 255, 255))
    d.ellipse([x + 14, y + h - 14, x + 34, y + h - 2], fill=(140, 90, 40))
    d.text((x + w - 58, y + 4), "OREGON", font=F(SANS_B, 10), fill=(255, 255, 255))


def scene_scoreboard(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(20, 22, 30))
    d.rectangle([x + 10, y + 8, x + w - 10, y + h - 8], fill=(10, 14, 22),
                outline=(120, 120, 130))
    d.text((x + 28, y + 12), "100TH", font=F(SANS_B, 12), fill=(255, 200, 60))
    d.text((x + w - 52, y + 12), "CUP", font=F(SANS_B, 12), fill=(255, 255, 255))
    # ARZ vs ASU, 0-0 before kickoff
    d.text((x + 16, y + 30), "ARZ", font=F(SANS_B, 13), fill=(200, 40, 44))
    d.text((x + w - 34, y + 30), "0", font=F(SANS_B, 13), fill=(255, 255, 255))
    d.text((x + 16, y + h - 26), "ASU", font=F(SANS_B, 13), fill=(150, 100, 30))
    d.text((x + w - 34, y + h - 26), "0", font=F(SANS_B, 13), fill=(255, 255, 255))
    d.line([(x + 10, y + h // 2), (x + w - 10, y + h // 2)], fill=(60, 60, 70), width=1)


def scene_field(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=(40, 130, 60))
    d.rectangle([x, y, x + w, y + 10], fill=(30, 100, 48))
    for i in range(6):
        xx = x + 16 + i * (w - 32) // 5
        d.line([(xx, y + 10), (xx, y + h)], fill=(255, 255, 255), width=2)
    # ball on the 50
    d.ellipse([x + w // 2 - 16, y + h // 2 - 8, x + w // 2 + 16, y + h // 2 + 8],
              fill=(140, 90, 40))
    d.line([(x + w // 2 - 10, y + h // 2), (x + w // 2 + 10, y + h // 2)],
           fill=(255, 255, 255), width=2)
    d.line([(x + w // 2 - 4, y + h // 2 - 5), (x + w // 2 - 4, y + h // 2 + 5)],
           fill=(255, 255, 255), width=1)
    d.line([(x + w // 2 + 4, y + h // 2 - 5), (x + w // 2 + 4, y + h // 2 + 5)],
           fill=(255, 255, 255), width=1)
    d.text((x + w - 58, y + 12), "31\u201331", font=F(SANS_B, 13), fill=(255, 255, 255))


def blit(img, name, x, y, w, h):
    tile = Image.new("RGB", (w, h), PAPER)
    td = ImageDraw.Draw(tile)
    SCENES[name](td, 0, 0, w, h)
    img.paste(tile, (x, y))

SCENES = {"ballot": scene_ballot, "summit": scene_summit, "racecar": scene_racecar,
          "tennis": scene_tennis, "oil": scene_oil, "talks": scene_talks,
          "stadium": scene_stadium, "helmet": scene_helmet,
          "scoreboard": scene_scoreboard, "field": scene_field}

# ---------------------------------------------------------------- map
# story number -> (lon, lat) of the real place
PINS = {1: (-3.70, 40.42),    # Madrid
        2: (-149.90, 61.22),  # Anchorage
        3: (51.45, 25.42),    # Lusail, Qatar
        4: (11.34, 44.49),    # Bologna
        5: (16.37, 48.21),    # Vienna
        6: (35.21, 31.77),    # Jerusalem
        7: (-87.53, 33.21),   # Tuscaloosa
        8: (-123.09, 44.05),  # Eugene
        9: (-110.97, 32.22),  # Tucson
        10: (-92.33, 38.95)}  # Columbia, Missouri
PIN_OFF = {1: (-18, -12), 2: (12, 4), 3: (10, -6), 4: (20, -16), 5: (-15, -10),
           6: (-16, -6), 7: (18, -14), 8: (16, -14), 9: (18, -6), 10: (20, 14)}

# Obenk's colour-coded world map (his screenshot, cropped to lon -180..180,
# lat ~80N..57S). Pins use a lat/lon fit on 17 grounded cities
# (equirectangular, rms ~6 px on the 1113 px source) plus an inverse-distance
# residual correction. Fit constants carried over from the 27 Nov build,
# which measured them against this same map file.
MAP_FIT = dict(ax=3.0279813817141754, bx=539.6389747783718,
               ay=-3.1622554035875488, by=281.575468661099, x0=0, y0=25)
MAP_REF = [  # (lat, lon, true source x, true source y)
    (51.51, -0.13, 528.7, 113.8), (30.04, 31.24, 646.7, 189.8),
    (35.68, 139.69, 957.2, 164.8), (-33.87, 151.21, 996.1, 384.1),
    (40.71, -74.0, 318.3, 162.6), (-22.91, -43.17, 405.1, 344.1),
    (-33.92, 18.42, 596.6, 394.1), (1.35, 103.82, 857.0, 271.4),
    (19.08, 72.88, 770.2, 221.4), (-55.98, -67.27, 339.5, 462.3),
    (-41.29, 174.78, 1062.9, 417.4), (61.22, -149.9, 80.1, 89.9),
    (29.3, 47.9, 690.1, 198.1), (13.75, 100.5, 850.3, 245.9),
    (38.9, -77.0, 307.2, 169.3), (27.7, 85.3, 804.7, 203.1),
    (39.0, 1.4, 546.5, 168.2)]
MAP_LEGEND = [("AMERICAS", (169, 194, 228)), ("EUROPE", (196, 181, 222)),
              ("AFRICA", (245, 190, 150)), ("ASIA + MID-EAST", (241, 234, 163)),
              ("SE ASIA + OCEANIA", (183, 221, 186))]

def map_px(lat, lon):
    f = MAP_FIT
    x = f["ax"] * lon + f["bx"]
    y = f["ay"] * lat + f["by"]
    wsum = dx = dy = 0.0
    for rla, rlo, rx, ry in MAP_REF:
        ex = rx - (f["ax"] * rlo + f["bx"])
        ey = ry - (f["ay"] * rla + f["by"])
        dist2 = (rla - lat) ** 2 + (rlo - lon) ** 2
        if dist2 < 1e-6:
            return rx - f["x0"], ry - f["y0"]
        wt = 1.0 / dist2
        wsum += wt; dx += wt * ex; dy += wt * ey
    return x + dx / wsum - f["x0"], y + dy / wsum - f["y0"]

def draw_map(img, d, x, y, w, h):
    base = Image.open(os.path.join(BASE, "map.png")).convert("RGB")
    s = w / base.width
    mh = round(base.height * s)
    d.rectangle([x, y, x + w, y + h], fill=(183, 224, 246))
    img.paste(base.resize((w, mh), Image.LANCZOS), (x, y))
    fk = F(SANS_B, 9)
    kx, ky = x + 6, y + mh + 6
    for name, col in MAP_LEGEND:
        tw = d.textlength(name, font=fk)
        if kx + 14 + tw > x + w - 4:
            kx, ky = x + 6, ky + 15
        d.rectangle([kx, ky + 1, kx + 10, ky + 10], fill=col, outline=(90, 86, 78))
        d.text((kx + 14, ky), name, font=fk, fill=INK)
        kx += 14 + tw + 12
    fnum = F(SANS_B, 10)
    for n, (lon, lat) in PINS.items():
        sx, sy = map_px(lat, lon)
        px, py = x + sx * s, y + sy * s
        ox, oy = PIN_OFF.get(n, (0, 0))
        bx, by = px + ox, py + oy
        d.line([px, py, bx, by], fill=INK, width=1)
        d.ellipse([px - 2, py - 2, px + 2, py + 2], fill=INK)
        d.ellipse([bx - 8, by - 8, bx + 8, by + 8], fill=RED,
                  outline=(255, 255, 255), width=1)
        t = str(n)
        tw = d.textlength(t, font=fnum)
        d.text((bx - tw / 2, by - 5), t, font=fnum, fill=(255, 255, 255))

# ---------------------------------------------------------------- page
def build():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, H - 1], outline=NAVY, width=3)

    # ---- top strap
    d.rectangle([3, 3, W - 4, 27], fill=RED)
    fstrap = F(SANS_B, 13)
    d.text((14, 8), "THE WORLD IN ONE DAY", font=fstrap, fill=(255, 255, 255))
    nreg = len(region_counts())
    mid = "%d STORIES  \u2022  %d REGIONS  \u2022  EVERY ONE DATED 29 NOV (UTC)" % (N_STORIES, nreg)
    mw = d.textlength(mid, font=fstrap)
    d.text(((W - mw) / 2, 8), mid, font=fstrap, fill=(255, 225, 150))
    d.text((W - 168, 8), "SUNDAY 29 NOV 2026", font=fstrap, fill=(255, 255, 255))
    y = 35

    # ---- masthead: full-width date glyph
    size = 72
    while size > 58:
        fdate = F(SERIF_B, size)
        if d.textlength("Sunday 29 November 2026", font=fdate) <= 990:
            break
        size -= 2
    fdate = F(SERIF_B, size)
    tw = d.textlength("Sunday 29 November 2026", font=fdate)
    d.text(((W - tw) / 2, y), "Sunday 29 November 2026", font=fdate, fill=INK)
    y += size + 4
    fdeck = F(SERIF, 16)
    deck = ("Spain votes, Trump meets Putin, Russell on pole in Qatar \u2014 "
            "the day ahead, as it stands in UTC")
    tw = d.textlength(deck, font=fdeck)
    if tw > W - 32:
        raise ValueError("deck too long")
    d.text(((W - tw) / 2, y), deck, font=fdeck, fill=(60, 56, 48))
    y += 22
    d.line([16, y, W - 16, y], fill=RED, width=2)
    y += 6

    # ---- DAY IN UTC strip
    futcb = F(SANS_B, 11)
    label = "THE DAY IN UTC  \u2022  "
    lw = d.textlength(label, font=futcb)
    rest = UTC_ITEMS
    usz = 11
    while usz > 8:
        futc = F(SANS, usz)
        if lw + d.textlength(rest, font=futc) <= 990:
            break
        usz -= 1
    futc = F(SANS, usz)
    total = lw + d.textlength(rest, font=futc)
    x0 = int((W - total) / 2)
    d.text((x0, y), label, font=futcb, fill=RED)
    d.text((x0 + lw, y), rest, font=futc, fill=INK)
    y += 18
    d.line([16, y, W - 16, y], fill=RULE, width=1)
    y += 5

    # ---- numbers strip
    fnum = F(SERIF_B, 25)
    flab = F(SANS_B, 9)
    cw = (W - 32) / len(NUMBERS)
    for i, (num, lab) in enumerate(NUMBERS):
        cx = 16 + i * cw
        nw = d.textlength(num, font=fnum)
        d.text((cx + (cw - nw) / 2, y), num, font=fnum, fill=RED)
        lw2 = d.textlength(lab, font=flab)
        d.text((cx + (cw - lw2) / 2, y + 29), lab, font=flab, fill=GREY)
        if i:
            d.line([cx, y + 2, cx, y + 42], fill=RULE, width=1)
    y += 44
    d.line([16, y, W - 16, y], fill=RULE, width=1)
    y += 5

    # ---- region chips
    fchip = F(SANS_B, 11)
    chips = []
    for name, cnt, col in region_counts():
        t = "%s %d" % (name, cnt)
        chips.append((t, col, d.textlength(t, font=fchip) + 16))
    tot = sum(w for _, _, w in chips) + 6 * (len(chips) - 1)
    cx = int((W - tot) / 2)
    for t, col, w in chips:
        d.rounded_rectangle([cx, y, cx + w, y + 18], radius=3, fill=col)
        d.text((cx + 8, y + 3), t, font=fchip, fill=(255, 255, 255))
        cx += w + 6
    y += 24

    # ---- heroes: 3 columns, stat banner + pictorial scene + headline + deck
    hero_y = y
    col_w, gap = 324, 10
    x0 = int((W - (3 * col_w + 2 * gap)) / 2)
    fkick = F(SANS_B, 11)
    fhead = F(SERIF_B, 22)
    fdeck2 = F(SANS, 12)
    ftag = F(SANS_B, 8)
    fban = F(SANS_B, 12)
    scene_h = 100
    for i, hro in enumerate(HEROES):
        hx = x0 + i * (col_w + gap)
        blit(img, hro["scene"], hx, hero_y, col_w, scene_h)
        # red stat banner across the top of the scene
        d.rectangle([hx, hero_y, hx + col_w, hero_y + 22], fill=RED)
        bw = d.textlength(hro["banner"], font=fban)
        if bw > col_w - 8:
            raise ValueError("hero banner too long: %r" % hro["banner"])
        d.text((hx + (col_w - bw) / 2, hero_y + 5), hro["banner"], font=fban,
               fill=(255, 255, 255))
        # numbered badge on the scene, below the banner
        d.ellipse([hx + 5, hero_y + 27, hx + 27, hero_y + 49], fill=RED,
                  outline=(255, 255, 255), width=1)
        t = str(hro["n"])
        tw2 = d.textlength(t, font=F(SANS_B, 12))
        d.text((hx + 16 - tw2 / 2, hero_y + 32), t, font=F(SANS_B, 12),
               fill=(255, 255, 255))
        ky = hero_y + scene_h + 6
        d.text((hx, ky), hro["place"], font=fkick, fill=RED)
        tag_chip(d, hx + col_w - 78, ky, hro["tag"], ftag)
        hy = ky + 17
        if len(wrap(hro["head"], fhead, col_w, d)) > 2:
            raise ValueError("hero head too long: %r" % hro["head"])
        for ln in wrap(hro["head"], fhead, col_w, d)[:2]:
            d.text((hx, hy), ln, font=fhead, fill=INK)
            hy += 25
        hy += 2
        if len(wrap(hro["deck"], fdeck2, col_w, d)) > 3:
            raise ValueError("hero deck too long: %r" % hro["head"])
        for ln in wrap(hro["deck"], fdeck2, col_w, d)[:3]:
            d.text((hx, hy), ln, font=fdeck2, fill=(60, 56, 48))
            hy += 15
    y = hero_y + scene_h + 6 + 17 + 50 + 2 + 45
    d.line([16, y, W - 16, y], fill=RED, width=2)
    y += 7

    # ---- cards: row 1 = 4, row 2 = 3 (centred)
    card_w, card_gap = 190, 10
    fck = F(SANS_B, 10)
    fch = F(SERIF_B, 13)
    fsub = F(SANS, 11)
    scene_h2 = 48
    rows = [CARDS[:4], CARDS[4:]]
    for row in rows:
        row_y = y
        n = len(row)
        cx0 = int((W - (n * card_w + (n - 1) * card_gap)) / 2)
        for col, c in enumerate(row):
            x = cx0 + col * (card_w + card_gap)
            blit(img, c["scene"], x, row_y, card_w, scene_h2)
            d.ellipse([x + 4, row_y + 4, x + 22, row_y + 22], fill=RED,
                      outline=(255, 255, 255), width=1)
            t = str(c["n"])
            tw2 = d.textlength(t, font=F(SANS_B, 10))
            d.text((x + 13 - tw2 / 2, row_y + 8), t, font=F(SANS_B, 10),
                   fill=(255, 255, 255))
            ky = row_y + scene_h2 + 4
            d.text((x, ky), c["place"], font=fck, fill=RED)
            tag_chip(d, x + card_w - 74, ky, c["tag"], ftag)
            hy = ky + 14
            if len(wrap(c["head"], fch, card_w, d)) > 2:
                raise ValueError("card head too long: %r" % c["head"])
            for ln in wrap(c["head"], fch, card_w, d)[:2]:
                d.text((x, hy), ln, font=fch, fill=INK)
                hy += 16
            if d.textlength(c["sub"], font=fsub) > card_w:
                raise ValueError("card sub too long: %r" % c["sub"])
            for ln in wrap(c["sub"], fsub, card_w, d)[:1]:
                d.text((x, hy), ln, font=fsub, fill=(60, 56, 48))
                hy += 13
        y = row_y + scene_h2 + 4 + 14 + 30 + 12 + 4
    d.line([16, y, W - 16, y], fill=RULE, width=1)
    y += 5

    # ---- map + index
    fsec = F(SANS_B, 13)
    d.text((16, y), "WHERE IT HAPPENED", font=fsec, fill=INK)
    d.text((16 + d.textlength("WHERE IT HAPPENED", font=fsec) + 8, y),
           "\u2014 pins match story numbers", font=F(SANS, 11), fill=GREY)
    ix = 358
    d.text((ix, y), "THE DAY IN TEN LINES \u2014 ALL 10 STORIES",
           font=fsec, fill=INK)
    y += 19
    map_y = y
    map_h = 168
    draw_map(img, d, 16, map_y, 330, map_h)
    d.rectangle([16, map_y, 346, map_y + map_h], outline=RULE, width=1)
    fidx = F(SANS, 12)
    fidxb = F(SANS_B, 11)
    fidxn = F(SANS_B, 12)
    colw = 322
    per_col = (len(INDEX) + 1) // 2
    for k, (n, reg, head, tg) in enumerate(INDEX):
        col = k // per_col
        row = k % per_col
        x = ix + col * (colw + 8)
        ly = map_y + 4 + row * 30
        if row:
            d.line([x, ly - 7, x + colw, ly - 7], fill=LIGHT, width=1)
        d.text((x, ly), str(n), font=fidxn, fill=RED)
        d.text((x + 22, ly), reg, font=fidxb, fill=NAVY)
        rw = d.textlength(reg, font=fidxb)
        hx0 = x + 24 + rw
        avail = x + colw - hx0 - 16
        if d.textlength(" \u2014 " + head, font=fidx) > avail:
            raise ValueError("index line too long: %r" % head)
        d.text((hx0, ly), " \u2014 " + head, font=fidx, fill=INK)
        tw3 = d.textlength(" \u2014 " + head, font=fidx)
        d.text((hx0 + tw3 + 4, ly), tg, font=fidxb, fill=GREY)
    y = map_y + map_h + 6

    # ---- DATE CHECK: exclusion list
    d.rectangle([16, y, W - 16, y + 80], outline=RED, width=2)
    d.text((26, y + 6), "DATE CHECK \u2014 WHAT WE LEFT OUT", font=F(SANS_B, 12),
           fill=RED)
    d.text((26 + d.textlength("DATE CHECK \u2014 WHAT WE LEFT OUT", font=F(SANS_B, 12)) + 10,
            y + 7), "Big stories from other days. They are NOT in today\u2019s %d." % N_STORIES,
           font=F(SANS, 11), fill=GREY)
    fdc = F(SANS, 11)
    for k, item in enumerate(LEFT_OUT):
        col = k // 4
        row = k % 4
        x = 26 + col * 330
        ly = y + 24 + row * 13
        d.text((x, ly), "\u2715", font=fdc, fill=RED)
        d.text((x + 14, ly), item, font=fdc, fill=INK)
    y += 84

    # ---- footer: legend + sources
    fleg = F(SANS, 10)
    d.text((16, y), "HOW WE CHECKED  \u2022  CONFIRMED = 2+ outlets  \u2022  "
           "SCHEDULED = happens today, worded as such  \u2022  REPORTED = one "
           "outlet  \u2022  S = SCHEDULED  \u2022  R = REPORTED  \u2022  times in UTC", font=fleg, fill=GREY)
    y += 13
    d.text((16, y), "Sources: Reuters \u2022 BBC \u2022 AP \u2022 ATP Tour \u2022 "
           "Formula1.com \u2022 OPEC \u2022 Xinhua \u2022 Sportradar  |  "
           "Scenes are drawn illustrations, not photos. Map: supplied colour map.",
           font=fleg, fill=GREY)
    y += 13
    d.text((16, y), "THE WORLD IN ONE DAY  \u2022  Sunday 29 November 2026  \u2022  "
           "%d stories" % N_STORIES, font=F(SANS_B, 10), fill=NAVY)
    d.text((W - 16 - d.textlength("29 NOV 2026", font=F(SANS_B, 10)), y),
           "29 NOV 2026", font=F(SANS_B, 10), fill=NAVY)
    if y > 1010:
        raise ValueError("page overflow: footer at y=%d" % y)
    return img

def main():
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE, "entry.png")
    img = build()
    img.save(out, format="PNG")
    print("wrote", out, img.size)

if __name__ == "__main__":
    main()
