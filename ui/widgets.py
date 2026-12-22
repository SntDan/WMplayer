"""Custom Qt widgets."""

from __future__ import annotations

from functools import lru_cache
from typing import Optional, Sequence

from PyQt6.QtCore import (
    QPoint,
    QPointF,
    QRectF,
    QSize,
    Qt,
    pyqtSignal,
)
from PyQt6.QtGui import (
    QAction,
    QBrush,
    QColor,
    QImage,
    QPainter,
    QPen,
    QPixmap,
)

try:
    from PyQt6.QtSvg import QSvgRenderer

except ImportError:  # pragma: no cover
    QSvgRenderer = None  # type: ignore[assignment]
from PyQt6.QtWidgets import (
    QDialogButtonBox,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QSizePolicy,
    QWidget,
)

from .hr_badge import HR_BADGE_HEIGHT, HR_BADGE_WIDTH, paint_hr_badge
from .theme import CONTEXT_MENU_QSS, PRIMARY_BTN_QSS, Theme

LUCIDE_STROKE: dict[str, str] = {
    "library": (
        "M12 7v14 "
        "M3 18a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h5a4 4 0 0 1 4 4 4 4 0 0 1 4-4h5a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1h-6a3 3 0 0 0-3 3 3 3 0 0 0-3-3z"
    ),
    "shuffle": (
        "M2 18h1.4c1.3 0 2.5-.6 3.3-1.7l6.1-8.6c.7-1.1 2-1.7 3.3-1.7H22 "
        "M18 2l4 4-4 4 "
        "M2 6h1.9c1.5 0 2.9.9 3.6 2.2 "
        "M22 18h-5.9c-1.3 0-2.6-.7-3.3-1.8l-.5-.8 "
        "M18 14l4 4-4 4"
    ),
    "repeat": (
        "M17 2 L21 6 L17 10 "
        "M21 6 L7 6 A4 4 0 0 0 3 10 L3 11 "
        "M7 22 L3 18 L7 14 "
        "M3 18 L17 18 A4 4 0 0 0 21 14 L21 13"
    ),
    "repeat_one": (
        "M17 2 L21 6 L17 10 "
        "M21 6 L7 6 A4 4 0 0 0 3 10 L3 11 "
        "M7 22 L3 18 L7 14 "
        "M3 18 L17 18 A4 4 0 0 0 21 14 L21 13 "
        "M11 9 L13 9 L13 15 "
        "M11.5 15 L14.5 15"
    ),
    "back": ("M9 14 4 9l5-5 M4 9h10.5a5.5 5.5 0 0 1 5.5 5.5 5.5 5.5 0 0 1-5.5 5.5H11"),
    "folder": (
        "M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.93a2 2 0 0 1-1.66-.9l-.82-1.2A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"
    ),
    "settings": (
        "M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z "
        "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z"
    ),
    "check": "M20 6 9 17l-5-5",
    "chevron_right": "M9 18 15 12 9 6",
}

LUCIDE_FILL: dict[str, str] = {
    "play": "M8 5v14l11-7z",
    "pause": "M6 5h4v14H6zM14 5h4v14h-4z",
    "prev": ("M5 5 L5 19 L7 19 L7 5 Z M19 5 L19 19 L8 12 Z"),
    "next": ("M5 5 L5 19 L16 12 Z M17 5 L17 19 L19 19 L19 5 Z"),
}


@lru_cache(maxsize=64)
def _svg_renderer(svg: str) -> QSvgRenderer:
    return QSvgRenderer(svg.encode("utf-8"))


def _draw_lucide_icon(
    painter: QPainter,
    rect: QRectF,
    path_data: str,
    color: QColor,
    *,
    stroke_ratio: Optional[float] = None,
) -> None:
    """Render static icons without reparsing their SVG on every repaint."""
    if QSvgRenderer is None:
        return
    side = min(rect.width(), rect.height())
    if side <= 0:
        return

    if stroke_ratio is None:
        attributes = f'fill="{color.name()}" stroke="none"'
    else:
        attributes = (
            f'fill="none" stroke="{color.name()}" '
            f'stroke-width="{stroke_ratio * 24:.2f}" '
            'stroke-linecap="round" stroke-linejoin="round"'
        )
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
        f'{attributes}><path d="{path_data}"/></svg>'
    )
    target = QRectF(
        rect.center().x() - side / 2,
        rect.center().y() - side / 2,
        side,
        side,
    )
    painter.save()
    _svg_renderer(svg).render(painter, target)
    painter.restore()


