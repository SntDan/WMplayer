"""Custom list delegates."""

from __future__ import annotations

import os
from typing import Optional

from PyQt6.QtCore import QRect, QRectF, QSize, Qt
from PyQt6.QtGui import (
    QColor,
    QFont,
    QFontMetrics,
    QPainter,
    QPixmap,
    QPixmapCache,
)
from PyQt6.QtWidgets import QStyle, QStyledItemDelegate, QStyleOptionViewItem

from .hr_badge import HR_BADGE_HEIGHT, HR_BADGE_WIDTH, paint_hr_badge

QPixmapCache.setCacheLimit(60 * 1024)  # 60 MB


ROLE_THUMB_PATH = Qt.ItemDataRole.UserRole + 1
ROLE_SUBTITLE = Qt.ItemDataRole.UserRole + 2
ROLE_IS_PLAYING = Qt.ItemDataRole.UserRole + 3
ROLE_IS_HR = Qt.ItemDataRole.UserRole + 4
ROLE_THUMB_PATHS = Qt.ItemDataRole.UserRole + 5
ROLE_SECTION_HEADER = Qt.ItemDataRole.UserRole + 6


_SEPARATOR_COLOR = QColor("#202020")
_HR_BADGE_SLOT_W = 26  # Keep the original text boundary independent of badge size.
_HR_BADGE_SCALE = 0.875


