#!/usr/bin/env python3
"""Draws Yao's original artwork from brand.toml: the mark, every app icon, the symbols, stickers, the welcome and
store pictures, and the notification sound. Overwrites upstream's files in place, keeping each file's size.

The mark: a tap (a dot) and two ripples going out from it. Drawn here from geometry, no font, no Yo artwork.
Pictures of the app (intro_*, store screenshots) are drawn mock-ups of the list; retake them from the running app
before a store release (docs/MANUAL_STEPS.md).

usage: python3 -I dev/brand_assets.py        (needs Pillow; text uses Montserrat Bold, OFL, from the repo)
"""

from __future__ import annotations

import json
import math
import re
import struct
import sys
import tomllib
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
if sys.platform == "win32" and not str(ROOT).startswith("\\\\?\\"):
    ROOT = Path("\\\\?\\" + str(ROOT))   # paths past Windows' 260 characters
BRAND = tomllib.loads((ROOT / "brand.toml").read_text(encoding="utf-8"))["brand"]
NAME, TAP = BRAND["name"], BRAND["tap_word"]
FONT = ROOT / "apps/ios/YoApp/Resources/Montserrat-Bold.ttf"
IOS = ROOT / "apps/ios/YoApp"
RES = IOS / "Resources"
AND = ROOT / "apps/android/app/src/main/res"
FASTLANE = ROOT / "apps/android/app/fastlane/metadata/android/en-US/images"


def hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


C1, C2 = hex_rgb(BRAND["color"]), hex_rgb(BRAND["color_alt"])
WHITE = (255, 255, 255)
# Row colours of the mock list (Flat UI, as the app's rows; the first is the brand's).
ROWS = [C1, (26, 188, 156), (46, 204, 113), (52, 152, 219), C2, (241, 196, 15), (52, 73, 94), (230, 126, 34)]

# ---------------------------------------------------------------------------------------------------------------- mark
# In a unit box, y down: the dot, and two arcs around it from -ANG to +ANG degrees.
DOT = (0.215, 0.5)
DOT_R = 0.14
ARCS = (0.40, 0.66)
ANG = 40.0
STROKE = 0.11
BBOX = (DOT[0] - DOT_R, DOT[0] + ARCS[1] + STROKE / 2)   # x extent, to centre the mark


def mark_path(x0: float, y0: float, size: float, stroke: float = STROKE, mirror: bool = False) -> str:
    """SVG path data of the mark in a size×size box at (x0, y0), filled shapes only (non-zero)."""
    shift = (1 - (BBOX[0] + BBOX[1])) / 2

    def pt(u: float, v: float) -> str:
        u = u + shift
        if mirror:
            u = 1 - u
        return f"{x0 + u * size:.3f} {y0 + v * size:.3f}"

    sw = 0 if mirror else 1
    d = []
    cx, cy = DOT
    r = DOT_R * size
    d.append(f"M{pt(cx - DOT_R, cy)} A{r:.3f} {r:.3f} 0 1 {sw} {pt(cx + DOT_R, cy)} "
             f"A{r:.3f} {r:.3f} 0 1 {sw} {pt(cx - DOT_R, cy)} Z")
    h = stroke / 2
    a0, a1 = math.radians(-ANG), math.radians(ANG)
    for rad in ARCS:
        def on(rr: float, a: float) -> str:
            return pt(cx + rr * math.cos(a), cy + rr * math.sin(a))
        ro, ri, hc = (rad + h) * size, (rad - h) * size, h * size
        d.append(f"M{on(rad + h, a0)} A{ro:.3f} {ro:.3f} 0 0 {sw} {on(rad + h, a1)} "
                 f"A{hc:.3f} {hc:.3f} 0 0 {sw} {on(rad - h, a1)} "
                 f"A{ri:.3f} {ri:.3f} 0 0 {1 - sw} {on(rad - h, a0)} "
                 f"A{hc:.3f} {hc:.3f} 0 0 {sw} {on(rad + h, a0)} Z")
    return " ".join(d)


