"""Color themes (Settings > Appearance): Graphite is the original look and renders exactly as before; the other themes recolor the surfaces and the buttons."""
import re
from pathlib import Path

import pytest

from core import settings

pytestmark = pytest.mark.usefixtures("fresh_data")
APP = str(Path(__file__).resolve().parent.parent / "app.py")


@pytest.fixture(autouse=True)
def graphite():
    settings.set_color_theme("graphite")
    yield
    settings.set_color_theme("graphite")


def names(palette):
    return set(re.findall(r"--([a-z0-9-]+):", palette))


def test_fifteen_themes_graphite_first_and_a_bad_choice_is_graphite():
    assert list(settings.COLOR_THEMES) == ["graphite", "ocean", "forest", "plum", "lemon", "berries", "coffee", "carrot", "hc_teal", "hc_violet", "cvd_deutan", "cvd_protan", "cvd_tritan", "cvd_weak", "cvd_mono"] and settings.get_color_theme() == "graphite"
    settings.set_color_theme("ocean")
    assert settings.get_color_theme() == "ocean"
    settings.set_color_theme("not a theme")
    assert settings.get_color_theme() == "graphite"














@pytest.mark.parametrize("key", ["ocean", "forest", "plum"])
def test_a_theme_is_visible_in_light_too_not_only_in_its_accent(key):
    base = settings.theme_colors("graphite", "light")
    mine = settings.theme_colors(key, "light")
    assert mine["bg"] != base["bg"] and mine["card"] != base["card"] and mine["accent"] != base["accent"]        # the page and the cards are tinted
    assert settings.theme_colors(key, "dark")["bg"] != settings.theme_colors("graphite", "dark")["bg"]
    assert settings.theme_colors("graphite", "light")["bg"] == "#ffffff"                                          # Graphite stays as it was




def test_lemon_buttons_carry_dark_text_and_a_deeper_gold_in_light():
    dark, light = settings.theme_colors("lemon", "dark"), settings.theme_colors("lemon", "light")
    assert dark["primary"] == "#f5c518" and light["primary"] == "#c99a00" and dark["on-primary"] == light["on-primary"] == "#1a1600"
    assert settings.theme_colors("graphite", "dark")["on-primary"] == "#ffffff" and settings.theme_colors("coffee", "light")["primary"] == "#a0673a"


def test_a_color_blind_theme_gives_its_own_meaning_colors_and_the_others_keep_red_and_green():
    import math
    names = {k: v[0] for k, v in settings.COLOR_THEMES.items()}
    assert [names[k] for k in names if k.startswith("cvd_")] == ["Blue and Orange (Deuteranopia)", "Gold and Blue (Protanopia)", "Red and Cyan (Tritanopia)",
                                                                  "Purple and Yellow (Red-Green Weak)", "Black and White (Achromatopsia)"]
    plain = settings.theme_colors("plum", "dark")
    assert (plain["good"], plain["bad"]) == ("#2e9e5b", "#d64545") and len(plain["scale"].split(",")) == 5
    deut = settings.theme_colors("cvd_deutan", "light")
    assert deut["good"] != plain["good"] and deut["bad"] != plain["bad"] and len(deut["scale"].split(",")) == 5

    def rgb(h):
        return [int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]

    def sim(h, m):                                                        # a color as a red-green blind eye sees it (Machado 2009, deuteranopia and protanopia)
        lin = [(x / 255) / 12.92 if x / 255 <= 0.04045 else ((x / 255 + 0.055) / 1.055) ** 2.4 for x in rgb(h)]
        return [sum(m[r][k] * lin[k] for k in range(3)) for r in range(3)]
    DEUT = [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]]
    PROT = [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]]
    for key, m in (("cvd_deutan", DEUT), ("cvd_protan", PROT)):
        c = settings.theme_colors(key, "dark")
        assert math.dist(sim(c["good"], m), sim(c["bad"], m)) > 3 * math.dist(sim("#2e9e5b", m), sim("#d64545", m)), key     # far easier to tell apart than red against green
    from library import homedata as hd
    assert hd.progress_color(10, deut["scale"].split(",")) == deut["scale"].split(",")[0] and hd.progress_color(100, deut["scale"].split(",")) == deut["scale"].split(",")[4]
    assert hd.progress_color(10) == "#e5484d"
