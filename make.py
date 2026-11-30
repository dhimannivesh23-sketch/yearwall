import os
import calendar
from datetime import datetime
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont

W, H, S = 1179, 2556, 2
MONTHS = ["JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE", "JULY",
          "AUGUST", "SEPTEMBER", "OCTOBER", "NOVEMBER", "DECEMBER"]
WEEKDAYS = ["M", "T", "W", "T", "F", "S", "S"]

# iPhone (SF Pro) jaisa clean font load karne ke liye fallback chain
# Agar repo mein 'SF-Pro.ttf' ya 'Inter-SemiBold.ttf' daaloge toh best result milega
FONT_CANDIDATES = [
    "SF-Pro-Display-Semibold.ttf",
    "Inter-SemiBold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
]
FONT_PATH = next((f for f in FONT_CANDIDATES if os.path.exists(f)), None)

now = datetime.now(ZoneInfo("Asia/Kolkata"))

# Chote dots aur thoda zyada spacing for a cleaner look
size, gap, cols = 42, 20, 7
grid_w = cols * size + (cols - 1) * gap
block_gap = 65
x_start = (W - (2 * grid_w + block_gap)) / 2
y_top = 890  # Lockscreen clock ke just neeche balanced position

img = Image.new("RGB", (W * S, H * S), "#161616") # Slightly deeper dark background
d = ImageDraw.Draw(img)

f_month = ImageFont.truetype(FONT_PATH, 26 * S)
f_week  = ImageFont.truetype(FONT_PATH, 16 * S)
f_num   = ImageFont.truetype(FONT_PATH, 18 * S)

for k in range(2):
    m0 = now.month - 1 + k
    yr, mo = now.year + m0 // 12, m0 % 12 + 1
    start_col, days = calendar.monthrange(yr, mo)
    bx = x_start + k * (grid_w + block_gap)

    # Month Title (Slightly tracked/spaced feel)
    month_title = " ".join(MONTHS[mo - 1]) if len(MONTHS[mo - 1]) <= 5 else MONTHS[mo - 1]
    d.text(((bx + grid_w / 2) * S, (y_top + 20) * S), MONTHS[mo - 1],
           font=f_month, fill="#e5774f" if k == 0 else "#f2f2f7", anchor="mm")

    # Weekdays Row (M T W T F S S)
    y_week = y_top + 68
    for c, wd in enumerate(WEEKDAYS):
        wx = bx + c * (size + gap) + size / 2
        d.text((wx * S, y_week * S), wd, font=f_week, fill="#6e6e73", anchor="mm")

    # Calendar Days
    y_grid_start = y_top + 105
    for day in range(1, days + 1):
        idx = start_col + day - 1
        c, r = idx % cols, idx // cols
        cx = bx + c * (size + gap) + size / 2
        cy = y_grid_start + r * (size + gap) + size / 2

        if k == 0 and day < now.day:
            # Beet chuki dates: Sirf ek chota minimal dot, bina number ke
            dot_r = (size * 0.24)  # Chota subtle dot
            d.ellipse([
                (cx - dot_r) * S, (cy - dot_r) * S,
                (cx + dot_r) * S, (cy + dot_r) * S
            ], fill="#48484a")
        else:
            # Aaj ki date (Orange) ya aane wali dates (Off-white)
            dot_r = size / 2
            if k == 0 and day == now.day:
                dot_color, txt_color = "#e5774f", "#ffffff"
            else:
                dot_color, txt_color = "#f2f2f7", "#161616"

            d.ellipse([
                (cx - dot_r) * S, (cy - dot_r) * S,
                (cx + dot_r) * S, (cy + dot_r) * S
            ], fill=dot_color)
            d.text((cx * S, cy * S), str(day), font=f_num, fill=txt_color, anchor="mm")

img.resize((W, H), Image.LANCZOS).save("wallpaper.png")