def draw_mark(img: Image.Image, box: tuple[float, float, float], color, mirror: bool = False) -> None:
    """Draws the mark into img at (x, y, size), antialiased by drawing 4× and scaling down."""
    x, y, size = box
    k = 4
    s = max(1, int(round(size * k)))
    layer = Image.new("L", (s, s), 0)
    dr = ImageDraw.Draw(layer)
    shift = (1 - (BBOX[0] + BBOX[1])) / 2

    def P(u, v):
        u = u + shift
        return ((1 - u) if mirror else u) * s, v * s

    cx, cy = P(*DOT)
    r = DOT_R * s
    dr.ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
    w = STROKE * s
    for rad in ARCS:
        R = rad * s
        start, end = (180 - ANG, 180 + ANG) if mirror else (-ANG, ANG)
        dr.arc((cx - R - w / 2, cy - R - w / 2, cx + R + w / 2, cy + R + w / 2), start, end, fill=255, width=int(w))
        for a in (start, end):
            ex, ey = cx + R * math.cos(math.radians(a)), cy + R * math.sin(math.radians(a))
            dr.ellipse((ex - w / 2, ey - w / 2, ex + w / 2, ey + w / 2), fill=255)
    layer = layer.resize((int(round(size)), int(round(size))), Image.LANCZOS)
    solid = Image.new("RGBA", layer.size, tuple(color) + (255,))
    img.paste(solid, (int(round(x)), int(round(y))), layer)


def font(px: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT), px)


def size_of(path: Path) -> tuple[int, int]:
    with Image.open(path) as im:
        return im.size


def save(img: Image.Image, path: Path, opaque: bool = True) -> None:
    (img.convert("RGB") if opaque else img).save(path, optimize=True)
    print(path.relative_to(ROOT))


def icon(w: int, h: int, bg, fg, scale: float = 0.62, mirror: bool = False) -> Image.Image:
    img = Image.new("RGBA", (w, h), tuple(bg) + (255,))
    s = min(w, h) * scale
    draw_mark(img, ((w - s) / 2, (h - s) / 2, s), fg, mirror)
    return img


def plain(w: int, h: int, bg) -> Image.Image:
    return Image.new("RGBA", (w, h), tuple(bg) + (255,))


# ---------------------------------------------------------------------------------------------------------- the icons
def icons() -> None:
    save(icon(1024, 1024, C1, WHITE), IOS / "AppIcon.png")
    save(icon(1024, 1024, C2, WHITE), IOS / "AppIcon-dev.png")
    for scale in ("2x", "3x"):
        for name, make in (("IconOriginal", lambda n: icon(n, n, C2, WHITE)),
                           ("IconNegative", lambda n: icon(n, n, WHITE, C1)),
                           ("IconOG2014", lambda n: plain(n, n, C1)),
                           ("IconLilac2015", lambda n: plain(n, n, C2))):
            p = RES / f"{name}@{scale}.png"
            save(make(size_of(p)[0]), p)
    p = RES / "IconStandard@3x.png"
    save(icon(*size_of(p), C1, WHITE), p)
    watch = ROOT / "apps/ios/YoWatch/Resources/Assets.xcassets/AppIcon.appiconset/AppIcon.png"
    save(icon(*size_of(watch), C1, WHITE), watch)
    for p in sorted((RES / "Stickers.xcassets/iMessage App Icon.stickersiconset").glob("*.png")):
        save(icon(*size_of(p), C1, WHITE, scale=0.7), p)
    # Android: the adaptive icon's layers (108 dp, the mark inside the 66 dp safe zone), store icon and banner.
    p = AND / "drawable-nodpi/launcher_wordmark.png"
    w, h = size_of(p)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    s = w * 0.48
    draw_mark(img, ((w - s) / 2, (h - s) / 2, s), WHITE)
    save(img, p, opaque=False)
    p = AND / "drawable-nodpi/icon_negative.png"
    save(icon(*size_of(p), WHITE, C1, scale=0.48), p)
    save(icon(*size_of(FASTLANE / "icon.png"), C1, WHITE), FASTLANE / "icon.png")
    w, h = size_of(FASTLANE / "featureGraphic.png")
    save(banner(w, h), FASTLANE / "featureGraphic.png")
    p = ROOT / "dev/readme-banner.png"
    w, h = size_of(p)
    save(icon(w, h, C1, WHITE, scale=0.6), p)


