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


# 1) Clock width alignment (1179px screen par ~135px left/right margin)
cols = 7
x_start = 135
grid_w = W - 2 * x_start          # 909px wide, aligned with clock edges
size = 28                         # Compact dot/circle size jaise reference mein hai
gap = (grid_w - cols * size) / (cols - 1)
col_step = size + gap

# 2) Compact vertical rhythm taaki sab kuch widgets se upar clean aaye
top_weekday_gap = 34
title_to_grid = 26
row_step = 48                     # Clean vertical spacing between rows
month_gap = 32                    # Clean gap between months

# Total height calculate karke clock (~850px) ke neeche aur widgets (~1920px) se upar rakhna
month_heights = []
total_months_h = 0
for mo in SELECTED_MONTHS:
    start_col, days = calendar.monthrange(TARGET_YEAR, mo)
    rows = (start_col + days + cols - 1) // cols
    mh = title_to_grid + (rows - 1) * row_step + size
    month_heights.append(mh)
    total_months_h += mh

total_months_h += month_gap * max(0, len(SELECTED_MONTHS) - 1)
countdown_gap = 34
countdown_h = 34
full_block_h = top_weekday_gap + total_months_h + countdown_gap + countdown_h

# Safe vertical band: y = 890 (clock ke neeche) se y = 1860 (widgets ke upar)
y_week_top = max(890, min(1860 - full_block_h, 910))

img = Image.new("RGB", (W * S, H * S), "#161616")
d = ImageDraw.Draw(img)

# 1pt larger crisp sizes
f_month = load_font(20 * S)
f_week = load_font(16 * S)
f_num = load_font(14 * S)
f_meta = load_font(20 * S)

# Top weekdays row (M T W T F S S) aligned with clock width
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
            dot_r = size * 0.22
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

# Last dot ka exact bottom y, uske neeche clean gap mein "<N> days left"
last_dot_bottom = y_cursor - month_gap
y_meta = last_dot_bottom + countdown_gap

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