import os
import calendar
from datetime import datetime, date
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont

W, H, S = 1179, 2556, 2
MONTHS = ["JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE", "JULY",
          "AUGUST", "SEPTEMBER", "OCTOBER", "NOVEMBER", "DECEMBER"]
WEEKDAYS = ["M", "T", "W", "T", "F", "S", "S"]

tz = ZoneInfo("Asia/Kolkata")
now = datetime.now(tz)
TARGET_YEAR = now.year
SELECTED_MONTHS = [1, 11, 12]  # Chaaho toh [1, 2, ..., 12] kar sakte ho

FONT_CANDIDATES = [
    "SF-Pro-Display-Semibold.ttf",
    "Inter-SemiBold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
]
FONT_PATH = next((f for f in FONT_CANDIDATES if os.path.exists(f)), None)

size, gap, cols = 38, 18, 7
grid_w = cols * size + (cols - 1) * gap
x_start = (W - grid_w) / 2

row_step = size + gap
title_to_grid = 34
month_gap = 42
top_weekday_gap = 38

# Har month ki height (title + grid)
month_heights = []
total_h = 0
for mo in SELECTED_MONTHS:
    start_col, days = calendar.monthrange(TARGET_YEAR, mo)
    rows = (start_col + days + cols - 1) // cols
    mh = title_to_grid + rows * row_step
    month_heights.append(mh)
    total_h += mh + month_gap
total_h -= month_gap

# Total block height mein top weekday row bhi include
full_block_h = top_weekday_gap + total_h
y_week_top = max(830, (H - full_block_h) // 2 - 30)

img = Image.new("RGB", (W * S, H * S), "#161616")
d = ImageDraw.Draw(img)

f_month = ImageFont.truetype(FONT_PATH, 23 * S)
f_week  = ImageFont.truetype(FONT_PATH, 16 * S)
f_num   = ImageFont.truetype(FONT_PATH, 16 * S)
f_meta  = ImageFont.truetype(FONT_PATH, 18 * S)

# 1) Weekdays sirf ek baar sabse upar: M T W T F S S
for c, wd in enumerate(WEEKDAYS):
    wx = x_start + c * row_step + size / 2
    d.text((wx * S, y_week_top * S), wd, font=f_week, fill="#6e6e73", anchor="mm")

# 2) Months stacked ek ke neeche ek
y_cursor = y_week_top + top_weekday_gap
today_date = now.date()

for idx_m, mo in enumerate(SELECTED_MONTHS):
    start_col, days = calendar.monthrange(TARGET_YEAR, mo)
    m_label = MONTHS[mo - 1].capitalize()

    # Month Name
    d.text((x_start * S, y_cursor * S), m_label,
           font=f_month, fill="#e5774f" if mo == now.month and TARGET_YEAR == now.year else "#f2f2f7",
           anchor="lt")

    # Days Grid
    y_grid = y_cursor + title_to_grid
    for day in range(1, days + 1):
        cell_date = date(TARGET_YEAR, mo, day)
        idx = start_col + day - 1
        c, r = idx % cols, idx // cols
        cx = x_start + c * row_step + size / 2
        cy = y_grid + r * row_step + size / 2

        if cell_date < today_date:
            dot_r = size * 0.22
            d.ellipse([
                (cx - dot_r) * S, (cy - dot_r) * S,
                (cx + dot_r) * S, (cy + dot_r) * S
            ], fill="#48484a")
        elif cell_date == today_date:
            dot_r = size / 2
            d.ellipse([
                (cx - dot_r) * S, (cy - dot_r) * S,
                (cx + dot_r) * S, (cy + dot_r) * S
            ], fill="#e5774f")
            d.text((cx * S, cy * S), str(day), font=f_num, fill="#ffffff", anchor="mm")
        else:
            dot_r = size / 2
            d.ellipse([
                (cx - dot_r) * S, (cy - dot_r) * S,
                (cx + dot_r) * S, (cy + dot_r) * S
            ], fill="#f2f2f7")
            d.text((cx * S, cy * S), str(day), font=f_num, fill="#161616", anchor="mm")

    y_cursor += month_heights[idx_m] + month_gap

# Bottom progress caption
end_of_year = date(TARGET_YEAR, 12, 31)
start_of_year = date(TARGET_YEAR, 1, 1)
total_days_year = (end_of_year - start_of_year).days + 1
days_left = max(0, (end_of_year - today_date).days)
pct_done = int(round(((today_date - start_of_year).days + 1) / total_days_year * 100))

d.text(((W / 2) * S, (y_cursor + 12) * S),
       f"{days_left}d left · {pct_done}%",
       font=f_meta, fill="#e5774f", anchor="mt")

img.resize((W, H), Image.LANCZOS).save("wallpaper.png")