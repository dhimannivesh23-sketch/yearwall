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


CANON = {"yellow": "gold", "holiday": "green"}  # same rang ke alag naam ek hi maane jayein


def load_marks(path, multi=None):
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
            if multi is not None:
                k = CANON.get(kind, kind)
                if k not in multi.setdefault(dt, []):
                    multi[dt].append(k)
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


UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")


def _get(url):
    try:
        req = urllib.request.Request(
            url, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9",
                          "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.read().decode("utf-8", "ignore")
    except Exception as e:
        print("Goodreads: fetch fail", url, e)
        return None


def _find_pct(text):
    """Text mein se percent nikalo (kai formats). None agar na mile."""
    pats = [
        r"user_status/show/\d+[^>]*>\s*\(?\s*(\d{1,3})\s*%",
        r"progress[^%]{0,600}?\(\s*(\d{1,3})\s*%\s*\)",
        r"\bis\s+(\d{1,3})\s*%\s+(?:done|through|finished)",
        r">\s*\(\s*(\d{1,3})\s*%\s*\)\s*<",
        r"(\d{1,3})\s*%\s*(?:done|complete|read)",
    ]
    for p in pats:
        m = re.search(p, text, re.I | re.S)
        if m and 0 <= int(m.group(1)) <= 100:
            return int(m.group(1))
    m = re.search(r"page\s+(\d+)\s+of\s+(\d+)", text, re.I)
    if m and int(m.group(2)) > 0:
        return min(100, round(int(m.group(1)) * 100 / int(m.group(2))))
    return None


def fetch_goodreads():
    """Goodreads se (title, pct ya None). Title na mile to None."""
    page = _get(GOODREADS_URL)
    if not page:
        return None

    title = None
    m = re.search(r"currently reading (.+?) by [^\"<>]+", page)
    if m:
        title = _html.unescape(m.group(1)).strip()

    b = page.lower().find("<body")
    body = page[b:] if b != -1 else page
    if not title:
        m = re.search(r'/book/show/\d+[^"]*"[^>]*>\s*([^<]{2,})<', body)
        if m:
            title = _html.unescape(m.group(1)).strip()
    if not title:
        return None

    # 1) profile page ke body se
    pct = _find_pct(body)

    # 2) profile par diya hua user_status (progress update) page
    if pct is None:
        m = re.search(r'(https?://www\.goodreads\.com)?(/user_status/show/\d+)', body)
        if m:
            sp = _get("https://www.goodreads.com" + m.group(2))
            if sp:
                pct = _find_pct(sp)

    # 3) updates RSS: "<name> is 58% done with <Title>"
    if pct is None:
        rss = _get(f"https://www.goodreads.com/user/updates_rss/{GOODREADS_USER_ID}")
        if rss:
            txt = _html.unescape(rss)
            for m in re.finditer(r"is\s+(\d{1,3})\s*%\s+done\s+with\s+(?:<a[^>]*>)?\s*([^<\n]+)", txt, re.I):
                if title.lower()[:12] in m.group(2).lower():
                    pct = int(m.group(1))
                    break

    if pct is None:
        print("Goodreads: percent nahi mila. Page snippet:")
        i = body.lower().find("progress")
        print(body[max(0, i - 200): i + 600] if i != -1 else body[:800])
    return title, (None if pct is None else max(0, min(100, pct)))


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
    cached = {}
    if os.path.exists(cache):
        try:
            with open(cache, encoding="utf-8") as fh:
                cached = json.load(fh)
        except Exception:
            cached = {}
    res = fetch_goodreads()
    if res:
        title, pct = res
        if pct is None:  # percent na mila: same book ka purana percent use karo
            pct = int(cached.get("pct", 0)) if cached.get("title") == title else 0
        else:
            try:
                with open(cache, "w", encoding="utf-8") as fh:
                    json.dump({"title": title, "pct": pct}, fh)
            except OSError:
                pass
        return title, pct
    if cached.get("title"):
        return cached["title"], int(cached.get("pct", 0))
    return None


_here = os.path.dirname(os.path.abspath(__file__))
MULTI = {}  # din -> us din ke saare alag rang (split dot ke liye)
MARKS = load_marks(os.path.join(_here, "calendar.txt"), MULTI)  # Apple Calendar se (Shortcut)
MARKS.update(load_marks(os.path.join(_here, "events.txt"), MULTI))  # haath se likhi lines, ye jeetti hain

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
size = 42  # layout ke liye (position isi se), ise mat chhedo
DOT = 47   # circle ka asli size (pehle 42)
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
f_num = load_font(21 * S, "Medium")  # pehle 18
f_meta = load_font(23 * S, "Regular")

# ---- Beete hue din: number dikhta hai, par dim ----
# PAST_STYLE: "ghost" (dark circle + grey number), "ring" (sirf outline), "bare" (sirf number)
PAST_STYLE = "ghost"
PAST_FILL = "#2c2c2e"   # ghost circle ka rang
PAST_RING = "#3a3a3c"   # ring ka rang
PAST_NUM = "#8e8e93"    # beete din ka number


def draw_past(cx, cy, day, kind):
    r = DOT / 2
    box = [(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S]
    num_col = PAST_NUM
    if PAST_STYLE == "ghost":
        d.ellipse(box, fill=PAST_FILL)
    elif PAST_STYLE == "ring":
        d.ellipse(box, outline=PAST_RING, width=int(2 * S))
    # beete event ka rang: number ke neeche chhota sa dot (yaad rahe kya tha)
    if kind:
        dr = 2.6
        dy = cy + r * 0.62
        d.ellipse([(cx - dr) * S, (dy - dr) * S, (cx + dr) * S, (dy + dr) * S], fill=COLORS[kind])
        if PAST_STYLE == "ring":
            d.ellipse(box, outline=COLORS[kind], width=int(2 * S))
    d.text((cx * S, cy * S), str(day), font=f_num, fill=num_col, anchor="mm")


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
            draw_past(cx, cy, day, MARKS.get(cell_date))
        elif cell_date == today_date:
            dot_r = DOT / 2
            d.ellipse(
                [(cx - dot_r) * S, (cy - dot_r) * S, (cx + dot_r) * S, (cy + dot_r) * S],
                fill="#e5774f",
            )
            d.text((cx * S, cy * S), str(day), font=f_num, fill="#ffffff", anchor="mm")
        elif cell_date in MARKS:
            kind = MARKS[cell_date]
            kinds = MULTI.get(cell_date) or [kind]
            dot_r = DOT / 2
            bx = [(cx - dot_r) * S, (cy - dot_r) * S, (cx + dot_r) * S, (cy + dot_r) * S]
            if len(kinds) >= 2:  # 2 events: aadha-aadha dot (left | right)
                d.pieslice(bx, 90, 270, fill=COLORS[kinds[0]])
                d.pieslice(bx, 270, 90, fill=COLORS[kinds[1]])
            else:
                d.ellipse(bx, fill=COLORS[kinds[0]])
            d.text((cx * S, cy * S), str(day), font=f_num, fill="#161616", anchor="mm")
        else:
            dot_r = DOT / 2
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

# ---- Next events: flashlight/camera ke beech, un dono ke vertical centre (y~2320) par ----
EVENTS_CENTER_Y = 2320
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
    row_step = 40 * S
    # block ka beech EVENTS_CENTER_Y par aaye
    y0 = EVENTS_CENTER_Y * S - (len(rows_) - 1) * row_step / 2
    for i, (ds, dw, t, kind_) in enumerate(rows_):
        yy = y0 + i * row_step
        r = 6 * S
        d.ellipse([x0, yy - r, x0 + 2 * r, yy + r], fill=COLORS[kind_])
        d.text((x0 + 28 * S, yy), ds, font=f_next_b, fill="#8e8e93", anchor="lm")
        d.text((x0 + 28 * S + dw + 14 * S, yy), t, font=f_next, fill="#f2f2f7", anchor="lm")

# ---- Goodreads: currently reading bar (location bilkul wahi, perfect hai) ----
book = load_book(_here)
if book:
    b_title, b_pct = book
    f_book = load_font(23 * S, "Medium")
    f_pct = load_font(23 * S, "Medium")

    bar_w = 480
    bar_h = 12
    bx0 = (W - bar_w) / 2
    y_label = 2430
    y_bar = y_label + 26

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

    d.rounded_rectangle(
        [bx0 * S, y_bar * S, (bx0 + bar_w) * S, (y_bar + bar_h) * S],
        radius=bar_h / 2 * S, fill="#3a3a3c",
    )
    fill_w = bar_w * b_pct / 100
    if fill_w > 0:
        d.rounded_rectangle(
            [bx0 * S, y_bar * S, (bx0 + max(fill_w, bar_h)) * S, (y_bar + bar_h) * S],
            radius=bar_h / 2 * S, fill="#e5774f",
        )

img.resize((W, H), Image.LANCZOS).save("wallpaper.png")