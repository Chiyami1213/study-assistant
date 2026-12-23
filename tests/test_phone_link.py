"""Sync with the phone over Wi-Fi / USB: the PC's small server (datafiles/phone_link.py)."""
import json
import time
import urllib.error
import urllib.request

from datafiles import phone_link


def _call(link, path, code=None, body=None):
    req = urllib.request.Request(f"http://127.0.0.1:{link.port}{path}", data=body, headers={"X-Code": code or link.code, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def test_the_phone_gets_an_export_and_sends_results_with_the_code(tmp_path):
    zip_dir = tmp_path / "out"
    zip_dir.mkdir()

    def make():
        p = zip_dir / "export.zip"
        p.write_bytes(b"PK zip bytes")
        return p
    merged, log = [], []
    link = phone_link.PhoneLink(port=0, log=log.append, make_export=make, merge=lambda d: merged.append(d) or "1 quiz attempt added.")
    link.port = 0
    link.start()
    link.port = link.server.server_address[1]
    try:
        status, body = _call(link, "/hello")
        assert status == 200 and json.loads(body)["app"] == "Study Assistant"
        status, body = _call(link, "/export")
        assert status == 200 and body == b"PK zip bytes"
        for _ in range(50):                                          # the temporary zip and its folder are gone once sent
            if not zip_dir.exists():
                break
            time.sleep(0.02)
        assert not zip_dir.exists()
        status, body = _call(link, "/results", body=json.dumps({"format": "x"}).encode())
        assert status == 200 and json.loads(body)["summary"] == "1 quiz attempt added." and merged == [{"format": "x"}]
        status, _ = _call(link, "/hello", code="000000" if link.code != "000000" else "111111")
        assert status == 403
    finally:
        link.stop()
    assert "The phone is connected." in log


def test_too_many_wrong_codes_close_the_door():
    link = phone_link.PhoneLink(port=0, make_export=lambda: None, merge=lambda d: "")
    link.start()
    link.port = link.server.server_address[1]
    wrong = "000000" if link.code != "000000" else "111111"
    try:
        for _ in range(phone_link.MAX_WRONG):
            assert _call(link, "/hello", code=wrong)[0] == 403
        assert _call(link, "/hello")[0] == 403                     # even the right code now
    finally:
        link.stop()


def test_usb_needs_adb_and_a_phone():
    class R:
        def __init__(self, out, code=0):
            self.stdout, self.stderr, self.returncode = out, "", code
    calls = []

    def run(cmd, **kw):
        calls.append(cmd)
        return R("List of devices attached\nR5CT123\tdevice\n") if cmd[1] == "devices" else R("")
    ok, sentence = phone_link.usb_reverse(8766, adb="adb", run=run)
    assert ok and "localhost:8766" in sentence and calls[-1] == ["adb", "reverse", "tcp:8766", "tcp:8766"]
    ok, sentence = phone_link.usb_reverse(8766, adb="adb", run=lambda cmd, **kw: R("List of devices attached\nR5CT123\tunauthorized\n"))
    assert not ok and "Allow USB debugging" in sentence


def test_the_connect_phone_window_shows_the_code_and_stops_the_server_when_closed(qtbot, monkeypatch):
    import pytest
    pytest.importorskip("PySide6")
    monkeypatch.setattr(phone_link, "PORT", 0)
    from qtui import phone_link_dialog
    monkeypatch.setattr(phone_link_dialog.phone_link.PhoneLink.__init__, "__defaults__", (0, None, None, None))
    d = phone_link_dialog.PhoneLinkDialog()
    qtbot.addWidget(d)
    assert d.link.server is not None
    texts = " ".join(w.text() for w in d.findChildren(phone_link_dialog.QLabel))
    assert d.link.code[:3] in texts and d.link.code[3:] in texts
    d.reject()
    assert d.link.server is None


def test_usb_opens_the_phone_app_with_a_sync_request_to_allow():
    class R:
        def __init__(self, out="", code=0):
            self.stdout, self.stderr, self.returncode = out, "", code
    calls = []
    ok, sentence = phone_link.usb_open_phone("123456", 8766, adb="adb", run=lambda cmd, **kw: calls.append(cmd) or R("Starting: Intent { ... }"))
    assert ok and "Allow" in sentence
    assert calls[0][:4] == ["adb", "shell", "am", "start"] and "'studyassistant://usb?port=8766&code=123456'" in calls[0]
    assert f"{phone_link.APP_ID}/.MainActivity" in calls[0]
    ok, sentence = phone_link.usb_open_phone("123456", 8766, adb="adb", run=lambda cmd, **kw: R("Error: Activity class does not exist."))
    assert not ok and "installed" in sentence