def banner(w: int, h: int) -> Image.Image:
    img = plain(w, h, C1)
    s = h * 0.5
    f = font(int(h * 0.28))
    text = f"{TAP}!"
    tw = f.getlength(text)
    gap = h * 0.08
    x = (w - (s + gap + tw)) / 2
    draw_mark(img, (x, (h - s) / 2, s), WHITE)
    ImageDraw.Draw(img).text((x + s + gap, h / 2), text, font=f, fill=WHITE, anchor="lm")
    return img


# ------------------------------------------------------------------------------------------------------------ vectors
def vectors() -> None:
    p = AND / "drawable/ic_yo_monochrome.xml"
    p.write_text('<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="108dp" '
                 'android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">\n'
                 f'<!-- {NAME}\'s mark (dev/brand_assets.py): a tap and two ripples, inside the 66 dp safe zone. -->\n'
                 f'<path android:fillColor="#FFFFFF" android:pathData="{mark_path(31, 31, 46)}" />\n</vector>\n',
                 encoding="utf-8")
    print(p.relative_to(ROOT))
    p = ROOT / "apps/android/wear/src/main/res/drawable/ic_yo_watch.xml"
    p.write_text('<vector xmlns:android="http://schemas.android.com/apk/res/android"\n    android:width="48dp"\n'
                 '    android:height="48dp"\n    android:viewportWidth="48"\n    android:viewportHeight="48">\n'
                 f'    <path\n        android:fillColor="{BRAND["color"]}"\n'
                 '        android:pathData="M24,0 A24,24 0 1,1 24,48 A24,24 0 1,1 24,0 Z" />\n'
                 f'    <path\n        android:fillColor="#FFFFFF"\n        android:pathData="{mark_path(11, 11, 26)}" />\n'
                 '</vector>\n', encoding="utf-8")
    print(p.relative_to(ROOT))
    # Icon Composer (iOS 26 icons): the mark as the layer's SVG, colours of the background from brand.toml.
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024">'
           f'<path fill="#FFFFFF" d="{mark_path(512 - 317, 512 - 317, 634)}"/></svg>\n')
    for name, bg, dark_bg, fills in (
        ("AppIcon", (lighter(C1, 0.18), C1), (darker(C1, 0.6), darker(C1, 0.8)),
         ("srgb:1.00000,1.00000,1.00000,0.80000", "srgb:1.00000,1.00000,1.00000,0.95000")),
        ("Negative", ((255, 255, 255), (238, 240, 240)), ((44, 44, 46), (20, 20, 22)),
         (srgb(C1, 0.9), srgb(lighter(C1, 0.25), 0.95)))):
        d = RES / f"{name}.icon"
        old = d / "Assets/Yo.svg"
        if old.exists():
            old.unlink()
        (d / "Assets/Mark.svg").write_text(svg, encoding="utf-8")
        spec = json.loads((d / "icon.json").read_text(encoding="utf-8"))
        spec["fill-specializations"][0]["value"]["linear-gradient"] = [srgb(bg[0]), srgb(bg[1])]
        spec["fill-specializations"][1]["value"]["linear-gradient"] = [srgb(dark_bg[0]), srgb(dark_bg[1])]
        layer = spec["groups"][0]["layers"][0]
        layer["image-name"] = "Mark.svg"
        layer["name"] = NAME
        spec["groups"][0]["name"] = NAME
        for fs in layer["fill-specializations"]:
            if fs.get("appearance") is None:
                fs["value"]["solid"] = fills[0]
            elif fs["appearance"] == "dark":
                fs["value"]["solid"] = fills[1]
        (d / "icon.json").write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
        print((d / "icon.json").relative_to(ROOT))


def srgb(c, a: float = 1.0) -> str:
    return "srgb:" + ",".join(f"{v / 255:.5f}" for v in c) + f",{a:.5f}"


