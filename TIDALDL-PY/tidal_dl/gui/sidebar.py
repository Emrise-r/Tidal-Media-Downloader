#!/usr/bin/env python
# -*- encoding: utf-8 -*-
"""
@File    :  sidebar.py
@Desc    :  The left side: your playlists, and the login.
"""
from PyQt5.QtCore import QRectF, QSize, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QPainter, QPen
from PyQt5.QtWidgets import (QFrame, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPushButton, QStyle,
                             QStyledItemDelegate, QVBoxLayout)

import apiKey
from events import loginByConfig, loginByPkce
from gui.rows import ITEM
from gui.style import ACCENT, MUTED, RAISED, SELECTED, TEXT, drawText
from gui.widgets import KeyboardFocus
from settings import SETTINGS
from tidal import TIDAL_API


class Playlists(KeyboardFocus, QListWidget):
    pass


class PlaylistDelegate(QStyledItemDelegate):
    def sizeHint(self, option, index):
        return QSize(80, 36)

    def paint(self, p, option, index):
        box, view = option.rect.adjusted(8, 1, -8, -1), self.parent()
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        selected = option.state & QStyle.State_Selected
        focused = view.keyboard and view.hasFocus() and view.currentIndex() == index
        if selected or focused or option.state & QStyle.State_MouseOver:
            p.setPen(QPen(QColor(ACCENT), 2) if focused else Qt.NoPen)
            p.setBrush(QColor(SELECTED if selected else RAISED))
            p.drawRoundedRect(QRectF(box), 6, 6)
        count = str(index.data(ITEM).numberOfTracks)
        inner = box.adjusted(12, 0, -12, 0)
        drawText(p, inner.adjusted(0, 0, -44, 0), index.data(), option.font, 14, TEXT)
        drawText(p, inner, count, option.font, 13, MUTED, right=True)
        p.restore()


class Sidebar(QFrame):
    opened = pyqtSignal(object)  # a playlist was chosen

    def __init__(self, api):
        super().__init__(objectName='side')
        self.api = api
        self.setFixedWidth(220)
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 20, 0, 16)
        box.setSpacing(6)
        brand = QLabel('tidal-dl', objectName='brand')
        section = QLabel('Your playlists', objectName='section')
        for label in (brand, section):
            label.setContentsMargins(20, 0, 20, 0)
        self.playlists = Playlists()
        self.playlists.setAccessibleName('Your playlists')
        self.playlists.setItemDelegate(PlaylistDelegate(self.playlists))
        self.playlists.setMouseTracking(True)
        self.playlists.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.playlists.itemClicked.connect(self.choose)
        self.playlists.itemActivated.connect(self.choose)
        self.account = QLabel('Logging in…', objectName='muted')
        self.account.setWordWrap(True)
        self.account.setContentsMargins(20, 0, 20, 0)
        self.login = QPushButton('Log in with TIDAL')
        self.login.clicked.connect(self.logIn)
        self.login.hide()
        loginBox = QHBoxLayout()
        loginBox.setContentsMargins(20, 0, 20, 0)
        loginBox.addWidget(self.login)
        box.addWidget(brand)
        box.addSpacing(12)
        box.addWidget(section)
        box.addWidget(self.playlists, 1)
        box.addWidget(self.account)
        box.addLayout(loginBox)

    def choose(self, item):
        self.opened.emit(item.data(ITEM))

    def clearChoice(self):
        self.playlists.clearSelection()
        self.playlists.setCurrentRow(-1)

    def start(self):
        self.api.do(loginByConfig, self.loggedIn, lambda e: self.loggedIn(False))

    def logIn(self):
        if apiKey.getAuthMethod(SETTINGS.apiKeyIndex) != 'pkce':
            index = next(i for i in range(apiKey.getNum()) if apiKey.getAuthMethod(i) == 'pkce')
            SETTINGS.apiKeyIndex = index
            SETTINGS.save()
            TIDAL_API.apiKey = apiKey.getItem(index)
        self.login.setEnabled(False)
        self.account.setText('Finish the login in your browser. This window continues by itself.')
        self.api.do(loginByPkce, self.loggedIn, lambda e: self.loggedIn(False))

    def loggedIn(self, ok):
        self.login.setEnabled(True)
        self.login.setVisible(not ok)
        self.account.setText('✓ Logged in' if ok else 'You are not logged in.')
        if ok:
            self.api.do(TIDAL_API.getPlaylistSelf, self.showPlaylists)

    def showPlaylists(self, playlists):
        self.playlists.clear()
        for playlist in playlists:
            item = QListWidgetItem(playlist.title)
            item.setData(ITEM, playlist)
            item.setToolTip(playlist.title)
            self.playlists.addItem(item)
