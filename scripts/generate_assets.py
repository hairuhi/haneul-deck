"""Generate app icons and Xcode asset catalogs for Haneul Deck (하늘덱)."""

from __future__ import annotations

import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent


def lerp(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        int(round(c1[0] + (c2[0] - c1[0]) * t)),
        int(round(c1[1] + (c2[1] - c1[1]) * t)),
        int(round(c1[2] + (c2[2] - c1[2]) * t)),
    )


def render_haneul_deck_icon(size: int = 1024) -> Image.Image:
    """Create a crisp 1024x1024 RGB icon combining Haneul sky gradient with glowing frosted keycaps."""
    top = (25, 68, 152)     # deep crisp sky blue
    high = (68, 146, 224)   # Haneul day sky
    mid = (158, 198, 236)   # airy horizon mist
    low = (248, 200, 174)   # warm dawn/dusk horizon glow

    base = Image.new("RGBA", (size, size), (0, 0, 0, 255))
    px = base.load()
    for y in range(size):
        v = y / (size - 1)
        if v < 0.38:
            row_col = lerp(top, high, v / 0.38)
        elif v < 0.72:
            row_col = lerp(high, mid, (v - 0.38) / 0.34)
        else:
            row_col = lerp(mid, low, (v - 0.72) / 0.28)
        for x in range(size):
            u = x / (size - 1)
            # subtle horizon sun bloom near bottom-right
            dx = (u - 0.78) * 1.15
            dy = (v - 0.90) * 1.15
            bloom = math.exp(-(dx * dx + dy * dy) * 3.8) * 0.48
            rgb = lerp(row_col, (255, 240, 212), bloom)
            px[x, y] = (rgb[0], rgb[1], rgb[2], 255)

    # Soft cloud sheen across the middle
    cloud_layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cloud_layer)
    cd.ellipse((int(-size * 0.15), int(size * 0.42), int(size * 0.65), int(size * 0.80)), fill=(255, 255, 255, 72))
    cd.ellipse((int(size * 0.35), int(size * 0.34), int(size * 1.15), int(size * 0.72)), fill=(255, 255, 255, 58))
    cloud_layer = cloud_layer.filter(ImageFilter.GaussianBlur(radius=int(size * 0.055)))
    base = Image.alpha_composite(base, cloud_layer)

    # Ambient drop shadow under deck panel
    shadow_layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow_layer)
    pad = int(size * 0.14)
    sd.rounded_rectangle(
        (pad, pad + int(size * 0.025), size - pad, size - pad + int(size * 0.025)),
        radius=int(size * 0.14),
        fill=(14, 24, 52, 95),
    )
    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(radius=int(size * 0.03)))
    base = Image.alpha_composite(base, shadow_layer)

    # Frosted outer deck plate
    plate = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    pd = ImageDraw.Draw(plate)
    pd.rounded_rectangle(
        (pad, pad, size - pad, size - pad),
        radius=int(size * 0.14),
        fill=(255, 255, 255, 76),
        outline=(255, 255, 255, 190),
        width=max(2, int(size * 0.008)),
    )
    base = Image.alpha_composite(base, plate)

    # 3x2 grid of tactile Stream Deck keys (one Night-Sky active key with neon mint dot!)
    cols, rows = 3, 2
    inner_left = pad + int(size * 0.065)
    inner_top = pad + int(size * 0.115)
    inner_right = size - pad - int(size * 0.065)
    inner_bottom = size - pad - int(size * 0.115)
    gap = int(size * 0.042)
    cell_w = (inner_right - inner_left - gap * (cols - 1)) // cols
    cell_h = (inner_bottom - inner_top - gap * (rows - 1)) // rows
    key_radius = int(min(cell_w, cell_h) * 0.24)

    glow_layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_layer)
    keys_layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    kd = ImageDraw.Draw(keys_layer)

    accent_colors = [
        (255, 255, 255, 225),
        (17, 26, 51, 245),    # signature Haneul Tabs Night-Sky active key!
        (255, 255, 255, 225),
        (255, 255, 255, 215),
        (255, 255, 255, 215),
        (255, 255, 255, 215),
    ]

    for r in range(rows):
        for c in range(cols):
            idx = r * cols + c
            x0 = inner_left + c * (cell_w + gap)
            y0 = inner_top + r * (cell_h + gap)
            x1 = x0 + cell_w
            y1 = y0 + cell_h

            if idx == 1:
                # Subtle cyan neon aura around active key
                gd.rounded_rectangle(
                    (x0 - 8, y0 - 8, x1 + 8, y1 + 8),
                    radius=key_radius + 8,
                    fill=(0, 245, 212, 130),
                )
            elif idx == 4:
                gd.rounded_rectangle(
                    (x0 - 4, y0 - 4, x1 + 4, y1 + 4),
                    radius=key_radius + 4,
                    fill=(76, 155, 234, 110),
                )

            kd.rounded_rectangle(
                (x0, y0, x1, y1),
                radius=key_radius,
                fill=accent_colors[idx],
                outline=(255, 255, 255, 235) if idx != 1 else (0, 245, 212, 240),
                width=max(2, int(size * 0.006)),
            )

            # Minimal geometric icon symbol inside each key
            cx = (x0 + x1) // 2
            cy = (y0 + y1) // 2
            rad = int(min(cell_w, cell_h) * 0.19)
            if idx == 1:
                # Glowing neon play triangle inside Night-Sky active button
                pts = [(cx - rad // 2, cy - rad), (cx + rad, cy), (cx - rad // 2, cy + rad)]
                kd.polygon(pts, fill=(0, 245, 212, 255))
            elif idx == 0:
                kd.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=(76, 155, 234, 210))
            elif idx == 2:
                kd.rounded_rectangle((cx - rad, cy - rad // 2, cx + rad, cy + rad // 2), radius=rad // 3, fill=(155, 93, 229, 210))
            elif idx == 3:
                kd.rounded_rectangle((cx - rad, cy - rad, cx + rad, cy + rad), radius=rad // 3, fill=(17, 26, 51, 185))
            elif idx == 4:
                kd.rounded_rectangle((cx - rad, cy - rad // 3, cx + rad, cy + rad // 3), radius=rad // 4, fill=(0, 187, 249, 225))
            else:
                kd.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), outline=(241, 91, 181, 225), width=max(4, int(size * 0.012)))

    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(radius=int(size * 0.018)))
    base = Image.alpha_composite(base, glow_layer)
    base = Image.alpha_composite(base, keys_layer)

    # IMPORTANT: iOS AppIcon MUST be RGB (no alpha channel!)
    return base.convert("RGB")


def main() -> None:
    icon = render_haneul_deck_icon(1024)

    # iOS Asset Catalog
    xcassets = ROOT / "ios" / "HaneulDeck" / "Assets.xcassets"
    appicon_dir = xcassets / "AppIcon.appiconset"
    accent_dir = xcassets / "AccentColor.colorset"
    appicon_dir.mkdir(parents=True, exist_ok=True)
    accent_dir.mkdir(parents=True, exist_ok=True)

    appicon_path = appicon_dir / "AppIcon.png"
    icon.save(appicon_path, format="PNG")

    (xcassets / "Contents.json").write_text(
        json.dumps({"info": {"author": "xcode", "version": 1}}, indent=2) + "\n",
        encoding="utf-8",
    )
    (appicon_dir / "Contents.json").write_text(
        json.dumps(
            {
                "images": [
                    {
                        "filename": "AppIcon.png",
                        "idiom": "universal",
                        "platform": "ios",
                        "size": "1024x1024",
                    }
                ],
                "info": {"author": "xcode", "version": 1},
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (accent_dir / "Contents.json").write_text(
        json.dumps(
            {
                "colors": [
                    {
                        "color": {
                            "color-space": "srgb",
                            "components": {"alpha": "1.000", "blue": "0.918", "green": "0.608", "red": "0.298"},
                        },
                        "idiom": "universal",
                    }
                ],
                "info": {"author": "xcode", "version": 1},
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    # Windows Icons
    win_assets = ROOT / "windows" / "assets"
    win_assets.mkdir(parents=True, exist_ok=True)
    icon.resize((256, 256), Image.Resampling.LANCZOS).save(win_assets / "icon.png", format="PNG")
    icon.save(
        win_assets / "icon.ico",
        format="ICO",
        sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)],
    )

    print(f"Generated RGB iOS icon: {appicon_path} mode={icon.mode} size={icon.size}")
    print(f"Generated Windows icons in: {win_assets}")


if __name__ == "__main__":
    main()
