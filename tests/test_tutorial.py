"""The getting-started tutorial on Home: it starts for a student with no course, ticks its steps off from what they have done, can be skipped for good, and comes back from Settings > Help."""
from pathlib import Path

import pytest

from study import tutorialdata as TD

from core import crud, settings

pytestmark = pytest.mark.usefixtures("fresh_data")
APP = str(Path(__file__).resolve().parent.parent / "app.py")


@pytest.fixture(autouse=True)
def reset():
    settings.set_tutorial(mode=None, welcomed=None)
    data = settings._load()
    data.pop("tutorial", None)
    settings._save(data)










def test_the_steps_are_ticked_off_from_what_the_student_has_done():
    crud._exec("DELETE FROM books")                                    # whatever an earlier test file left in the shared data folder
    f = {"courses": 0, "terms": 0, "meetings": 0, "books": 0, "guides": 0, "tasks": 0, "sessions": 0}
    assert not any(TD.done_flags(f).values())
    crud.add_course("AE 1", "A", "Fall 2026", 0, "Active")
    got = TD.facts()
    assert got["courses"] == 1 and TD.done_flags(got)["courses"] and not TD.done_flags(got)["files"]
    assert TD.done_flags({**f, "courses": 2, "terms": 1, "meetings": 1, "books": 3, "guides": 1, "tasks": 4, "sessions": 5}) == {k: True for k, *_ in TD.STEPS}
    assert [k for k, *_ in TD.STEPS] == ["courses", "term", "meetings", "files", "guides", "tasks", "schedule"]
















