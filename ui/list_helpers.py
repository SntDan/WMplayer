"""Shared helpers for searchable list panels."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Callable, Iterator, List, Optional, Sequence

from PyQt6.QtCore import QObject, QPoint, Qt, QTimer
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.config import normalize_track_path
from core.metadata import TrackMetadata
from core.playlist_store import PlaylistStore
from core.thumbnails import thumb_path_for
from ui.fading_list import FadingListWidget
from ui.i18n import tr
from ui.list_delegates import (
    ROLE_IS_HR,
    ROLE_SUBTITLE,
    ROLE_THUMB_PATH,
    CoverRowDelegate,
)
from ui.theme import PAGE_TITLE_QSS
from ui.widgets import ContextMenu


def add_list_header(
    layout: QVBoxLayout, title: str, count: str
) -> tuple[QLabel, QLabel]:
    """Add the common list title and right-aligned count."""
    row = QHBoxLayout()
    title_label, count_label = QLabel(title), QLabel(count)
    title_label.setStyleSheet(PAGE_TITLE_QSS)
    count_label.setStyleSheet("color: #9E9E9E;")
    row.addWidget(title_label)
    row.addStretch(1)
    row.addWidget(count_label)
    layout.addLayout(row)
    return title_label, count_label


def cover_list(*, uniform_sizes: bool = True) -> QListWidget:
    """Build the shared cover list without imposing panel-specific selection."""
    widget = FadingListWidget()
    widget.setStyleSheet("QListWidget { padding-left: 1px; padding-right: 1px; }")
    widget.setTextElideMode(Qt.TextElideMode.ElideRight)
    widget.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    widget.setUniformItemSizes(uniform_sizes)
    widget.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
    widget.setMouseTracking(True)
    widget.setItemDelegate(CoverRowDelegate(widget))
    return widget


def track_item(track: TrackMetadata, data: object) -> QListWidgetItem:
    """Build a track row; panels choose whether its identity is a path or index."""
    item = QListWidgetItem(track.title or "")
    item.setData(Qt.ItemDataRole.UserRole, data)
    item.setData(ROLE_THUMB_PATH, thumb_path_for(track.path))
    item.setData(ROLE_SUBTITLE, track.artist or "")
    item.setData(ROLE_IS_HR, track.is_high_res())
    return item


def connect_debounced_filter(
    parent: QObject,
    editor: QLineEdit,
    callback: Callable[[str], None],
    interval_ms: int = 90,
) -> QTimer:
    """Call a text filter after typing has paused for a short interval."""
    timer = QTimer(parent)
    timer.setSingleShot(True)
    timer.setInterval(interval_ms)
    timer.timeout.connect(lambda: callback(editor.text()))
    editor.textChanged.connect(lambda _text: timer.start())
    return timer


def filter_items_by_text(
    widget: QListWidget,
    text: str,
    role: int = Qt.ItemDataRole.UserRole,
) -> None:
    """Show list items whose string data contains the requested text."""
    query = (text or "").strip().lower()
    for index in range(widget.count()):
        item = widget.item(index)
        value = item.data(role)
        item.setHidden(bool(query) and query not in str(value or "").lower())


@contextmanager
def suspended_updates(widget: QWidget) -> Iterator[None]:
    """Temporarily pause repainting while rebuilding a widget."""
    enabled = widget.updatesEnabled()
    widget.setUpdatesEnabled(False)
    try:
        yield
    finally:
        widget.setUpdatesEnabled(enabled)


def populate_playlist_submenu(
    menu: ContextMenu,
    paths: Sequence[str],
    playlist_store: Optional[PlaylistStore],
) -> tuple[ContextMenu, dict[QAction, str], QAction]:
    """Attach the cascading 'Add to Playlist' submenu with membership checkmarks."""
    target_keys = [normalize_track_path(p) for p in paths if p]
    entries: List[tuple[str, bool]] = []
    if playlist_store is not None:
        for name, playlist_paths in playlist_store.iter_playlists():
            existing_keys = {normalize_track_path(p) for p in playlist_paths if p}
            checked = bool(target_keys) and all(k in existing_keys for k in target_keys)
            entries.append((name, checked))
    return menu.add_playlist_submenu(
        tr("join_playlist"), entries, tr("new_playlist_ellipsis")
    )


def exec_tracks_context_menu(
    parent: QWidget,
    global_pos: QPoint,
    paths: Sequence[str],
    *,
    playlist_store: Optional[PlaylistStore],
    is_shuffle_excluded: Optional[Callable[[str], bool]],
    on_play_now: Callable[[List[str]], None],
    on_play_next: Callable[[List[str]], None],
    on_enqueue: Callable[[List[str]], None],
    on_toggle_playlist: Callable[[str, List[str]], None],
    on_create_playlist: Callable[[List[str]], None],
    on_toggle_shuffle_excluded: Callable[[List[str]], None],
) -> None:
    """Show the unified context menu for songs, albums, and artists."""
    clean_paths = [p for p in paths if p]
    if not clean_paths:
        return
    menu = ContextMenu(parent)
    a_play = menu.addAction(tr("play_now"))
    a_next = menu.addAction(tr("play_next"))
    a_enq = menu.addAction(tr("play_last"))
    _, playlist_actions, a_new_playlist = populate_playlist_submenu(
        menu, clean_paths, playlist_store
    )
    excluded = is_shuffle_excluded is not None and all(
        is_shuffle_excluded(p) for p in clean_paths
    )
    a_exclude = menu.add_right_check_action(tr("exclude_from_shuffle"), excluded)
    act = menu.exec(global_pos)
    if act is None:
        return
    if act == a_play:
        on_play_now(clean_paths)
    elif act == a_next:
        on_play_next(clean_paths)
    elif act == a_enq:
        on_enqueue(clean_paths)
    elif act in playlist_actions:
        on_toggle_playlist(playlist_actions[act], clean_paths)
    elif act == a_new_playlist:
        on_create_playlist(clean_paths)
    elif act == a_exclude:
        on_toggle_shuffle_excluded(clean_paths)


def exec_cover_context_menu(
    parent: QWidget,
    global_pos: QPoint,
    paths: Sequence[str],
    *,
    playlist_store: Optional[PlaylistStore],
    is_shuffle_excluded: Optional[Callable[[str], bool]],
    on_toggle_playlist: Callable[[str, List[str]], None],
    on_create_playlist: Callable[[List[str]], None],
    on_toggle_shuffle_excluded: Callable[[List[str]], None],
) -> None:
    """Show the playback-cover context menu with playlist and shuffle-exclusion actions."""
    clean_paths = [p for p in paths if p]
    if not clean_paths:
        return
    menu = ContextMenu(parent)
    _, playlist_actions, a_new_playlist = populate_playlist_submenu(
        menu, clean_paths, playlist_store
    )
    excluded = is_shuffle_excluded is not None and all(
        is_shuffle_excluded(p) for p in clean_paths
    )
    a_exclude = menu.add_right_check_action(tr("exclude_from_shuffle"), excluded)
    act = menu.exec(global_pos)
    if act is None:
        return
    if act in playlist_actions:
        on_toggle_playlist(playlist_actions[act], clean_paths)
    elif act == a_new_playlist:
        on_create_playlist(clean_paths)
    elif act == a_exclude:
        on_toggle_shuffle_excluded(clean_paths)