class ContextMenu(QMenu):
    _CHECK_ICON_PX = 14.0
    _CHECK_RIGHT_MARGIN = 10.0

    def __init__(self, parent: QWidget, title: str = "") -> None:
        if title:
            super().__init__(title, parent)
        else:
            super().__init__(parent)
        self._right_checked: dict[QAction, bool] = {}
        self._submenu_actions: list[QAction] = []
        self._has_right_slot = False
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet(CONTEXT_MENU_QSS)
        self.ensurePolished()
        # The Windows 11 Qt style adds a shadow that clips at the rounded corners.
        self.setGraphicsEffect(None)

    def _ensure_right_slot(self) -> None:
        if self._has_right_slot:
            return
        self._has_right_slot = True
        self.setStyleSheet(
            CONTEXT_MENU_QSS + "\nQMenu::item { padding: 6px 32px 6px 10px; }\n"
        )
        self.ensurePolished()

    def add_right_check_action(self, text: str, checked: bool) -> QAction:
        """Add an action whose checkmark renders on the right side."""
        self._ensure_right_slot()
        action = self.addAction(text)
        state = bool(checked)
        action.setProperty("right_checked", state)
        self._right_checked[action] = state
        return action

    def add_submenu(self, title: str) -> ContextMenu:
        """Add a cascading submenu styled identically to the parent menu."""
        self._ensure_right_slot()
        submenu = ContextMenu(self, title)
        action = self.addMenu(submenu)
        self._submenu_actions.append(action)
        return submenu

    def add_playlist_submenu(
        self,
        title: str,
        playlists: Sequence[tuple[str, bool]],
        new_playlist_label: str,
    ) -> tuple[ContextMenu, dict[QAction, str], QAction]:
        """Add a cascading playlist selector with right checkmarks and a bottom create item."""
        submenu = self.add_submenu(title)
        playlist_actions: dict[QAction, str] = {}
        for name, checked in playlists:
            action = submenu.add_right_check_action(name.replace("&", "&&"), checked)
            action.setData(name)
            playlist_actions[action] = name
        if playlists:
            submenu.addSeparator()
        new_action = submenu.addAction(new_playlist_label)
        return submenu, playlist_actions, new_action

    def is_right_checked(self, action: QAction) -> bool:
        return bool(self._right_checked.get(action, False))

    def _root_menu(self) -> ContextMenu:
        menu = self
        while isinstance(menu.parentWidget(), ContextMenu):
            menu = menu.parentWidget()
        return menu

    def _contains_global(self, global_pos: QPoint) -> bool:
        if self.rect().contains(self.mapFromGlobal(global_pos)):
            return True
        for action in self._submenu_actions:
            sub = action.menu()
            if isinstance(sub, ContextMenu) and sub.isVisible():
                if sub._contains_global(global_pos):
                    return True
        return False

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            root = self._root_menu()
            if not root._contains_global(event.globalPosition().toPoint()):
                root.close()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def paintEvent(self, event) -> None:  # noqa: N802
        super().paintEvent(event)
        if not any(self._right_checked.values()) and not self._submenu_actions:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        size = self._CHECK_ICON_PX
        for action, checked in self._right_checked.items():
            if not checked:
                continue
            rect = self.actionGeometry(action)
            if rect.isEmpty():
                continue
            x = rect.right() - self._CHECK_RIGHT_MARGIN - size
            y = rect.top() + (rect.height() - size) / 2.0
            _draw_lucide_icon(
                painter,
                QRectF(x, y, size, size),
                LUCIDE_STROKE["check"],
                Theme.ACCENT,
                stroke_ratio=2.4 / 24.0,
            )
        active = self.activeAction()
        for action in self._submenu_actions:
            rect = self.actionGeometry(action)
            if rect.isEmpty():
                continue
            x = rect.right() - self._CHECK_RIGHT_MARGIN - size
            y = rect.top() + (rect.height() - size) / 2.0
            color = Theme.TEXT if active is action else Theme.TEXT_DIM
            _draw_lucide_icon(
                painter,
                QRectF(x, y, size, size),
                LUCIDE_STROKE["chevron_right"],
                color,
                stroke_ratio=2.2 / 24.0,
            )
        painter.end()