def lighter(c, k):
    return tuple(int(v + (255 - v) * k) for v in c)


def darker(c, k):
    return tuple(int(v * (1 - k)) for v in c)


# ------------------------------------------------------------------------------------------------------------ symbols
COLX = {"Ultralight": 560.0, "Regular": 1400.0, "Black": 2880.0}
SYM_STROKE = {"Ultralight": 0.06, "Regular": 0.11, "Black": 0.15}
SYM_SIZE = 74.0


def symbols() -> None:
    for name, mirror in (("yo.letter", False), ("yo.wordmark", False), ("yo.back", True)):
        p = RES / f"Symbols.xcassets/{name}.symbolset/{name}.svg"
        svg = p.read_text(encoding="utf-8")
        svg = re.sub(r"<!--Generated by[^>]*-->", "<!--Generated by dev/brand_assets.py: Yao's mark-->", svg)
        for weight, colx in COLX.items():
            ox = colx - SYM_SIZE / 2
            d = mark_path(0, -SYM_SIZE, SYM_SIZE, SYM_STROKE[weight], mirror)
            svg = re.sub(rf'(<g id="{weight}-S" transform=")[^"]*(">\s*<path d=")[^"]*(")',
                         lambda m: f'{m.group(1)}matrix(1 0 0 1 {ox:.3f} 696.0){m.group(2)}{d}{m.group(3)}', svg)
            for side, x in (("left", ox - 6.0), ("right", ox + SYM_SIZE + 6.0)):
                svg = re.sub(rf'(<line id="{side}-margin-{weight}-S"[^>]*x1=")[^"]*(" x2=")[^"]*(")',
                             lambda m: f"{m.group(1)}{x:.3f}{m.group(2)}{x:.3f}{m.group(3)}", svg)
        p.write_text(svg, encoding="utf-8")
        print(p.relative_to(ROOT))


# ----------------------------------------------------------------------------------------------------------- stickers
def stickers() -> None:
    texts = [None, f"{TAP}!", f"{TAP}", None, f"{TAP.upper()}!", f"{TAP} back", f"{TAP} {TAP}", f"{TAP}ooo",
             f"Sent {TAP}!", None, f"Just {TAP}", f"{TAP}"]
    files = sorted((RES / "Stickers.xcassets/Sticker Pack.stickerpack").glob("*.sticker/*.png"))
    for i, p in enumerate(files):
        w, h = size_of(p)
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        dr = ImageDraw.Draw(img)
        color = ROWS[i % len(ROWS)]
        text = texts[i % len(texts)]
        pad = w * 0.06
        if text is None:
            dr.ellipse((pad, pad, w - pad, h - pad), fill=color + (255,))
            s = w * 0.55
            draw_mark(img, ((w - s) / 2, (h - s) / 2, s), WHITE, mirror=(i % 2 == 1))
        else:
            dr.rounded_rectangle((pad, h * 0.25, w - pad, h * 0.75), radius=h * 0.12, fill=color + (255,))
            size = int(h * 0.22)
            f = font(size)
            while f.getlength(text.upper()) > w - 4 * pad and size > 8:
                size -= 2
                f = font(size)
            dr.text((w / 2, h / 2), text.upper(), font=f, fill=WHITE, anchor="mm")
        save(img, p, opaque=False)


# ---------------------------------------------------------------------------------------------- pictures of the list
NAMES = ["MIA", "LEO", "NOA", "ARI", "#CREW", "SAM", "TAL", "+"]


def mock_list(w: int, h: int, lines: dict[int, str] | None = None, top: str | None = None) -> Image.Image:
    img = plain(w, h, (255, 255, 255))
    dr = ImageDraw.Draw(img)
    y = 0
    if top:
        bar = int(h * 0.12)
        dr.rectangle((0, 0, w, bar), fill=C1)
        dr.text((w / 2, bar / 2), top, font=font(int(bar * 0.36)), fill=WHITE, anchor="mm")
        y = bar
    row = int(h * 0.11)
    i = 0
    while y < h:
        color = ROWS[i % len(ROWS)]
        dr.rectangle((0, y, w, y + row), fill=color)
        text = (lines or {}).get(i, NAMES[i % len(NAMES)])
        dr.text((w / 2, y + row / 2), text, font=font(int(row * 0.32)), fill=WHITE, anchor="mm")
        y += row
        i += 1
    return img


