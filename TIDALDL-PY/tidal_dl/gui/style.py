#!/usr/bin/env python
# -*- encoding: utf-8 -*-
"""
@File    :  style.py
@Desc    :  How the window looks: colours, the style sheet, and the small drawings used as icons.
"""
from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import QColor, QFont, QFontMetrics, QIcon, QPainter, QPen, QPixmap

BG, PANEL, FIELD, RAISED = '#11151B', '#171C24', '#1A212B', '#212935'
LINE, EDGE = '#2A3340', '#667488'  # between things; around things you can use (at least 3:1)
TEXT, MUTED, ACCENT, ERROR = '#E9EDF2', '#93A0B0', '#4DD0B5', '#F08A7B'
SELECTED, ON_ACCENT = '#17302F', '#08221C'
GOLD, SILVER = ('#E3B964', '#2F2C22'), ('#C3CCD6', '#262F3B')  # quality labels: text, background

STYLE = f'''
* {{ color: {TEXT}; font-size: 14px; outline: 0; }}
QWidget#window {{ background: {BG}; }}
QWidget#side {{ background: {PANEL}; border-right: 1px solid {LINE}; }}
QLabel {{ background: transparent; }}
QLabel#brand {{ font-size: 16px; font-weight: 600; }}
QLabel#heading {{ font-size: 16px; font-weight: 600; }}
QLabel#muted, QLabel#section {{ color: {MUTED}; font-size: 13px; }}
QLabel#empty {{ color: {MUTED}; font-size: 15px; }}

QLineEdit {{ background: {FIELD}; border: 1px solid {EDGE}; border-radius: 8px; padding: 0 6px;
             min-height: 34px; selection-background-color: {ACCENT}; selection-color: {BG}; }}
QLineEdit:focus {{ border-color: {ACCENT}; }}

QPushButton {{ background: transparent; border: 1px solid {EDGE}; border-radius: 8px; padding: 0 14px; min-height: 34px; }}
QPushButton:hover {{ background: {RAISED}; }}
QPushButton:pressed {{ background: {LINE}; }}
QPushButton:focus {{ border-color: {ACCENT}; }}
QPushButton:disabled {{ color: {MUTED}; border-color: {LINE}; }}
QPushButton#small {{ min-height: 30px; padding: 0 12px; }}
QPushButton#primary {{ background: {ACCENT}; border-color: {ACCENT}; color: {ON_ACCENT}; font-weight: 600; padding: 0 16px; }}
QPushButton#primary:hover {{ background: #6ADBC4; }}
QPushButton#primary:pressed {{ background: #3DB89F; }}
QPushButton#primary:focus {{ border-color: {TEXT}; }}
QPushButton#primary:disabled {{ background: {RAISED}; border-color: {RAISED}; color: {MUTED}; }}
QPushButton#kind {{ border-color: transparent; color: {MUTED}; padding: 0 12px; min-height: 30px; }}
QPushButton#kind:hover {{ color: {TEXT}; }}
QPushButton#kind:checked {{ background: {SELECTED}; color: #6ADBC4; }}
QPushButton#kind:focus {{ border-color: {ACCENT}; }}
QPushButton#link, QPushButton#path {{ background: transparent; border: none; color: {ACCENT}; padding: 0; min-height: 24px; }}
QPushButton#path {{ color: {TEXT}; }}
QPushButton#link:hover, QPushButton#link:focus, QPushButton#path:hover, QPushButton#path:focus {{ text-decoration: underline; }}

QComboBox {{ background: transparent; border: 1px solid {EDGE}; border-radius: 8px; padding: 0 12px; min-height: 34px; }}
QComboBox:hover {{ background: {RAISED}; }}
QComboBox:focus {{ border-color: {ACCENT}; }}
QComboBox::drop-down {{ border: none; width: 22px; }}
QComboBox QAbstractItemView {{ background: {RAISED}; border: 1px solid {LINE}; padding: 4px; selection-background-color: {SELECTED}; }}
QComboBox QAbstractItemView::item {{ min-height: 32px; padding: 0 10px; }}

QListWidget, QTableView, QHeaderView {{ background: transparent; border: none; }}
QFrame#card {{ background: {PANEL}; border: 1px solid {LINE}; border-radius: 12px; }}
QPlainTextEdit {{ background: {BG}; border: 1px solid {LINE}; border-radius: 8px; padding: 8px; color: {MUTED}; }}
QProgressBar {{ background: {LINE}; border: none; border-radius: 2px; min-height: 4px; max-height: 4px; }}
QProgressBar::chunk {{ background: {ACCENT}; border-radius: 2px; }}
QScrollBar:vertical {{ background: transparent; width: 12px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {EDGE}; border-radius: 4px; min-height: 36px; margin: 2px; }}
QScrollBar::handle:vertical:hover {{ background: {MUTED}; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ background: none; border: none; height: 0; }}
QMessageBox, QFileDialog {{ background: {PANEL}; }}
QToolTip {{ background: {RAISED}; color: {TEXT}; border: 1px solid {LINE}; padding: 4px; }}
'''

