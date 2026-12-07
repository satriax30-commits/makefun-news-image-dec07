#!/usr/bin/env python3
"""Draw the 7 December 2026 world-news broadsheet (1024x1024, deterministic).

Every story below happened or was first reported on Monday 7 December 2026,
as carried by that day's wires and papers -- except the two items in the
DEVELOPING block, which were first reported on Sunday 6 December 2026 and
are labelled background on the page. No figure is invented: where a number
is given it comes from the reported story; where a figure was not confirmed
it is left out. No network, no wall clock, no unseeded randomness.
"""
import hashlib
from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
PAPER = (248, 244, 232)
INK = (20, 20, 20)
RED = (158, 27, 27)
NAVY = (30, 58, 95)
NAVY_LT = (216, 226, 234)
RULE = (120, 110, 90)
GREY = (90, 86, 76)
MAP_FILL = (203, 214, 224)
MAP_LINE = (70, 95, 125)
UN_BLUE = (91, 146, 229)

SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def wrap(draw, text, fnt, width):
    """Greedy word wrap; returns a list of lines that fit width."""
    lines, cur = [], ""
    for word in text.split(" "):
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=fnt) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_wrapped(draw, x, y, text, fnt, width, fill, leading=None,
                 max_lines=None):
    """Draw wrapped text; returns the y just below the last line."""
    if leading is None:
        leading = int(fnt.size * 1.28)
    lines = wrap(draw, text, fnt, width)
    if max_lines is not None:
        lines = lines[:max_lines]
    for line in lines:
        draw.text((x, y), line, font=fnt, fill=fill)
        y += leading
    return y


# ---------------------------------------------------------------- data
# Lead: (kicker, headline, summary, field)
LEAD = (
    "LEAD \u00b7 GENEVA \u2014 7 DEC 2026 \u00b7 Source: Asia Daily",
    "UN rights council meets on Myanmar after genocide ruling",
    "The UN Human Rights Council holds its 40th special session on Myanmar "
    "in Geneva at 14:00 today, at the request of 25 countries \u2014 weeks "
    "after the International Court of Justice ruled on 19 November that "
    "Myanmar breached the Genocide Convention and ordered reparations. "
    "The UN Security Council holds an open briefing on Myanmar the same "
    "day, at Britain's request.",
    "Human Rights",
)

# (kicker, headline, summary, field, icon) -- the two supporting leads.
HALF_LEADS = [
    ("WESTMINSTER \u2014 7 DEC 2026 \u00b7 Source: The Guardian / AFP",
     "Westminster bans smart glasses",
     "Parliament bars smart glasses and wearable cameras from the "
     "Westminster complex from today \u2014 including Meta Ray-Ban glasses, "
     "camera badge pins and some earbuds. Phones and smartwatches are "
     "exempt.",
     "Regulation", "glasses"),
    ("WASHINGTON \u2014 7 DEC 2026 \u00b7 Source: DroneLife / AVweb",
     "Drone-rule deadline arrives with FAA rule still stuck",
     "The statutory deadline for the FAA's Part 108 beyond-visual-line-of-"
     "sight drone rule falls today, but the final rule has sat in White "
     "House OIRA review since 10 July 2026. It was proposed on "
     "7 August 2025, under a 16-month clock.",
     "Aviation", "drone"),
]

