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
SELECTED_MONTHS = [1, 11, 12]  # Chaaho toh yahan months badal sakte ho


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


# 1) Width matched to lockscreen clock ("11:06" span on 1179px width)
cols = 7
size = 38
clock_left = 112
clock_right = W - 112
grid_w = clock_right - clock_left          # ~955px matching clock edges
gap = (grid_w - cols * size) / (cols - 1)
col_step = size + gap
x_start = clock_left

# 2) Vertical safe zone: clock ke neeche aur bottom widgets (~1930px) se upar, with breathing room
safe_top = 910
safe_bottom = 1888
meta_height = 44
max_content_h = safe_bottom - safe_top - meta_height

total_rows = 0
month_row_counts = []
for mo in SELECTED_MONTHS:
    start_col, days = calendar.monthrange(TARGET_YEAR, mo)
    rows = (start_col + days + cols - 1) // cols
    month_row_counts.append(rows)
    total_rows += rows

n_months = max(1, len(SELECTED_MONTHS))
top_weekday_gap = 34
title_to_grid = 28

# 3) Up-down (vertical) spacing between rows & months — extra generous for white circles
base_fixed = top_weekday_gap + n_months * title_to_grid
rem_h = max(180, max_content_h - base_fixed)
row_step = min(size + 30, max(size + 18, rem_h / (total_rows + 1.65 * max(0, n_months - 1))))
month_gap = row_step * 0.72

month_heights = [title_to_grid + r * row_step for r in month_row_counts]
total_months_h = sum(month_heights) + month_gap * max(0, n_months - 1)
full_grid_h = top_weekday_gap + total_months_h

# Push slightly lower inside safe band while keeping bottom widgets clear
y_week_top = safe_top + max(0, int((max_content_h - full_grid_h) * 0.65))

img = Image.new("RGB", (W * S, H * S), "#161616")
d = ImageDraw.Draw(img)

# 1) Letters +1pt larger than previous version
f_month = load_font(20 * S)
f_week = load_font(15 * S)
f_num = load_font(16 * S)
f_meta = load_font(20 * S)

# Top weekdays aligned to clock left/right edges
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

# 4) Year countdown placed lower, leaving a clean gap above bottom widgets
end_of_year = date(TARGET_YEAR, 12, 31)
days_left = max(0, (end_of_year - today_date).days)
label_text = f"{days_left} day left" if days_left == 1 else f"{days_left} days left"

last_dot_bottom = y_cursor - month_gap
y_meta = min(last_dot_bottom + 34, safe_bottom)

d.text(
    ((W / 2) * S, y_meta * S),
    label_text,
    font=f_meta,
    fill="#e5774f",
    anchor="mt",
)

img.resize((W, H), Image.LANCZOS).save("wallpaper.png")