#!/usr/bin/env python
# -*- encoding: utf-8 -*-
"""
@File    :  table.py
@Desc    :  The list of results: a table with tick boxes that draws its own rows and header.
"""
from PyQt5.QtCore import QEvent, QItemSelectionModel, QRect, QRectF, QSize, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PyQt5.QtWidgets import (QAbstractItemView, QHeaderView, QScrollBar, QStyle, QStyledItemDelegate, QTableView,
                             QVBoxLayout, QWidget)

from enums import Type
from gui.rows import ITEM, RowModel
from gui.style import (ACCENT, BG, EDGE, FIELD, LINE, MUTED, ON_ACCENT, RAISED, SELECTED, TEXT, drawGlyph,
                       drawText)
from gui.widgets import KeyboardFocus


def drawTick(p, box, state):
    """A tick box at the left of `box`: 0 empty, 1 some rows, 2 ticked."""
    square = QRectF(box.left() + 11, box.center().y() - 7.5, 16, 16)
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor(ACCENT if state else EDGE), 1.4))
    p.setBrush(QColor(ACCENT) if state else Qt.NoBrush)
    p.drawRoundedRect(square, 4, 4)
    p.restore()
    if state:
        drawGlyph(p, 'check' if state == 2 else 'some', square.adjusted(1.5, 1.5, -1.5, -1.5), ON_ACCENT, 2.2)


class Header(QHeaderView):
    """Column titles on the same grid as the rows, and one box that ticks all of them."""

    def __init__(self, view):
        super().__init__(Qt.Horizontal, view)
        self.setFixedHeight(36)
        self.setMouseTracking(True)

    def paintSection(self, p, box, column):
        view = self.parent()
        if column:
            drawText(p, view.inner(box, column), self.model().headers[column], self.font(), 13, MUTED,
                             right=column == 3)
        else:
            ticked, rows = len(view.selectionModel().selectedRows()), view.model().rowCount()
            drawTick(p, box, 2 if rows and ticked == rows else 1 if ticked else 0)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and event.x() < self.sectionSize(0) + 6:
            view = self.parent()
            full = len(view.selectionModel().selectedRows()) == view.model().rowCount()
            view.clearSelection() if full else view.selectAll()