# Blocks: (title, header_tag, kind, items, source_line, field)
# kind "bullets": items are (text, field); kind "numbers": items are
# (big number, caption).
BLOCKS = [
    ("EUROPE", "7 DEC", "bullets", [
        ("First EU T+1 rules apply today: allocation and confirmation must "
         "now arrive in machine-readable form by 23:00 CET on trade day, "
         "under Delegated Regulation (EU) 2026/1536.", "Regulation"),
        ("Settlement itself stays T+2 until 11 October 2027.",
         "Regulation"),
    ], "Source: ESMA \u00b7 Fintech Weekly \u00b7 7 Dec 2026", "Regulation"),
    ("DIPLOMACY", "7 DEC", "bullets", [
        ("Finance ministers meet on private capital: Germany's Lars "
         "Klingbeil hosts the finance ministers of Estonia, France, "
         "Luxembourg and Portugal at 13:30 GMT to discuss mobilising "
         "private capital for investment in Europe.", "Diplomacy"),
    ], "Source: Reuters diary via Devdiscourse \u00b7 7 Dec 2026",
     "Diplomacy"),
    ("ASIA", "7 DEC", "bullets", [
        ("India: OECD lifts growth forecast to 7.5% for 2026-27.",
         "Economy"),
        ("November GST receipts jump 27.2% to \u20b92.16 lakh crore.",
         "Economy"),
        ("Manufacturing PMI 55.7 and services PMI 56.0 in November; "
         "forex reserves $699.39bn.", "Economy"),
    ], "Source: Current-affairs roundup \u00b7 7 Dec 2026", "Economy"),
    ("THE DAY IN NUMBERS", "7 DEC", "numbers", [
        ("25", "countries requested the UN Myanmar session"),
        ("40th", "special session of the Human Rights Council"),
        ("14:00", "UN session opens in Geneva (CET)"),
        ("13:30", "finance ministers meet (GMT)"),
        ("23:00", "EU T+1 machine-readable deadline (CET)"),
        ("16 mo.", "FAA Act clock on the drone rule"),
    ], "Sources: as cited on this page \u00b7 7 Dec 2026", "Data"),
    ("DEVELOPING \u2014 BACKGROUND", "6 DEC", "bullets", [
        ("Barrick halts all work at Reko Diq after the siege: 9 killed, "
         "including 1 Australian and 2 South Africans; 23 hostages, "
         "19 freed; a 2,000 kg car bomb; BLF claims the attack.",
         "Security"),
        ("Sri Lanka arrests 120 in scam-centre raid: raid on Friday "
         "4 Dec; announced Sunday 6 Dec.", "Security"),
    ], "Sources: Reuters \u00b7 CNN \u00b7 AFP \u00b7 reported 6 Dec 2026",
     "Security"),
    ("OBSERVANCES", "7 DEC", "bullets", [
        ("Armed Forces Flag Day \u2014 India: observed every 7 December "
         "since 1949 to honour the armed forces.", "Observances"),
        ("International Civil Aviation Day: marked worldwide every "
         "7 December.", "Observances"),
    ], "7 December observances \u00b7 7 Dec 2026", "Observances"),
]

# Schematic continent blobs (x, y); schematic, not to scale.
CONTINENTS = [
    [(58, 266), (108, 246), (168, 244), (202, 256), (192, 274),
     (152, 286), (108, 284), (68, 278)],
    [(214, 278), (246, 274), (256, 288), (240, 306), (222, 298)],
    [(470, 248), (512, 244), (532, 256), (506, 268), (480, 264)],
    [(470, 271), (522, 268), (542, 284), (522, 306), (480, 306), (462, 286)],
    [(540, 244), (700, 240), (762, 256), (742, 278), (662, 286),
     (580, 278), (545, 264)],
    [(700, 288), (742, 286), (747, 300), (706, 302)],
]
# (x, y, label, dx, dy) -- dots for the day's places, label offset in px.
DOTS = [
    (150, 268, "Washington", -4, -13),
    (472, 252, "London", -46, -4),
    (500, 260, "Geneva", 8, -4),
    (522, 252, "Berlin", 6, -12),
    (600, 268, "Reko Diq", 6, -12),
    (645, 274, "Delhi", 6, -4),
    (650, 292, "Colombo", 6, 2),
]

UTC_TICKS = [
    ("00:00 UTC", "Monday begins \u00b7 Sydney 11:00"),
    ("13:30 GMT", "Finance ministers meet"),
    ("14:00 CET", "UN Myanmar session \u00b7 Geneva"),
    ("23:00 CET", "EU T+1 machine-readable cutoff"),
    ("23:59 UTC", "Day closes \u00b7 Sydney 10:59 Tue"),
]


