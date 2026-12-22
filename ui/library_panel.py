"""Library search and playback panel."""

from __future__ import annotations

from collections import defaultdict
from typing import Callable, List, Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.library import Library, album_track_sort_key
from core.playlist_store import PlaylistStore
from core.thumbnails import thumb_path_for
from ui.i18n import tr
from ui.list_delegates import (
    ROLE_IS_HR,
    ROLE_SECTION_HEADER,
    ROLE_SUBTITLE,
    ROLE_THUMB_PATH,
)
from ui.list_helpers import (
    add_list_header,
    connect_debounced_filter,
    cover_list,
    exec_tracks_context_menu,
    suspended_updates,
)
from ui.theme import BTN_QSS as _BTN_QSS


class LibraryPanel(QWidget):
    play_library_from = pyqtSignal(str)
    play_paths_now = pyqtSignal(list)
    enqueue_paths = pyqtSignal(list)
    play_next_paths = pyqtSignal(list)
    add_paths_to_playlist = pyqtSignal(list)
    toggle_paths_in_playlist = pyqtSignal(str, list)
    create_playlist_with_paths = pyqtSignal(list)
    toggle_shuffle_excluded = pyqtSignal(list)
    toggle_shuffle_excluded_entries = pyqtSignal(list)
    open_artist_requested = pyqtSignal(str)
    open_album_requested = pyqtSignal(str, str)
    rescan_requested = pyqtSignal()

    def __init__(
        self,
        library: Library,
        parent: Optional[QWidget] = None,
        *,
        is_shuffle_excluded: Optional[Callable[[str], bool]] = None,
        playlist_store: Optional[PlaylistStore] = None,
    ) -> None:
        super().__init__(parent)
        self._library = library
        self._is_shuffle_excluded = is_shuffle_excluded
        self._playlist_store = playlist_store
        self._build_ui()
        self._wire()
        self.refresh()

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 6, 20, 16)
        outer.setSpacing(10)

        header = QVBoxLayout()
        header.setSpacing(6)
        outer.addLayout(header)
        self.title_label, self.count_label = add_list_header(
            header, tr("library"), tr("tracks_count", n=0)
        )

        action_row = QHBoxLayout()
        action_row.setSpacing(6)
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("search_library"))
        self.search.setClearButtonEnabled(True)
        action_row.addWidget(self.search, 1)

        self.btn_scan = QPushButton(tr("scan_library"))
        self.btn_scan.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_scan.setStyleSheet(_BTN_QSS)
        action_row.addWidget(self.btn_scan)
        header.addLayout(action_row)

        self.progress = QProgressBar()
        self.progress.setVisible(False)
        self.progress.setTextVisible(True)
        self.progress.setStyleSheet(
            "QProgressBar{border:1px solid #333; border-radius:3px; "
            "background:#1a1a1a; height:14px; text-align:center;}"
            "QProgressBar::chunk{background:#E63946; border-radius:2px;}"
        )
        outer.addWidget(self.progress)

        self.list = cover_list(uniform_sizes=False)
        self.list.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        self.list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        outer.addWidget(self.list, 1)

    def _wire(self) -> None:
        self._library.tracks_changed.connect(self.refresh)
        self._library.scan_started.connect(self._on_scan_started)
        self._library.scan_progress.connect(self._on_scan_progress)
        self._library.scan_finished.connect(self._on_scan_finished)
        self.btn_scan.clicked.connect(self.rescan_requested.emit)
        self._search_timer = connect_debounced_filter(
            self, self.search, self._apply_filter
        )
        self.list.itemDoubleClicked.connect(self._on_double_click)
        self.list.customContextMenuRequested.connect(self._on_context_menu)

    _ROLE_RESULT_KIND = Qt.ItemDataRole.UserRole + 10
    _ROLE_ALBUM_ARTIST = Qt.ItemDataRole.UserRole + 11
    _ROLE_GROUP_PATHS = Qt.ItemDataRole.UserRole + 12

    def refresh(self) -> None:
        self.count_label.setText(tr("tracks_count", n=len(self._library.tracks)))
        self._rebuild_results(self.search.text())

    def _rebuild_results(self, text: str) -> None:
        with suspended_updates(self.list):
            self.list.clear()
            tracks = self._library.tracks
            q = (text or "").strip().lower()
            self.list.setUniformItemSizes(not bool(q))
            if not q:
                self._add_song_rows(tracks)
                return

            artist_rows, album_rows, song_rows = _group_search_results(tracks, q)
            self._add_artist_rows(artist_rows)
            self._add_album_rows(album_rows)
            self._add_header(tr("song_header", n=len(song_rows)))
            self._add_song_rows(song_rows)

    def _add_artist_rows(self, rows) -> None:
        self._add_header(tr("artist_header", n=len(rows)))
        unknown_album = tr("unknown_album")
        for artist, tracks in rows:
            album_count = len(
                {
                    (track.album or unknown_album).strip() or unknown_album
                    for track in tracks
                }
            )
            item = self._add_result_item(
                "artist",
                artist,
                tr("album_track_count", albums=album_count, tracks=len(tracks)),
                tracks[0].path if tracks else "",
                data=artist,
            )
            item.setData(self._ROLE_GROUP_PATHS, [t.path for t in tracks if t.path])

    def _add_album_rows(self, rows) -> None:
        self._add_header(tr("album_header", n=len(rows)))
        for album, artist, tracks in rows:
            item = self._add_result_item(
                "album",
                album,
                tr("artist_track_count", artist=artist, tracks=len(tracks)),
                tracks[0].path if tracks else "",
                data=album,
            )
            item.setData(self._ROLE_ALBUM_ARTIST, artist)
            item.setData(self._ROLE_GROUP_PATHS, [t.path for t in tracks if t.path])

    def _add_song_rows(self, tracks) -> None:
        for t in tracks:
            self._add_result_item(
                "song",
                t.title or "",
                f"{t.artist or ''} - {t.album or ''}".strip(" -"),
                t.path,
                data=t.path,
                is_hr=t.is_high_res(),
            )

    def _add_header(self, text: str) -> None:
        item = QListWidgetItem(text)
        item.setFlags(Qt.ItemFlag.NoItemFlags)
        item.setData(ROLE_SECTION_HEADER, True)
        self.list.addItem(item)

    def _add_result_item(
        self,
        kind: str,
        title: str,
        subtitle: str,
        thumb_source_path: str,
        *,
        data: str,
        is_hr: bool = False,
    ) -> QListWidgetItem:
        item = QListWidgetItem(title)
        item.setData(Qt.ItemDataRole.UserRole, data)
        item.setData(self._ROLE_RESULT_KIND, kind)
        item.setData(
            ROLE_THUMB_PATH,
            thumb_path_for(thumb_source_path) if thumb_source_path else "",
        )
        item.setData(ROLE_SUBTITLE, subtitle)
        item.setData(ROLE_IS_HR, is_hr)
        self.list.addItem(item)
        return item

    def _on_scan_started(self) -> None:
        self.progress.setVisible(True)
        self.progress.setRange(0, 0)
        self.progress.setFormat(tr("scanning"))
        self.btn_scan.setEnabled(False)

    def _on_scan_progress(self, done: int, total: int) -> None:
        if total > 0:
            self.progress.setRange(0, total)
            self.progress.setValue(done)
            self.progress.setFormat(tr("scan_progress", done=done, total=total))

    def _on_scan_finished(self) -> None:
        self.progress.setVisible(False)
        self.btn_scan.setEnabled(True)

    def _selected_paths(self) -> List[str]:
        items = self.list.selectedItems() or (
            [self.list.currentItem()] if self.list.currentItem() else []
        )
        paths: List[str] = []
        for item in items:
            if item.data(self._ROLE_RESULT_KIND) != "song":
                continue
            p = item.data(Qt.ItemDataRole.UserRole)
            if p:
                paths.append(p)
        return paths

    def _selected_paths_for_kind(self, kind: str) -> List[str]:
        if kind == "song":
            return self._selected_paths()
        items = self.list.selectedItems() or (
            [self.list.currentItem()] if self.list.currentItem() else []
        )
        paths: List[str] = []
        seen: set[str] = set()
        for item in items:
            if item.data(self._ROLE_RESULT_KIND) != kind:
                continue
            for p in item.data(self._ROLE_GROUP_PATHS) or ():
                if p and p not in seen:
                    paths.append(p)
                    seen.add(p)
        return paths

    def _selected_exclusion_entries_for_kind(self, kind: str) -> List[dict]:
        items = self.list.selectedItems() or (
            [self.list.currentItem()] if self.list.currentItem() else []
        )
        entries: List[dict] = []
        for item in items:
            if item.data(self._ROLE_RESULT_KIND) != kind:
                continue
            group_paths = [p for p in (item.data(self._ROLE_GROUP_PATHS) or ()) if p]
            if not group_paths:
                continue
            if kind == "artist":
                entries.append(
                    {
                        "kind": "artist",
                        "artist": item.data(Qt.ItemDataRole.UserRole) or "",
                        "paths": group_paths,
                    }
                )
            elif kind == "album":
                entries.append(
                    {
                        "kind": "album",
                        "album": item.data(Qt.ItemDataRole.UserRole) or "",
                        "artist": item.data(self._ROLE_ALBUM_ARTIST) or "",
                        "paths": group_paths,
                    }
                )
        return entries

    def _on_double_click(self, item: QListWidgetItem) -> None:
        kind = item.data(self._ROLE_RESULT_KIND)
        if kind == "artist":
            artist = item.data(Qt.ItemDataRole.UserRole)
            if artist:
                self.open_artist_requested.emit(artist)
            return
        if kind == "album":
            album = item.data(Qt.ItemDataRole.UserRole)
            if album:
                self.open_album_requested.emit(album, item.data(self._ROLE_ALBUM_ARTIST))
            return
        if kind != "song":
            return
        path = item.data(Qt.ItemDataRole.UserRole)
        if not path:
            return

        self.play_library_from.emit(path)

    def _on_context_menu(self, pos) -> None:
        item = self.list.itemAt(pos)
        if item is None:
            return
        kind = item.data(self._ROLE_RESULT_KIND)
        if kind not in ("song", "artist", "album"):
            return
        if not item.isSelected():
            self.list.setCurrentItem(item)
        paths = self._selected_paths_for_kind(kind)
        if kind == "song":
            on_toggle_excluded = self.toggle_shuffle_excluded.emit
        else:
            entries = self._selected_exclusion_entries_for_kind(kind)
            on_toggle_excluded = lambda _paths: self.toggle_shuffle_excluded_entries.emit(
                entries
            )
        exec_tracks_context_menu(
            self,
            self.list.viewport().mapToGlobal(pos),
            paths,
            playlist_store=self._playlist_store,
            is_shuffle_excluded=self._is_shuffle_excluded,
            on_play_now=self.play_paths_now.emit,
            on_play_next=self.play_next_paths.emit,
            on_enqueue=self.enqueue_paths.emit,
            on_toggle_playlist=self.toggle_paths_in_playlist.emit,
            on_create_playlist=self.create_playlist_with_paths.emit,
            on_toggle_shuffle_excluded=on_toggle_excluded,
        )

    def _apply_filter(self, text: str) -> None:
        self._rebuild_results(text)

    def retranslate(self) -> None:
        self.title_label.setText(tr("library"))
        self.search.setPlaceholderText(tr("search_library"))
        self.btn_scan.setText(tr("scan_library"))
        self.refresh()


