#!/usr/bin/env python
# -*- encoding: utf-8 -*-
"""
@File    :  widgets.py
@Desc    :  Small changes to standard controls.
"""
from PyQt5.QtCore import QRectF, QSize, Qt
from PyQt5.QtGui import QPainter
from PyQt5.QtWidgets import QComboBox, QLabel, QLineEdit, QStyle, QStyleOptionComboBox, QStylePainter

from gui.style import MUTED, drawGlyph, glyph


class KeyboardFocus:
    """Remembers whether the keyboard is in use: only then is the current row outlined."""
    keyboard = False
    NAVIGATION = (Qt.Key_Up, Qt.Key_Down, Qt.Key_PageUp, Qt.Key_PageDown, Qt.Key_Home, Qt.Key_End, Qt.Key_Space)

    def focusInEvent(self, event):
        self.keyboard = event.reason() in (Qt.TabFocusReason, Qt.BacktabFocusReason)
        super().focusInEvent(event)

    def keyPressEvent(self, event):
        if event.key() in self.NAVIGATION:  # not for every key: a screenshot shortcut isn't navigation
            self.keyboard = True
        super().keyPressEvent(event)
        self.viewport().update()

    def mousePressEvent(self, event):
        self.keyboard = False
        super().mousePressEvent(event)


class Combo(QComboBox):
    """Closed, it shows the short name ("Max"); the open list has the full one ("Max (up to 24-bit)")."""

    def __init__(self, entries, current):
        super().__init__()
        for value, label in entries:
            self.addItem(label, value)
        self.setCurrentIndex(max(0, self.findData(current)))

    @staticmethod
    def short(text):
        return text.split(' (')[0]

    def sizeHint(self):
        words = [self.fontMetrics().horizontalAdvance(self.short(self.itemText(i))) for i in range(self.count())]
        return QSize(max(words) + 50, super().sizeHint().height())

    minimumSizeHint = sizeHint

    def showPopup(self):
        self.view().setMinimumWidth(self.view().sizeHintForColumn(0) + 32)
        super().showPopup()

    def paintEvent(self, event):
        p, option = QStylePainter(self), QStyleOptionComboBox()
        self.initStyleOption(option)
        option.currentText = self.short(option.currentText)
        p.drawComplexControl(QStyle.CC_ComboBox, option)
        p.drawControl(QStyle.CE_ComboBoxLabel, option)
        drawGlyph(p, 'down', QRectF(self.width() - 28, self.height() / 2 - 8, 16, 16), MUTED)


class SearchBox(QLineEdit):
    def __init__(self, hint):
        super().__init__()
        self.setPlaceholderText(hint)
        self.setAccessibleName(hint)
        self.addAction(glyph('search', MUTED), QLineEdit.LeadingPosition)
        clear = self.addAction(glyph('clear', MUTED), QLineEdit.TrailingPosition)
        clear.setToolTip('Clear (Esc)')
        clear.setVisible(False)
        clear.triggered.connect(self.clear)
        self.textChanged.connect(lambda text: clear.setVisible(bool(text)))

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.clear()
        else:
            super().keyPressEvent(event)


class Elided(QLabel):
    """A one-line label that ends in "…" instead of making the window wider."""

    def minimumSizeHint(self):
        return QSize(40, super().minimumSizeHint().height())

    def paintEvent(self, event):
        text = self.fontMetrics().elidedText(self.text(), Qt.ElideRight, self.width())
        QPainter(self).drawText(self.rect(), int(Qt.AlignVCenter | Qt.AlignLeft), text)
