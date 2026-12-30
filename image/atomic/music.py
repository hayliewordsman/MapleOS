"""Local music queue owned by the session, independent of the visible player."""

from pathlib import Path

from PySide6.QtCore import (
    Property,
    QObject,
    QSettings,
    QStandardPaths,
    QTimer,
    QUrl,
    Signal,
    Slot,
)
from PySide6.QtMultimedia import QAudioOutput, QMediaMetaData, QMediaPlayer

AUDIO = {".flac", ".opus", ".ogg", ".wav", ".m4a", ".aac", ".mp3"}


class Music(QObject):
    changed = Signal()
    progress = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.settings = QSettings("MapleOS", "Music")
        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)
        self.player.setAudioOutput(self.audio)
        self.files = []
        self.current = -1
        self.library = []
        self.resume = 0
        self.filtered = False
        self.favourites = self.settings.value("favourites", [], type=list)
        self.checkpoint = QTimer(self, interval=5000)
        self.checkpoint.timeout.connect(self.remember)
        self.checkpoint.start()
        self.error = ""
        self.player.playbackStateChanged.connect(lambda _: self.changed.emit())
        self.player.positionChanged.connect(lambda _: self.progress.emit())
        self.player.durationChanged.connect(lambda _: self.progress.emit())
        self.player.metaDataChanged.connect(self.changed)
        self.player.mediaStatusChanged.connect(self.status)
        self.player.errorOccurred.connect(self.failed)
        self.directory = self.settings.value("directory", "") or QStandardPaths.writableLocation(
            QStandardPaths.MusicLocation
        )
        if self.directory and Path(self.directory).is_dir():
            path = Path(self.settings.value("track", ""))
            position = self.settings.value("position", 0, type=int)
            filtered = self.settings.value("filtered", False, type=bool)
            self.openFolder(QUrl.fromLocalFile(self.directory))
            if filtered and any(str(f) in self.favourites for f in self.library):
                self.filterQueue()
            if path in self.files:
                self.current = self.files.index(path)
                self.resume = position
                self.player.setSource(QUrl.fromLocalFile(str(path)))

    @Slot()
    def remember(self):
        self.settings.setValue("filtered", self.filtered)
        self.settings.setValue("favourites", self.favourites)
        self.settings.setValue("track", str(self.files[self.current]) if self.current >= 0 else "")
        self.settings.setValue("position", self.resume or self.position)
        self.settings.sync()

    @Slot()
    def favourite(self):
        if self.current < 0:
            return
        path = str(self.files[self.current])
        if path in self.favourites:
            self.favourites.remove(path)
            if self.filtered:
                self.filterQueue()
        else:
            self.favourites.append(path)
        self.remember()
        self.changed.emit()

    @Slot()
    def filterQueue(self):
        tracks = [f for f in self.library if str(f) in self.favourites]
        if not tracks and not self.filtered:
            return
        previous = self.files[self.current] if self.current >= 0 else None
        self.filtered = not self.filtered
        self.files = tracks if self.filtered else self.library
        if previous in self.files:
            self.current = self.files.index(previous)
        else:
            self.resume = 0
            self.player.stop()
            self.player.setSource(QUrl())
            self.current = 0 if self.files else -1
        self.remember()
        self.changed.emit()

    filteredQueue = Property(bool, lambda self: self.filtered, notify=changed)
    starred = Property(
        bool,
        lambda self: self.current >= 0 and str(self.files[self.current]) in self.favourites,
        notify=changed,
    )
    hasFavourites = Property(
        bool, lambda self: any(str(f) in self.favourites for f in self.library), notify=changed
    )

    @Slot(result=QUrl)
    def browseFrom(self):
        # The picker navigates local directories only.
        current = Path(self.directory) if self.directory else Path.home()
        return QUrl.fromLocalFile(str(current if current.is_dir() else Path.home()))

    @Slot(QUrl)
    def openFolder(self, url):
        if not url.isLocalFile():
            return
        folder = Path(url.toLocalFile())
        try:
            files = sorted(
                (
                    f
                    for f in folder.iterdir()
                    if f.suffix.lower() in AUDIO and f.is_file() and not f.is_symlink()
                ),
                key=lambda f: f.name.casefold(),
            )
        except OSError:
            self.error = "This folder is unavailable. Choose another folder."
            self.changed.emit()
            return
        self.player.stop()
        self.player.setSource(QUrl())
        self.directory = str(folder)
        self.settings.setValue("directory", self.directory)
        self.filtered = False
        self.resume = 0
        self.library = self.files = files
        self.current = 0 if files else -1
        self.error = "" if files else "No audio files in this folder."
        self.changed.emit()

    @Slot(int)
    def select(self, index):
        if 0 <= index < len(self.files):
            self.resume = 0
            self.current = index
            self.error = ""
            self.player.setSource(QUrl.fromLocalFile(str(self.files[index])))
            self.player.play()
            self.changed.emit()

    @Slot()
    def toggle(self):
        if self.playing:
            self.player.pause()
            self.remember()
        elif self.player.source().isEmpty() or self.error:
            self.select(self.current)
        else:
            self.player.play()

    @Slot(int)
    def step(self, direction):
        if self.files:
            self.select((self.current + direction) % len(self.files))

    @Slot(int)
    def seek(self, position):
        if self.player.isSeekable():
            self.player.setPosition(max(0, min(self.player.duration(), position)))

    @Slot()
    def stop(self):
        self.player.stop()

    def status(self, state):
        if state == QMediaPlayer.LoadedMedia and self.resume:
            self.seek(self.resume)
            self.resume = 0
        if state == QMediaPlayer.EndOfMedia and self.current + 1 < len(self.files):
            self.select(self.current + 1)

    def failed(self, code, message):
        self.error = message or "Playback failed"
        self.changed.emit()

    @Property("QStringList", notify=changed)
    def tracks(self):
        return [f.stem for f in self.files]

    @Property(str, notify=changed)
    def title(self):
        if self.current < 0:
            return "Choose a music folder"
        return self.player.metaData().stringValue(QMediaMetaData.Title) or self.files[self.current].stem

    @Property(str, notify=changed)
    def subtitle(self):
        return (
            self.error
            or self.player.metaData().stringValue(QMediaMetaData.ContributingArtist)
            or Path(self.directory).name
        )

    @Property(str, notify=changed)
    def artwork(self):
        for name in ("cover.jpg", "cover.png", "folder.jpg"):
            cover = Path(self.directory, name)
            if cover.is_file() and not cover.is_symlink():
                return QUrl.fromLocalFile(str(cover)).toString()
        return ""

    @Property(bool, notify=changed)
    def playing(self):
        return self.player.playbackState() == QMediaPlayer.PlayingState

    index = Property(int, lambda self: self.current, notify=changed)
    position = Property(int, lambda self: self.player.position(), notify=progress)
    duration = Property(int, lambda self: self.player.duration(), notify=progress)