def draw_un_building(d, x0, y0, x1, y1):
    """Stylised Palais des Nations panel for the lead illustration."""
    d.rectangle([x0, y0, x1, y1], fill=(222, 232, 240), outline=NAVY,
                width=1)
    # flag poles with small flags
    for i, col in enumerate([(91, 146, 229), (158, 27, 27), (46, 125, 50)]):
        px = x0 + 26 + i * 34
        d.line([(px, y0 + 14), (px, y0 + 52)], fill=INK, width=2)
        d.polygon([(px, y0 + 14), (px + 22, y0 + 19), (px, y0 + 24)],
                  fill=col, outline=INK)
    # main slab building
    bx0, bx1 = x0 + 30, x1 - 30
    by0, by1 = y0 + 52, y1 - 22
    d.rectangle([bx0, by0, bx1, by1], fill=(255, 255, 255), outline=NAVY,
                width=2)
    for gx in range(bx0 + 12, bx1 - 4, 14):
        d.line([(gx, by0 + 6), (gx, by1 - 6)], fill=(150, 165, 185),
               width=2)
    d.line([(bx0, by0 + 16), (bx1, by0 + 16)], fill=NAVY, width=1)
    # UN emblem disc
    cx, cy, r = x1 - 34, y0 + 30, 20
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=UN_BLUE, outline=INK,
              width=2)
    d.text((cx, cy), "UN", font=font(SERIF_B, 15), fill=(255, 255, 255),
           anchor="mm")
    d.text(((x0 + x1) // 2, y1 - 13), "Palais des Nations, Geneva",
           font=font(SANS, 9), fill=GREY, anchor="ma")


def draw_glasses_ban(d, x, y, s):
    """Smart glasses under a red prohibition sign."""
    # lenses + bridge + temples
    d.ellipse([x + 2, y + 16, x + 22, y + 36], outline=INK, width=3)
    d.ellipse([x + 32, y + 16, x + 52, y + 36], outline=INK, width=3)
    d.line([(x + 22, y + 24), (x + 32, y + 24)], fill=INK, width=3)
    d.line([(x + 2, y + 22), (x - 2, y + 14)], fill=INK, width=2)
    d.line([(x + 52, y + 22), (x + 56, y + 14)], fill=INK, width=2)
    # prohibition circle + slash
    cx, cy, r = x + s // 2, y + s // 2, s // 2 - 2
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=RED, width=4)
    d.line([(cx - r + 5, cy + r - 5), (cx + r - 5, cy - r + 5)],
           fill=RED, width=4)


def draw_drone(d, x, y, s):
    """Small quadcopter drone."""
    cx, cy = x + s // 2, y + s // 2
    d.rectangle([cx - 10, cy - 7, cx + 10, cy + 7], fill=NAVY,
                outline=INK)
    d.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=RED)
    for sx, sy in [(-1, -1), (1, -1), (-1, 1), (1, 1)]:
        ex, ey = cx + sx * 20, cy + sy * 16
        d.line([(cx + sx * 9, cy + sy * 6), (ex, ey)], fill=INK, width=2)
        d.ellipse([ex - 5, ey - 5, ex + 5, ey + 5], outline=INK, width=2)
        d.line([(ex - 12, ey), (ex + 12, ey)], fill=INK, width=2)
    d.line([(cx, cy + 7), (cx, cy + 16)], fill=INK, width=2)


