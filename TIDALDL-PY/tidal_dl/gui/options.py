#!/usr/bin/env python
# -*- encoding: utf-8 -*-
"""
@File    :  options.py
@Desc    :  The bottom line: where downloads are saved, and the audio and video quality.
"""
import os

from PyQt5.QtCore import QSize, Qt, QUrl
from PyQt5.QtGui import QDesktopServices, QFontMetrics
from PyQt5.QtWidgets import QFileDialog, QHBoxLayout, QLabel, QPushButton, QWidget

from enums import AudioQuality, VideoQuality
from gui.style import MUTED, glyph
from gui.widgets import Combo
from settings import SETTINGS

AUDIO = {AudioQuality.Max: 'Max (up to 24-bit)', AudioQuality.Master: 'Master (MQA)',
         AudioQuality.HiFi: 'Lossless (16-bit)', AudioQuality.High: 'High (320 kbps)',
         AudioQuality.Normal: 'Normal (96 kbps)'}


class Options(QWidget):
    def __init__(self):
        super().__init__()
        self.audio = Combo(AUDIO.items(), SETTINGS.audioQuality)
        self.video = Combo([(q, q.name[1:] + 'p') for q in reversed(VideoQuality)], SETTINGS.videoQuality)
        self.audio.currentIndexChanged.connect(lambda _: self.saveSetting('audioQuality', self.audio.currentData()))
        self.video.currentIndexChanged.connect(lambda _: self.saveSetting('videoQuality', self.video.currentData()))
        self.audio.setAccessibleName('Audio quality')
        self.video.setAccessibleName('Video quality')
        self.folder = QPushButton(objectName='path')
        self.folder.setIcon(glyph('folder', MUTED, gap=4))
        self.folder.setIconSize(QSize(20, 16))
        self.folder.clicked.connect(self.openFolder)
        change = QPushButton('Change', objectName='link')
        change.setToolTip('Choose where downloads are saved')
        change.clicked.connect(self.changeFolder)
        line = QHBoxLayout(self)
        line.setContentsMargins(0, 0, 0, 0)
        line.setSpacing(8)
        line.addWidget(self.folder)
        line.addWidget(change)
        line.addStretch(1)
        for label, combo in (('Audio', self.audio), ('Video', self.video)):
            line.addSpacing(4)
            line.addWidget(QLabel(label, objectName='muted'))
            line.addWidget(combo)
        self.showFolder()

    @staticmethod
    def saveSetting(name, value):
        setattr(SETTINGS, name, value)
        SETTINGS.save()

    def showFolder(self):
        path = os.path.abspath(SETTINGS.downloadPath)
        self.folder.setText(QFontMetrics(self.font()).elidedText(path, Qt.ElideMiddle, 280))
        self.folder.setToolTip('Open %s' % path)

    def openFolder(self):
        path = os.path.abspath(SETTINGS.downloadPath)
        os.makedirs(path, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def changeFolder(self):
        path = QFileDialog.getExistingDirectory(self, 'Save downloads to', os.path.abspath(SETTINGS.downloadPath))
        if path:
            self.saveSetting('downloadPath', os.path.normpath(path))
            self.showFolder()
