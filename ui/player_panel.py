"""Left-side playback panel."""

from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import QPoint, QPointF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QSpacerItem,
    QVBoxLayout,
    QWidget,
)

from core.metadata import TrackMetadata
from core.playlist import RepeatMode

from .i18n import tr
from .widgets import (
    AlbumCover,
    CircleButton,
    HRBadge,
    IconButton,
    ProgressBar,
    ScrollingLabel,
)


def _format_ms(ms: int) -> str:
    if ms <= 0:
        return "00:00"
    s = ms // 1000
    return f"{s // 60:02d}:{s % 60:02d}"


PLAYER_INFO_TOP_GAP = 0
PLAYER_INFO_HEIGHT = 85
PLAYER_INFO_TITLE_PX = 20
PLAYER_INFO_ARTIST_PX = 16
PLAYER_INFO_ALBUM_PX = 16
PLAYER_INFO_LINE_SPACING = 3
PLAYER_INFO_BOTTOM_GAP = 0
PLAYER_TIME_POINT_SIZE = 12
PLAYER_TIME_ROW_HEIGHT = 15
PLAYER_TIME_PAINT_HEIGHT = 24
PLAYER_LIBRARY_BUTTON_HEIGHT = 46
PLAYER_LIBRARY_ICON_Y_OFFSET = 14
PLAYER_HR_Y_OFFSET = 3


