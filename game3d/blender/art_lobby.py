"""Pictures for the lobby of the Marlow: python3 art_lobby.py [name...]. Writes art/lobby_*.png"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from art import ART

SANS = "/System/Library/Fonts/HelveticaNeue.ttc"                # 0 regular, 10 medium, 7 light
face = lambda size, index=0: ImageFont.truetype(SANS, size, index=index)


def laptop():
    """Sam's laptop on the sound desk, locked. The screen is 306 by 196 mm: 1600 pixels across is sharp from a hand away."""
    W, H = 1600, 1024
    y, x = np.mgrid[0:H, 0:W].astype(float)
    x, y = x / W, y / H
    # the wallpaper it came with: long folds, nearly black at this time of night
    f = 0.5 + 0.5 * np.sin(5.2 * x + 3.1 * y + 1.3 * np.sin(2.6 * x - 1.7 * y))
    g = 0.5 + 0.5 * np.sin(3.4 * x - 4.6 * y + 1.8 * np.sin(1.9 * x + 2.2 * y) + 1.0)
    im = np.stack([14 + 16 * f + 8 * g, 24 + 24 * f + 16 * g, 46 + 42 * f + 22 * g], 2)
    im *= (1 - 0.45 * np.clip(np.hypot((x - 0.5) * 1.1, y - 0.45), 0, 1) ** 1.6)[..., None]
    im += np.random.default_rng(7).normal(0, 0.8, im.shape)       # no bands in the dark
    im = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im, "RGBA")
    white, soft = (232, 238, 248, 255), (198, 210, 230, 255)
    d.text((W / 2, 232), "11:14", font=face(236, 7), fill=white, anchor="mm")
    # his message, on a card
    d.rounded_rectangle((330, 428, W - 330, 650), 30, fill=(8, 12, 24, 170), outline=(150, 170, 205, 60), width=2)
    d.text((W / 2, 500), "Please leave the lid open.", font=face(74, 10), fill=white, anchor="mm")
    d.text((W / 2, 590), "S.", font=face(66, 10), fill=soft, anchor="mm")
    # who is asked for a password
    d.ellipse((W / 2 - 46, 706, W / 2 + 46, 798), fill=(70, 88, 122, 255))
    d.text((W / 2, 753), "SD", font=face(40, 10), fill=white, anchor="mm")
    d.text((W / 2, 834), "Sound desk", font=face(38, 10), fill=soft, anchor="mm")
    d.rounded_rectangle((W / 2 - 190, 868, W / 2 + 190, 926), 29, fill=(8, 12, 24, 150), outline=(150, 170, 205, 90), width=2)
    d.text((W / 2 - 162, 897), "Password", font=face(30), fill=(150, 165, 192, 255), anchor="lm")
    # plugged in, and full
    d.rounded_rectangle((W - 126, 38, W - 62, 68), 8, outline=soft, width=3)
    d.rounded_rectangle((W - 120, 44, W - 68, 62), 4, fill=soft)
    d.rectangle((W - 60, 47, W - 55, 59), fill=soft)
    d.text((W - 140, 53), "100%", font=face(30), fill=soft, anchor="rm")
    im.save(ART / "lobby_laptop.png")


if __name__ == "__main__":
    for t in sys.argv[1:] or ["laptop"]:
        globals()[t]()
