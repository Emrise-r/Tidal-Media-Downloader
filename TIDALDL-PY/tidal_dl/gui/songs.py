#!/usr/bin/env python
# -*- encoding: utf-8 -*-
"""
@File    :  songs.py
@Desc    :  The songs of a running download, each with its own progress.
"""
from PyQt5.QtCore import QRectF, QSize, Qt
from PyQt5.QtGui import QColor, QPainter
from PyQt5.QtWidgets import QListWidget, QListWidgetItem, QSizePolicy, QStyledItemDelegate

from gui.rows import ITEM
from gui.style import ACCENT, EDGE, ERROR, LINE, MUTED, TEXT, drawGlyph, drawText

WAITING, RUNNING, DONE, FAILED, LEFT = 'Waiting', 'Downloading', 'Done', 'Failed', 'Not downloaded'


class Song:
    def __init__(self, item):
        self.item, self.state, self.percent = item, WAITING, 0
        version = getattr(item, 'version', None)
        self.title = '%s (%s)' % (item.title, version) if version else item.title

    def share(self):
        """How much of this song is finished, from 0 to 1."""
        return 1 if self.state in (DONE, FAILED) else self.percent / 100


class SongDelegate(QStyledItemDelegate):
    HEIGHT = 30

    def sizeHint(self, option, index):
        return QSize(80, self.HEIGHT)

    def paint(self, p, option, index):
        song, box = index.data(ITEM), option.rect.adjusted(0, 0, -14, 0)
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        icon = QRectF(box.left(), box.center().y() - 7.5, 16, 16)
        if song.state in (DONE, FAILED):
            drawGlyph(p, *(('check', icon, ACCENT) if song.state == DONE else ('clear', icon, ERROR)))
        else:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(ACCENT if song.state == RUNNING else EDGE))
            p.drawEllipse(icon.center(), 3, 3)
        running = song.state == RUNNING
        drawText(p, box, '%d%%' % song.percent if running else song.state, option.font, 13,
                 ERROR if song.state == FAILED else MUTED, right=True)
        if running:
            track = QRectF(box.right() - 164, box.center().y() - 1.5, 120, 4)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(LINE))
            p.drawRoundedRect(track, 2, 2)
            p.setBrush(QColor(ACCENT))
            p.drawRoundedRect(QRectF(track.left(), track.top(), track.width() * song.percent / 100, 4), 2, 2)
        drawText(p, box.adjusted(26, 0, -176 if running else -110, 0), song.title, option.font, 14,
                 MUTED if song.state in (WAITING, LEFT) else TEXT)
        p.restore()


class SongList(QListWidget):
    def __init__(self):
        super().__init__()
        self.setAccessibleName('Songs in this download')
        self.setItemDelegate(SongDelegate(self))
        self.setSelectionMode(QListWidget.NoSelection)
        self.setFocusPolicy(Qt.NoFocus)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollMode(QListWidget.ScrollPerPixel)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.entries = {}  # by identity: a playlist can have the same song twice

    def sizeHint(self):
        most = 5 if self.window().height() >= 660 else 3  # leave room for the results in a small window
        return QSize(200, SongDelegate.HEIGHT * min(most, max(1, self.count())))

    def start(self):
        self.clear()
        self.entries = {}

    def songs(self):
        return [song for song, _ in self.entries.values()]

    def add(self, items):
        for item in items:
            song, entry = Song(item), QListWidgetItem()
            entry.setData(ITEM, song)
            self.entries[id(item)] = song, entry
            self.addItem(entry)
            self.change(item, WAITING)
        self.updateGeometry()
        return [self.entries[id(item)][0] for item in items]

    def change(self, item, state, percent=0, error=''):
        if id(item) not in self.entries:
            return
        song, entry = self.entries[id(item)]
        song.state, song.percent = state, percent
        entry.setText('%s, %s' % (song.title, state))  # for screen readers
        entry.setToolTip(error)
        if state == RUNNING and not percent:
            self.scrollToItem(entry)

    def finish(self):
        """What hasn't been downloaded by now never will be."""
        for song in self.songs():
            if song.state in (WAITING, RUNNING):
                self.change(song.item, LEFT)