class StyledInputDialog(QInputDialog):
    """Frameless rounded input dialog matching ContextMenu and primary red buttons."""

    _BG_COLOR = QColor("#171717")
    _BORDER_COLOR = QColor("#454545")
    _RADIUS = 8.0

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(
            parent,
            Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint,
        )
        self._styled = False
        self._drag_offset: Optional[QPoint] = None
        self.setWindowTitle("")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setGraphicsEffect(None)
        self.setStyleSheet(
            "QInputDialog { background: transparent; border: none; }\n"
            "QInputDialog QLabel, QInputDialog QDialogButtonBox { background: transparent; }\n"
            "QInputDialog QLineEdit, QInputDialog QComboBox {"
            " background-color: #1a1a1a; border: 1px solid #333333;"
            " border-radius: 4px; padding: 6px 8px; color: #FFFFFF; }\n"
            "QInputDialog QLineEdit:focus, QInputDialog QComboBox:focus {"
            " border-color: #555555; }\n"
        )

    def _apply_inner_style(self) -> None:
        if self._styled:
            return
        self._styled = True
        layout = self.layout()
        if layout is not None:
            layout.setContentsMargins(16, 14, 16, 14)
            layout.setSpacing(10)
        for box in self.findChildren(QDialogButtonBox):
            for btn in box.buttons():
                btn.setCursor(Qt.CursorShape.PointingHandCursor)
                btn.setStyleSheet(PRIMARY_BTN_QSS)
        for edit in self.findChildren(QLineEdit):
            edit.setMinimumWidth(240)
        self.adjustSize()

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        self._apply_inner_style()
        parent = self.parentWidget()
        if parent is not None and parent.isVisible():
            center = parent.window().frameGeometry().center()
            geo = self.frameGeometry()
            geo.moveCenter(center)
            self.move(geo.topLeft())

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = (
                event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            )
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if (
            self._drag_offset is not None
            and event.buttons() & Qt.MouseButton.LeftButton
        ):
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = None
        super().mouseReleaseEvent(event)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setBrush(self._BG_COLOR)
        painter.setPen(QPen(self._BORDER_COLOR, 1.0))
        painter.drawRoundedRect(rect, self._RADIUS, self._RADIUS)
        painter.end()

    @classmethod
    def getText(  # noqa: N802
        cls,
        parent: Optional[QWidget],
        title: str,
        label: str,
        echo: QLineEdit.EchoMode = QLineEdit.EchoMode.Normal,
        text: str = "",
        flags: Qt.WindowType = Qt.WindowType.Widget,
        inputMethodHints: Qt.InputMethodHint = Qt.InputMethodHint.ImhNone,
    ) -> tuple[str, bool]:
        dlg = cls(parent)
        dlg.setInputMode(QInputDialog.InputMode.TextInput)
        dlg.setLabelText(label)
        dlg.setTextEchoMode(echo)
        dlg.setTextValue(text)
        dlg.setInputMethodHints(inputMethodHints)
        ok = dlg.exec() == int(QInputDialog.DialogCode.Accepted)
        return dlg.textValue(), ok

    @classmethod
    def getItem(  # noqa: N802
        cls,
        parent: Optional[QWidget],
        title: str,
        label: str,
        items: Sequence[str],
        current: int = 0,
        editable: bool = True,
        flags: Qt.WindowType = Qt.WindowType.Widget,
        inputMethodHints: Qt.InputMethodHint = Qt.InputMethodHint.ImhNone,
    ) -> tuple[str, bool]:
        dlg = cls(parent)
        dlg.setInputMode(QInputDialog.InputMode.TextInput)
        dlg.setComboBoxItems(list(items))
        if 0 <= current < len(items):
            dlg.setTextValue(items[current])
        dlg.setComboBoxEditable(editable)
        dlg.setLabelText(label)
        dlg.setInputMethodHints(inputMethodHints)
        ok = dlg.exec() == int(QInputDialog.DialogCode.Accepted)
        return dlg.textValue(), ok


