"""Settings dialog."""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QEvent, QFileSystemWatcher, QObject, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QKeySequence, QPainter, QPainterPath, QPen, QShortcut
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSlider,
    QStyle,
    QStyleOptionTabWidgetFrame,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core import m3u
from core.config import (
    DEFAULT_CONFIG,
    DEFAULT_VOLUME,
    LIBRARY_CACHE_PATH,
    QUEUE_CACHE_PATH,
    QUEUE_ORIGINAL_CACHE_PATH,
    Config,
    default_library_dir,
    default_playlists_dir,
    normalize_track_path,
)
from core.library import Library, album_track_sort_key
from core.metadata import TrackMetadata, read_metadata
from core.thumbnails import THUMB_DIR, thumb_path_for
from ui.i18n import language, set_language, tr
from ui.list_delegates import (
    ROLE_IS_HR,
    ROLE_SECTION_HEADER,
    ROLE_SUBTITLE,
    ROLE_THUMB_PATH,
)
from ui.list_helpers import cover_list, suspended_updates, track_item
from ui.theme import BTN_QSS as _BTN_QSS
from ui.theme import PRIMARY_BTN_QSS as _PRIMARY_BTN_QSS

_CORNER_RADIUS = 4
_TAB_GAP = 2
_ROLE_DEFAULT = Qt.ItemDataRole.UserRole + 1
_ROLE_EXCLUDED_KIND = Qt.ItemDataRole.UserRole + 10
_ROLE_EXCLUDED_ITEM_ID = Qt.ItemDataRole.UserRole + 11

_SETTINGS_QSS = f"""
QTabWidget, QTabBar, QLabel#settingsAbout {{
    background: transparent;
}}
QTabWidget::pane {{
    background: transparent;
    border: none;
    padding: 5px;
}}
QTabBar::tab {{
    background: transparent;
    border: none;
    padding: 5px 11px;
    margin-right: {_TAB_GAP}px;
    margin-bottom: {_TAB_GAP}px;
}}
QListWidget {{
    background: #0a0a0a;
}}
QListWidget, QComboBox, QComboBox QAbstractItemView {{
    border: 1px solid #333;
    border-radius: {_CORNER_RADIUS}px;
}}
QCheckBox::indicator {{
    border-radius: {_CORNER_RADIUS}px;
}}
"""


class _SettingsTabs(QTabWidget):
    """Draw the selected tab and pane as one outline with curved joins."""

    def __init__(self) -> None:
        super().__init__()
        self.currentChanged.connect(lambda _index: self.update())

    def paintEvent(self, event) -> None:  # noqa: N802
        if self.currentIndex() < 0:
            return
        option = QStyleOptionTabWidgetFrame()
        self.initStyleOption(option)
        pane = QRectF(self.style().subElementRect(
            QStyle.SubElement.SE_TabWidgetTabPane, option, self
        )).adjusted(0.5, 0.5, -0.5, -0.5)
        bar = self.tabBar()
        tab = QRectF(bar.tabRect(self.currentIndex()))
        tab.translate(bar.x(), bar.y())
        # Keep the stroke inside the widget and exclude the QSS tab spacing.
        tab.adjust(0.5, 0.5, -_TAB_GAP - 0.5, -_TAB_GAP - 0.5)
        radius = float(_CORNER_RADIUS)
        path = QPainterPath()
        path.moveTo(tab.left() + radius, tab.top())
        path.lineTo(tab.right() - radius, tab.top())
        path.quadTo(tab.right(), tab.top(), tab.right(), tab.top() + radius)
        path.lineTo(tab.right(), pane.top() - radius)
        path.quadTo(tab.right(), pane.top(), tab.right() + radius, pane.top())
        path.lineTo(pane.right() - radius, pane.top())
        path.quadTo(pane.right(), pane.top(), pane.right(), pane.top() + radius)
        path.lineTo(pane.right(), pane.bottom() - radius)
        path.quadTo(pane.right(), pane.bottom(), pane.right() - radius, pane.bottom())
        path.lineTo(pane.left() + radius, pane.bottom())
        path.quadTo(pane.left(), pane.bottom(), pane.left(), pane.bottom() - radius)
        if tab.left() > pane.left() + 2 * radius:
            path.lineTo(pane.left(), pane.top() + radius)
            path.quadTo(pane.left(), pane.top(), pane.left() + radius, pane.top())
            path.lineTo(tab.left() - radius, pane.top())
            path.quadTo(tab.left(), pane.top(), tab.left(), pane.top() - radius)
        path.lineTo(tab.left(), tab.top() + radius)
        path.quadTo(tab.left(), tab.top(), tab.left() + radius, tab.top())
        path.closeSubpath()

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor("#333"), 1.0))
        painter.setBrush(QColor("#000"))
        painter.drawPath(path)


