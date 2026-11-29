"""Import From Calendar without any widget (moved out of `views/calendar_import.py`, which imports it under the same names): the help text for each service, reading a saved feed again and the
reading of every feed when the app opens."""
from datetime import datetime, timezone

from core import crud, settings
from planner import calsync, store

HELP = {
    "Canvas": "Canvas: open **Calendar**, then **Calendar Feed** (at the bottom right) and copy the link.",
    "Brightspace": "Brightspace: open **Calendar**, then **Subscribe** (or the settings of the calendar) and copy the link of the feed.",
    "Google Calendar": "Google Calendar (a computer): **Settings** > the calendar > **Integrate calendar** > **Secret address in iCal format**. To import without a link: **Settings** > **Import & export** > **Export**, then use Import a File.",
    "Shovel": "Shovel: open the **Calendar** tab, press the **share** icon at the top, choose what to include (events, planned tasks, or both) and copy the .ics link. For one course: its settings > share. Timed items come in as events on your Calendar, so Shovel's planned study time is not turned into a second task.",
    "Other": "Any calendar service that gives an iCalendar address (a link ending in .ics, or starting with webcal://).",
}


AUTO_HOURS = 3


def _courses():
    return [{"id": c["id"], "code": c.get("code") or "", "name": c.get("name") or ""} for c in crud.list_courses(section=None)]


def _when(row):
    zone = store.get_term().zone
    if row["kind"] == "Task":
        return row["due"].astimezone(zone).strftime("%a %b %d, %H:%M")
    start = row["start"].astimezone(zone)
    return start.strftime("%a %b %d") + ("" if row["all_day"] else start.strftime(", %H:%M"))


def sync_one(feed):
    """Read one saved feed again; returns a short message (and keeps when it was read, or why it could not be)."""
    try:
        result = calsync.sync_feed(feed, _courses())
        settings.mark_feed_seen(feed["id"], result["keys"])
        settings.update_feed(feed["id"], last_sync=datetime.now().strftime("%b %d, %H:%M"), status="", synced_at=datetime.now(timezone.utc).isoformat())
        return f"{feed['name']}: added {result['added']}, updated {result['updated']}."
    except Exception as e:
        settings.update_feed(feed["id"], status="could not be read")
        return f"{feed['name']} could not be read ({str(e)[:80]})."


def auto_sync():
    """Once in a while when the app opens: read the saved feeds again (a few hours apart), quietly. Returns the messages."""
    if not settings.get_auto_sync():
        return []
    out = []
    now = datetime.now(timezone.utc)
    for f in settings.list_feeds():
        last = f.get("synced_at")
        try:
            if last and (now - datetime.fromisoformat(last)).total_seconds() < AUTO_HOURS * 3600:
                continue
        except ValueError:
            pass
        out.append(sync_one(f))
    return out
