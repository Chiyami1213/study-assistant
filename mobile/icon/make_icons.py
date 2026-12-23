"""Writes the phone app's icon (the desktop app's mortarboard, `tools/build_exe.make_icon`) into the Android project and www/:

    python icon/make_icons.py        (from the mobile folder, after `npx cap add android`; run it again after a new `cap add`)

Android: the adaptive icon (foreground mortarboard on the dark background color) and the older square and round icons, every density.
Needs Pillow (`pip install pillow`), which the desktop app already uses."""
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
MOBILE = HERE.parent
RES = MOBILE / "android" / "app" / "src" / "main" / "res"
BG = (14, 17, 23, 255)                     # the app's dark background
RED = (255, 75, 75, 255)                   # the desktop icon's ring
BIG = 1024
DENSITIES = {"mdpi": 1, "hdpi": 1.5, "xhdpi": 2, "xxhdpi": 3, "xxxhdpi": 4}


def cap(size, scale=1.0):
    """The mortarboard alone on a clear square; scale < 1 keeps it inside the adaptive icon's safe circle."""
    img = Image.new("RGBA", (BIG, BIG), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    k = BIG / 256 * scale
    o = BIG / 2 - 128 * k
    pt = lambda x, y: (o + x * k, o + y * k + 6 * k)          # centered a little lower: the board is heavier at the top
    d.polygon([pt(128, 60), pt(222, 108), pt(128, 156), pt(34, 108)], fill=(255, 255, 255, 255))
    d.polygon([pt(70, 136), pt(70, 176), pt(128, 200), pt(186, 176), pt(186, 136), pt(128, 162)], fill=(220, 224, 232, 255))
    d.line([pt(200, 117), pt(200, 170)], fill=RED, width=max(1, int(7 * k)))          # the tassel
    d.ellipse([pt(193, 166), pt(207, 180)], fill=RED)
    return img.resize((size, size), Image.LANCZOS)


def square(size, round_=False):
    img = Image.new("RGBA", (BIG, BIG), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if round_:
        d.ellipse((16, 16, BIG - 16, BIG - 16), fill=BG, outline=RED, width=32)
    else:
        d.rounded_rectangle((16, 16, BIG - 16, BIG - 16), 190, fill=BG, outline=RED, width=32)
    img.alpha_composite(cap(BIG, 0.78))
    return img.resize((size, size), Image.LANCZOS)


def main():
    if not RES.is_dir():
        raise SystemExit(f"{RES} is missing: run `npx cap add android` first.")
    for name, f in DENSITIES.items():
        folder = RES / f"mipmap-{name}"
        folder.mkdir(exist_ok=True)
        square(round(48 * f)).save(folder / "ic_launcher.png")
        square(round(48 * f), True).save(folder / "ic_launcher_round.png")
        fg = Image.new("RGBA", (round(108 * f),) * 2, (0, 0, 0, 0))
        fg.alpha_composite(cap(round(108 * f), 0.72))                 # inside the 66 dp safe zone
        fg.save(folder / "ic_launcher_foreground.png")
    any_dpi = RES / "mipmap-anydpi-v26"
    any_dpi.mkdir(exist_ok=True)
    xml = ('<?xml version="1.0" encoding="utf-8"?>\n<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
           '    <background android:drawable="@color/ic_launcher_background"/>\n    <foreground android:drawable="@mipmap/ic_launcher_foreground"/>\n</adaptive-icon>\n')
    (any_dpi / "ic_launcher.xml").write_text(xml, encoding="utf-8")
    (any_dpi / "ic_launcher_round.xml").write_text(xml, encoding="utf-8")
    values = RES / "values"
    values.mkdir(exist_ok=True)
    (values / "ic_launcher_background.xml").write_text('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <color name="ic_launcher_background">#0E1117</color>\n</resources>\n', encoding="utf-8")
    for f in RES.glob("drawable*/ic_launcher_foreground.xml"):        # the template's vector foreground would win over the png
        f.unlink()
    for f in RES.glob("drawable*/ic_launcher_background.xml"):
        f.unlink()
    print("Android icons written to", RES)


if __name__ == "__main__":
    main()
