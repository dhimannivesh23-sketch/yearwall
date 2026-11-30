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
SELECTED_MONTHS = [1, 11, 12]


def load_font(px_size):
    candidates = [
        "SF-Pro-Display-Semibold.ttf",
        "SF-Pro.ttf",
        "Inter-SemiBold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, int(round(px_size)))
    return ImageFont.load_default()


# Clock width ke saath align + 0.5 size kam
cols = 7
x_start = 114
grid_w = W - 2 * x_start          # 951px wide
size = 44                         # 0.5 step down from 46
gap = (grid_w - cols * size) / (cols - 1)
col_step = size + gap

top_weekday_gap = 36
title_to_grid = 28
row_step = 53                     # Thoda compact taaki days left upar aaye
month_gap = 22

month_heights = []
total_months_h = 0
for mo in SELECTED_MONTHS:
    start_col, days = calendar.monthrange(TARGET_YEAR, mo)
    rows = (start_col + days + cols - 1) // cols
    mh = title_to_grid + (rows - 1) * row_step + size
    month_heights.append(mh)
    total_months_h += mh

total_months_h += month_gap * max(0, len(SELECTED_MONTHS) - 1)
countdown_gap = 26                # Days left ko widgets se upar clean gap dene ke liye
countdown_h = 34
full_block_h = top_weekday_gap + total_months_h + countdown_gap + countdown_h

# Safe vertical zone: clock ke neeche aur widgets (~1925) se upar
y_week_top = max(895, min(1870 - full_block_h, 900))

img = Image.new("RGB", (W * S, H * S), "#161616")
d = ImageDraw.Draw(img)

# 0.5 size kam font sizes
f_month = load_font(24.5 * S)
f_week = load_font(19.5 * S)
f_num = load_font(19.5 * S)
f_meta = load_font(24.0 * S)

# Top weekdays (ek baar)
for c, wd in enumerate(WEEKDAYS):
    wx = x_start + c * col_step + size / 2
    d.text((wx * S, y_week_top * S), wd, font=f_week, fill="#8e8e93", anchor="mm")

y_cursor = y_week_top + top_weekday_gap
today_date = now.date()

for idx_m, mo in enumerate(SELECTED_MONTHS):
    start_col, days = calendar.monthrange(TARGET_YEAR, mo)
    m_label = MONTHS[mo - 1].capitalize()

    d.text(
        (x_start * S, y_cursor * S),
        m_label,
        font=f_month,
        fill="#e5774f" if (mo == now.month and TARGET_YEAR == now.year) else "#f2f2f7",
        anchor="lt",
    )

    y_grid = y_cursor + title_to_grid
    for day in range(1, days + 1):
        cell_date = date(TARGET_YEAR, mo, day)
        idx = start_col + day - 1
        c, r = idx % cols, idx // cols
        cx = x_start + c * col_step + size / 2
        cy = y_grid + r * row_step + size / 2

        if cell_date < today_date:
            dot_r = size * 0.25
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
        else:
            dot_r = size / 2
            d.ellipse(
                [(cx - dot_r) * S, (cy - dot_r) * S, (cx + dot_r) * S, (cy + dot_r) * S],
                fill="#f2f2f7",
            )
            d.text((cx * S, cy * S), str(day), font=f_num, fill="#161616", anchor="mm")

    y_cursor += month_heights[idx_m] + month_gap

# Aakhiri row ke thoda upar/clean gap mein "<N> days left" (widgets se safe upar)
last_dot_bottom = y_cursor - month_gap
y_meta = min(last_dot_bottom + countdown_gap, 1875)

end_of_year = date(TARGET_YEAR, 12, 31)
days_left = max(0, (end_of_year - today_date).days)
label_text = f"{days_left} day left" if days_left == 1 else f"{days_left} days left"

d.text(
    ((W / 2) * S, y_meta * S),
    label_text,
    font=f_meta,
    fill="#e5774f",
    anchor="mt",
)

img.resize((W, H), Image.LANCZOS).save("wallpaper.png")