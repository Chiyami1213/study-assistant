"""Connect Phone (Settings > Backup > Phone): while this window is open the phone app can sync with the PC over Wi-Fi, or over a USB cable through adb. The window shows the
address and the code to type on the phone, and what the phone did. The logic is the pure `datafiles/phone_link.py`."""
import queue

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QListWidget, QPushButton, QVBoxLayout

from datafiles import phone_link


class PhoneLinkDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Connect Phone")
        self.setMinimumSize(560, 520)
        self.events = queue.Queue()                  # the server's threads put sentences here; the timer shows them
        root = QVBoxLayout(self)
        root.setSpacing(10)
        head = QLabel("<b>Connect Phone</b>")
        head.setObjectName("h2")
        root.addWidget(head)
        self.link = phone_link.PhoneLink(log=self.events.put)
        try:
            self.link.start()
            started = None
        except OSError as e:                         # the port is taken (another window, or another program)
            started = e
        addresses = phone_link.lan_addresses()
        intro = QLabel("On the phone open Sync with PC, choose Wi-Fi or USB, and type the address and the code below. Keep this window open while the phone syncs: "
                       "it gets a fresh export (the courses and types last chosen in Export for Phone) and sends its quiz results and changes. The phone and this PC must be on the same Wi-Fi.")
        intro.setWordWrap(True)
        intro.setObjectName("caption")
        root.addWidget(intro)
        if started:
            msg = QLabel(f"The connection could not start: {started}. Close other Connect Phone windows and try again.")
            msg.setWordWrap(True)
            root.addWidget(msg)
        else:
            addr = QLabel("<br>".join(f"<span style='font-size:20px;font-weight:700'>{a}:{self.link.port}</span>" for a in addresses)
                          or "No Wi-Fi network found on this PC. Use a USB cable instead.")
            addr.setTextInteractionFlags(Qt.TextSelectableByMouse)
            root.addWidget(QLabel("Address"))
            root.addWidget(addr)
            root.addWidget(QLabel("Code"))
            code = QLabel(f"<span style='font-size:34px;font-weight:800;letter-spacing:6px'>{self.link.code[:3]} {self.link.code[3:]}</span>")
            code.setTextInteractionFlags(Qt.TextSelectableByMouse)
            root.addWidget(code)
            firewall = QLabel("The first time, Windows may ask whether Study Assistant may use the network: allow it on private networks.")
            firewall.setWordWrap(True)
            firewall.setObjectName("caption")
            root.addWidget(firewall)
        row = QHBoxLayout()
        self.usb = QPushButton("Use USB Cable")
        self.usb.setToolTip("sets up the cable with android's adb (comes with android studio) and opens the phone app, which asks you to allow the sync")
        self.usb.clicked.connect(self._usb)
        self.usb.setEnabled(not started)
        row.addWidget(self.usb)
        row.addStretch(1)
        root.addLayout(row)
        root.addWidget(QLabel("What happened"))
        self.log = QListWidget()
        root.addWidget(self.log, 1)
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        end = QHBoxLayout()
        end.addStretch(1)
        end.addWidget(close)
        root.addLayout(end)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._drain)
        self.timer.start(300)
        if not started:
            self.log.addItem("Waiting for the phone...")

    def _drain(self):
        while not self.events.empty():
            self.log.addItem(self.events.get())
            self.log.scrollToBottom()

    def _usb(self):
        ok, sentence = phone_link.usb_reverse(self.link.port)
        self.log.addItem(sentence)
        if ok:                                       # then the phone app opens and asks to allow the sync
            ok, sentence = phone_link.usb_open_phone(self.link.code, self.link.port)
            self.log.addItem(sentence)
        self.log.scrollToBottom()

    def done(self, result):                          # closing the window, however it is closed, stops the server
        self.timer.stop()
        self.link.stop()
        super().done(result)
