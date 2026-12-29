"""Draw one clean and one deliberately bad poster for testing. Run: python examples/make_posters.py"""
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

here = Path(__file__).parent


def font(size, bold=True):
    for name in (("arialbd.ttf" if bold else "arial.ttf"), "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


good = Image.new("RGB", (1080, 1350), "#f4efe4")
d = ImageDraw.Draw(good)
d.rectangle((0, 0, 1080, 610), fill="#123c37")
d.ellipse((330, 120, 750, 540), fill="#f4efe4")
d.ellipse((400, 190, 680, 470), fill="#d9672b")
d.text((80, 690), "Couscous\ndu vendredi", font=font(128), fill="#123c37", spacing=6)
d.text((80, 1010), "18 DT, sur place ou à emporter", font=font(48, False), fill="#123c37")
d.rectangle((80, 1130, 1000, 1260), fill="#d9672b")
d.text((120, 1162), "Réservez : 20 000 000", font=font(60), fill="white")
good.save(here / "bonne-affiche.png")

random.seed(3)
bad = Image.new("RGB", (560, 700), "#ff3df2")
d = ImageDraw.Draw(bad)
colors = ["#ff0000", "#ffee00", "#00c8ff", "#00ff37", "#7a00ff", "#ff7b00", "#0026ff", "#ff0099"]
for _ in range(420):
    x, y, r = random.randrange(560), random.randrange(700), random.randrange(6, 34)
    d.ellipse((x - r, y - r, x + r, y + r), fill=random.choice(colors), outline=random.choice(colors), width=3)
for y in range(20, 690, 44):
    d.text((random.randrange(10, 60), y), random.choice(["PROMO PROMO !!!", "Super Prix Choc", "Quallité garantit", "Venez vite 100%"]), font=font(36), fill=random.choice(colors))
bad.filter(ImageFilter.GaussianBlur(1.1)).save(here / "mauvaise-affiche.jpg", quality=18)
print("2 posters written to", here)
