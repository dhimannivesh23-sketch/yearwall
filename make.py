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


# Red box horizontal proportion (centered cleanly inside screen)
cols = 7
box_left = 205
box_right = W - 164              # ~810px proportional width inside red box
grid_w = box_right - box_left
size = 42                        # Clean, readable circle size
gap = (grid_w - cols * size) / (cols - 1)
col_step = size + gap
x_start = box_left

# Red box vertical proportion (clock ke neeche se bottom widgets ke upar tak)
box_top = 920
box_bottom = 1845
meta_gap = 26
meta_h = 34
max_content_h = (box_bottom - meta_gap - meta_h) - box_top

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

base_fixed = top_weekday_gap + n_months * title_to_grid
rem_h = max(180, max_content_h - base_fixed)
row_step = min(size + 14, max(size + 8, rem_h / (total_rows + 1.45 * max(0, n_months - 1))))
month_gap = row_step * 0.65

month_heights = [title_to_grid + r * row_step for r in month_row_counts]
total_months_h = sum(month_heights) + month_gap * max(0, n_months - 1)
full_grid_h = top_weekday_gap + total_months_h

# Center vertically inside the red box proportion
y_week_top = box_top + max(0, (max_content_h - full_grid_h) // 2)

img = Image.new("RGB", (W * S, H * S), "#161616")
d = ImageDraw.Draw(img)

f_month = load_font(23 * S)
f_week = load_font(18 * S)
f_num = load_font(18 * S)
f_meta = load_font(23 * S)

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
        else:
            dot_r = size / 2
            d.ellipse(
                [(cx - dot_r) * S, (cy - dot_r) * S, (cx + dot_r) * S, (cy + dot_r) * S],
                fill="#f2f2f7",
            )
            d.text((cx * S, cy * S), str(day), font=f_num, fill="#161616", anchor="mm")

    y_cursor += month_heights[idx_m] + month_gap

# Year countdown placed cleanly below the last row and well above bottom widgets
last_dot_bottom = y_cursor - month_gap
y_meta = min(last_dot_bottom + meta_gap, box_bottom - 6)

end_of_year = date(TARGET_YEAR, 12, 31)
days_left = max(0, (end_of_year - today_date).days)
label_text = f"{days_left} day left" if days_left == 1 else f"{days_left} days left"

d.text(
    ((x_start + grid_w / 2) * S, y_meta * S),
    label_text,
    font=f_meta,
    fill="#e5774f",
    anchor="mt",
)

img.resize((W, H), Image.LANCZOS).save("wallpaper.png")