from typing import Callable, Dict, List, Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QLineEdit,
    QListWidgetItem,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from core.library import Library, album_track_sort_key
from core.metadata import TrackMetadata
from core.playlist_store import PlaylistStore
from core.thumbnails import thumb_path_for
from ui.i18n import tr
from ui.list_delegates import ROLE_SUBTITLE, ROLE_THUMB_PATH
from ui.list_helpers import (
    add_list_header,
    connect_debounced_filter,
    cover_list,
    exec_tracks_context_menu,
    filter_items_by_text,
    suspended_updates,
)


class ArtistsPanel(QWidget):
    play_album_requested = pyqtSignal(list, int, bool)
    play_paths_now = pyqtSignal(list)
    play_paths_shuffled = pyqtSignal(list)
    enqueue_paths = pyqtSignal(list)
    play_next_paths = pyqtSignal(list)
    add_paths_to_playlist = pyqtSignal(list)
    toggle_paths_in_playlist = pyqtSignal(str, list)
    create_playlist_with_paths = pyqtSignal(list)
    toggle_shuffle_excluded = pyqtSignal(list)
    toggle_shuffle_excluded_entries = pyqtSignal(list)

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
        self._artists_tracks: Dict[str, List[TrackMetadata]] = {}
        self._build_ui()
        self._wire()
        self.refresh()

    def _build_ui(self) -> None:
        self.stack = QStackedWidget(self)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.stack)

        self.page_list = QWidget()
        l0 = QVBoxLayout(self.page_list)
        l0.setContentsMargins(20, 6, 20, 16)
        l0.setSpacing(10)

        header = QVBoxLayout()
        header.setSpacing(6)
        l0.addLayout(header)
        self.title_label, self.artist_count = add_list_header(header, tr("artists"), "0")

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText(tr("search_artists"))
        self.search_box.setClearButtonEnabled(True)
        header.addWidget(self.search_box)

        self.list_artists = cover_list()
        self.list_artists.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        l0.addWidget(self.list_artists)
        self.stack.addWidget(self.page_list)

        from .albums_panel import AlbumsPanel

        self.albums_subpanel = AlbumsPanel(
            library=self._library,
            embedded=True,
            is_shuffle_excluded=self._is_shuffle_excluded,
            playlist_store=self._playlist_store,
        )
        self.albums_subpanel.play_album_requested.connect(self.play_album_requested.emit)
        self.albums_subpanel.play_paths_now.connect(self.play_paths_now.emit)
        self.albums_subpanel.play_paths_shuffled.connect(self.play_paths_shuffled.emit)
        self.albums_subpanel.enqueue_paths.connect(self.enqueue_paths.emit)
        self.albums_subpanel.play_next_paths.connect(self.play_next_paths.emit)
        self.albums_subpanel.add_paths_to_playlist.connect(
            self.add_paths_to_playlist.emit
        )
        self.albums_subpanel.toggle_paths_in_playlist.connect(
            self.toggle_paths_in_playlist.emit
        )
        self.albums_subpanel.create_playlist_with_paths.connect(
            self.create_playlist_with_paths.emit
        )
        self.albums_subpanel.toggle_shuffle_excluded.connect(
            self.toggle_shuffle_excluded.emit
        )
        self.albums_subpanel.toggle_shuffle_excluded_entries.connect(
            self.toggle_shuffle_excluded_entries.emit
        )
        self.albums_subpanel.back_to_artists_requested.connect(
            lambda: self.stack.setCurrentIndex(0)
        )
        self.stack.addWidget(self.albums_subpanel)

    def _wire(self) -> None:
        self._library.tracks_changed.connect(self.refresh)
        self._search_timer = connect_debounced_filter(
            self, self.search_box, self._apply_filter
        )
        self.list_artists.itemClicked.connect(self._on_artist_clicked)
        self.list_artists.customContextMenuRequested.connect(
            self._on_artist_context_menu
        )

    def refresh(self) -> None:
        artists_tracks: Dict[str, List[TrackMetadata]] = {}
        unknown_artist = tr("unknown_artist")
        for t in self._library.tracks:
            artist = (t.artist or "").strip() or unknown_artist
            artists_tracks.setdefault(artist, []).append(t)

        for tracks in artists_tracks.values():
            tracks.sort(key=lambda t: (t.album or "", *album_track_sort_key(t)))
        self._artists_tracks = artists_tracks

        artists = sorted(artists_tracks)
        with suspended_updates(self.list_artists):
            self.list_artists.clear()
            for a in artists:
                tracks = artists_tracks[a]
                first = min(tracks, key=lambda t: (t.album or "", t.title or ""))
                it = QListWidgetItem(a)
                it.setData(Qt.ItemDataRole.UserRole, a)
                it.setData(ROLE_THUMB_PATH, thumb_path_for(first.path))
                album_count = len({t.album for t in tracks})
                it.setData(ROLE_SUBTITLE, tr("albums_count", n=album_count))
                self.list_artists.addItem(it)
        self.artist_count.setText(tr("artists_count", n=len(artists)))
        self._apply_filter(self.search_box.text())

    def _apply_filter(self, text: str) -> None:
        filter_items_by_text(self.list_artists, text)

    def show_artist(self, artist: str) -> None:
        self.albums_subpanel.set_artist_filter(artist)
        self.stack.setCurrentIndex(1)

    def _on_artist_clicked(self, item: QListWidgetItem) -> None:
        artist = item.data(Qt.ItemDataRole.UserRole)
        self.show_artist(artist)

    def _on_artist_context_menu(self, pos) -> None:
        item = self.list_artists.itemAt(pos)
        if item is None:
            return
        if not item.isSelected():
            self.list_artists.setCurrentItem(item)
        artist = item.data(Qt.ItemDataRole.UserRole)
        paths = [t.path for t in self._artists_tracks.get(artist, []) if t.path]
        exec_tracks_context_menu(
            self,
            self.list_artists.viewport().mapToGlobal(pos),
            paths,
            playlist_store=self._playlist_store,
            is_shuffle_excluded=self._is_shuffle_excluded,
            on_play_now=self.play_paths_now.emit,
            on_play_next=self.play_next_paths.emit,
            on_enqueue=self.enqueue_paths.emit,
            on_toggle_playlist=self.toggle_paths_in_playlist.emit,
            on_create_playlist=self.create_playlist_with_paths.emit,
            on_toggle_shuffle_excluded=lambda target_paths: self.toggle_shuffle_excluded_entries.emit(
                [{"kind": "artist", "artist": artist, "paths": target_paths}]
            ),
        )

    def retranslate(self) -> None:
        self.title_label.setText(tr("artists"))
        self.search_box.setPlaceholderText(tr("search_artists"))
        self.refresh()
        self.albums_subpanel.retranslate()
