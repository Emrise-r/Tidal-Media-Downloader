#!/usr/bin/env python
# -*- encoding: utf-8 -*-
"""
@File    :  downloads.py
@Desc    :  The card that shows a running download: the songs, a bar for all of them, and Stop.
"""
import re
import sys

import aigpy
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFontDatabase
from PyQt5.QtWidgets import QFrame, QHBoxLayout, QLabel, QPlainTextEdit, QProgressBar, QPushButton, QVBoxLayout

import download
from download import STOP, Watch
from enums import Type
from events import start_type
from gui.rows import KINDS, kindName, plural
from gui.songs import DONE, FAILED, RUNNING, SongList
from gui.style import ERROR, TEXT
from gui.workers import Workers
from model import Video
from printf import Printf

PROGRESS = re.compile(r'^\s*(\d+)%\|')
ANSI = re.compile(r'\x1b\[[0-9;]*m')


class Percent(aigpy.download.UserProgress):
    """The download code counts bytes; this passes on whole percents."""

    def __init__(self, tell):
        super().__init__()
        self.tell, self.last = tell, 0

    def updateCurNum(self):
        percent = min(100, self.curNum * 100 // max(1, self.maxNum))
        if percent != self.last:
            self.last = percent
            self.tell(percent)

    def updateMaxNum(self):
        pass

    def updateStream(self, stream):
        pass


class Follow(Watch):
    """Runs in the download's threads and passes everything on to the window's thread."""

    def __init__(self, tell):
        self.tell = tell

    def part(self, number, total):
        self.tell('showPart', (number, total))

    def queued(self, items, parent):
        self.tell('showSongs', (items, parent))

    def started(self, item):
        self.tell('showSong', (item, RUNNING))
        return Percent(lambda percent: self.tell('showSong', (item, RUNNING, percent)))

    def finished(self, item, error):
        self.tell('showSong', (item, FAILED if error else DONE, 100, error))


class Downloads(QFrame):
    changed = pyqtSignal()  # a download has started or ended
    told = pyqtSignal(str, object)  # from a download thread: the method to call, and its arguments

    def __init__(self):
        super().__init__(objectName='card')
        self.loader = Workers(self, 1)
        self.busy, self.buffer, self.problems = False, '', []
        self.kind, self.step, self.part = Type.Track, (1, 1), (1, 1)  # item 1 of 1; an artist: album 1 of 1
        self.group, self.parent_ = [], None  # the songs of the current album or playlist
        self.status = QLabel('')
        self.status.setWordWrap(True)
        self.status.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.counter = QLabel('', objectName='muted')
        self.details = QPushButton('Details', objectName='small')
        self.details.clicked.connect(self.toggleLog)
        self.halt = QPushButton('Stop', objectName='small')
        self.halt.clicked.connect(self.stop)
        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setAccessibleName('Download progress')
        self.songs = SongList()
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(2000)
        self.log.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.log.setFixedHeight(150)
        mono = 'Consolas' if sys.platform == 'win32' else QFontDatabase.systemFont(QFontDatabase.FixedFont).family()
        self.log.setStyleSheet('font-family: "%s"; font-size: 12px;' % mono)
        self.log.hide()
        line = QHBoxLayout()
        line.setSpacing(8)
        line.addWidget(self.status, 1)
        for widget in (self.counter, self.details, self.halt):
            line.addWidget(widget)
        box = QVBoxLayout(self)
        box.setContentsMargins(16, 12, 12, 12)
        box.setSpacing(10)
        box.addLayout(line)
        box.addWidget(self.bar)
        box.addWidget(self.songs)
        box.addWidget(self.log)
        self.hide()
        self.told.connect(self.hear)
        download.WATCH = Follow(self.told.emit)

    def download(self, kind, items):
        names = [item.name if kind == Type.Artist else item.title for item in items]
        self.busy, self.problems, self.buffer = True, [], ''
        self.kind, self.group, self.parent_ = kind, [], None
        STOP.clear()
        self.log.clear()
        self.halt.setText('Stop')
        self.halt.setEnabled(True)
        self.bar.show()
        self.songs.start()
        self.songs.hide()
        self.show()
        self.changed.emit()
        what = names[0] if len(names) == 1 else kindName(kind, len(names))
        self.setStatus('Downloading %s' % what)
        self.showItem(1, len(items))
        if kind in (Type.Track, Type.Video):
            self.showSongs(items, None)

        def work():
            for number, (item, name) in enumerate(zip(items, names), 1):
                if STOP.is_set():
                    return False
                self.told.emit('showItem', (number, len(items), name))
                try:
                    start_type(kind, item)
                except Exception as e:
                    Printf.err(str(e))
            return not STOP.is_set()
        self.loader.do(work, lambda complete: self.finished(what, complete))

    def stop(self):
        if not self.busy:
            self.hide()
            return
        STOP.set()
        self.halt.setEnabled(False)
        self.halt.setText('Stopping…')
        self.setStatus('Stopping after this song…')

    def hear(self, name, arguments):
        getattr(self, name)(*arguments)

    def showItem(self, number, total, name=None):
        """One of the ticked rows starts. For tracks and videos that is the song itself."""
        self.step, self.part = (number, total), (1, 1)
        if self.kind not in (Type.Track, Type.Video):
            self.group = []
            if name and not STOP.is_set():
                self.setStatus('Downloading %s' % name)
        self.showProgress()

    def showPart(self, number, total):
        self.part, self.group = (number, total), []
        self.showProgress()

    def showSongs(self, items, parent):
        if parent is not self.parent_:
            self.parent_, self.group = parent, []
        self.group = self.group + self.songs.add(items)
        if parent and not STOP.is_set():
            self.setStatus('Downloading %s' % parent.title)
        self.songs.setVisible(self.songs.count() > 1 and self.log.isHidden())
        self.showProgress()

    def showSong(self, item, state, percent=0, error=''):
        self.songs.change(item, state, percent, error)
        self.songs.viewport().update()
        self.showProgress()

    def showProgress(self):
        """The bar counts everything that is known: it fills once, not once for each song."""
        songs, single = self.group, self.kind in (Type.Track, Type.Video)
        share = sum(song.share() for song in songs) / len(songs) if songs else 0
        if not single:
            for number, total in (self.part, self.step):
                share = (number - 1 + share) / total
        self.bar.setRange(0, 100 if share else 0)  # 0 to 0: busy, nothing has arrived yet
        self.bar.setValue(int(share * 100))
        words = []
        for (number, total), kind in ((self.step, self.kind), (self.part, Type.Album)):
            if total > 1 and not single:
                words.append('%s %d of %d' % (dict(KINDS)[kind][:-1], number, total))
        if len(songs) > 1:
            words.append('%d of %d done' % (sum(song.state in (DONE, FAILED) for song in songs), len(songs)))
        elif share and not words:
            words.append('%d%%' % (share * 100))
        self.counter.setText(' · '.join(words))

    def finished(self, what, complete):
        self.busy = False
        self.songs.finish()
        self.bar.hide()
        self.counter.setText('')
        self.halt.setText('Close')
        self.halt.setEnabled(True)
        if self.problems:
            self.setStatus('%s with %s: %s' % ('Finished' if complete else 'Stopped',
                                               plural(len(self.problems), 'problem'), self.problems[0]), ERROR)
        elif complete:
            self.setStatus('Downloaded %s' % what)
        else:
            self.setStatus('Stopped. Finished songs are in your download folder.')
        self.changed.emit()

    def setStatus(self, text, color=TEXT):
        self.status.setStyleSheet('color: %s;' % color)
        self.status.setText(text)

    def printed(self, text):
        self.buffer += text
        *lines, self.buffer = re.split(r'[\r\n]', self.buffer)
        for line in lines:
            line = ANSI.sub('', line).rstrip()
            percent = PROGRESS.match(line)
            if percent:
                # Tracks report by themselves (Percent); for videos the printed line is all there is.
                for song in self.songs.songs():
                    if song.state == RUNNING and isinstance(song.item, Video):
                        self.showSong(song.item, RUNNING, int(percent.group(1)))
            elif line:
                self.log.appendPlainText(line)
                if '[ERR]' in line:
                    self.problems.append(line.split('[ERR]', 1)[1].strip())

    def toggleLog(self):
        self.log.setVisible(self.log.isHidden())
        self.songs.setVisible(self.songs.count() > 1 and self.log.isHidden())
        self.details.setText('Details' if self.log.isHidden() else 'Hide details')
