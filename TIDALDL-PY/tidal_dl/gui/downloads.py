#!/usr/bin/env python
# -*- encoding: utf-8 -*-
"""
@File    :  downloads.py
@Desc    :  The card that shows a running download. The download code prints its progress, so
            printed() turns those lines into the progress bar and the details log.
"""
import re
import sys

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFontDatabase
from PyQt5.QtWidgets import QFrame, QHBoxLayout, QLabel, QPlainTextEdit, QProgressBar, QPushButton, QVBoxLayout

from download import STOP
from enums import Type
from events import start_type
from gui.rows import kindName, plural
from gui.style import ERROR, TEXT
from gui.workers import Workers
from printf import Printf

PROGRESS = re.compile(r'^\s*(\d+)%\|')
ANSI = re.compile(r'\x1b\[[0-9;]*m')


class Downloads(QFrame):
    changed = pyqtSignal()  # a download has started or ended
    itemStarted = pyqtSignal(int, int, str)

    def __init__(self):
        super().__init__(objectName='card')
        self.loader = Workers(self, 1)
        self.busy, self.buffer, self.problems, self.step = False, '', [], (0, 0)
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
        box.addWidget(self.log)
        self.hide()
        self.itemStarted.connect(self.showItem)

    def download(self, kind, items):
        names = [item.name if kind == Type.Artist else item.title for item in items]
        self.busy, self.problems, self.buffer = True, [], ''
        STOP.clear()
        self.log.clear()
        self.halt.setText('Stop')
        self.halt.setEnabled(True)
        self.bar.show()
        self.show()
        self.changed.emit()

        def work():
            for number, (item, name) in enumerate(zip(items, names), 1):
                if STOP.is_set():
                    return False
                self.itemStarted.emit(number, len(items), name)
                try:
                    start_type(kind, item)
                except Exception as e:
                    Printf.err(str(e))
            return not STOP.is_set()
        what = names[0] if len(names) == 1 else kindName(kind, len(names))
        self.loader.do(work, lambda complete: self.finished(what, complete))

    def stop(self):
        if not self.busy:
            self.hide()
            return
        STOP.set()
        self.halt.setEnabled(False)
        self.halt.setText('Stopping…')
        self.setStatus('Stopping after this song…')

    def showItem(self, number, total, name):
        self.step = number, total
        if not STOP.is_set():
            self.setStatus('Downloading %s' % name)
        self.showPercent(None)

    def showPercent(self, percent):
        """None: busy, before the first percentage arrives."""
        self.bar.setRange(0, 0 if percent is None else 100)
        if percent is not None:
            self.bar.setValue(percent)
        number, total = self.step
        self.counter.setText(' · '.join(x for x in ('%d of %d' % (number, total) if total > 1 else '',
                                                     '' if percent is None else '%d%%' % percent) if x))

    def finished(self, what, complete):
        self.busy = False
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
                if self.busy:
                    self.showPercent(int(percent.group(1)))
            elif line:
                self.log.appendPlainText(line)
                if '[ERR]' in line:
                    self.problems.append(line.split('[ERR]', 1)[1].strip())

    def toggleLog(self):
        self.log.setVisible(self.log.isHidden())
        self.details.setText('Details' if self.log.isHidden() else 'Hide details')
