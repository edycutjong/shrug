"""Cuts the two pictures of the Meko block from docs/architecture.png: with Meko, and without it.

    python3 build/web/scripts/make_plan.py        needs Pillow

The second one is made from the same picture: the lower strip ("this is left") on the street, and the
pipes as empty outlines.
"""

from pathlib import Path

from PIL import Image, ImageOps

HERE = Path(__file__).resolve().parents[1]
full = Image.open(HERE.parent / "docs" / "architecture.png").convert("RGB")
W, TOP, GROUND, END = 2400, 249, 872, 1650  # the street starts, the ground starts, the last pipe ends
PAPER, GHOST = (228, 234, 227), (179, 192, 182)

with_meko = full.crop((0, TOP, W, END))

# the street without Meko: its words at the height of the first picture's, its figures on the ground line
without = with_meko.copy()
words = full.crop((0, 1950, W, 2112))
figures = full.crop((0, 2080, W, 2266))
panel = full.crop((0, 1952, W, 1953)).resize((W, GROUND - TOP))  # one row of the panels, drawn out
LOW, PUMP = 2112 - 2080, (1150, 1320)  # the second line of words ends below the top of the pump
words.paste(panel.crop((*PUMP[:1], 0, PUMP[1], LOW)), (PUMP[0], words.height - LOW))
without.paste(panel, (0, 0))
without.paste(words, (0, 351 - 1986 + 1950 - TOP))
foot = GROUND - TOP - figures.height + 11
without.paste(figures.crop((0, LOW, W, figures.height)), (0, foot + LOW))
without.paste(figures.crop((PUMP[0], 0, PUMP[1], LOW)), (PUMP[0], foot))
ground = ImageOps.colorize(
    ImageOps.grayscale(full.crop((0, GROUND + 11, W, END))), PAPER, GHOST, blackpoint=30, whitepoint=236
)
without.paste(ground, (0, GROUND + 11 - TOP))

for name, picture in (("with", with_meko), ("without", without)):
    out = HERE / "public" / f"plan-{name}.png"
    picture.quantize(colors=64, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(
        out, optimize=True
    )
    print(out.name, picture.size, out.stat().st_size)
