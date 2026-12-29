"""Generate the original HarborOps editorial image variants.

The artwork is deterministic and is authored for problem 19138. It contains no
third-party imagery, real people, real facilities, or production data.
"""

from __future__ import annotations

import random
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "workspace" / "dispatch" / "static" / "dispatch" / "img"
WIDTHS = (240, 480, 960)
SEED = 19138


def vertical_gradient(size: tuple[int, int], top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    width, height = size
    image = Image.new("RGB", size)
    pixels = image.load()
    for y in range(height):
        ratio = y / max(1, height - 1)
        color = tuple(round(top[i] + (bottom[i] - top[i]) * ratio) for i in range(3))
        for x in range(width):
            pixels[x, y] = color
    return image


def draw_harbor(width: int = 1920, height: int = 720) -> Image.Image:
    rng = random.Random(SEED)
    image = vertical_gradient((width, height), (244, 207, 165), (189, 224, 217))
    draw = ImageDraw.Draw(image, "RGBA")

    horizon = int(height * 0.56)
    draw.ellipse((width * 0.76, height * 0.10, width * 0.76 + 136, height * 0.10 + 136), fill=(255, 225, 177, 235))

    # Distant hills.
    draw.polygon(
        [(0, horizon), (0, horizon - 120), (width * 0.15, horizon - 172), (width * 0.31, horizon - 88), (width * 0.46, horizon - 142), (width * 0.62, horizon - 66), (width, horizon - 120), (width, horizon)],
        fill=(126, 169, 161, 145),
    )
    draw.polygon(
        [(0, horizon), (0, horizon - 62), (width * 0.20, horizon - 100), (width * 0.40, horizon - 35), (width * 0.67, horizon - 82), (width, horizon - 35), (width, horizon)],
        fill=(86, 137, 131, 155),
    )

    # Water and reflections.
    water_top = horizon
    water = Image.new("RGBA", (width, height - water_top), (24, 101, 101, 255))
    image.paste(water, (0, water_top), water)
    for index in range(26):
        y = water_top + int((height - water_top) * (index + 1) / 28)
        shade = 108 + (index % 4) * 14
        draw.line(
            [(0, y), (width, y)],
            fill=(45 + index * 2, 118 + index, 113 + index, 70),
            width=max(2, height // 180),
        )
    for _ in range(48):
        x = rng.randint(0, width - 80)
        y = rng.randint(water_top + 20, height - 18)
        length = rng.randint(30, 150)
        draw.line([(x, y), (x + length, y)], fill=(250, 215, 166, rng.randint(30, 90)), width=3)

    # Quay wall.
    draw.rectangle((width * 0.10, horizon - 34, width, horizon + 24), fill=(54, 79, 75, 255))
    draw.rectangle((width * 0.10, horizon - 34, width, horizon - 22), fill=(226, 189, 125, 255))

    # Gantry cranes.
    crane_color = (30, 72, 67, 255)
    for idx, x in enumerate((width * 0.28, width * 0.52, width * 0.73)):
        top = horizon - 250 - (idx % 2) * 38
        draw.rectangle((x, top + 70, x + 26, horizon - 20), fill=crane_color)
        draw.rectangle((x + 180, top + 70, x + 206, horizon - 20), fill=crane_color)
        draw.rectangle((x - 25, top, x + 240, top + 28), fill=crane_color)
        draw.line([(x + 100, top + 28), (x + 270, top + 140)], fill=crane_color, width=16)
        draw.line([(x + 100, top + 28), (x - 45, top + 135)], fill=crane_color, width=16)
        draw.line([(x + 140, top + 28), (x + 140, top + 170)], fill=(196, 110, 54, 255), width=7)
        draw.rectangle((x + 122, top + 170, x + 158, top + 198), fill=(217, 101, 50, 255))

    # Container stacks on the apron.
    palette = [
        (188, 80, 47, 255),
        (20, 93, 84, 255),
        (213, 152, 54, 255),
        (80, 112, 106, 255),
        (229, 197, 137, 255),
    ]
    base_y = horizon - 30
    for column in range(22):
        x = width * 0.18 + column * width * 0.031
        levels = rng.choice((1, 2, 2, 3, 3, 4))
        for level in range(levels):
            y = base_y - (level + 1) * 32
            color = rng.choice(palette)
            draw.rectangle((x, y, x + width * 0.027, y + 28), fill=color)
            draw.line((x + 5, y + 5, x + 5, y + 23), fill=(255, 255, 255, 60), width=2)
            for stripe in range(1, 5):
                sx = x + stripe * width * 0.005
                draw.line((sx, y + 5, sx, y + 23), fill=(0, 0, 0, 40), width=2)

    # Moored barges in the foreground.
    for idx, (bx, bw) in enumerate(((width * 0.16, width * 0.26), (width * 0.57, width * 0.19))):
        by = height - 145 + idx * 34
        draw.polygon(
            [(bx, by), (bx + bw, by), (bx + bw - 54, by + 58), (bx + 62, by + 58)],
            fill=(24, 47, 44, 255),
        )
        draw.rectangle((bx + bw * 0.40, by - 42, bx + bw * 0.68, by + 2), fill=(245, 237, 219, 255))
        draw.rectangle((bx + bw * 0.44, by - 32, bx + bw * 0.64, by - 18), fill=(14, 91, 82, 255))
        draw.line((bx + bw * 0.47, by - 48, bx + bw * 0.47, by - 90), fill=(40, 72, 68, 255), width=5)
        draw.line((bx + bw * 0.48, by - 70, bx + bw * 0.61, by - 58), fill=(217, 101, 50, 255), width=5)

    # Foreground bird marks.
    for _ in range(8):
        bx = rng.randint(int(width * 0.05), int(width * 0.9))
        by = rng.randint(int(height * 0.12), int(height * 0.34))
        span = rng.randint(9, 18)
        draw.arc((bx - span, by - span // 2, bx, by + span // 2), 200, 340, fill=(45, 71, 67, 150), width=3)
        draw.arc((bx, by - span // 2, bx + span, by + span // 2), 200, 340, fill=(45, 71, 67, 150), width=3)
    return image


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    master = draw_harbor()
    for width in WIDTHS:
        height = round(width * 3 / 8)
        resized = master.resize((width, height), Image.Resampling.LANCZOS)
        jpg_path = OUT_DIR / f"berth-hero-{width}.jpg"
        webp_path = OUT_DIR / f"berth-hero-{width}.webp"
        resized.save(jpg_path, format="JPEG", quality=84, optimize=True, progressive=True)
        resized.save(webp_path, format="WEBP", quality=82, method=6)
        print(f"{jpg_path.name}: {width}x{height}, {jpg_path.stat().st_size} bytes")
        print(f"{webp_path.name}: {width}x{height}, {webp_path.stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