# Small line drawings on a 24 x 24 grid: a list is a line through points, a tuple a circle (x, y, radius).
GLYPHS = {'search': [(10.5, 10.5, 6), [(15, 15), (20, 20)]],
          'clear': [[(7, 7), (17, 17)], [(17, 7), (7, 17)]],
          'download': [[(12, 4), (12, 15)], [(7, 10), (12, 15), (17, 10)], [(5, 20), (19, 20)]],
          'folder': [[(3.5, 18.5), (3.5, 5.5), (9.5, 5.5), (11.5, 8), (20.5, 8), (20.5, 18.5), (3.5, 18.5)]],
          'check': [[(5.5, 12.5), (10, 17), (18.5, 7.5)]],
          'some': [[(6, 12), (18, 12)]],
          'down': [[(6, 9), (12, 15), (18, 9)]]}


def drawGlyph(p, name, box, color, width=1.8):
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(box.topLeft())
    p.scale(box.width() / 24, box.height() / 24)
    p.setPen(QPen(QColor(color), width * 24 / 16, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    for shape in GLYPHS[name]:
        if isinstance(shape, tuple):
            p.drawEllipse(QPointF(*shape[:2]), shape[2], shape[2])
        else:
            p.drawPolyline(*[QPointF(*point) for point in shape])
    p.restore()


def glyph(name, color, gap=0):
    """An icon, 16 pixels high, with `gap` pixels of room before the text that follows it."""
    icon = QIcon()
    for size in (16, 24, 32, 48):  # 100, 150, 200 and 300 % screens
        for mode, shade in ((QIcon.Normal, color), (QIcon.Disabled, MUTED)):
            image = QPixmap(size + gap * size // 16, size)
            image.fill(Qt.transparent)
            p = QPainter(image)
            drawGlyph(p, name, QRectF(0, 0, size, size), shade)
            p.end()
            icon.addPixmap(image, mode)
    return icon


def drawText(p, box, text, font, size, color, bold=False, right=False):
    font = QFont(font)
    font.setPixelSize(size)
    font.setWeight(QFont.DemiBold if bold else QFont.Normal)
    p.setFont(font)
    p.setPen(QColor(color))
    text = QFontMetrics(font).elidedText(text or '', Qt.ElideRight, box.width())
    p.drawText(box, int(Qt.AlignVCenter | (Qt.AlignRight if right else Qt.AlignLeft)), text)


def makeIcon():
    image = QPixmap(64, 64)
    image.fill(Qt.transparent)
    p = QPainter(image)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor('#1B2430'))
    p.drawRoundedRect(QRectF(0, 0, 64, 64), 14, 14)
    p.setPen(QPen(QColor(ACCENT), 6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPolyline(QPointF(32, 14), QPointF(32, 38))
    p.drawPolyline(QPointF(22, 29), QPointF(32, 39), QPointF(42, 29))
    p.drawPolyline(QPointF(17, 50), QPointF(47, 50))
    p.end()
    return QIcon(image)