def build():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    mx = 26
    cw = W - 2 * mx  # content width 972

    # ---- masthead ----
    d.line([(mx, 14), (W - mx, 14)], fill=INK, width=3)
    d.line([(mx, 18), (W - mx, 18)], fill=INK, width=1)
    d.text((W // 2, 30), "THE WORLD IN ONE DAY",
           font=font(SERIF_B, 40), fill=INK, anchor="ma")
    d.text((W // 2, 76), "MONDAY 7 DECEMBER 2026",
           font=font(SERIF_B, 44), fill=RED, anchor="ma")
    d.text((W // 2, 126),
           "One day \u00b7 One page \u00b7 Every story dated",
           font=font(SANS, 14), fill=GREY, anchor="ma")

    n_items = 1 + len(HALF_LEADS)
    n_items += sum(len(it) for *_, it, _, _ in BLOCKS)
    fields = {LEAD[3]} | {f for *_, f, _ in HALF_LEADS}
    for _t, _tag, kind, items, _s, bf in BLOCKS:
        if kind == "numbers":
            fields.add(bf)
        else:
            fields |= {f for _, f in items}

    # ---- meta strip ----
    meta = (f"{n_items} AUDITED ITEMS  \u00b7  {len(BLOCKS)} BLOCKS  "
            f"\u00b7  {len(fields)} FIELDS  \u00b7  2 BACKGROUND ITEMS "
            f"LABELLED 6 DEC")
    d.rectangle([mx, 146, W - mx, 172], fill=NAVY)
    d.text((W // 2, 159), meta, font=font(SANS_B, 14), fill=(255, 255, 255),
           anchor="mm")

    # ---- UTC timeline strip ----
    d.text((mx, 176), "THE DAY ACROSS THE WORLD \u2014 7 DECEMBER 2026 (UTC)",
           font=font(SANS_B, 12), fill=NAVY)
    ty = 197
    d.line([(mx, ty), (W - mx, ty)], fill=RULE, width=2)
    n = len(UTC_TICKS)
    for i, (t, label) in enumerate(UTC_TICKS):
        x = mx + int(i * (cw - 1) / (n - 1))
        d.line([(x, ty - 5), (x, ty + 5)], fill=RED, width=2)
        anchor = "ma"
        if i == 0:
            anchor = "la"
        elif i == n - 1:
            anchor = "ra"
        d.text((x, ty + 7), t, font=font(SANS_B, 11), fill=INK,
               anchor=anchor)
        d.text((x, ty + 23), label, font=font(SANS, 10), fill=GREY,
               anchor=anchor)

    # ---- schematic world map strip ----
    my0 = 236
    d.text((mx, my0), "WHERE THE DAY HAPPENED \u2014 SCHEMATIC MAP, NOT TO SCALE",
           font=font(SANS_B, 12), fill=NAVY)
    for poly in CONTINENTS:
        d.polygon([(px, py + 10) for px, py in poly], fill=MAP_FILL,
                  outline=MAP_LINE)
    for x, y, label, dx, dy in DOTS:
        y += 10
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=RED,
                  outline=(255, 255, 255))
        d.text((x + dx, y + dy), label, font=font(SANS_B, 9), fill=INK)

    # ---- lead ----
    ly = 322
    d.text((mx, ly), "THE LEAD \u2014 GENEVA \u00b7 7 DECEMBER 2026",
           font=font(SANS_B, 13), fill=RED)
    d.line([(mx, ly + 20), (W - mx, ly + 20)], fill=INK, width=2)
    lead_y = ly + 30
    text_w = 690
    kicker, head, summ, _f = LEAD
    d.text((mx, lead_y), kicker, font=font(SANS_B, 11), fill=RED)
    y = lead_y + 18
    y = draw_wrapped(d, mx, y, head, font(SERIF_B, 21), text_w, INK,
                     leading=26, max_lines=2)
    y += 4
    draw_wrapped(d, mx, y, summ, font(SANS, 12), text_w, INK,
                 leading=16, max_lines=5)
    draw_un_building(d, 736, lead_y, W - mx, lead_y + 138)

    # ---- two supporting leads ----
    hy = lead_y + 148
    col_w = (cw - 12) // 2
    for i, (kicker, head, summ, _f, icon) in enumerate(HALF_LEADS):
        x = mx + i * (col_w + 12)
        d.text((x, hy), kicker, font=font(SANS_B, 10), fill=RED)
        iy = hy + 18
        if icon == "glasses":
            draw_glasses_ban(d, x, iy, 56)
        else:
            draw_drone(d, x, iy, 56)
        tx = x + 66
        tw = col_w - 66
        yy = draw_wrapped(d, tx, iy, head, font(SERIF_B, 17), tw, INK,
                          leading=21, max_lines=2)
        yy += 3
        draw_wrapped(d, tx, yy, summ, font(SANS, 12), tw, INK,
                     leading=14, max_lines=4)
        if i == 0:
            d.line([(x + col_w + 6, hy),
                    (x + col_w + 6, hy + 108)], fill=RULE, width=1)

    # ---- region blocks grid: 3 cols x 2 rows ----
    gy = hy + 122
    gh = 950 - gy
    rows, cols = 2, 3
    cell_w = (cw - (cols - 1) * 12) // cols
    cell_h = gh // rows
    for idx, (title, tag, kind, items, source, _f) in enumerate(BLOCKS):
        r, c = divmod(idx, cols)
        x = mx + c * (cell_w + 12)
        y = gy + r * cell_h
        # header bar
        d.rectangle([x, y, x + cell_w, y + 20], fill=NAVY)
        d.text((x + 8, y + 10), f"{title}  \u00b7  {tag}",
               font=font(SANS_B, 12), fill=(255, 255, 255), anchor="lm")
        src_y = y + cell_h - 18
        if kind == "numbers":
            # 2 cols x 3 rows of big numbers with captions
            inner_w = (cell_w - 16) // 2
            for j, (num, cap) in enumerate(items):
                nr, nc = divmod(j, 2)
                nx = x + 8 + nc * (inner_w + 4)
                ny = y + 22 + nr * 40
                d.text((nx, ny), num, font=font(SANS_B, 14), fill=RED)
                draw_wrapped(d, nx, ny + 17, cap, font(SANS, 10),
                             inner_w, INK, leading=11, max_lines=2)
        else:
            inner_w = cell_w - 16
            avail = (src_y - 4) - (y + 24)
            size = 12
            while size > 9:
                fnt = font(SANS, size)
                lead = int(size * 1.22)
                total = 0
                for text, _f in items:
                    lines = wrap(d, text, fnt, inner_w)
                    total += len(lines) * lead + 3
                if total <= avail:
                    break
                size -= 1
            fnt = font(SANS, size)
            lead = int(size * 1.22)
            iy = y + 24
            for text, _f in items:
                lines = wrap(d, text, fnt, inner_w)
                for j, line in enumerate(lines):
                    bullet = "\u2022  " if j == 0 else "     "
                    d.text((x + 6, iy), bullet + line, font=fnt, fill=INK)
                    iy += lead
                iy += 3
        d.text((x + 6, src_y), source, font=font(SANS_B, 10), fill=NAVY)
        d.rectangle([x, y, x + cell_w, y + cell_h - 4], outline=RULE,
                    width=1)

    # ---- footer: date check ----
    fy = 956
    d.line([(mx, fy), (W - mx, fy)], fill=INK, width=2)
    d.text((W // 2, fy + 8),
           "DATE CHECK \u2014 Every item on this page happened or was first "
           "reported on Monday 7 December 2026,",
           font=font(SANS_B, 11), fill=RED, anchor="ma")
    d.text((W // 2, fy + 24),
           "except the two DEVELOPING items, reported Sunday 6 December "
           "and labelled background.",
           font=font(SANS_B, 11), fill=RED, anchor="ma")
    d.text((W // 2, fy + 40),
           "No story is undated; no figure is invented. Sources: the day's "
           "wires and morning papers.  \u00b7  v1",
           font=font(SANS, 10), fill=GREY, anchor="ma")
    return img


if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "entry.png"
    image = build()
    image.save(out, optimize=True)
    data = open(out, "rb").read()
    n = 1 + len(HALF_LEADS) + sum(len(it) for *_, it, _, _ in BLOCKS)
    fields = {LEAD[3]} | {f for *_, f, _ in HALF_LEADS}
    for _t, _tag, kind, items, _s, bf in BLOCKS:
        if kind == "numbers":
            fields.add(bf)
        else:
            fields |= {f for _, f in items}
    print(f"items={n} blocks={len(BLOCKS)} fields={len(fields)} "
          f"bytes={len(data)} sha256={hashlib.sha256(data).hexdigest()}")
