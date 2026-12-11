"""In-memory playback queue and playback modes."""

from __future__ import annotations

import random
from collections import defaultdict, deque
from copy import copy
from enum import Enum
from typing import Iterable, List, Optional, Tuple

from PyQt6.QtCore import QObject, pyqtSignal

from core.config import normalize_track_path
from core.metadata import TrackMetadata


class RepeatMode(Enum):
    NONE = "none"
    ALL = "all"
    ONE = "one"


class Playlist(QObject):
    """In-memory playback queue."""

    changed = pyqtSignal()
    current_changed = pyqtSignal(int)
    shuffled_changed = pyqtSignal(bool)
    repeat_changed = pyqtSignal(RepeatMode)

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self._tracks: List[TrackMetadata] = []
        self._current_index: int = -1
        self._shuffled: bool = False
        self._repeat: RepeatMode = RepeatMode.NONE
        self._original_order: Optional[List[TrackMetadata]] = None
        self._shuffle_excluded_keys: set[str] = set()
        self._shuffle_hidden_ids: set[int] = set()

    def set_shuffle_excluded_paths(self, paths: Iterable[str]) -> None:
        """Update the set of track paths excluded from shuffle playback."""
        self._shuffle_excluded_keys = {
            normalize_track_path(path) for path in paths if path
        }

    def is_shuffle_excluded(self, path: str) -> bool:
        return bool(path) and normalize_track_path(path) in self._shuffle_excluded_keys

    def _is_track_shuffle_excluded(self, track: TrackMetadata) -> bool:
        return self.is_shuffle_excluded(track.path)

    def replace_with_tracks(
        self, tracks: List[TrackMetadata], start_index: int = -1
    ) -> int:
        """Replace the queue with parsed tracks."""
        self._tracks = [copy(track) for track in tracks]
        if 0 <= start_index < len(self._tracks):
            self._current_index = start_index
        else:
            self._current_index = -1

        self._original_order = None
        self._shuffle_hidden_ids.clear()
        if self._shuffled and self._tracks:
            self._enter_shuffle()
        else:
            self.changed.emit()

        return max(0, self._current_index)

    def restore_with_tracks(
        self,
        tracks: List[TrackMetadata],
        original_tracks: Optional[List[TrackMetadata]] = None,
        *,
        skip_before: int = 0,
    ) -> None:
        """Restore a queue snapshot, optionally omitting past occurrences."""
        self._tracks = [copy(track) for track in tracks]
        self._original_order = None
        self._shuffle_hidden_ids.clear()
        if original_tracks:
            occurrences = defaultdict(deque)
            for track in self._tracks:
                occurrences[track.path].append(track)
            self._original_order = []
            for track in original_tracks:
                if occurrences[track.path]:
                    self._original_order.append(occurrences[track.path].popleft())
                elif self._is_track_shuffle_excluded(track):
                    hidden = copy(track)
                    self._original_order.append(hidden)
                    self._shuffle_hidden_ids.add(id(hidden))
        if skip_before > 0:
            self._tracks = self._tracks[skip_before:]
            if self._original_order is not None:
                remaining_ids = {id(track) for track in self._tracks} | self._shuffle_hidden_ids
                self._original_order = [
                    track for track in self._original_order if id(track) in remaining_ids
                ]
        self._current_index = -1
        self.changed.emit()

    def append_tracks(self, tracks: List[TrackMetadata]) -> int:
        """Append playback occurrences, including songs already in the queue."""
        return self._insert_tracks(tracks, len(self._tracks))

    def insert_next(self, tracks: List[TrackMetadata]) -> int:
        """Play these tracks after the current song, preserving selection order."""
        return self._insert_tracks(tracks, self._current_index + 1, play_next=True)

    def _insert_tracks(
        self, tracks: List[TrackMetadata], index: int, *, play_next: bool = False
    ) -> int:
        # Each occurrence needs its own identity for shuffle and removal.
        additions = [copy(track) for track in tracks]
        if not additions:
            return 0
        if self._original_order is not None:
            if not play_next:
                original_index = len(self._original_order)
            else:
                original_index = next(
                    (i + 1 for i, track in enumerate(self._original_order)
                     if track is self.current), 0
                )
            self._original_order[original_index:original_index] = additions
        self._tracks[index:index] = additions
        self.changed.emit()
        return len(additions)

    def remove(self, index: int) -> None:
        if 0 <= index < len(self._tracks):
            removed = self._tracks.pop(index)
            self._shuffle_hidden_ids.discard(id(removed))
            if self._original_order is not None:
                self._original_order = [t for t in self._original_order if t is not removed]
            if index == self._current_index:
                self._current_index = -1
            elif index < self._current_index:
                self._current_index -= 1
            self.changed.emit()

    def remove_for_shuffle_exclusion(
        self, paths: Iterable[str]
    ) -> Tuple[bool, bool, Optional[int]]:
        """Hide excluded tracks from the active shuffled queue, preserving original order.

        Returns (removed_any, was_current_removed, next_index).
        """
        target_keys = {normalize_track_path(path) for path in paths if path}
        if not target_keys or not self._tracks:
            return False, False, None

        remove_indices = {
            i
            for i, track in enumerate(self._tracks)
            if normalize_track_path(track.path) in target_keys
        }
        if not remove_indices:
            return False, False, None

        old_current = self._current_index
        was_current_removed = old_current in remove_indices
        removed_before = sum(1 for i in remove_indices if i < old_current)

        for i in remove_indices:
            self._shuffle_hidden_ids.add(id(self._tracks[i]))

        self._tracks = [
            track for i, track in enumerate(self._tracks) if i not in remove_indices
        ]

        next_idx: Optional[int] = None
        if not self._tracks:
            self._current_index = -1
        elif was_current_removed:
            self._current_index = -1
            candidate = old_current - removed_before
            next_idx = candidate if candidate < len(self._tracks) else 0
        elif old_current >= 0:
            self._current_index = old_current - removed_before

        self.changed.emit()
        return True, was_current_removed, next_idx

    def clear(self) -> None:
        self._tracks.clear()
        self._current_index = -1
        self._original_order = None
        self._shuffle_hidden_ids.clear()
        self.changed.emit()

    def __len__(self) -> int:
        return len(self._tracks)

    def __iter__(self):
        return iter(self._tracks)

    def get(self, index: int) -> Optional[TrackMetadata]:
        if 0 <= index < len(self._tracks):
            return self._tracks[index]
        return None

    @property
    def tracks(self) -> List[TrackMetadata]:
        return self._tracks

    @property
    def paths(self) -> List[str]:
        return [t.path for t in self._tracks]

    @property
    def original_paths(self) -> Optional[List[str]]:
        if self._original_order is not None:
            return [t.path for t in self._original_order]
        return None

    @property
    def current_index(self) -> int:
        return self._current_index

    @property
    def current(self) -> Optional[TrackMetadata]:
        return self.get(self._current_index)

    def set_current(self, index: int) -> None:
        if 0 <= index < len(self._tracks):
            self._current_index = index
            self.current_changed.emit(index)

    def find_index_by_path(self, path: str) -> int:
        for i, t in enumerate(self._tracks):
            if t.path == path:
                return i
        return -1

    def next_index(self, auto: bool = False) -> Optional[int]:
        n = len(self._tracks)
        if n == 0:
            return None
        if auto and self._repeat == RepeatMode.ONE:
            return self._current_index if self._current_index >= 0 else 0
        nxt = self._current_index + 1
        if nxt >= n:
            if self._repeat == RepeatMode.ALL:
                return 0
            return None if auto else 0
        return nxt

    def prev_index(self) -> Optional[int]:
        n = len(self._tracks)
        if n == 0:
            return None
        prv = self._current_index - 1
        if prv < 0:
            if self._repeat == RepeatMode.ALL:
                return n - 1
            return 0
        return prv

    @property
    def shuffled(self) -> bool:
        return self._shuffled

    @property
    def repeat(self) -> RepeatMode:
        return self._repeat

    def set_shuffled(self, shuffled: bool) -> None:
        if shuffled == self._shuffled:
            return
        self._shuffled = shuffled
        if shuffled:
            self._enter_shuffle()
        else:
            self._exit_shuffle()
        self.shuffled_changed.emit(shuffled)

    def set_repeat(self, repeat: RepeatMode) -> None:
        if repeat == self._repeat:
            return
        self._repeat = repeat
        self.repeat_changed.emit(repeat)

    def _enter_shuffle(self) -> None:
        if not self._tracks:
            return
        self._original_order = list(self._tracks)
        self._shuffle_hidden_ids.clear()
        cur = self.current
        rest: List[TrackMetadata] = []
        for i, track in enumerate(self._tracks):
            if i == self._current_index:
                continue
            if self._is_track_shuffle_excluded(track):
                self._shuffle_hidden_ids.add(id(track))
            else:
                rest.append(track)
        random.shuffle(rest)
        if cur is not None:
            self._tracks = [cur] + rest
            self._current_index = 0
        else:
            self._tracks = rest
            self._current_index = -1
        self.changed.emit()

    def _exit_shuffle(self) -> None:
        if not self._original_order:
            self._shuffle_hidden_ids.clear()
            return
        cur = self.current
        keep_ids = {id(t) for t in self._tracks} | self._shuffle_hidden_ids
        original_ids = {id(t) for t in self._original_order}
        rebuilt = [t for t in self._original_order if id(t) in keep_ids]
        rebuilt += [t for t in self._tracks if id(t) not in original_ids]
        self._tracks = rebuilt
        self._original_order = None
        self._shuffle_hidden_ids.clear()
        if cur is not None:
            try:
                self._current_index = next(
                    i for i, track in enumerate(self._tracks) if track is cur
                )
            except StopIteration:
                self._current_index = -1
        else:
            self._current_index = -1
        self.changed.emit()