def _excluded_song_sort_key(track: TrackMetadata) -> tuple:
    disc, number, title = album_track_sort_key(track)
    return (
        (track.artist or "").lower(),
        (track.album or "").lower(),
        disc,
        number,
        title.lower(),
    )


def _path_item(
    path: str, *, default: bool = False, show_default: bool = True
) -> QListWidgetItem:
    path = os.path.abspath(path)
    item = QListWidgetItem(tr("default_path", path=path) if default and show_default else path)
    item.setData(Qt.ItemDataRole.UserRole, path)
    item.setData(_ROLE_DEFAULT, default)
    item.setToolTip(path)
    return item


class _LeftButtonOnlyFilter(QObject):
    """Ignore non-left mouse clicks on controls that should only respond to left click."""

    def eventFilter(self, watched, event) -> bool:  # noqa: N802
        if event.type() in (
            QEvent.Type.MouseButtonPress,
            QEvent.Type.MouseButtonRelease,
            QEvent.Type.MouseButtonDblClick,
        ) and event.button() != Qt.MouseButton.LeftButton:
            event.ignore()
            return True
        return super().eventFilter(watched, event)


class SettingsDialog(QDialog):
    volume_changed = pyqtSignal(int)

    def __init__(
        self,
        config: Config,
        parent: Optional[QWidget] = None,
        library: Optional[Library] = None,
    ) -> None:
        super().__init__(parent)
        self._config = config
        self._library = library
        self._left_only_filter = _LeftButtonOnlyFilter(self)
        set_language(str(self._config.get("language", language())))
        self.setWindowTitle(tr("settings"))
        self.setMinimumSize(620, 500)
        self.setStyleSheet(_SETTINGS_QSS)

        layout = QVBoxLayout(self)

        self.tabs = _SettingsTabs()
        self.tabs.addTab(self._build_playback_tab(), tr("playback"))
        self.tabs.addTab(self._build_library_tab(), tr("library"))
        self.tabs.addTab(self._build_playlists_tab(), tr("playlists"))
        self.tabs.addTab(self._build_general_tab(), tr("general"))
        layout.addWidget(self.tabs, 1)

        btns = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        for b in btns.buttons():
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(_PRIMARY_BTN_QSS)
        footer = QHBoxLayout()
        footer.setContentsMargins(0, 0, 8, 0)
        footer.addStretch(1)
        footer.addWidget(btns, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addLayout(footer)

    def _build_library_tab(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setSpacing(8)

        hint = QLabel(tr("library_sources_hint"))
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #888;")
        v.addWidget(hint)

        self.lst_folders = QListWidget()
        self.lst_folders.viewport().installEventFilter(self._left_only_filter)
        self.lst_folders.addItem(_path_item(default_library_dir(), default=True))
        for f in self._config.get("library_folders", []) or []:
            if f and not self._list_contains(self.lst_folders, f):
                self.lst_folders.addItem(_path_item(f))
        v.addWidget(self.lst_folders, 1)

        row = QHBoxLayout()
        b_add = QPushButton(tr("add_folder"))
        b_remove = QPushButton(tr("remove_selected"))
        for b in (b_add, b_remove):
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(_BTN_QSS)
            row.addWidget(b)
        row.addStretch(1)
        v.addLayout(row)
        b_add.clicked.connect(self._add_library_folder)
        b_remove.clicked.connect(lambda: self._remove_selected(self.lst_folders))
        self.lst_folders.itemSelectionChanged.connect(
            lambda: b_remove.setEnabled(self._has_removable_selection(self.lst_folders))
        )
        b_remove.setEnabled(False)
        return w

    def _add_library_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, tr("choose_library_root"))
        if not folder:
            return
        if self._list_contains(self.lst_folders, folder):
            return
        self.lst_folders.addItem(_path_item(folder))

    def _build_playlists_tab(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setSpacing(8)

        hint = QLabel(tr("playlist_sources_hint"))
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #888;")
        v.addWidget(hint)

        self.lst_playlist_locs = QListWidget()
        self.lst_playlist_locs.viewport().installEventFilter(self._left_only_filter)
        self._refresh_default_playlists()
        for loc in self._config.get("playlist_locations", []) or []:
            if loc:
                for path in m3u.list_files(loc):
                    self._add_playlist_location_item(path)
        v.addWidget(self.lst_playlist_locs, 1)

        row = QHBoxLayout()
        b_add_file = QPushButton(tr("add_playlist_file"))
        b_remove = QPushButton(tr("remove_selected"))
        for b in (b_add_file, b_remove):
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(_BTN_QSS)
            row.addWidget(b)
        row.addStretch(1)
        v.addLayout(row)
        b_add_file.clicked.connect(self._add_playlist_file)
        b_remove.clicked.connect(lambda: self._remove_selected(self.lst_playlist_locs))
        self.lst_playlist_locs.itemSelectionChanged.connect(
            lambda: b_remove.setEnabled(self._has_removable_selection(self.lst_playlist_locs))
        )
        b_remove.setEnabled(False)

        self._playlist_watcher = QFileSystemWatcher(self)
        directory = default_playlists_dir()
        if os.path.isdir(directory):
            self._playlist_watcher.addPath(directory)
        self._playlist_watcher.directoryChanged.connect(self._refresh_default_playlists)

        return w

    def _refresh_default_playlists(self) -> None:
        for index in range(self.lst_playlist_locs.count() - 1, -1, -1):
            if self.lst_playlist_locs.item(index).data(_ROLE_DEFAULT):
                self.lst_playlist_locs.takeItem(index)
        for index, path in enumerate(m3u.list_files(default_playlists_dir())):
            self.lst_playlist_locs.insertItem(
                index, _path_item(path, default=True, show_default=False)
            )

    def _add_playlist_location_item(self, loc: str) -> None:
        if not loc or not os.path.isfile(loc) or not loc.lower().endswith((".m3u", ".m3u8")):
            return
        ap = os.path.abspath(loc)
        if self._list_contains(self.lst_playlist_locs, ap):
            return
        if os.path.normcase(os.path.dirname(ap)) == os.path.normcase(os.path.abspath(default_playlists_dir())):
            self._refresh_default_playlists()
        else:
            self.lst_playlist_locs.addItem(_path_item(ap))

    def _add_playlist_file(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self, tr("choose_playlist_file"), "", tr("m3u_playlist_filter")
        )
        for path in paths:
            self._add_playlist_location_item(path)

    def _build_playback_tab(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setSpacing(10)

        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)

        self.slider_vol = QSlider(Qt.Orientation.Horizontal)
        self.slider_vol.installEventFilter(self._left_only_filter)
        self.slider_vol.setRange(0, 100)
        self.slider_vol.setValue(int(self._config.get("volume", DEFAULT_VOLUME)))
        self.lbl_vol = QLabel(f"{self.slider_vol.value()}%")
        self.slider_vol.valueChanged.connect(
            lambda val: self.lbl_vol.setText(f"{val}%")
        )
        self.slider_vol.valueChanged.connect(self.volume_changed.emit)
        wrap = QWidget()
        h = QHBoxLayout(wrap)
        h.setContentsMargins(0, 0, 0, 0)
        h.addWidget(self.slider_vol, 1)
        h.addWidget(self.lbl_vol)
        form.addRow(tr("volume"), wrap)

        self.chk_resume = QCheckBox(tr("auto_resume"))
        self.chk_resume.setChecked(bool(self._config.get("auto_resume")))
        form.addRow(self.chk_resume)

        self.chk_album_continuation = QCheckBox(tr("album_continuation"))
        self.chk_album_continuation.setChecked(
            bool(self._config.get("album_continuation"))
        )
        self.chk_album_continuation.setToolTip(tr("album_continuation_hint"))
        form.addRow(self.chk_album_continuation)

        v.addLayout(form)

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("color: #333;")
        v.addWidget(line)

        hdr = QHBoxLayout()
        lbl_excluded = QLabel(tr("shuffle_excluded_tracks"))
        lbl_excluded.setStyleSheet("font-weight: bold;")
        hdr.addWidget(lbl_excluded)
        hdr.addStretch(1)
        v.addLayout(hdr)

        self._excluded_items: List[Dict[str, Any]] = self._config.shuffle_excluded_items()
        self.lst_shuffle_excluded = cover_list(uniform_sizes=False)
        self.lst_shuffle_excluded.setFrameShape(QFrame.Shape.NoFrame)
        self.lst_shuffle_excluded.setStyleSheet(
            "QListWidget { background: #000000; border: none; border-radius: 0; "
            "padding: 4px 1px; }"
        )
        self.lst_shuffle_excluded.setSelectionMode(
            QListWidget.SelectionMode.ExtendedSelection
        )
        self.lst_shuffle_excluded.setMinimumHeight(140)
        self._rebuild_excluded_list()
        v.addWidget(self.lst_shuffle_excluded, 1)

        row = QHBoxLayout()
        self.btn_exempt = QPushButton(tr("exempt"))
        self.btn_exempt_all = QPushButton(tr("exempt_all"))
        for b in (self.btn_exempt, self.btn_exempt_all):
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(_BTN_QSS)
            row.addWidget(b)
        row.addStretch(1)
        v.addLayout(row)

        self.btn_exempt.clicked.connect(self._exempt_selected)
        self.btn_exempt_all.clicked.connect(self._exempt_all)
        self.lst_shuffle_excluded.itemSelectionChanged.connect(
            self._update_excluded_controls
        )
        sc = QShortcut(QKeySequence("Delete"), self.lst_shuffle_excluded)
        sc.activated.connect(self._exempt_selected)
        self._update_excluded_controls()

        return w

    def _rebuild_excluded_list(self) -> None:
        artist_rows, album_rows, song_rows = self._group_excluded_items()
        with suspended_updates(self.lst_shuffle_excluded):
            self.lst_shuffle_excluded.clear()
            if artist_rows:
                self._add_excluded_header(tr("artist_header", n=len(artist_rows)))
                for entry_idx, artist, album_count, tracks in artist_rows:
                    item = QListWidgetItem(artist)
                    item.setData(Qt.ItemDataRole.UserRole, artist)
                    item.setData(_ROLE_EXCLUDED_KIND, "artist")
                    item.setData(_ROLE_EXCLUDED_ITEM_ID, entry_idx)
                    item.setData(
                        ROLE_THUMB_PATH,
                        thumb_path_for(tracks[0].path) if tracks else "",
                    )
                    item.setData(
                        ROLE_SUBTITLE,
                        tr("album_track_count", albums=album_count, tracks=len(tracks)),
                    )
                    self.lst_shuffle_excluded.addItem(item)
            if album_rows:
                self._add_excluded_header(tr("album_header", n=len(album_rows)))
                for entry_idx, album, artist, tracks in album_rows:
                    item = QListWidgetItem(album)
                    item.setData(Qt.ItemDataRole.UserRole, album)
                    item.setData(_ROLE_EXCLUDED_KIND, "album")
                    item.setData(_ROLE_EXCLUDED_ITEM_ID, entry_idx)
                    item.setData(
                        ROLE_THUMB_PATH,
                        thumb_path_for(tracks[0].path) if tracks else "",
                    )
                    item.setData(
                        ROLE_SUBTITLE,
                        tr("artist_track_count", artist=artist, tracks=len(tracks)),
                    )
                    item.setData(ROLE_IS_HR, all(t.is_high_res() for t in tracks))
                    self.lst_shuffle_excluded.addItem(item)
            if song_rows:
                self._add_excluded_header(tr("song_header", n=len(song_rows)))
                for entry_idx, track, path in song_rows:
                    item = track_item(track, path)
                    item.setData(
                        ROLE_SUBTITLE,
                        f"{track.artist or ''} - {track.album or ''}".strip(" -"),
                    )
                    item.setData(_ROLE_EXCLUDED_KIND, "song")
                    item.setData(_ROLE_EXCLUDED_ITEM_ID, entry_idx)
                    item.setToolTip(path)
                    self.lst_shuffle_excluded.addItem(item)

    def _add_excluded_header(self, text: str) -> None:
        item = QListWidgetItem(text)
        item.setFlags(Qt.ItemFlag.NoItemFlags)
        item.setData(ROLE_SECTION_HEADER, True)
        self.lst_shuffle_excluded.addItem(item)

    def _group_excluded_items(self):
        unknown_artist = tr("unknown_artist")
        unknown_album = tr("unknown_album")
        artist_rows = []
        album_rows = []
        song_rows = []

        for idx, entry in enumerate(self._excluded_items):
            kind = entry.get("kind")
            paths = list(entry.get("paths") or ())
            if not paths:
                continue
            if kind == "artist":
                artist = str(entry.get("artist") or "").strip() or unknown_artist
                tracks = sorted(
                    (self._track_for_path(p) for p in paths),
                    key=lambda t: (t.album or "", *album_track_sort_key(t)),
                )
                album_count = len(
                    {
                        (t.album or unknown_album).strip() or unknown_album
                        for t in tracks
                    }
                )
                artist_rows.append((idx, artist, album_count, tracks))
            elif kind == "album":
                album = str(entry.get("album") or "").strip() or unknown_album
                tracks = sorted(
                    (self._track_for_path(p) for p in paths),
                    key=album_track_sort_key,
                )
                artist = (
                    str(entry.get("artist") or "").strip()
                    or ((tracks[0].artist or "").strip() if tracks else "")
                    or unknown_artist
                )
                album_rows.append((idx, album, artist, tracks))
            else:
                path = str(entry.get("path") or paths[0])
                song_rows.append((idx, self._track_for_path(path), path))

        artist_rows.sort(key=lambda row: row[1].lower())
        album_rows.sort(key=lambda row: (row[1].lower(), row[2].lower()))
        song_rows.sort(key=lambda row: _excluded_song_sort_key(row[1]))
        return artist_rows, album_rows, song_rows

    def _track_for_path(self, path: str) -> TrackMetadata:
        if self._library is not None:
            found = self._library.find_by_path(path)
            if found is not None:
                return found
        if os.path.isfile(path):
            try:
                return read_metadata(path, with_cover=False)
            except Exception:
                pass
        return TrackMetadata(path=path, title=os.path.basename(path) or path)

    def _exempt_selected(self) -> None:
        remove_ids = {
            item.data(_ROLE_EXCLUDED_ITEM_ID)
            for item in self.lst_shuffle_excluded.selectedItems()
            if isinstance(item.data(_ROLE_EXCLUDED_ITEM_ID), int)
        }
        if not remove_ids:
            return
        self._excluded_items = [
            entry
            for idx, entry in enumerate(self._excluded_items)
            if idx not in remove_ids
        ]
        self._rebuild_excluded_list()
        self._update_excluded_controls()

    def _exempt_all(self) -> None:
        self._excluded_items.clear()
        self._rebuild_excluded_list()
        self._update_excluded_controls()

    def _update_excluded_controls(self) -> None:
        self.btn_exempt.setEnabled(bool(self.lst_shuffle_excluded.selectedItems()))
        self.btn_exempt_all.setEnabled(bool(self._excluded_items))

    def _build_general_tab(self) -> QWidget:
        w = QWidget()
        v = QVBoxLayout(w)
        v.setSpacing(10)

        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)

        self.combo_language = QComboBox()
        self.combo_language.view().viewport().installEventFilter(self._left_only_filter)
        self.combo_language.addItem(tr("language_en"), "en")
        self.combo_language.addItem(tr("language_zh"), "zh")
        current_lang = str(self._config.get("language", "en"))
        idx = self.combo_language.findData(current_lang)
        self.combo_language.setCurrentIndex(idx if idx >= 0 else 0)
        form.addRow(tr("language"), self.combo_language)

        v.addLayout(form)
        v.addStretch(1)

        self.lbl_about = QLabel(tr("about"))
        self.lbl_about.setObjectName("settingsAbout")
        self.lbl_about.setWordWrap(True)
        v.addWidget(self.lbl_about)

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("color: #333;")
        v.addWidget(line)

        btn_reset = QPushButton(tr("factory_reset"))
        btn_reset.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_reset.setStyleSheet(
            "QPushButton{background:#1a0505; border:1px solid #5a1a1a;"
            "padding:5px 12px; border-radius:4px; color:#FF6B6B;}"
            "QPushButton:hover{background:#2a0808; border-color:#E63946; color:#FFF;}"
        )
        btn_reset.clicked.connect(self._on_factory_reset)
        v.addWidget(btn_reset)

        return w

    def _on_factory_reset(self) -> None:
        reply = QMessageBox.question(
            self,
            tr("factory_reset_title"),
            tr("factory_reset_confirm"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        for path in (LIBRARY_CACHE_PATH, QUEUE_CACHE_PATH, QUEUE_ORIGINAL_CACHE_PATH):
            try:
                if os.path.isfile(path):
                    os.remove(path)
            except Exception:
                pass

        try:
            if os.path.isdir(THUMB_DIR):
                import shutil

                shutil.rmtree(THUMB_DIR, ignore_errors=True)
        except Exception:
            pass

        for key, value in DEFAULT_CONFIG.items():
            self._config.set(key, list(value) if isinstance(value, list) else value)
        self._config.save()

        self._config.mark_factory_reset()
        QApplication.instance().quit()

    @staticmethod
    def _list_contains(lst: QListWidget, value: str) -> bool:
        target = os.path.normcase(os.path.abspath(value))
        for i in range(lst.count()):
            it = lst.item(i)
            existing = it.data(Qt.ItemDataRole.UserRole)
            if existing and os.path.normcase(os.path.abspath(existing)) == target:
                return True
        return False

    @staticmethod
    def _remove_selected(lst: QListWidget) -> None:
        for it in lst.selectedItems():
            if not it.data(_ROLE_DEFAULT):
                lst.takeItem(lst.row(it))

    @staticmethod
    def _has_removable_selection(lst: QListWidget) -> bool:
        return any(not it.data(_ROLE_DEFAULT) for it in lst.selectedItems())

    def collected_library_folders(self) -> List[str]:
        return [
            self.lst_folders.item(i).data(Qt.ItemDataRole.UserRole)
            for i in range(self.lst_folders.count())
            if not self.lst_folders.item(i).data(_ROLE_DEFAULT)
        ]

    def collected_playlist_locations(self) -> List[str]:
        return [
            self.lst_playlist_locs.item(i).data(Qt.ItemDataRole.UserRole)
            for i in range(self.lst_playlist_locs.count())
            if not self.lst_playlist_locs.item(i).data(_ROLE_DEFAULT)
        ]

    def collected_shuffle_excluded_paths(self) -> List[str]:
        result: List[str] = []
        seen: set[str] = set()
        for entry in self._excluded_items:
            for path in entry.get("paths") or ():
                key = normalize_track_path(path)
                if key and key not in seen:
                    seen.add(key)
                    result.append(path)
        return result

    def apply_to_config(self) -> None:
        self._config.set("library_folders", self.collected_library_folders())
        self._config.set("playlist_locations", self.collected_playlist_locations())
        self._config.set("volume", self.slider_vol.value())
        self._config.set("auto_resume", self.chk_resume.isChecked())
        self._config.set("album_continuation", self.chk_album_continuation.isChecked())
        self._config.set_shuffle_excluded_items(self._excluded_items)
        self._config.set("language", self.combo_language.currentData() or "en")
        set_language(str(self._config.get("language", "en")))
        self._config.save()
