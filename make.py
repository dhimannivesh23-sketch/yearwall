import os
import re
import json
import html as _html
import calendar
import urllib.request
from datetime import datetime, date
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont

W, H, S = 1179, 2556, 2

MONTHS = ["JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE", "JULY",
          "AUGUST", "SEPTEMBER", "OCTOBER", "NOVEMBER", "DECEMBER"]
WEEKDAYS = ["S", "M", "T", "W", "T", "F", "S"]

COLORS = {
    "gold": "#f2b705", "yellow": "#f2b705", "blue": "#4ea8ff", "green": "#3fb87f", "pink": "#ff6fae",
    "red": "#e5484d", "teal": "#2dd4bf", "purple": "#a78bfa", "holiday": "#a78bfa",
}

# ---- Goodreads ----
GOODREADS_USER_ID = "192118527"
GOODREADS_URL = f"https://www.goodreads.com/user/show/{GOODREADS_USER_ID}"


def parse_date(text):
    """05-01-2027 (din-mahina-saal) ya 2027-01-05 dono chalega. / aur . bhi chalega."""
    p = [x for x in re.split(r"[-/.]", text) if x]
    if len(p) != 3 or not all(x.isdigit() for x in p):
        return None
    try:
        if len(p[0]) == 4:
            return date(int(p[0]), int(p[1]), int(p[2]))
        yr = int(p[2])
        if yr < 100:
            yr += 2000
        return date(yr, int(p[1]), int(p[0]))
    except ValueError:
        return None


# Apple Calendar ke naam -> rang (Shortcut sirf calendar ka naam likhta hai)
CAL_MAP = {
    "payment": "red",
    "races": "gold",
    "birthdays": "pink",
    "holidays in india": "holiday",
    "dhimannivesh10@gmail.com": "blue",
    "events": "blue",
}


def load_marks(path):
    """events.txt: har line `05-01-2027 blue`. Galat line chhod di jati hai, crash nahi hota."""
    marks = {}
    if not os.path.exists(path):
        return marks
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
            parts = line.split()
            dt = parse_date(parts[0])
            if dt is None:
                continue
            rest = " ".join(parts[1:]).lower()
            first = parts[1].lower() if len(parts) > 1 else ""
            if not rest:
                kind = "gold"
            elif first in COLORS:  # `rang` ya `rang Title...`
                kind = first
            else:
                kind = CAL_MAP.get(rest, "blue")
            marks[dt] = kind
    return marks


def load_titled(path):
    """calendar.txt: `DD-MM-YYYY colour Title...` -> [(date, colour, title)]. Title na ho to skip."""
    out = []
    if not os.path.exists(path):
        return out
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.split("#", 1)[0].strip()
            parts = line.split(None, 2)
            if len(parts) < 3:
                continue
            dt = parse_date(parts[0])
            kind = parts[1].lower()
            if dt is None or kind not in COLORS:
                continue
            out.append((dt, kind, parts[2].strip()))
    out.sort(key=lambda x: x[0])
    return out


