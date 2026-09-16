"""Generate JARA-style color-tile buttons: PNG preview + .webp static-sticker tiles.
PNG  -> visual preview
webp -> usable as Telegram Custom Emoji tile button background
"""
import os, math
from PIL import Image, ImageDraw, ImageFont

PALETTE = {
    "red":    ("#f0424a", "#d92b32"),
    "green":  ("#31c46b", "#1f9e52"),
    "blue":   ("#3b82f6", "#2563eb"),
    "purple": ("#a855f7", "#7c3aed"),
    "orange": ("#f97316", "#ea580c"),
}

LABELS = {
    "JOIN VC": "green", "BATCH 200": "blue", "MY ROOMS": "green",
    "PREMIUM": "red", "GLITCH ALL": "blue", "LEAVE ALL": "red",
    "OWNER PANEL": "red", "HOME": "green",
    "30 DAYS": "red", "90 DAYS": "green", "365 DAYS": "blue",
    "GRANT": "green", "REVOKE": "red", "STATS": "blue", "CANCEL": "red",
}
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SIZE = 512


def hex2rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


def vgradient(size, c_top, c_bot, radius, transparent_corners):
    t_rgb, b_rgb = hex2rgb(c_top), hex2rgb(c_bot)
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for y in range(size):
        tt = y / max(size - 1, 1)
        r = int(t_rgb[0] + (b_rgb[0]-t_rgb[0])*tt)
        g = int(t_rgb[1] + (b_rgb[1]-t_rgb[1])*tt)
        b = int(t_rgb[2] + (b_rgb[2]-t_rgb[2])*tt)
        d.line([(0, y), (size, y)], fill=(r, g, b, 255))
    if transparent_corners:
        mask = Image.new("L", (size, size), 0)
        md = ImageDraw.Draw(mask)
        md.rounded_rectangle([0, 0, size-1, size-1], radius=radius, fill=255)
        img.putalpha(mask)
    return img


def overlay(label, img, fs=96):
    d = ImageDraw.Draw(img)
    glow = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.rectangle([0, 0, SIZE, 44], fill=(255, 255, 255, 40))
    gd.rectangle([0, SIZE-44, SIZE, SIZE], fill=(0, 0, 0, 50))
    img = Image.alpha_composite(img, glow)
    d = ImageDraw.Draw(img)
    txt = label.upper()
    font = ImageFont.truetype(FONT, fs)
    while True:
        bbox = d.textbbox((0, 0), txt, font=font)
        tw = bbox[2] - bbox[0]
        if tw < SIZE - 80 or fs <= 30:
            break
        fs -= 4
        font = ImageFont.truetype(FONT, fs)
    bbox = d.textbbox((0, 0), txt, font=font)
    tw, th = bbox[2]-bbox[0], bbox[3]-bbox[1]
    x = (SIZE - tw)//2 - bbox[0]
    y = (SIZE - th)//2 - bbox[1]
    d.text((x+4, y+5), txt, font=font, fill=(0, 0, 0, 120))
    d.text((x, y), txt, font=font, fill=(255, 255, 255, 255))
    return img


def main(out_dir, sticker_dir):
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(sticker_dir, exist_ok=True)
    for label, color in LABELS.items():
        c_top, c_bot = PALETTE[color]
        fname = label.lower().replace(" ", "_")
        # PNG preview (transparent rounded corners)
        base_img = vgradient(SIZE, c_top, c_bot, radius=64, transparent_corners=True)
        base_img = overlay(label, base_img)
        base_img.save(os.path.join(out_dir, fname + ".png"))
        # webp static-sticker tile (opaque, rounded) -> usable as custom-emoji bg
        tile = vgradient(SIZE, c_top, c_bot, radius=48, transparent_corners=True)
        tile = overlay(label, tile)
        tile.save(os.path.join(sticker_dir, fname + ".webp"))
    print("OK: %d PNG + %d WEBP tiles" % (len(LABELS), len(LABELS)))


if __name__ == "__main__":
    import sys
    main(sys.argv[1] if len(sys.argv) > 1 else "tiles",
         sys.argv[2] if len(sys.argv) > 2 else "tiles_webp")
