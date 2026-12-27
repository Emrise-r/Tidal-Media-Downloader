#!/usr/bin/env python
# -*- encoding: utf-8 -*-
"""
@File    :  window.py
@Desc    :  The tidal-dl window: search or paste a link, tick rows, download.
"""
import requests
from PyQt5.QtCore import QSize, Qt
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import (QButtonGroup, QHBoxLayout, QLabel, QMessageBox, QPushButton, QStackedWidget,
                             QVBoxLayout, QWidget)

from enums import Type
from gui.downloads import Downloads
from gui.options import Options
from gui.rows import KINDS, Row, kindName
from gui.sidebar import Sidebar
from gui.style import ON_ACCENT, glyph, makeIcon
from gui.table import RowDelegate, Table, TableBox
from gui.widgets import Elided, SearchBox
from gui.workers import Workers, explain
from tidal import TIDAL_API


class Window(QWidget):
    def __init__(self):
        super().__init__(objectName='window')
        self.api = Workers(self, 1)  # TIDAL_API holds shared state: one call at a time
        self.images, self.covers = Workers(self, 4), {}
        self.request = 0  # only the newest search may fill the table
        self.kind, self.playlist = Type.Track, None

        self.setWindowTitle('tidal-dl')
        self.setWindowIcon(makeIcon())
        self.setMinimumSize(880, 560)
        self.resize(1120, 720)
        self.sidebar = Sidebar(self.api)
        self.sidebar.opened.connect(self.openPlaylist)
        page = QHBoxLayout(self)
        page.setContentsMargins(0, 0, 0, 0)
        page.setSpacing(0)
        page.addWidget(self.sidebar)
        page.addWidget(self.buildMain(), 1)
        self.setKind(Type.Track)
        self.updateDownload()

    def resizeEvent(self, event):
        self.downloads.songs.updateGeometry()  # it shows fewer songs in a small window

    def start(self):
        self.message('Search for music, or choose one of your playlists.')
        self.sidebar.start()
        self.search.setFocus()

    def buildMain(self):
        main = QWidget()
        box = QVBoxLayout(main)
        box.setContentsMargins(24, 20, 24, 20)
        box.setSpacing(12)

        self.search = SearchBox('Search TIDAL or paste a link')
        self.search.returnPressed.connect(self.runSearch)
        go = QPushButton('Search')
        go.clicked.connect(self.runSearch)
        line = QHBoxLayout()
        line.setSpacing(8)
        line.addWidget(self.search, 1)
        line.addWidget(go)
        box.addLayout(line)

        self.kindButtons = QButtonGroup(self)
        line = QHBoxLayout()
        line.setSpacing(4)
        for kind, label in KINDS:
            button = QPushButton(label, objectName='kind')
            button.setCheckable(True)
            self.kindButtons.addButton(button, kind.value)
            line.addWidget(button)
        line.addStretch(1)
        self.kindButtons.buttonClicked.connect(self.kindClicked)
        box.addLayout(line)

        self.heading = Elided('', objectName='heading')
        self.count = QLabel('')
        self.all = QPushButton('Select all')
        self.none = QPushButton('Clear')
        self.button = QPushButton('Download', objectName='primary')
        self.button.setIcon(glyph('download', ON_ACCENT, gap=4))
        self.button.setIconSize(QSize(20, 16))
        self.button.clicked.connect(self.downloadSelected)
        line = QHBoxLayout()
        line.setSpacing(8)
        for widget in (self.heading, self.count, self.all, self.none):
            line.addWidget(widget)
        line.addStretch(1)
        line.addWidget(self.button)
        line.setContentsMargins(0, 0, 0, 0)
        self.toolbar = QWidget()
        self.toolbar.setLayout(line)
        box.addWidget(self.toolbar)

        self.table = Table(self.covers)
        self.table.selectionModel().selectionChanged.connect(lambda *_: self.updateDownload())
        self.table.chosen.connect(self.downloadChosen)
        self.all.clicked.connect(self.table.selectAll)
        self.none.clicked.connect(self.table.clearSelection)

        self.empty = QLabel('', objectName='empty')
        self.empty.setAlignment(Qt.AlignCenter)
        self.empty.setWordWrap(True)
        self.pages = QStackedWidget()
        self.pages.addWidget(self.empty)
        self.tableBox = TableBox(self.table)
        self.pages.addWidget(self.tableBox)
        box.addWidget(self.pages, 1)

        self.downloads = Downloads()
        self.downloads.changed.connect(self.updateDownload)
        box.addWidget(self.downloads)
        self.options = Options()
        box.addWidget(self.options)
        for button in main.findChildren(QPushButton):
            button.setFocusPolicy(Qt.TabFocus)  # a mouse click shouldn't leave a focus outline behind
        return main

    # -------------------------------------------------------------- search
    def setKind(self, kind):
        self.kind = kind
        self.kindButtons.button(kind.value).setChecked(True)

    def kindClicked(self, button):
        self.setKind(Type(self.kindButtons.id(button)))
        if self.search.text().strip() and not self.search.text().startswith('http'):
            self.runSearch()

    def runSearch(self):
        text = self.search.text().strip()
        if not text:
            self.search.setFocus()
            return
        kind = self.kind

        def find():
            if not text.startswith('http'):
                return kind, TIDAL_API.getSearchResultItems(TIDAL_API.search(text, kind, limit=50), kind)
            linked, id = TIDAL_API.parseUrl(text)
            if linked not in [k for k, _ in KINDS]:
                raise Exception("This link isn't a TIDAL track, album, playlist, artist or video.")
            return linked, [TIDAL_API.getTypeData(id, linked)]

        self.sidebar.clearChoice()
        self.load(find, 'Searching…', 'Nothing found for “%s”.' % text)

    def openPlaylist(self, playlist):
        self.search.clear()
        self.setKind(Type.Track)
        self.load(lambda: (Type.Track, TIDAL_API.getItems(playlist.uuid, Type.Playlist)[0]),
                  'Loading…', 'This playlist has no tracks.', playlist)

    def load(self, work, waiting, nothing, playlist=None):
        self.request += 1
        request = self.request
        self.playlist = playlist
        self.heading.setText(playlist.title if playlist else '')
        self.heading.setVisible(playlist is not None)
        self.showRows(self.kind, [None] * max(3, (self.pages.height() - 36) // RowDelegate.HEIGHT))
        self.count.setText(waiting)

        def done(result):
            if request != self.request:
                return
            kind, items = result
            rows = [Row(kind, item) for item in items or [] if item is not None]
            if not rows:
                self.message(nothing)
                return
            self.setKind(kind)
            self.showRows(kind, rows)
            for url in {row.coverUrl() for row in rows} - set(self.covers) - {None}:
                self.covers[url] = None  # requested, so it isn't loaded twice
                self.images.do(lambda url=url: (url, requests.get(url, timeout=10)), self.showCover)

        def failed(error):
            if request == self.request:
                self.message(explain(error))
        self.api.do(work, done, failed)

    def showRows(self, kind, rows):
        self.table.fill(kind, rows)
        self.tableBox.fitScroll()
        self.toolbar.show()
        self.pages.setCurrentWidget(self.tableBox)
        self.updateDownload()

    def message(self, text):
        self.playlist = None
        self.table.fill(self.kind, [])
        self.toolbar.hide()
        self.empty.setText(text)
        self.pages.setCurrentWidget(self.empty)
        self.updateDownload()

    def showCover(self, result):
        url, response = result
        cover = QPixmap()
        if response.ok and cover.loadFromData(response.content):
            self.covers[url] = cover
            self.table.viewport().update()

    # ------------------------------------------------------------ download
    def updateDownload(self):
        count, rows, kind = len(self.table.ticked()), self.table.model().rows, self.table.model().kind
        ready = bool(rows and rows[0])
        if ready:
            self.count.setText('%d selected' % count if count else kindName(kind, len(rows)))
        self.all.setEnabled(ready)
        self.none.setEnabled(count > 0)
        self.button.setEnabled(ready and not self.downloads.busy and (count > 0 or self.playlist is not None))
        if count and kind == Type.Artist:
            self.button.setText('Download all albums')
        elif count:
            self.button.setText('Download %d' % count)
        else:
            self.button.setText('Download playlist' if self.playlist else 'Download')
        self.button.setToolTip('Wait until this download is finished.' if self.downloads.busy else
                               '' if self.button.isEnabled() else 'Tick what you want to download first.')

    def downloadSelected(self):
        rows = self.table.ticked()
        if self.downloads.busy:
            return
        if rows:
            self.downloads.download(rows[0].kind, [row.item for row in rows])
        elif self.playlist:
            self.downloads.download(Type.Playlist, [self.playlist])

    def downloadChosen(self):
        """Enter in the table: the ticked rows, or the current one if nothing is ticked."""
        if not self.table.ticked() and self.table.currentIndex().isValid():
            self.table.selectRow(self.table.currentIndex().row())
        if self.table.ticked():
            self.downloadSelected()

    def closeEvent(self, event):
        question = 'A download is still running. Stop it and quit?'
        if self.downloads.busy and QMessageBox.question(self, 'tidal-dl', question, QMessageBox.Yes | QMessageBox.No,
                                                        QMessageBox.No) != QMessageBox.Yes:
            event.ignore()
            return
        self.images.clear()
        event.accept()