class RowDelegate(QStyledItemDelegate):
    """Draws the rows. One place for all positions, so columns and headers line up exactly."""
    HEIGHT, COVER, PAD = 48, 36, 12

    def __init__(self, view, covers):
        super().__init__(view)
        self.view, self.covers, self.hovered = view, covers, -1

    def sizeHint(self, option, index):
        return QSize(28, self.HEIGHT)

    def paint(self, p, option, index):
        row, box, column = index.data(ITEM), option.rect, index.column()
        p.save()
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        ticked = bool(option.state & QStyle.State_Selected)
        if ticked:
            p.fillRect(box, QColor(SELECTED))
        elif row and index.row() == self.hovered:
            p.fillRect(box, QColor(FIELD))
        p.fillRect(QRect(box.left(), box.bottom(), box.width(), 1), QColor(LINE))
        inner = self.view.inner(box, column)
        if row is None:
            self.paintWaiting(p, inner, index)
        elif column == 0:
            drawTick(p, box, 2 if ticked else 0)
        elif column == 1:
            self.paintTitle(p, inner, row, option.font)
        elif column == 4:
            self.paintBadge(p, inner, row, option.font)
        else:
            drawText(p, inner, index.data(), option.font, 13, MUTED, right=column == 3)
        if self.view.keyboard and self.view.hasFocus() and index.row() == self.view.currentIndex().row():
            self.paintFocus(p, box, column)
        p.restore()

    def cover(self, box):
        return QRect(box.left(), box.top() + (box.height() - self.COVER) // 2, self.COVER, self.COVER)

    def paintTitle(self, p, box, row, font):
        square = self.cover(box)
        shape = QPainterPath()
        radius = self.COVER / 2 if row.kind == Type.Artist else 4
        shape.addRoundedRect(QRectF(square), radius, radius)
        p.save()
        p.setClipPath(shape)
        p.fillRect(square, QColor(RAISED))
        cover = self.covers.get(row.coverUrl())
        if cover:
            side = min(cover.width(), cover.height())
            p.drawPixmap(square, cover, QRect((cover.width() - side) // 2, (cover.height() - side) // 2, side, side))
        p.restore()
        box = box.adjusted(self.COVER + self.PAD, 0, 0, 0)
        if row.subtitle:
            drawText(p, QRect(box.left(), box.top() + 5, box.width(), 20), row.title, font, 14, TEXT, bold=True)
            drawText(p, QRect(box.left(), box.top() + 24, box.width(), 18), row.subtitle, font, 13, MUTED)
        else:
            drawText(p, box, row.title, font, 14, TEXT, bold=True)

    def paintBadge(self, p, box, row, font):
        if not row.badge:
            return
        text, (color, back) = row.badge
        font = QFont(font)
        font.setPixelSize(12)
        font.setWeight(QFont.DemiBold)
        pill = QRectF(box.left(), box.center().y() - 10, QFontMetrics(font).horizontalAdvance(text) + 16, 20)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(back))
        p.drawRoundedRect(pill, 10, 10)
        p.setFont(font)
        p.setPen(QColor(color))
        p.drawText(pill, int(Qt.AlignCenter), text)

    def paintWaiting(self, p, box, index):
        """Grey shapes where the row will be, so the list keeps its place while it loads."""
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(RAISED))
        middle, column = box.center().y(), index.column()
        if column == 1:
            p.drawRoundedRect(self.cover(box), 4, 4)
            left, room = box.left() + self.COVER + self.PAD, box.width() - self.COVER - self.PAD
            p.drawRoundedRect(QRectF(left, middle - 12, room * (.5, .34, .42)[index.row() % 3], 9), 4, 4)
            p.drawRoundedRect(QRectF(left, middle + 5, room * (.22, .28, .18)[index.row() % 3], 8), 4, 4)
        elif column:
            width = (0, 0, box.width() * .6, 30, 56)[column]
            p.drawRoundedRect(QRectF(box.right() - width if column == 3 else box.left(), middle - 4, width, 9), 4, 4)

    def paintFocus(self, p, box, column):
        header = self.view.horizontalHeader()
        last = max(c for c in range(5) if not header.isSectionHidden(c))
        color = QColor(ACCENT)
        p.fillRect(QRect(box.left(), box.top(), box.width(), 2), color)
        p.fillRect(QRect(box.left(), box.bottom() - 1, box.width(), 2), color)
        if column == 0:
            p.fillRect(QRect(box.left(), box.top(), 2, box.height()), color)
        if column == last:
            p.fillRect(QRect(box.right() - 1, box.top(), 2, box.height()), color)


class Table(KeyboardFocus, QTableView):
    """A click ticks or unticks a row, Shift ticks a range, the arrow keys only move. Space ticks, Enter downloads."""
    chosen = pyqtSignal()

    def __init__(self, covers):
        super().__init__()
        self.setAccessibleName('Results')
        self.delegate = RowDelegate(self, covers)
        self.setModel(RowModel(self))
        self.setItemDelegate(self.delegate)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)  # TableBox has its own
        self.setShowGrid(False)
        self.setWordWrap(False)
        self.setMouseTracking(True)
        self.setTabKeyNavigation(False)
        self.verticalHeader().hide()
        self.verticalHeader().setMinimumSectionSize(RowDelegate.HEIGHT)
        self.verticalHeader().setDefaultSectionSize(RowDelegate.HEIGHT)
        self.verticalHeader().setSectionResizeMode(QHeaderView.Fixed)
        header = Header(self)
        self.setHorizontalHeader(header)
        header.setMinimumSectionSize(28)
        header.setSectionResizeMode(QHeaderView.Fixed)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        self.entered.connect(lambda index: self.hover(index.row()))
        self.viewportEntered.connect(lambda: self.hover(-1))
        self.selectionModel().selectionChanged.connect(lambda *_: header.viewport().update())

    def fill(self, kind, rows):
        self.delegate.hovered = -1
        self.model().show(kind, rows)
        self.fitColumns()
        self.scrollToTop()

    def ticked(self):
        return [self.model().rows[index.row()] for index in self.selectionModel().selectedRows()]

    def hover(self, row):
        if self.delegate.hovered != row:
            self.delegate.hovered = row
            self.viewport().update()

    def selectionCommand(self, index, event=None):
        if event is None:
            return super().selectionCommand(index, event)
        shift, kind = event.modifiers() & Qt.ShiftModifier, event.type()
        if kind in (QEvent.MouseButtonPress, QEvent.MouseButtonDblClick):
            if event.button() != Qt.LeftButton or not index.isValid():
                return QItemSelectionModel.NoUpdate
            return (QItemSelectionModel.SelectCurrent if shift else QItemSelectionModel.Toggle) | QItemSelectionModel.Rows
        if kind == QEvent.KeyPress and event.key() == Qt.Key_Space:
            return QItemSelectionModel.Toggle | QItemSelectionModel.Rows
        if kind == QEvent.KeyPress and shift:
            return QItemSelectionModel.SelectCurrent | QItemSelectionModel.Rows
        return QItemSelectionModel.NoUpdate

    def mouseDoubleClickEvent(self, event):
        self.mousePressEvent(event)  # two quick clicks are two clicks

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.chosen.emit()
        else:
            super().keyPressEvent(event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fitColumns()

    def inner(self, box, column):
        """Where a cell's text goes. Times keep clear of the scroll bar when no column follows them."""
        last = column == 3 and not self.model().headers[4]
        return box.adjusted(RowDelegate.PAD, 0, -RowDelegate.PAD - (12 if last else 0), 0)

    def fitColumns(self):
        """Titles get the space they need: the album column shrinks, then hides, in a small window."""
        model, space = self.model(), self.viewport().width()
        for column, width in ((0, 28), (3, 76 if model.headers[4] else 88), (4, 104)):
            used = column == 0 or bool(model.headers[column])
            self.setColumnHidden(column, not used)
            self.setColumnWidth(column, width)
            space -= width * used
        self.setColumnHidden(2, space < 440 or not model.headers[2])
        self.setColumnWidth(2, min(360, int(space * .38)) if model.kind == Type.Track else 190)


class TableBox(QWidget):
    """The rounded frame around the table. Style sheets can't clip rows to round corners, so a
    see-through layer on top covers the corners and draws the outline. The scroll bar lies over
    the rows, so they reach the edge."""

    class Rim(QWidget):
        def paintEvent(self, event):
            p = QPainter(self)
            p.setRenderHint(QPainter.Antialiasing)
            frame, corners = QPainterPath(), QPainterPath()
            frame.addRoundedRect(QRectF(self.rect()).adjusted(.5, .5, -.5, -.5), 8, 8)
            corners.addRect(QRectF(self.rect()))
            p.fillPath(corners - frame, QColor(BG))
            p.setPen(QPen(QColor(LINE), 1))
            p.drawPath(frame)

    def __init__(self, table):
        super().__init__()
        self.table = table
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.addWidget(table)
        self.bar, self.rim = QScrollBar(Qt.Vertical, self), TableBox.Rim(self)
        self.rim.setAttribute(Qt.WA_TransparentForMouseEvents)
        inner = table.verticalScrollBar()
        inner.rangeChanged.connect(self.fitScroll)
        inner.valueChanged.connect(self.bar.setValue)
        self.bar.valueChanged.connect(inner.setValue)

    def fitScroll(self, *_):
        inner, rows = self.table.verticalScrollBar(), self.table.model().rows
        self.bar.setPageStep(inner.pageStep())
        self.bar.setSingleStep(inner.singleStep())
        self.bar.setRange(inner.minimum(), inner.maximum())
        self.bar.setValue(inner.value())
        self.bar.setVisible(inner.maximum() > 0 and bool(rows and rows[0]))

    def resizeEvent(self, event):
        self.bar.setGeometry(self.width() - 13, 37, 12, self.height() - 41)
        self.rim.resize(self.size())
        self.rim.raise_()

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(0, 0, self.width(), 36, QColor(FIELD))
        p.fillRect(0, 35, self.width(), 1, QColor(LINE))
