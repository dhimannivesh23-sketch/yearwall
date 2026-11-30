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
SELECTED_MONTHS = [1, 11, 12]  # Yahan apne hisaab se months badal sakte ho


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
            return ImageFont.truetype(path, px_size)
    return ImageFont.load_default()


# Sideways stretch ke liye wide horizontal grid
cols = 7
side_margin = 68                  # Kam side margin -> sideways zyada stretch
grid_w = W - 2 * side_margin      # ~1043px wide
size = 44
gap = (grid_w - cols * size) / (cols - 1)  # ~129px horizontal gap between columns
col_step = size + gap
row_step = size + 20              # Compact vertical rows

x_start = side_margin
title_to_grid = 32
month_gap = 28
top_weekday_gap = 36

month_heights = []
total_h = 0
for mo in SELECTED_MONTHS:
    start_col, days = calendar.monthrange(TARGET_YEAR, mo)
    rows = (start_col + days + cols - 1) // cols
    mh = title_to_grid + rows * row_step
    month_heights.append(mh)
    total_h += mh + month_gap
total_h -= month_gap

# Clock (~840px) ke neeche aur bottom widgets (~1910px) ke andar safe placement
safe_top = 875
safe_bottom = 1850
full_block_h = top_weekday_gap + total_h
y_week_top = max(safe_top, min(safe_bottom - full_block_h, (safe_top + safe_bottom - full_block_h) // 2))

img = Image.new("RGB", (W * S, H * S), "#161616")
d = ImageDraw.Draw(img)

f_month = load_font(22 * S)
f_week = load_font(16 * S)
f_num = load_font(16 * S)
f_meta = load_font(19 * S)

# Weekdays sirf ek baar sabse upar
for c, wd in enumerate(WEEKDAYS):
    wx = x_start + c * col_step + size / 2
    d.text((wx * S, y_week_top * S), wd, font=f_week, fill="#7a7a80", anchor="mm")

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
            dot_r = size * 0.20
            d.ellipse(
                [(cx - dot_r) * S, (cy - dot_r) * S, (cx + dot_r) * S, (cy + dot_r) * S],
                fill="#48484a",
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

# Year countdown: current year (31 Dec) ke bache hue din
end_of_year = date(TARGET_YEAR, 12, 31)
days_left = max(0, (end_of_year - today_date).days)
label_text = f"{days_left} day left" if days_left == 1 else f"{days_left} days left"

# Widgets ke just upar clean placement
y_meta = min(y_cursor + 10, 1875)
d.text(
    ((W / 2) * S, y_meta * S),
    label_text,
    font=f_meta,
    fill="#e5774f",
    anchor="mt",
)

img.resize((W, H), Image.LANCZOS).save("wallpaper.png")