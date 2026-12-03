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
    assert list(settings.COLOR_THEMES) == ["graphite", "ocean", "forest", "plum", "lemon", "berries", "coffee", "carrot", "hc_blue", "hc_purple", "hc_teal", "hc_red", "hc_green", "hc_gold", "hc_violet"] and settings.get_color_theme() == "graphite"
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
