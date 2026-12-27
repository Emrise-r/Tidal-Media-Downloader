#!/usr/bin/env python
# -*- encoding: utf-8 -*-
"""
@File    :  rows.py
@Desc    :  Turns what TIDAL returns into rows for the table.
"""
import re

from PyQt5.QtCore import QAbstractTableModel, QModelIndex, Qt

from enums import Type
from gui.style import GOLD, SILVER
from printf import Printf
from tidal import TIDAL_API

KINDS = [(Type.Track, 'Tracks'), (Type.Album, 'Albums'), (Type.Playlist, 'Playlists'),
         (Type.Artist, 'Artists'), (Type.Video, 'Videos')]
BADGES = {'HI_RES_LOSSLESS': ('Hi-Res', GOLD), 'HI_RES': ('Master', GOLD), 'MQA': ('Master', GOLD),
          'LOSSLESS': ('Lossless', SILVER), 'HIGH': ('High', SILVER), 'LOW': ('Low', SILVER)}
ITEM = Qt.UserRole


def plural(count, word):
    return '%d %s%s' % (count, word, '' if count == 1 else 's')


def clock(seconds):
    if not seconds:
        return ''
    minutes, seconds = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return '%d:%02d:%02d' % (hours, minutes, seconds) if hours else '%d:%02d' % (minutes, seconds)


class Row:
    """What the table shows for one search result, whatever its type."""

    def __init__(self, kind, item):
        self.kind, self.item = kind, item
        self.title = item.name if kind == Type.Artist else item.title
        if getattr(item, 'version', None):
            self.title += ' (%s)' % item.version
        self.subtitle = self.info = ''
        self.time = clock(getattr(item, 'duration', 0))
        self.badge = None
        self.cover, self.size = None, '160x160'
        if kind in (Type.Track, Type.Album, Type.Video):
            self.subtitle = TIDAL_API.getArtistsName(item.artists)
        if kind in (Type.Track, Type.Album):
            quality = Printf.__maxQuality__(item)
            self.badge = BADGES.get(quality, (quality, SILVER)) if quality else None

        if kind == Type.Track:
            self.info, self.cover = item.album.title or '', item.album.cover
        elif kind == Type.Album:
            year = (item.releaseDate or '')[:4]
            self.info = ' · '.join(x for x in (plural(item.numberOfTracks, 'track'), year) if x)
            self.cover = item.cover
        elif kind == Type.Playlist:
            self.subtitle = (item.description or '').replace('\n', ' ')
            self.info = plural(item.numberOfTracks, 'track')
            self.cover = item.squareImage
        elif kind == Type.Artist:
            self.cover = item.picture
        elif kind == Type.Video:
            height = re.search(r'(\d+)P', str(item.quality))
            self.badge = (height.group(1) + 'p', SILVER) if height else None
            self.cover, self.size = item.imageID, '160x107'

    def coverUrl(self):
        return TIDAL_API.getCoverUrl(self.cover, *self.size.split('x')) if self.cover else None


class RowModel(QAbstractTableModel):
    """Columns: tick box, title, album or details, time, quality. A row that is None is still loading."""

    def __init__(self, parent):
        super().__init__(parent)
        self.kind, self.rows, self.headers = Type.Track, [], [''] * 5

    def show(self, kind, rows):
        self.beginResetModel()
        self.kind, self.rows = kind, rows
        self.headers = ['', 'Name' if kind == Type.Artist else 'Title',
                        {Type.Track: 'Album', Type.Album: 'Details', Type.Playlist: 'Details'}.get(kind, ''),
                        '' if kind == Type.Artist else 'Time',
                        '' if kind in (Type.Artist, Type.Playlist) else 'Quality']
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else 5

    def flags(self, index):
        ready = index.isValid() and self.rows[index.row()]
        return Qt.ItemIsEnabled | Qt.ItemIsSelectable if ready else Qt.NoItemFlags

    def data(self, index, role=Qt.DisplayRole):
        row = self.rows[index.row()]
        if role == ITEM:
            return row
        if row and role in (Qt.DisplayRole, Qt.ToolTipRole):
            return ('', row.title, row.info, row.time, row.badge[0] if row.badge else '')[index.column()]
        if row and role == Qt.AccessibleTextRole and index.column() == 1:
            return ', '.join(x for x in (row.title, row.subtitle) if x)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return self.headers[section]


def kindName(kind, count):
    """"1 track", "50 albums"."""
    return plural(count, dict(KINDS)[kind][:-1].lower())
