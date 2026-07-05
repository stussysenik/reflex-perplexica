"""Generate the checked-in PWA icon set (run: uv run python scripts/gen_icons.py).

A geometric FYOA mark — Carbon blue rounded square, white "F" — rendered at every
size the manifest and iOS need. Regenerate rather than hand-edit.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

CARBON_BLUE = (15, 98, 254)  # #0f62fe — matches manifest theme_color
OUT = Path(__file__).resolve().parent.parent / "assets" / "icons"
FONT = "/System/Library/Fonts/Helvetica.ttc"


def _mark(size: int, *, maskable: bool = False, radius_ratio: float = 0.22) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    radius = 0 if maskable else int(size * radius_ratio)
    draw.rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=CARBON_BLUE)
    # Maskable icons must keep content in the central 80% safe zone.
    glyph_scale = 0.5 if maskable else 0.58
    font = ImageFont.truetype(FONT, int(size * glyph_scale), index=1)  # index 1 = bold
    box = draw.textbbox((0, 0), "F", font=font)
    x = (size - (box[2] - box[0])) / 2 - box[0]
    y = (size - (box[3] - box[1])) / 2 - box[1]
    draw.text((x, y), "F", font=font, fill="white")
    return img


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    _mark(192).save(OUT / "icon-192.png")
    _mark(512).save(OUT / "icon-512.png")
    _mark(512, maskable=True).save(OUT / "icon-512-maskable.png")
    _mark(180).convert("RGB").save(OUT / "apple-touch-icon.png")
    print(f"wrote 4 icons to {OUT}")


if __name__ == "__main__":
    main()