class PlayerPanel(QWidget):
    play_pause_clicked = pyqtSignal()
    prev_clicked = pyqtSignal()
    next_clicked = pyqtSignal()
    seek_requested = pyqtSignal(int)
    shuffle_toggle_requested = pyqtSignal(bool)
    repeat_change_requested = pyqtSignal(RepeatMode)
    back_clicked = pyqtSignal()
    open_files_clicked = pyqtSignal()
    settings_clicked = pyqtSignal()
    library_clicked = pyqtSignal()
    artist_double_clicked = pyqtSignal()
    album_double_clicked = pyqtSignal()
    cover_context_menu_requested = pyqtSignal(QPoint)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._has_track: bool = False
        self._build_ui()
        self._shuffled: bool = False
        self._repeat: RepeatMode = RepeatMode.NONE
        self._info_scroll_pos = 0
        self._info_scroll_direction = 1
        self._info_scroll_pause_ticks = 0
        self._refresh_mode_buttons()
        self._scroll_timer = QTimer(self)
        self._scroll_timer.setInterval(60)
        self._scroll_timer.timeout.connect(self._tick_scrolling_labels)
        self._scroll_timer.start()

    def _build_ui(self) -> None:
        self._margin = 24
        outer = QVBoxLayout(self)
        outer.setContentsMargins(self._margin, self._margin, self._margin, self._margin)
        outer.setSpacing(0)

        self.cover = AlbumCover(self)
        self.cover.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.cover.customContextMenuRequested.connect(self._on_cover_context_menu)
        outer.addWidget(self.cover, 1)

        self._below = QWidget(self)
        below = QVBoxLayout(self._below)
        below.setContentsMargins(0, 0, 0, 0)
        below.setSpacing(8)
        outer.addWidget(self._below, 0)

        labels_row = QHBoxLayout()
        labels_row.setContentsMargins(
            0,
            0,
            0,
            PLAYER_TIME_ROW_HEIGHT - PLAYER_TIME_PAINT_HEIGHT,
        )
        self.lbl_pos = QLabel("00:00", self)
        self.lbl_index = QLabel("0/0", self)
        self.lbl_dur = QLabel("00:00", self)
        f = QFont()
        f.setPointSize(PLAYER_TIME_POINT_SIZE)
        for lbl in (self.lbl_pos, self.lbl_index, self.lbl_dur):
            lbl.setFont(f)
            lbl.setFixedHeight(PLAYER_TIME_PAINT_HEIGHT)
            lbl.setStyleSheet("color: #FFFFFF; padding-bottom: 5px;")
        self.lbl_pos.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        self.lbl_index.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_dur.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        labels_row.addWidget(self.lbl_pos, 1)
        labels_row.addWidget(self.lbl_index, 1)
        labels_row.addWidget(self.lbl_dur, 1)

        self.progress = ProgressBar(self)
        self.progress.seek_requested.connect(self.seek_requested.emit)

        time_progress_group = QVBoxLayout()
        time_progress_group.setContentsMargins(0, 0, 0, 0)
        time_progress_group.setSpacing(0)
        time_progress_group.addLayout(labels_row)
        time_progress_group.addWidget(self.progress)
        below.addLayout(time_progress_group)

        below.addSpacerItem(QSpacerItem(0, PLAYER_INFO_TOP_GAP + 8))

        self.lbl_title = ScrollingLabel(self)
        self._set_info_label_font(self.lbl_title, PLAYER_INFO_TITLE_PX, bold=True)

        self.lbl_artist = ScrollingLabel(self)
        self._set_info_label_font(self.lbl_artist, PLAYER_INFO_ARTIST_PX)
        self.lbl_artist.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lbl_artist.double_clicked.connect(self.artist_double_clicked.emit)

        self.lbl_album = ScrollingLabel(self)
        self._set_info_label_font(self.lbl_album, PLAYER_INFO_ALBUM_PX, color="#9E9E9E")
        self.lbl_album.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lbl_album.double_clicked.connect(self.album_double_clicked.emit)

        self._info_container = QWidget(self)
        self._info_container.setFixedHeight(PLAYER_INFO_HEIGHT)
        info_layout = QVBoxLayout(self._info_container)
        info_layout.setContentsMargins(0, 0, 0, 0)
        info_layout.setSpacing(PLAYER_INFO_LINE_SPACING)
        info_layout.addWidget(self.lbl_title)
        info_layout.addWidget(self.lbl_artist)
        info_layout.addWidget(self.lbl_album)

        self.btn_library = IconButton("library", size=32)
        self.btn_library.setFixedSize(QSize(32, PLAYER_LIBRARY_BUTTON_HEIGHT))
        self.btn_library.set_enabled_visual(False)
        self.btn_library.set_icon_y_offset(PLAYER_LIBRARY_ICON_Y_OFFSET)
        self.btn_library.clicked.connect(self.library_clicked.emit)

        self.hr_badge = HRBadge(self)

        self._hr_badge_box = QWidget(self)
        self._hr_badge_box.setFixedHeight(PLAYER_INFO_HEIGHT)
        hr_layout = QVBoxLayout(self._hr_badge_box)
        hr_layout.setContentsMargins(0, 0, 0, PLAYER_HR_Y_OFFSET)
        hr_layout.setSpacing(0)
        hr_layout.addStretch(1)
        hr_layout.addWidget(self.hr_badge, 0, Qt.AlignmentFlag.AlignHCenter)

        info_row = QHBoxLayout()
        info_row.setContentsMargins(0, 0, 0, 0)
        info_row.setSpacing(0)
        info_row.addWidget(self.btn_library, 0, Qt.AlignmentFlag.AlignBottom)
        info_row.addStretch(1)
        info_row.addWidget(self._info_container, 0)
        info_row.addStretch(1)
        info_row.addWidget(self._hr_badge_box, 0)
        below.addLayout(info_row)
        below.addSpacerItem(QSpacerItem(0, PLAYER_INFO_BOTTOM_GAP + 4))

        ctrl_row = QHBoxLayout()
        ctrl_row.setContentsMargins(0, 4, 0, 0)
        ctrl_row.setSpacing(0)

        self.btn_shuffle = IconButton("shuffle", size=32)
        self.btn_shuffle.clicked.connect(self._on_shuffle_clicked)

        self.btn_prev = CircleButton("prev", size=52)
        self.btn_prev.clicked.connect(self.prev_clicked.emit)

        self.btn_play = CircleButton("play", size=68)
        self.btn_play.clicked.connect(self.play_pause_clicked.emit)

        self.btn_next = CircleButton("next", size=52)
        self.btn_next.clicked.connect(self.next_clicked.emit)

        self.btn_repeat = IconButton("repeat", size=32)
        self.btn_repeat.clicked.connect(self._on_repeat_clicked)

        ctrl_row.addWidget(self.btn_shuffle, 0, Qt.AlignmentFlag.AlignVCenter)
        ctrl_row.addStretch(1)
        ctrl_row.addWidget(self.btn_prev, 0, Qt.AlignmentFlag.AlignVCenter)
        ctrl_row.addSpacing(10)
        ctrl_row.addWidget(self.btn_play, 0, Qt.AlignmentFlag.AlignVCenter)
        ctrl_row.addSpacing(10)
        ctrl_row.addWidget(self.btn_next, 0, Qt.AlignmentFlag.AlignVCenter)
        ctrl_row.addStretch(1)
        ctrl_row.addWidget(self.btn_repeat, 0, Qt.AlignmentFlag.AlignVCenter)
        below.addLayout(ctrl_row)

        below.addSpacerItem(QSpacerItem(0, 10))

        bottom_row = QHBoxLayout()
        bottom_row.setContentsMargins(0, 0, 0, 0)
        bottom_row.setSpacing(0)
        self.btn_back = IconButton("back", size=32)
        self.btn_back.clicked.connect(self.back_clicked.emit)
        self.btn_files = IconButton("folder", size=32)
        self.btn_files.clicked.connect(self.open_files_clicked.emit)
        self.btn_settings = IconButton("settings", size=32)
        self.btn_settings.clicked.connect(self.settings_clicked.emit)
        bottom_row.addWidget(self.btn_back, 0, Qt.AlignmentFlag.AlignLeft)
        bottom_row.addStretch(1)
        bottom_row.addWidget(self.btn_files, 0, Qt.AlignmentFlag.AlignCenter)
        bottom_row.addStretch(1)
        bottom_row.addWidget(self.btn_settings, 0, Qt.AlignmentFlag.AlignRight)
        below.addLayout(bottom_row)
        self.retranslate()

    def retranslate(self) -> None:
        self.btn_library.setToolTip(tr("lyrics"))
        self.btn_shuffle.setToolTip(tr("shuffle"))
        self.btn_repeat.setToolTip(tr("repeat"))
        self.btn_back.setToolTip(tr("back_to_queue"))
        self.btn_files.setToolTip(tr("library"))
        self.btn_settings.setToolTip(tr("settings"))
        if not self._has_track:
            self.lbl_title.setText(tr("song_placeholder"))
            self.lbl_artist.setText(tr("artist_placeholder"))
            self.lbl_album.setText(tr("album_placeholder"))

    def _set_info_label_font(
        self,
        label: ScrollingLabel,
        pixel_size: int,
        *,
        bold: bool = False,
        color: str = "#FFFFFF",
    ) -> None:
        font = QFont()
        font.setPixelSize(pixel_size)
        font.setBold(bold)
        label.setFont(font)
        weight = "700" if bold else "400"
        label.setStyleSheet(
            f"color: {color}; font-size: {pixel_size}px; font-weight: {weight};"
        )

    def set_track(self, track: Optional[TrackMetadata], index: int, total: int) -> None:
        if track is None:
            self._has_track = False
            self.lbl_title.setText(tr("song_placeholder"))
            self.lbl_artist.setText(tr("artist_placeholder"))
            self.lbl_album.setText(tr("album_placeholder"))
            self.lbl_index.setText(f"0/{total}")
            self.cover.set_cover(None)
            self.lbl_dur.setText("00:00")
            self.lbl_pos.setText("00:00")
            self.progress.set_position(0)
            self.progress.set_duration(0)
            self.hr_badge.set_visible_hr(False)
            self._reset_info_scrolling()
            return
        self._has_track = True
        self.lbl_title.setText(track.title)
        self.lbl_artist.setText(track.artist)
        self.lbl_album.setText(track.album)
        self._reset_info_scrolling()
        self.lbl_index.setText(f"{index + 1}/{total}")
        self.cover.set_cover(track.cover)
        self.lbl_dur.setText(_format_ms(track.duration_ms))
        self.lbl_pos.setText("00:00")
        self.progress.set_position(0)
        self.progress.set_duration(track.duration_ms)
        self.hr_badge.set_visible_hr(track.is_high_res())

    def set_position(self, ms: int) -> None:
        self.progress.set_position(ms)
        self.lbl_pos.setText(_format_ms(ms))

    def set_duration(self, ms: int) -> None:
        self.progress.set_duration(ms)
        self.lbl_dur.setText(_format_ms(ms))

    def set_playing(self, playing: bool) -> None:
        self.btn_play.set_icon("pause" if playing else "play")

    def set_shuffled(self, shuffled: bool) -> None:
        self._shuffled = shuffled
        self._refresh_mode_buttons()

    def set_repeat(self, repeat: RepeatMode) -> None:
        self._repeat = repeat
        self._refresh_mode_buttons()

    def set_lyrics_available(self, available: bool) -> None:
        """Update the lyrics icon state."""
        self.btn_library.set_enabled_visual(available)

    def _on_cover_context_menu(self, pos: QPoint) -> None:
        if not self._has_track:
            return
        if not self.cover.cover_rect().contains(QPointF(pos)):
            return
        self.cover_context_menu_requested.emit(self.cover.mapToGlobal(pos))

    def _on_shuffle_clicked(self) -> None:
        self.shuffle_toggle_requested.emit(not self._shuffled)

    def _on_repeat_clicked(self) -> None:
        order = [RepeatMode.NONE, RepeatMode.ALL, RepeatMode.ONE]
        i = order.index(self._repeat) if self._repeat in order else 0
        new_repeat = order[(i + 1) % len(order)]
        self.repeat_change_requested.emit(new_repeat)

    def _refresh_mode_buttons(self) -> None:
        repeat_on = self._repeat in (RepeatMode.ALL, RepeatMode.ONE)
        self.btn_shuffle.set_enabled_visual(self._shuffled)
        self.btn_repeat.set_active(repeat_on)
        self.btn_repeat.set_enabled_visual(repeat_on)
        self.btn_repeat.set_icon(
            "repeat_one" if self._repeat == RepeatMode.ONE else "repeat"
        )

    def _reset_info_scrolling(self) -> None:
        self._info_scroll_pos = 0
        self._info_scroll_direction = 1
        self._info_scroll_pause_ticks = 0
        for lbl in (self.lbl_title, self.lbl_artist, self.lbl_album):
            lbl.reset_scroll()

    def resizeEvent(self, e):  # noqa: N802
        super().resizeEvent(e)
        self._lock_width_to_height()

    def showEvent(self, e):  # noqa: N802
        super().showEvent(e)
        self._lock_width_to_height()

    def _lock_width_to_height(self) -> None:
        """Keep cover geometry balanced as the window changes."""
        h = self.height()
        if h <= 0:
            return
        ideal_w = h - self._below.sizeHint().height()

        win = self.window()
        if win and win.width() > 0:
            half_w = (win.width() - 1) // 2  # Leave one pixel for the divider.
            ideal_w = min(ideal_w, half_w)

        ideal_w = max(280, ideal_w)
        if self.maximumWidth() != ideal_w or self.minimumWidth() != ideal_w:
            self.setFixedWidth(ideal_w)

        info = getattr(self, "_info_container", None)
        if info is not None:
            info_w = max(240, min(420, int(ideal_w * 0.70)))
            if info.maximumWidth() != info_w or info.minimumWidth() != info_w:
                info.setFixedWidth(info_w)

    def _tick_scrolling_labels(self) -> None:
        labels = (self.lbl_title, self.lbl_artist, self.lbl_album)
        limits = [lbl.scroll_limit() if lbl.isVisible() else 0 for lbl in labels]
        max_limit = max(limits, default=0)
        if max_limit <= 0:
            if self._info_scroll_pos:
                self._reset_info_scrolling()
            return

        if self._info_scroll_pos > max_limit:
            self._info_scroll_pos = max_limit

        if self._info_scroll_pause_ticks > 0:
            self._info_scroll_pause_ticks -= 1
        else:
            self._info_scroll_pos += self._info_scroll_direction
            if self._info_scroll_pos >= max_limit:
                self._info_scroll_pos = max_limit
                self._info_scroll_direction = -1
                self._info_scroll_pause_ticks = 12
            elif self._info_scroll_pos <= 0:
                self._info_scroll_pos = 0
                self._info_scroll_direction = 1
                self._info_scroll_pause_ticks = 12

        for lbl, limit in zip(labels, limits, strict=False):
            lbl.set_scroll_offset(min(self._info_scroll_pos, limit))
