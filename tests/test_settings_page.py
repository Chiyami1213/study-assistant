"""Settings: the time zone list shows UTC offsets, and the bar at the top has a link for every section."""
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import available_timezones

import pytest

from planner import store, timeutil

pytestmark = pytest.mark.usefixtures("fresh_data")
APP = str(Path(__file__).resolve().parent.parent / "app.py")
WINTER = datetime(2026, 1, 15, 12, tzinfo=timezone.utc)
SUMMER = datetime(2026, 7, 15, 12, tzinfo=timezone.utc)


def test_utc_offsets_as_text():
    ny = "America/New_York"
    assert timeutil.utc_offset_text(ny, WINTER) == "UTC-05:00" and timeutil.utc_offset_text(ny, SUMMER) == "UTC-04:00"      # daylight saving
    assert timeutil.utc_offset_text("Asia/Kolkata", WINTER) == "UTC+05:30"
    assert timeutil.utc_offset_text("Asia/Kathmandu", WINTER) == "UTC+05:45"
    assert timeutil.utc_offset_text("UTC", WINTER) == "UTC+00:00"
    assert timeutil.utc_offset_text("Pacific/Kiritimati", WINTER) == "UTC+14:00"
    assert timeutil.utc_offset_text("America/New_York").startswith("UTC-0")                                                  # now


def test_zone_labels_show_the_offset_and_the_short_name_when_there_is_one():
    assert timeutil.zone_label("America/New_York", WINTER) == "America/New York (UTC-05:00, EST)"
    assert timeutil.zone_label("America/New_York", SUMMER) == "America/New York (UTC-04:00, EDT)"
    assert timeutil.zone_label("Asia/Dubai", WINTER) == "Asia/Dubai (UTC+04:00)"                      # its short name is just "+04": left out
    assert timeutil.zone_label("Europe/Paris", WINTER) == "Europe/Paris (UTC+01:00, CET)"


def test_every_zone_has_a_label():
    for name in available_timezones():
        label = timeutil.zone_label(name, WINTER)
        assert label.startswith(name.replace("_", " ") + " (UTC") and label.endswith(")"), label


def test_zones_are_listed_from_west_to_east():
    names = ["Asia/Tokyo", "America/Los_Angeles", "Europe/London", "America/New_York", "Asia/Kolkata", "Pacific/Honolulu"]
    assert timeutil.zones_by_offset(names, WINTER) == ["Pacific/Honolulu", "America/Los_Angeles", "America/New_York", "Europe/London", "Asia/Kolkata", "Asia/Tokyo"]
    ordered = timeutil.zones_by_offset(available_timezones(), WINTER)
    offsets = [WINTER.astimezone(timeutil.zone(n)).utcoffset() for n in ordered]
    assert offsets == sorted(offsets)








def test_the_clock_is_24_hour_unless_12_hour_is_chosen(fresh_data):
    from core import settings
    assert settings.get_time_format() == "24h" and settings.fmt_clock(14, 5) == "14:05" and settings.clock_text("09:30") == "09:30"
    settings.set_time_format("12h")
    assert settings.fmt_clock(14, 5) == "2:05 PM" and settings.fmt_clock(0, 30) == "12:30 AM" and settings.clock_text("23:59") == "11:59 PM" and settings.clock_text("none") == "none"
    assert settings.qt_time_format() == "h:mm AP"
    settings.set_time_format("bad")
    assert settings.get_time_format() == "24h"
