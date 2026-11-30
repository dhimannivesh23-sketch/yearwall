import calendar
from datetime import datetime
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont

W, H, S = 1179, 2556, 2
MONTHS = ["JANUARY","FEBRUARY","MARCH","APRIL","MAY","JUNE","JULY",
          "AUGUST","SEPTEMBER","OCTOBER","NOVEMBER","DECEMBER"]
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

now = datetime.now(ZoneInfo("Asia/Kolkata"))
size, gap, cols = 54, 12, 7
grid_w = cols * size + (cols - 1) * gap
block_gap = 40
x_start = (W - (2 * grid_w + block_gap)) / 2
y_top = 880

img = Image.new("RGB", (W * S, H * S), "#1c1c1c")
d = ImageDraw.Draw(img)
f_month = ImageFont.truetype(FONT, 30 * S)
f_num = ImageFont.truetype(FONT, 21 * S)

for k in range(2):
    m0 = now.month - 1 + k
    yr, mo = now.year + m0 // 12, m0 % 12 + 1
    start_col, days = calendar.monthrange(yr, mo)
    bx = x_start + k * (grid_w + block_gap)

    d.text(((bx + grid_w / 2) * S, (y_top + 25) * S), MONTHS[mo - 1],
           font=f_month, fill="#e5774f" if k == 0 else "#ffffff", anchor="mm")

    for day in range(1, days + 1):
        idx = start_col + day - 1
        c, r = idx % cols, idx // cols
        x = bx + c * (size + gap)
        y = y_top + 75 + r * (size + gap)
        if k == 0 and day < now.day:    dot, txt = "#555555", "#ffffff"
        elif k == 0 and day == now.day: dot, txt = "#e5774f", "#ffffff"
        else:                           dot, txt = "#fafafa", "#1c1c1c"
        d.ellipse([x * S, y * S, (x + size) * S, (y + size) * S], fill=dot)
        d.text(((x + size / 2) * S, (y + size / 2) * S), str(day),
               font=f_num, fill=txt, anchor="mm")

img.resize((W, H), Image.LANCZOS).save("wallpaper.png")