def pictures() -> None:
    sent = f"SENT {TAP.upper()}!"
    for p, lines in ((RES / "IntroTap@3x.png", {1: sent}),
                     (RES / "IntroYoBack@3x.png", {0: f"{TAP.upper()} FROM MIA", 1: f"{TAP.upper()} BACK"}),
                     (RES / "IntroAdd@3x.png", {7: "+ ADD A FRIEND"}),
                     (AND / "drawable-nodpi/intro_tap.png", {1: sent})):
        save(mock_list(*size_of(p), lines), p)
    shots = sorted((FASTLANE / "phoneScreenshots").glob("*.png"))
    variants = [({}, NAME.upper()), ({1: sent}, NAME.upper()), ({0: f"2× {TAP.upper()} FROM MIA"}, NAME.upper()),
                ({4: f"{TAP.upper()} IN #CREW"}, NAME.upper()), ({7: "+ ADD A FRIEND"}, NAME.upper())]
    for p, (lines, top) in zip(shots, variants):
        save(mock_list(*size_of(p), lines, top), p)
    for p in (ROOT / "apps/android/screenshots/welcome.png", ROOT / "apps/android/screenshots/choose-name.png"):
        w, h = size_of(p)
        img = plain(w, h, C1)
        s = w * 0.4
        draw_mark(img, ((w - s) / 2, h * 0.28, s), WHITE)
        label = f"Welcome to {NAME}" if "welcome" in p.name else "Choose a name"
        ImageDraw.Draw(img).text((w / 2, h * 0.28 + s + h * 0.08), label, font=font(int(w * 0.07)), fill=WHITE,
                                 anchor="mm")
        save(img, p)


# -------------------------------------------------------------------------------------------------------------- sound
RATE = 44100


def chime() -> list[float]:
    """Two notes, rising (the tap word's two syllables): A5 then E6, soft attack, bell-like decay."""
    out: list[float] = []
    for freq, dur, at in ((880.0, 0.16, 0.0), (1318.51, 0.34, 0.11)):
        start = int(at * RATE)
        n = int(dur * RATE)
        if len(out) < start + n:
            out.extend([0.0] * (start + n - len(out)))
        for i in range(n):
            t = i / RATE
            env = min(1.0, t / 0.006) * math.exp(-t * 9.0)
            v = (math.sin(2 * math.pi * freq * t) + 0.35 * math.sin(2 * math.pi * 2 * freq * t)
                 + 0.12 * math.sin(2 * math.pi * 3.01 * freq * t))
            out[start + i] += 0.42 * env * v
    peak = max(abs(v) for v in out)
    return [v / peak * 0.85 for v in out]


def sound() -> None:
    pcm = chime()
    le = b"".join(struct.pack("<h", int(v * 32767)) for v in pcm)
    p = AND / "raw/yo.wav"
    p.parent.mkdir(exist_ok=True)
    with open(p, "wb") as fh, wave.open(fh, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(le)
    print(p.relative_to(ROOT))
    # CAF, linear PCM 16-bit little-endian mono: what iOS plays for a notification (Resources/yo.caf).
    # mSampleRate, mFormatID, mFormatFlags (2: little-endian), bytes/packet, frames/packet, channels, bits.
    desc = struct.pack(">dIIIIII", float(RATE), int.from_bytes(b"lpcm", "big"), 2, 2, 1, 1, 16)
    caf = b"caff" + struct.pack(">HH", 1, 0)
    caf += b"desc" + struct.pack(">q", len(desc)) + desc
    data = struct.pack(">I", 0) + le
    caf += b"data" + struct.pack(">q", len(data)) + data
    p = RES / "yo.caf"
    p.write_bytes(caf)
    print(p.relative_to(ROOT))


if __name__ == "__main__":
    icons()
    vectors()
    symbols()
    stickers()
    pictures()
    sound()
