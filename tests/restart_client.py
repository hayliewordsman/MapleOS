"""Fail the first Qt shell process, then verify a fresh client on the same seat."""
import os
from pathlib import Path
import sys

from PySide6.QtCore import QTimer

base = Path(os.environ["MAPLE_TEST_BASE"])
sys.path.insert(0, str(base / "maple"))
import session


class RestartProbe(session.Session):
    def __init__(self, app, root):
        super().__init__(app, root)
        self.timer = QTimer(root, interval=150)
        self.timer.timeout.connect(self.check)
        self.timer.start()

    def check(self):
        notes = dict(session.windows(session.sway("-t", "get_tree"))).get("Maple Notes")
        if not notes or not notes["focused"] or notes["rect"]["width"] != 550:
            return
        editor = self.root.property("note")
        if editor.property("text") != "Saved before restart" or editor.property("cursorPosition") != 4:
            self.app.exit(1)
            return
        proof = base / "restored"
        if not proof.exists():
            proof.write_text(str(os.getpid()))
            # Skip graceful shutdown to exercise the real supervisor.
            os._exit(17)
        if int(proof.read_text()) != os.getpid():
            proof.write_text("recovered")
        self.app.quit()


session.Session = RestartProbe
sys.exit(session.main())
