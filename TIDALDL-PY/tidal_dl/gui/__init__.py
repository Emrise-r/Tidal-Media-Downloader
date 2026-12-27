#!/usr/bin/env python
# -*- encoding: utf-8 -*-
"""
@File    :  __init__.py
@Desc    :  `tidal-dl -g`. The window (app.py) is loaded only when it is needed, so the command line
            doesn't wait for PyQt5.
"""
from printf import Printf


def startGui():
    try:
        from gui import app
    except ModuleNotFoundError as e:
        if not str(e.name).startswith('PyQt5'):
            raise
        Printf.err("The GUI needs one extra package. Please type: pip3 install PyQt5")
        return
    app.run()