class CoverRowDelegate(QStyledItemDelegate):
    """Delegate for cover rows."""

    THUMB_PX = 52
    PAD = 10
    ROW_H = 52

    def sizeHint(self, option: QStyleOptionViewItem, index) -> QSize:  # noqa: N802
        if bool(index.data(ROLE_SECTION_HEADER)):
            height = 30 if index.row() == 0 else 42
            return QSize(option.rect.width() if option.rect.width() > 0 else 200, height)
        return QSize(
            option.rect.width() if option.rect.width() > 0 else 200, self.ROW_H
        )

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index) -> None:
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = option.rect
        painter.setClipRect(rect, Qt.ClipOperation.IntersectClip)

        if bool(index.data(ROLE_SECTION_HEADER)):
            self._paint_section_header(
                painter,
                rect,
                index.data(Qt.ItemDataRole.DisplayRole) or "",
                option.font,
                first=(index.row() == 0),
            )
            painter.restore()
            return

        if option.state & QStyle.StateFlag.State_Selected:
            painter.fillRect(rect, QColor("#3a1010"))
        elif option.state & QStyle.StateFlag.State_MouseOver:
            painter.fillRect(rect, QColor("#1a1a1a"))

        thumb_x = rect.left()
        thumb_y = rect.top()
        thumb_rect = QRect(thumb_x, thumb_y, self.THUMB_PX, self.THUMB_PX)

        thumb_paths = index.data(ROLE_THUMB_PATHS)
        if isinstance(thumb_paths, (list, tuple)) and thumb_paths:
            self._paint_mosaic(painter, thumb_rect, list(thumb_paths)[:4], option.font)
        else:
            thumb_path = index.data(ROLE_THUMB_PATH)
            pix = self._load_pixmap(thumb_path)
            if pix is not None and not pix.isNull():
                painter.drawPixmap(thumb_rect, pix)
            else:
                self._paint_placeholder(painter, thumb_rect, option.font)

        is_hr = bool(index.data(ROLE_IS_HR))
        badge_right = rect.right() - 14
        badge_left = badge_right - _HR_BADGE_SLOT_W
        if is_hr:
            painter.save()
            painter.translate(
                badge_left + _HR_BADGE_SLOT_W / 2,
                rect.top() + self.THUMB_PX / 2,
            )
            painter.scale(_HR_BADGE_SCALE, _HR_BADGE_SCALE)
            badge_rect = QRectF(
                -HR_BADGE_WIDTH / 2,
                -HR_BADGE_HEIGHT / 2,
                HR_BADGE_WIDTH,
                HR_BADGE_HEIGHT,
            )
            paint_hr_badge(painter, badge_rect)
            painter.restore()

        rows = self._text_rows(option, index)
        if not rows:
            painter.restore()
            return
        is_playing = bool(index.data(ROLE_IS_PLAYING))
        for row, (text_rect, font, text) in enumerate(rows):
            painter.setFont(font)
            color = "#9A9A9A" if row else ("#E63946" if is_playing else "#FFFFFF")
            painter.setPen(QColor(color))
            visible = QFontMetrics(font).elidedText(
                text, Qt.TextElideMode.ElideRight, text_rect.width()
            )
            painter.drawText(
                text_rect,
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                visible,
            )

        painter.setPen(_SEPARATOR_COLOR)
        # Keep the divider clear of the cover, which occupies the full row height.
        painter.drawLine(rows[0][0].left(), rect.bottom(), rect.right(), rect.bottom())
        painter.restore()

    def _text_rows(self, option: QStyleOptionViewItem, index):
        text_x = option.rect.left() + self.THUMB_PX - 1 + self.PAD
        text_w = option.rect.right() - 14 - _HR_BADGE_SLOT_W - self.PAD - text_x
        if text_w < 30:
            return []
        base_pt = self._base_pt(option.font)
        title_font = QFont(option.font)
        self._set_font_size(title_font, base_pt + 1)
        title_font.setBold(bool(index.data(ROLE_IS_PLAYING)) or title_font.bold())
        sub_font = QFont(option.font)
        self._set_font_size(sub_font, max(8, base_pt - 1))
        title_h = QFontMetrics(title_font).height()
        sub_h = QFontMetrics(sub_font).height()
        block_h = title_h + 2 + sub_h
        block_top = option.rect.top() + (self.THUMB_PX - block_h) // 2
        title_rect = QRect(text_x, block_top, text_w, title_h)
        sub_rect = QRect(text_x, title_rect.bottom() + 2, text_w, sub_h)
        return [
            (title_rect, title_font, str(index.data(Qt.ItemDataRole.DisplayRole) or "")),
            (sub_rect, sub_font, str(index.data(ROLE_SUBTITLE) or "")),
        ]

    @classmethod
    def _paint_section_header(
        cls,
        painter: QPainter,
        rect: QRect,
        text: str,
        base_font: QFont,
        *,
        first: bool = False,
    ) -> None:
        painter.fillRect(rect, QColor("#000000"))
        f = QFont(base_font)
        cls._set_font_size(f, cls._base_pt(base_font) + 3)
        f.setBold(True)
        painter.setFont(f)
        painter.setPen(QColor("#FFFFFF"))
        if first:
            text_rect = QRect(rect.left(), rect.top(), rect.width(), rect.height() - 4)
            align = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop
        else:
            text_rect = QRect(rect.left(), rect.top() + 8, rect.width(), rect.height() - 12)
            align = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        painter.drawText(text_rect, align, str(text))
        painter.setPen(_SEPARATOR_COLOR)
        painter.drawLine(rect.left(), rect.bottom(), rect.right(), rect.bottom())

    @classmethod
    def _paint_mosaic(
        cls, painter: QPainter, rect: QRect, thumb_paths: list, base_font: QFont
    ) -> None:
        tile_w = rect.width() // 2
        tile_h = rect.height() // 2
        for i in range(4):
            col = i % 2
            row = i // 2
            tile = QRect(
                rect.left() + col * tile_w,
                rect.top() + row * tile_h,
                tile_w if col == 0 else rect.width() - tile_w,
                tile_h if row == 0 else rect.height() - tile_h,
            )
            path = thumb_paths[i] if i < len(thumb_paths) else None
            pix = cls._load_pixmap(path)
            if pix is not None and not pix.isNull():
                painter.drawPixmap(tile, pix)
            else:
                cls._paint_placeholder(painter, tile, base_font, compact=True)

    @classmethod
    def _paint_placeholder(
        cls,
        painter: QPainter,
        rect: QRect,
        base_font: QFont,
        *,
        compact: bool = False,
    ) -> None:
        painter.fillRect(rect, QColor("#222"))
        painter.setPen(QColor("#555"))
        f = QFont(base_font)
        delta = 0 if compact else 4
        cls._set_font_size(f, cls._base_pt(base_font) + delta)
        painter.setFont(f)
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "♪")

    @staticmethod
    def _base_pt(font: QFont) -> int:
        """Return a safe point size for a font."""
        pt = font.pointSize()
        if pt > 0:
            return pt
        px = font.pixelSize()
        if px > 0:
            return max(8, int(round(px / 1.333)))
        return 10

    @staticmethod
    def _set_font_size(font: QFont, pt: int) -> None:
        font.setPointSize(max(1, int(pt)))

    @staticmethod
    def _load_pixmap(thumb_path) -> Optional[QPixmap]:
        if not thumb_path:
            return None
        key = str(thumb_path)
        cached = QPixmapCache.find(key)
        if cached is not None:
            return cached
        if not os.path.isfile(key) or os.path.getsize(key) == 0:
            return None
        pix = QPixmap(key)
        if pix.isNull():
            return None
        QPixmapCache.insert(key, pix)
        return pix