def _group_search_results(tracks, query: str):
    artists = defaultdict(list)
    albums = defaultdict(list)
    unknown_artist = tr("unknown_artist")
    unknown_album = tr("unknown_album")

    for track in tracks:
        artist = (track.artist or unknown_artist).strip() or unknown_artist
        album = (track.album or unknown_album).strip() or unknown_album
        artists[artist].append(track)
        albums[(album, artist)].append(track)

    artist_rows = [
        (artist, sorted(items, key=_artist_track_sort_key))
        for artist, items in artists.items()
        if query in artist.lower()
    ]
    album_rows = [
        (album, artist, sorted(items, key=album_track_sort_key))
        for (album, artist), items in albums.items()
        if query in album.lower() or query in artist.lower()
    ]
    song_rows = [
        track
        for track in tracks
        if query
        in f"{track.title or ''} {track.artist or ''} {track.album or ''}".lower()
    ]

    artist_rows.sort(key=lambda row: row[0].lower())
    album_rows.sort(key=lambda row: (row[0].lower(), row[1].lower()))
    song_rows.sort(key=_song_search_sort_key)
    return artist_rows, album_rows, song_rows


def _artist_track_sort_key(track) -> tuple:
    return track.album or "", *album_track_sort_key(track)


def _song_search_sort_key(track) -> tuple:
    disc, number, title = album_track_sort_key(track)
    return (
        (track.artist or "").lower(),
        (track.album or "").lower(),
        disc,
        number,
        title.lower(),
    )
