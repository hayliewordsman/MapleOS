"""Decode real local audio without requiring speakers or a sound server."""

from pathlib import Path
import os
import sys
import tempfile
import wave
from PySide6.QtCore import QCoreApplication, QUrl
from PySide6.QtMultimedia import QAudioBufferOutput
from PySide6.QtTest import QTest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "image/atomic"))
from music import Music


def wait_for(predicate):
    for _ in range(100):
        QTest.qWait(50)
        if predicate():
            return
    raise AssertionError(f"playback timeout: {music.error}")


app = QCoreApplication([])
with tempfile.TemporaryDirectory() as temp:
    os.environ["XDG_CONFIG_HOME"] = temp
    for track in ("B", "A"):
        with wave.open(str(Path(temp, track + ".wav")), "wb") as audio:
            audio.setparams((1, 2, 16000, 0, "NONE", ""))
            audio.writeframes(b"\x00\x20\x00\xe0" * 12000)
    music = Music()
    buffers = QAudioBufferOutput()
    decoded = []
    buffers.audioBufferReceived.connect(lambda buf: decoded.append(buf.frameCount()))
    music.player.setAudioOutput(None)
    music.player.setAudioBufferOutput(buffers)
    music.openFolder(QUrl.fromLocalFile(temp))
    assert music.tracks == ["A", "B"]
    music.toggle()
    wait_for(lambda: sum(decoded) > 0 and music.duration > 0)
    music.toggle()
    assert not music.playing
    music.seek(800)
    music.toggle()
    wait_for(lambda: music.index == 1 and music.playing)
    music.step(-1)
    assert music.index == 0
    music.favourite()
    music.filterQueue()
    assert music.tracks == ["A"] and music.starred
    music.toggle()
    wait_for(lambda: music.player.isSeekable() and music.duration > 0)
    music.seek(530)
    music.remember()
    restored = Music()
    wait_for(lambda: restored.position >= 500)
    assert not restored.playing and restored.filteredQueue and restored.tracks == ["A"]
    restored.filterQueue()
    assert restored.tracks == ["A", "B"]
    print("PASS favourites, restored track and paused playhead")
    music.stop()
    print("PASS local music playback, pause, seek, automatic next and previous")
