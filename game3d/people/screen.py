"""The call screen shown on the stand-in phone in the pictures. people/screen.py -> art/people/screen_call.png (the game draws its own)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H = 1080, 2300; i = Image.new("RGB", (W, H)); d = ImageDraw.Draw(i)
for y in range(H): t = y / H; d.line((0, y, W, y), fill=(int(20 + 26 * (1 - t)), int(26 + 32 * (1 - t)), int(33 + 38 * (1 - t))))
f = lambda s, w="Regular": ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", s, index=0 if w == "Regular" else 10)
def mid(y, s, font, c): w = d.textlength(s, font=font); d.text(((W - w) / 2, y), s, font=font, fill=c)
mid(330, "calling…", f(58), (190, 205, 215)); mid(410, "Maya", f(150), (250, 252, 255)); d.text((70, 60), "11:32", font=f(52), fill=(240, 245, 250)); d.text((880, 60), "6%", font=f(52), fill=(255, 120, 100))
for r, y0 in enumerate((1240, 1540)):
    for c in range(3): x = 230 + c * 310; d.ellipse((x - 105, y0 - 105, x + 105, y0 + 105), fill=(62, 74, 84)); d.rounded_rectangle((x - 34, y0 - 34, x + 34, y0 + 34), 16, outline=(235, 242, 248), width=8)
d.ellipse((435, 1840, 645, 2050), fill=(225, 58, 48)); d.rounded_rectangle((475, 1925, 605, 1965), 20, fill=(255, 245, 240)); d.rounded_rectangle((390, 2235, 690, 2247), 6, fill=(230, 236, 240)); i.save(Path(__file__).resolve().parents[1] / "art/people/screen_call.png")