def fetch_goodreads():
    """Goodreads profile se 'currently reading' book + percent. Fail ho to None."""
    try:
        req = urllib.request.Request(
            GOODREADS_URL,
            headers={"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
                                   "AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1",
                     "Accept-Language": "en-US,en;q=0.9"},
        )
        with urllib.request.urlopen(req, timeout=20) as r:
            page = r.read().decode("utf-8", "ignore")
    except Exception:
        return None

    # Title: og:description = "... is currently reading <Title> by <Author>"
    title = None
    m = re.search(r"currently reading (.+?) by [^\"<>]+", page)
    if m:
        title = _html.unescape(m.group(1)).strip()

    # Percent: og:description head mein bhi hota hai, isliye <body> ke baad hi dhundho
    b = page.lower().find("<body")
    body = page[b:] if b != -1 else page
    if not title:
        m = re.search(r'/book/show/\d+[^"]*"[^>]*>\s*([^<]{2,})<', body)
        if m:
            title = _html.unescape(m.group(1)).strip()
    if not title:
        return None

    pct = None
    pats = [
        r"user_status/show/\d+[^>]*>\s*\(?\s*(\d{1,3})\s*%",   # (58%) wala link
        r"progress[^%]{0,600}?\(\s*(\d{1,3})\s*%\s*\)",         # progress: ... (58%)
        r">\s*\(\s*(\d{1,3})\s*%\s*\)\s*<",                  # kisi bhi tag mein (58%)
        r"(\d{1,3})\s*%\s*(?:done|complete|read)",
    ]
    for p in pats:
        m = re.search(p, body, re.I | re.S)
        if m:
            pct = int(m.group(1))
            break
    if pct is None:
        m = re.search(r"page\s+(\d+)\s+of\s+(\d+)", body, re.I)
        if m and int(m.group(2)) > 0:
            pct = round(int(m.group(1)) * 100 / int(m.group(2)))
    if pct is None:
        print("Goodreads: percent nahi mila, 0 maan raha hoon")
        pct = 0
    return title, max(0, min(100, pct))


def load_book(here):
    """Priority: goodreads.txt (haath se: `Title | 58`) > live Goodreads > purana cache."""
    manual = os.path.join(here, "goodreads.txt")
    cache = os.path.join(here, "goodreads_cache.json")
    if os.path.exists(manual):
        with open(manual, encoding="utf-8") as fh:
            line = fh.readline().split("#", 1)[0].strip()
        if "|" in line:
            t, p = line.rsplit("|", 1)
            p = p.strip().rstrip("%")
            if t.strip() and p.isdigit():
                return t.strip(), max(0, min(100, int(p)))
    res = fetch_goodreads()
    if res:
        try:
            with open(cache, "w", encoding="utf-8") as fh:
                json.dump({"title": res[0], "pct": res[1]}, fh)
        except OSError:
            pass
        return res
    if os.path.exists(cache):
        try:
            with open(cache, encoding="utf-8") as fh:
                c = json.load(fh)
            return c["title"], int(c["pct"])
        except Exception:
            pass
    return None


_here = os.path.dirname(os.path.abspath(__file__))
MARKS = load_marks(os.path.join(_here, "calendar.txt"))  # Apple Calendar se (Shortcut)
MARKS.update(load_marks(os.path.join(_here, "events.txt")))  # haath se likhi lines, ye jeetti hain

tz = ZoneInfo("Asia/Kolkata")
now = datetime.now(tz)
today_date = now.date()

