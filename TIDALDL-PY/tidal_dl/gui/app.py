#!/usr/bin/env python
# -*- encoding: utf-8 -*-
"""
@File    :  app.py
@Desc    :  Starts the window and sends everything that is printed to it.
"""
import os
import sys

import aigpy
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QFontDatabase
from PyQt5.QtWidgets import QApplication

from gui.style import STYLE
from gui.window import Window
from gui.workers import Stream
from printf import Printf


def darkTitleBar(window):
    """Windows 10/11: match the title bar to the window. Other systems follow their own theme."""
    if sys.platform == 'win32':
        import ctypes
        on = ctypes.c_int(1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(int(window.winId()), 20, ctypes.byref(on), ctypes.sizeof(on))


def run():
    # Without these, text follows the screen's scaling and everything else doesn't.
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv[:1])
    app.setStyle('Fusion')
    # Qt 5 still picks the Windows XP font (Tahoma) by itself.
    app.setFont(QFont('Segoe UI') if sys.platform == 'win32' else QFontDatabase.systemFont(QFontDatabase.GeneralFont))
    app.setStyleSheet(STYLE)

    window = Window()
    stream, stdout, hook = Stream(), sys.stdout, sys.excepthook
    stream.text.connect(window.downloads.printed)
    aigpy.cmd.enableColor(False)
    sys.stdout = stream
    # An error in a click handler would otherwise close the whole program.
    sys.excepthook = lambda kind, error, trace: Printf.err('%s: %s' % (kind.__name__, error))
    try:
        darkTitleBar(window)
        window.show()
        window.start()
        app.exec_()
    finally:
        sys.stdout, sys.excepthook = stdout, hook
    if any(pool.activeThreadCount() for pool in (window.api, window.images, window.downloads.loader)):
        os._exit(0)  # quitting was confirmed; don't wait for a running download