class IconButton(QPushButton):
    def __init__(
        self,
        icon_name: str,
        size: int = 36,
        color: QColor = Theme.TEXT,
        active: bool = False,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._icon_name = icon_name
        self._color = color
        self._hover_color = QColor("#FFFFFF")
        self._disabled_color = QColor("#555555")
        self._active = active
        self._enabled_visual = True
        self._icon_y_offset = 0
        self.setFixedSize(QSize(size, size))
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_icon(self, icon_name: str) -> None:
        self._icon_name = icon_name
        self.update()

    def set_active(self, active: bool) -> None:
        self._active = active
        self.update()

    def set_enabled_visual(self, enabled: bool) -> None:
        """Change visual availability without disabling clicks."""
        if self._enabled_visual != enabled:
            self._enabled_visual = enabled
            self.update()

    def set_icon_y_offset(self, offset: int) -> None:
        """Move icon drawing without changing layout."""
        if self._icon_y_offset != offset:
            self._icon_y_offset = offset
            self.update()

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(0, 0, self.width(), self.height())
        if self._active and self._enabled_visual:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 255, 255, 28))
            p.drawEllipse(rect.adjusted(2, 2, -2, -2))
        if not self._enabled_visual:
            col = self._disabled_color
        elif self.underMouse():
            col = self._hover_color
        else:
            col = self._color
        inset = max(2.0, self.width() * 0.10)
        icon_rect = rect.adjusted(inset, inset, -inset, -inset)
        if self._icon_y_offset:
            icon_rect.translate(0, self._icon_y_offset)
        path = LUCIDE_STROKE.get(self._icon_name)
        if path:
            _draw_lucide_icon(p, icon_rect, path, col, stroke_ratio=2.2 / 24.0)
        p.end()