# Past month, Current month, Upcoming month (with year wrap)
month_entries = []
for offset in (-1, 0, 1):
    m_idx = (now.month - 1) + offset
    yr = now.year + (m_idx // 12)
    mo = (m_idx % 12) + 1
    month_entries.append((yr, mo))

INTER = "/usr/share/fonts/opentype/inter/Inter-%s.otf"
FALLBACK = [
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def load_font(px_size, weight="Medium"):
    candidates = [INTER % weight] + FALLBACK
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, int(round(px_size)))
    return ImageFont.load_default()


# Thoda horizontally chipka hua / compact width (sketch ke box jaisa)
cols = 7
box_left = 215
box_right = W - 215
grid_w = box_right - box_left  # 749px (pehle se thoda zyada tight/compact)
size = 42
gap = (grid_w - cols * size) / (cols - 1)
col_step = size + gap
x_start = box_left

top_weekday_gap = 34
title_to_grid = 28
row_step = 52
month_gap = 34

month_heights = []
total_months_h = 0
for yr, mo in month_entries:
    start_col, days = calendar.monthrange(yr, mo)
    start_col = (start_col + 1) % 7  # week Sunday se shuru
    rows = (start_col + days + cols - 1) // cols
    mh = title_to_grid + (rows - 1) * row_step + size
    month_heights.append(mh)
    total_months_h += mh
total_months_h += month_gap * max(0, len(month_entries) - 1)

countdown_gap = 36  # Aakhiri dot ke kaafi neeche clean gap ke liye
countdown_h = 36
full_block_h = top_weekday_gap + total_months_h + countdown_gap + countdown_h

# Clock (~895) ke neeche aur bottom widgets (~1930) se upar safe space
y_week_top = max(895, min(1875 - full_block_h, 902))

img = Image.new("RGB", (W * S, H * S), "#161616")
d = ImageDraw.Draw(img)

f_month = load_font(23 * S, "Medium")
f_week = load_font(18 * S, "Regular")
f_num = load_font(18 * S, "Medium")
f_meta = load_font(23 * S, "Regular")

# Top weekdays (ek baar)
for c, wd in enumerate(WEEKDAYS):
    wx = x_start + c * col_step + size / 2
    d.text((wx * S, y_week_top * S), wd, font=f_week, fill="#8e8e93", anchor="mm")

y_cursor = y_week_top + top_weekday_gap

for idx_m, (yr, mo) in enumerate(month_entries):
    start_col, days = calendar.monthrange(yr, mo)
    start_col = (start_col + 1) % 7  # week Sunday se shuru

    m_label = MONTHS[mo - 1].capitalize()
    d.text(
        ((x_start + grid_w / 2) * S, y_cursor * S),
        m_label,
        font=f_month,
        fill="#e5774f" if (yr == now.year and mo == now.month) else "#f2f2f7",
        anchor="mt",
    )

    y_grid = y_cursor + title_to_grid

    for day in range(1, days + 1):
        cell_date = date(yr, mo, day)
        idx = start_col + day - 1
        c, r = idx % cols, idx // cols
        cx = x_start + c * col_step + size / 2
        cy = y_grid + r * row_step + size / 2

        if cell_date < today_date:
            dot_r = size * 0.24
            d.ellipse(
                [(cx - dot_r) * S, (cy - dot_r) * S, (cx + dot_r) * S, (cy + dot_r) * S],
                fill="#525257",
            )
        elif cell_date == today_date:
            dot_r = size / 2
            d.ellipse(
                [(cx - dot_r) * S, (cy - dot_r) * S, (cx + dot_r) * S, (cy + dot_r) * S],
                fill="#e5774f",
            )
            d.text((cx * S, cy * S), str(day), font=f_num, fill="#ffffff", anchor="mm")
        elif cell_date in MARKS:
            kind = MARKS[cell_date]
            col = COLORS[kind]
            dot_r = size / 2
            d.ellipse(
                [(cx - dot_r) * S, (cy - dot_r) * S, (cx + dot_r) * S, (cy + dot_r) * S],
                fill=col,
            )
            d.text((cx * S, cy * S), str(day), font=f_num, fill="#161616", anchor="mm")
        else:
            dot_r = size / 2
            d.ellipse(
                [(cx - dot_r) * S, (cy - dot_r) * S, (cx + dot_r) * S, (cy + dot_r) * S],
                fill="#f2f2f7",
            )
            d.text((cx * S, cy * S), str(day), font=f_num, fill="#161616", anchor="mm")

    y_cursor += month_heights[idx_m] + month_gap

# Aakhiri row ke neeche clean gap mein "<N> days left"
last_dot_bottom = y_cursor - month_gap
y_meta = last_dot_bottom + countdown_gap
end_of_year = date(now.year, 12, 31)
days_left = max(0, (end_of_year - today_date).days)
label_text = (f"{days_left} day left in {now.year}" if days_left == 1
              else f"{days_left} days left in {now.year}")
d.text(
    ((x_start + grid_w / 2) * S, y_meta * S),
    label_text,
    font=f_meta,
    fill="#e5774f",
    anchor="mt",
)

# ---- Next events (widgets ke neeche, flashlight/camera ke beech ki khali jagah) ----
NEXT_COUNT = 3
nxt = [e for e in load_titled(os.path.join(_here, "calendar.txt")) if e[0] >= today_date]
seen, upcoming = set(), []
for dt_, kind_, title_ in nxt:  # ek hi din ka ek hi title dobara na aaye
    if (dt_, title_) in seen:
        continue
    seen.add((dt_, title_))
    upcoming.append((dt_, kind_, title_))
upcoming = upcoming[:NEXT_COUNT]

if upcoming:
    f_next = load_font(24 * S, "Regular")
    f_next_b = load_font(24 * S, "Medium")
    max_w = 500 * S  # centre ki khali patti (buttons ke beech)

    rows_ = []
    for dt_, kind_, title_ in upcoming:
        ds = f"{dt_.day:02d} {MONTHS[dt_.month - 1][:3].capitalize()}"
        dw = d.textlength(ds, font=f_next_b)
        avail = max_w - dw - 40 * S
        t = title_
        while t and d.textlength(t, font=f_next) > avail:
            t = t[:-1]
        if t != title_:
            t = t.rstrip() + "\u2026"
        rows_.append((ds, dw, t, kind_))

    dw_max = max(r[1] for r in rows_)  # date column ek jaisi chaudi, taaki titles seedhe rahein
    rows_ = [(ds, dw_max, t, k) for ds, dw, t, k in rows_]
    block_w = max(28 * S + dw + 14 * S + d.textlength(t, font=f_next) for ds, dw, t, k in rows_)
    x0 = (W * S - block_w) / 2
    y0 = 2218 * S
    for i, (ds, dw, t, kind_) in enumerate(rows_):
        yy = y0 + i * 40 * S
        r = 6 * S
        d.ellipse([x0, yy - r, x0 + 2 * r, yy + r], fill=COLORS[kind_])
        d.text((x0 + 28 * S, yy), ds, font=f_next_b, fill="#8e8e93", anchor="lm")
        d.text((x0 + 28 * S + dw + 14 * S, yy), t, font=f_next, fill="#f2f2f7", anchor="lm")

# ---- Goodreads: currently reading bar (events ke neeche, laal marked jagah) ----
book = load_book(_here)
if book:
    b_title, b_pct = book
    f_book = load_font(23 * S, "Medium")
    f_pct = load_font(23 * S, "Medium")

    bar_w = 480                    # flashlight (~311) aur camera (~867) ke beech fit
    bar_h = 12
    bx0 = (W - bar_w) / 2
    y_label = 2430                 # naam + % wali line
    y_bar = y_label + 26           # bar ki top

    pct_txt = f"{b_pct}%"
    pct_w = d.textlength(pct_txt, font=f_pct) / S
    avail_w = (bar_w - pct_w - 20) * S
    t = b_title
    while t and d.textlength(t, font=f_book) > avail_w:
        t = t[:-1]
    if t != b_title:
        t = t.rstrip() + "\u2026"

    d.text((bx0 * S, y_label * S), t, font=f_book, fill="#f2f2f7", anchor="lm")
    d.text(((bx0 + bar_w) * S, y_label * S), pct_txt, font=f_pct, fill="#e5774f", anchor="rm")

    # track
    d.rounded_rectangle(
        [bx0 * S, y_bar * S, (bx0 + bar_w) * S, (y_bar + bar_h) * S],
        radius=bar_h / 2 * S, fill="#3a3a3c",
    )
    # fill
    fill_w = bar_w * b_pct / 100
    if fill_w > 0:
        d.rounded_rectangle(
            [bx0 * S, y_bar * S, (bx0 + max(fill_w, bar_h)) * S, (y_bar + bar_h) * S],
            radius=bar_h / 2 * S, fill="#e5774f",
        )

img.resize((W, H), Image.LANCZOS).save("wallpaper.png")
