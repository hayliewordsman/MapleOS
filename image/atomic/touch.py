"""Coordinate the on-screen keyboard and edge gestures with the active output."""
import json
import os
from pathlib import Path
import shutil
import sys
import subprocess

from input_method import InputMethod
from typing_policy import hardware_keyboard, sym_binding, wayland_options

from PySide6.QtCore import QObject, QEvent, QProcess, QProcessEnvironment, QTimer, Qt
from PySide6.QtGui import QKeyEvent, QWindow, QInputMethodEvent
from PySide6.QtQuick import QQuickItem


class TouchController(QObject):
    def __init__(self, app, root, session):
        super().__init__(root)
        self.app, self.root, self.session = app, root, session
        self.child = QProcess(self)
        self.child.setProcessChannelMode(QProcess.ForwardedErrorChannel)
        env = QProcessEnvironment.systemEnvironment()
        env.insert("GDK_BACKEND", "wayland")
        self.child.setProcessEnvironment(env)
        self.child.readyReadStandardOutput.connect(self.read)
        self.child.finished.connect(self.exited)
        self.child.errorOccurred.connect(self.failed)
        self.active = False
        self.last = None
        self.target = None
        self.ime = InputMethod(self)
        self.epoch = None
        self.owner = None
        self.generation = 0
        self.automatic = False
        self.prefer_keys = os.getenv("MAPL_FORM_FACTOR") == "keys"
        self.root.setProperty("symbolsOnly", self.prefer_keys)
        self.binding = None
        if self.prefer_keys:
            session.tracker.symPressed.connect(self.sym_pressed)
        self.hardware = False
        self.devices = QTimer(self, interval=80, singleShot=True)
        self.devices.timeout.connect(self.scan_devices)
        session.tracker.inputsChanged.connect(self.devices.start)
        self.scan_devices()
        self.next_update = QTimer(self, interval=45, singleShot=True)
        self.next_update.timeout.connect(self.update_panel)
        self.ime.changed.connect(self.next_update.start)
        root.keyboardRequested.connect(self.toggle)
        root.tasksChanged.connect(self.next_update.start)
        root.officeLightChanged.connect(self.next_update.start)
        root.controlsOpenChanged.connect(self.navigation)
        root.pageChanged.connect(self.navigation)
        root.inAppChanged.connect(self.navigation)
        app.focusWindowChanged.connect(self.focus_changed)
        app.focusObjectChanged.connect(self.check_field)
        app.installEventFilter(self)
        app.aboutToQuit.connect(self.stop)
        root.setProperty("keyboardAvailable", bool(shutil.which("wtype")))
        self.next_update.start()

    @property
    def auto(self):
        return not (self.prefer_keys or self.hardware)

    def scan_devices(self):
        try:
            inputs = self.session.tracker.sway("-t", "get_inputs")
        except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired):
            return
        if self.prefer_keys:
            binding = sym_binding(inputs, os.getenv("MAPL_SYM_DEVICE", ""), os.getenv("MAPL_SYM_EVDEV", "194"))
            if binding and self.binding != binding:
                try:
                    self.session.tracker.sway(binding)
                    self.binding = binding
                except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as exc:
                    print("Sym binding unavailable:", exc, file=sys.stderr)
            if not binding:
                self.binding = None
        self.hardware = hardware_keyboard(inputs)
        if self.hardware and self.automatic:
            self.show(False)

    def options(self):
        if self.target:
            item = self.field()
            if item:
                flags = item.property("inputMethodHints") or Qt.ImhNone
                private = bool(flags & (Qt.ImhHiddenText | Qt.ImhSensitiveData))
                modes = [(Qt.ImhDigitsOnly, "digits"), (Qt.ImhDialableCharactersOnly, "tel"),
                         (Qt.ImhFormattedNumbersOnly | Qt.ImhPreferNumbers, "number"),
                         (Qt.ImhEmailCharactersOnly, "email"), (Qt.ImhUrlCharactersOnly, "url")]
                mode = next((mode for flag, mode in modes if flags & flag), "text")
                prose = mode == "text" and not private
                return dict(mode=mode, private=private,
                            predict=prose and not (flags & Qt.ImhNoPredictiveText),
                            capitalize=prose and not (flags & (Qt.ImhNoAutoUppercase | Qt.ImhLowercaseOnly)),
                            initial=bool(prose and item.property("length") == 0
                                         and not item.objectName().lower().endswith("search")),
                            upper=bool(flags & Qt.ImhUppercaseOnly))
        elif self.epoch is not None:
            return wayland_options(self.ime.purpose, self.ime.hint, self.ime.empty)
        return dict(mode="text", private=True, predict=False, capitalize=False, initial=False, upper=False)

    def field(self):
        item = self.app.focusObject()
        if isinstance(item, QQuickItem) and item.property("cursorPosition") is not None and not item.property("readOnly"):
            return item
        return None

    def enabled(self):
        return (self.root.property("keyboardAvailable") and not self.session.external
                and (self.root.property("mobile") or self.root.property("tablet")))

    def eventFilter(self, obj, event):
        if event.type() == QEvent.TouchEnd and isinstance(obj, QWindow) and self.auto:
            point = event.points()[0]
            pos = point.position()
            if (pos - point.pressPosition()).manhattanLength() < 14:
                QTimer.singleShot(0, lambda: self.tapped(pos))
        return False

    def tapped(self, pos):
        item = self.field()
        if (self.enabled() and item and item.isVisible()
                and item.contains(item.mapFromScene(pos))):
            self.show(True, automatic=True)

    def check_field(self, *_):
        if self.active and self.target is not None and self.app.focusWindow() and not self.field():
            self.show(False)
        elif self.active and self.target is not None:
            self.generation += 1
            self.next_update.start()

    def navigation(self):
        self.show(False)

    def focus_changed(self, *_):
        if self.active and self.app.focusWindow() is not None and self.app.focusWindow() != self.target:
            self.show(False)
        self.next_update.start()

    def sym_pressed(self):
        if self.active:
            self.show(False)
        elif self.enabled() and (self.field() or (self.owner and not self.app.focusWindow())):
            self.show(True, sym=True)

    def show(self, value, automatic=False, sym=False):
        if value and self.prefer_keys and not sym:
            return
        enable = bool(value and self.enabled())
        if enable == self.active:
            return
        self.generation += 1
        self.automatic = enable and automatic
        self.active = enable
        self.target = self.app.focusWindow() if self.active else None
        if self.target:
            self.session.reserve_editor(self.target)
        if not self.active:
            self.session.fit_editor(restore=True)
        self.root.setProperty("keyboardOpen", self.active)
        self.next_update.start()

    def toggle(self):
        self.show(not self.active)

    def update_panel(self):
        screen = next((s for s in self.app.screens() if s.name() == self.session.builtin), None)
        if screen is None:
            return
        # Keep the seat capability stable across hotplug. Removing its only
        # keyboard can strand Qt focus on the previous output. Only the panel
        # is suspended while docked. A desktop-only session never binds.
        if self.enabled():
            self.ime.enable(True)
        external = next((row["id"] for row in self.session.tracker.rows.values()
                         if row["focused"] and row["output"] == self.session.builtin), None)
        focus = self.app.focusWindow()
        if self.active and (not self.enabled() or (external and self.target is not None)):
            self.show(False)
        # A manual dismissal lasts until the next field activation. Do not
        # reopen on surrounding-text updates, window titles or layout changes.
        epoch = self.ime.epoch if self.enabled() and self.ime.active and external and focus is None else None
        if self.owner != external or self.epoch != epoch:
            if self.active and not self.target:
                self.show(False)
            self.owner, self.epoch = external, epoch
            if epoch is not None and self.auto:
                self.show(True, automatic=True)
        full = focus is not None and focus is not self.root and focus.visibility() == QWindow.FullScreen
        state = dict(keyboard=self.active, symbolsOnly=self.prefer_keys,
                     native=self.target is not None, edges=bool(self.enabled() and (external or full)),
                     tablet=self.root.property("tablet"), light=self.root.property("officeLight"),
                     x=screen.geometry().x(), y=screen.geometry().y(),
                     width=screen.geometry().width(), height=screen.geometry().height())
        if self.active:
            state.update(generation=self.generation, protocol=self.epoch is not None,
                         virtual=self.ime.virtual)
            if not self.prefer_keys:
                state.update(self.options())
        if self.last == state:
            return
        if self.child.state() == QProcess.NotRunning:
            if not (state["keyboard"] or state["edges"]):
                return
            self.child.start("/usr/bin/python3", [str(Path(__file__).with_name("touch_panel.py"))])
        self.last = state
        self.child.write((json.dumps(state) + "\n").encode())

    def native_key(self, key):
        # Deliver only to the focused editor. Keep the real Wayland seat intact.
        if not (self.active and self.target and self.target == self.app.focusWindow() and self.field()):
            return
        if len(key) > 1:
            event = QInputMethodEvent()
            event.setCommitString(key)
            self.app.sendEvent(self.field(), event)
            return
        special = {"⌫": (Qt.Key_Backspace, "\b"), "↵": (Qt.Key_Return, "\r")}
        code, text = special.get(key, (ord(key.upper()) if key.isascii() else 0, key))
        for kind in (QEvent.KeyPress, QEvent.KeyRelease):
            self.app.sendEvent(self.target, QKeyEvent(kind, code, Qt.NoModifier, text))

    def read(self):
        while self.child.canReadLine():
            action = bytes(self.child.readLine()).strip()
            if action.startswith(b"key "):
                generation, key = json.loads(action[4:])
                if not self.active or generation != self.generation:
                    continue
                if self.target:
                    self.native_key(key)
                elif self.epoch is not None and not self.app.focusWindow():
                    self.ime.commit(self.epoch, key)
            elif action == b"unavailable":
                self.failed()
            elif action in (b"show", b"hide"):
                self.show(action == b"show")
            elif action in (b"overview", b"hub", b"controls", b"back") and self.enabled():
                self.show(False)
                if action == b"back":
                    if not self.ime.special("esc"):
                        QProcess.startDetached("wtype", ["-k", "Escape"])
                    continue
                for row in self.session.tracker.rows.values():
                    if row["focused"] and row["output"] == self.session.builtin:
                        self.session.tracker.perform(row["id"], "hide")
                        break
                self.root.showOverview()
                if action == b"hub":
                    self.root.openHub()
                elif action == b"controls":
                    self.root.setControls(True)

    def failed(self, *_):
        self.root.setProperty("keyboardAvailable", False)
        self.show(False)
        print("Touch panel unavailable. Check GTK Layer Shell and wtype.", file=sys.stderr)

    def exited(self, code, *_):
        self.last = None
        if code:
            self.failed()

    def stop(self):
        self.ime.enable(False)
        self.devices.stop()
        self.next_update.stop()
        if self.child.state() != QProcess.NotRunning:
            self.child.closeWriteChannel()
            if not self.child.waitForFinished(750):
                self.child.kill()
                self.child.waitForFinished(500)