class CircleButton(QPushButton):
    def __init__(
        self,
        icon_name: str,
        size: int = 64,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._icon_name = icon_name
        self.setFixedSize(QSize(size, size))
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_icon(self, icon_name: str) -> None:
        self._icon_name = icon_name
        self.update()

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(2, 2, self.width() - 4, self.height() - 4)
        col = QColor("#CCCCCC") if self.underMouse() else Theme.TEXT
        pen = QPen(col)
        pen.setWidthF(max(1.6, self.width() * 0.030))
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(rect)
        icon_side = self.width() * 0.42
        icon_rect = QRectF(
            rect.center().x() - icon_side / 2,
            rect.center().y() - icon_side / 2,
            icon_side,
            icon_side,
        )
        path = LUCIDE_FILL.get(self._icon_name)
        if path:
            _draw_lucide_icon(p, icon_rect, path, col)
        p.end()


class AlbumCover(QWidget):
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._pixmap: Optional[QPixmap] = None
        self.setMinimumSize(180, 180)
        sp = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        sp.setHeightForWidth(True)
        self.setSizePolicy(sp)

    def set_cover(self, data: Optional[bytes]) -> None:
        if data:
            img = QImage()
            if img.loadFromData(data):
                self._pixmap = QPixmap.fromImage(img)
                self.update()
                return
        self._pixmap = None
        self.update()

    def hasHeightForWidth(self) -> bool:  # noqa: N802
        return True

    def heightForWidth(self, w: int) -> int:  # noqa: N802
        return w

    def cover_rect(self) -> QRectF:
        rect = self.rect()
        base_side = min(rect.width(), rect.height())
        side = int(base_side * 0.97)
        x = (rect.width() - side) // 2
        y = x if rect.height() >= rect.width() else (rect.height() - side) // 2
        return QRectF(x, y, side, side)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        target = self.cover_rect()
        x = int(target.x())
        y = int(target.y())
        side = int(target.width())
        if self._pixmap and not self._pixmap.isNull():
            scaled = self._pixmap.scaled(
                side,
                side,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            sx = x + (side - scaled.width()) // 2
            sy = y + (side - scaled.height()) // 2
            p.drawPixmap(sx, sy, scaled)
        else:
            p.fillRect(target, QColor("#000000"))
        p.end()


class ProgressBar(QWidget):
    """Draggable progress bar."""

    seek_requested = pyqtSignal(int)  # Target position in milliseconds.

    _DOT_R = 5  # Thumb radius.
    _PAD = 7  # Padding prevents clipped antialiasing.

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._position = 0
        self._duration = 0
        self._dragging = False
        self.setFixedHeight(self._DOT_R * 2 + 2)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_position(self, ms: int) -> None:
        if not self._dragging:
            self._position = max(0, min(ms, self._duration))
            self.update()

    def set_duration(self, ms: int) -> None:
        self._duration = max(0, ms)
        self.update()

    def _bar_range(self) -> tuple[int, int]:
        """Return the visible progress bar range."""
        return self._PAD, max(self._PAD, self.width() - self._PAD)

    def _ms_at(self, x: int) -> int:
        if self._duration <= 0:
            return 0
        left, right = self._bar_range()
        bar_w = right - left
        if bar_w <= 0:
            return 0
        ratio = max(0.0, min(1.0, (x - left) / bar_w))
        return int(ratio * self._duration)

    def mousePressEvent(self, e):  # noqa: N802
        if e.button() == Qt.MouseButton.LeftButton and self._duration > 0:
            self._dragging = True
            self._position = self._ms_at(int(e.position().x()))
            self.update()

    def mouseMoveEvent(self, e):  # noqa: N802
        if self._dragging:
            self._position = self._ms_at(int(e.position().x()))
            self.update()

    def mouseReleaseEvent(self, e):  # noqa: N802
        if self._dragging and e.button() == Qt.MouseButton.LeftButton:
            self._dragging = False
            self.seek_requested.emit(self._position)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        h = 4
        y = (self.height() - h) // 2
        left, right = self._bar_range()
        bar_w = right - left

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(Theme.PROGRESS_BG))
        p.drawRoundedRect(QRectF(left, y, bar_w, h), 2, 2)

        if self._duration > 0 and bar_w > 0:
            ratio = max(0.0, min(1.0, self._position / self._duration))
            played_w = bar_w * ratio
            p.setBrush(QBrush(Theme.PROGRESS_FG))
            p.drawRoundedRect(QRectF(left, y, played_w, h), 2, 2)

            cx = left + played_w
            cy = self.height() / 2
            p.drawEllipse(QPointF(cx, cy), self._DOT_R, self._DOT_R)

        p.end()


class ScrollingLabel(QLabel):
    """Label with external marquee control."""

    double_clicked = pyqtSignal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._offset = 0
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sp = QSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.setSizePolicy(sp)

    def sizeHint(self) -> QSize:  # noqa: N802
        fm = self.fontMetrics()
        return QSize(0, fm.height() + 4)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return self.sizeHint()

    def setText(self, text: str) -> None:  # noqa: N802
        super().setText(text)
        self._offset = 0
        self.update()

    def scroll_limit(self) -> int:
        text_w = self.fontMetrics().horizontalAdvance(self.text())
        return max(0, text_w - self.width() + 20)

    def set_scroll_offset(self, offset: int) -> None:
        new_offset = max(0, min(int(offset), self.scroll_limit()))
        if self._offset != new_offset:
            self._offset = new_offset
            self.update()

    def reset_scroll(self) -> None:
        self._offset = 0
        self.update()

    def mouseDoubleClickEvent(self, e):  # noqa: N802
        super().mouseDoubleClickEvent(e)
        if e.button() == Qt.MouseButton.LeftButton:
            self.double_clicked.emit()

    def paintEvent(self, e) -> None:  # noqa: N802
        fm = self.fontMetrics()
        if fm.horizontalAdvance(self.text()) <= self.width():
            super().paintEvent(e)
            return
        p = QPainter(self)
        p.setPen(self.palette().color(self.foregroundRole()))
        p.setFont(self.font())
        y = (self.height() + fm.ascent() - fm.descent()) // 2
        p.drawText(-self._offset, y, self.text())
        p.end()


class HRBadge(QWidget):
    """High-resolution audio badge."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._visible = False
        # Match the 32 px library button so badge styling cannot shift song text.
        self.setFixedSize(QSize(32, HR_BADGE_HEIGHT + 2))

    def set_visible_hr(self, visible: bool) -> None:
        if self._visible != visible:
            self._visible = visible
            self.update()

    def paintEvent(self, _e) -> None:  # noqa: N802
        if not self._visible:
            return
        p = QPainter(self)
        bw, bh = HR_BADGE_WIDTH, HR_BADGE_HEIGHT
        cx, cy = self.width() / 2, self.height() / 2
        rect = QRectF(cx - bw / 2, cy - bh / 2, bw, bh)
        paint_hr_badge(p, rect)
        p.end()
