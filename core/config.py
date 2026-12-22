"""Application paths and persistent settings."""

from __future__ import annotations

import json
import os
import sys
from typing import Any, Dict, Iterable, List

from core import m3u


def program_root() -> str:
    """Return the project root directory."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def default_library_dir() -> str:
    """Return the bundled library folder."""
    return os.path.join(program_root(), "library")


def default_playlists_dir() -> str:
    """Return the default playlist folder."""
    return os.path.join(program_root(), "playlists")


def _config_dir() -> str:
    if sys.platform == "win32":
        base = os.environ.get("APPDATA", os.path.expanduser("~"))
    elif sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Application Support")
    else:
        base = os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config"))
    path = os.path.join(base, "MusicPlayer")
    os.makedirs(path, exist_ok=True)
    return path


CONFIG_DIR = _config_dir()
CONFIG_PATH = os.path.join(CONFIG_DIR, "settings.json")
LIBRARY_CACHE_PATH = os.path.join(CONFIG_DIR, "library_cache.json")
QUEUE_CACHE_PATH = os.path.join(CONFIG_DIR, "queue.m3u8")
QUEUE_ORIGINAL_CACHE_PATH = os.path.join(CONFIG_DIR, "queue_original.m3u8")


DEFAULT_VOLUME = 100

DEFAULT_CONFIG: Dict[str, Any] = {
    "volume": DEFAULT_VOLUME,
    "shuffled": False,
    "repeat": "none",
    "last_position_ms": 0,
    "last_track_path": "",
    "auto_resume": False,
    "album_continuation": True,
    "language": "en",
    "library_folders": [],
    "playlist_locations": [],
    "shuffle_excluded_paths": [],
    "shuffle_excluded_items": [],
}


def normalize_track_path(path: str) -> str:
    """Return a normalized comparison key for a track path."""
    return os.path.normcase(os.path.normpath(path)) if path else ""


def _dedupe_paths(paths: Iterable[str]) -> List[str]:
    result: List[str] = []
    seen: set[str] = set()
    for path in paths:
        if not isinstance(path, str) or not path:
            continue
        key = normalize_track_path(path)
        if not key or key in seen:
            continue
        seen.add(key)
        result.append(path)
    return result


def _normalize_excluded_entry(entry: Any) -> Dict[str, Any] | None:
    if not isinstance(entry, dict):
        return None
    kind = entry.get("kind")
    if kind == "artist":
        artist = str(entry.get("artist") or "").strip()
        paths = _dedupe_paths(entry.get("paths") or ())
        if not artist or not paths:
            return None
        return {"kind": "artist", "artist": artist, "paths": paths}
    if kind == "album":
        album = str(entry.get("album") or "").strip()
        artist = str(entry.get("artist") or "").strip()
        paths = _dedupe_paths(entry.get("paths") or ())
        if not album or not paths:
            return None
        return {"kind": "album", "album": album, "artist": artist, "paths": paths}
    if kind == "song":
        raw_path = entry.get("path")
        paths = _dedupe_paths([raw_path] if isinstance(raw_path, str) and raw_path else (entry.get("paths") or ()))
        if not paths:
            return None
        return {"kind": "song", "path": paths[0], "paths": [paths[0]]}
    return None


def _collapse_excluded_items(items: Iterable[Any]) -> List[Dict[str, Any]]:
    artists: List[Dict[str, Any]] = []
    artist_idx: Dict[str, int] = {}
    albums: List[Dict[str, Any]] = []
    album_idx: Dict[tuple[str, str], int] = {}
    songs: List[Dict[str, Any]] = []

    for raw in items:
        entry = _normalize_excluded_entry(raw)
        if entry is None:
            continue
        kind = entry["kind"]
        if kind == "artist":
            key = entry["artist"].lower()
            if key in artist_idx:
                merged = _dedupe_paths(artists[artist_idx[key]]["paths"] + entry["paths"])
                artists[artist_idx[key]] = {
                    "kind": "artist",
                    "artist": entry["artist"],
                    "paths": merged,
                }
            else:
                artist_idx[key] = len(artists)
                artists.append(entry)
        elif kind == "album":
            key = (entry["album"].lower(), entry["artist"].lower())
            if key in album_idx:
                merged = _dedupe_paths(albums[album_idx[key]]["paths"] + entry["paths"])
                albums[album_idx[key]] = {
                    "kind": "album",
                    "album": entry["album"],
                    "artist": entry["artist"],
                    "paths": merged,
                }
            else:
                album_idx[key] = len(albums)
                albums.append(entry)
        elif kind == "song":
            songs.append(entry)

    covered_keys: set[str] = set()
    result: List[Dict[str, Any]] = []

    for entry in artists:
        result.append(entry)
        covered_keys.update(normalize_track_path(p) for p in entry["paths"])

    for entry in albums:
        entry_keys = {normalize_track_path(p) for p in entry["paths"]}
        if entry_keys and entry_keys.issubset(covered_keys):
            continue
        result.append(entry)
        covered_keys.update(entry_keys)

    for entry in songs:
        key = normalize_track_path(entry["path"])
        if not key or key in covered_keys:
            continue
        result.append(entry)
        covered_keys.add(key)

    return result


_MISSING = object()


class Config:
    def __init__(self) -> None:
        self._data: Dict[str, Any] = {
            k: list(v) if isinstance(v, list) else v
            for k, v in DEFAULT_CONFIG.items()
        }
        self._factory_reset_pending: bool = False
        self.load()

    def load(self) -> None:
        if os.path.isfile(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)
                # Migrate the old combined mode once; persist only separate states.
                old_mode = data.pop("play_mode", None)
                if old_mode is not None:
                    data.setdefault("shuffled", old_mode == "shuffle")
                    data.setdefault("repeat", {
                        "repeat_all": "all", "repeat_one": "one",
                    }.get(old_mode, "none"))
                self._data.update(data)
            except Exception:
                pass

    def save(self) -> None:
        try:
            tmp = CONFIG_PATH + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self._data, f, ensure_ascii=False, indent=2)
            os.replace(tmp, CONFIG_PATH)
        except Exception:
            pass

    def get(self, key: str, default: Any = _MISSING) -> Any:
        if key in self._data:
            return self._data[key]
        if default is not _MISSING:
            return default
        return DEFAULT_CONFIG.get(key)

    def set(self, key: str, value: Any) -> None:
        self._data[key] = value

    def mark_factory_reset(self) -> None:
        self._factory_reset_pending = True

    @property
    def factory_reset_pending(self) -> bool:
        return self._factory_reset_pending

    def library_folders_effective(self) -> List[str]:
        """Return active library folders."""
        result: List[str] = []
        d = default_library_dir()
        if os.path.isdir(d):
            result.append(os.path.abspath(d))
        for f in self.get("library_folders", []) or []:
            if not f:
                continue
            ap = os.path.abspath(f)
            if os.path.isdir(ap) and ap not in result:
                result.append(ap)
        return result

    def playlist_locations_effective(self) -> List[str]:
        """Return external playlist files, expanding legacy folder sources."""
        result: List[str] = []
        seen: set[str] = set()
        default_abs = os.path.normcase(os.path.abspath(default_playlists_dir()))
        for loc in self.get("playlist_locations", []) or []:
            if not loc:
                continue
            for path in m3u.list_files(loc):
                key = os.path.normcase(path)
                if os.path.normcase(os.path.dirname(path)) == default_abs or key in seen:
                    continue
                seen.add(key)
                result.append(path)
        return result

    def shuffle_excluded_paths(self) -> List[str]:
        """Return deduplicated track paths excluded from shuffle."""
        return _dedupe_paths(self.get("shuffle_excluded_paths", []) or [])

    def shuffle_excluded_items(self) -> List[Dict[str, Any]]:
        """Return explicit artist/album/song exclusion entries synced with excluded paths."""
        active_paths = self.shuffle_excluded_paths()
        active_keys = {normalize_track_path(p) for p in active_paths}
        if not active_keys:
            return []

        raw_items = self.get("shuffle_excluded_items", []) or []
        kept: List[Dict[str, Any]] = []
        for raw in raw_items:
            entry = _normalize_excluded_entry(raw)
            if entry is None:
                continue
            entry_keys = [normalize_track_path(p) for p in entry["paths"]]
            if entry_keys and all(k in active_keys for k in entry_keys):
                kept.append(entry)

        collapsed = _collapse_excluded_items(kept)
        covered = {
            normalize_track_path(p)
            for entry in collapsed
            for p in entry["paths"]
        }
        for path in active_paths:
            key = normalize_track_path(path)
            if key and key not in covered:
                collapsed.append({"kind": "song", "path": path, "paths": [path]})
                covered.add(key)
        return [
            {**entry, "paths": list(entry["paths"])}
            for entry in collapsed
        ]

    def set_shuffle_excluded_items(self, items: Iterable[Dict[str, Any]]) -> None:
        """Persist explicit exclusion entries and their flattened track paths."""
        collapsed = _collapse_excluded_items(items)
        paths = _dedupe_paths(p for entry in collapsed for p in entry["paths"])
        self.set("shuffle_excluded_items", collapsed)
        self.set("shuffle_excluded_paths", paths)

    def set_shuffle_excluded_paths(self, paths: Iterable[str]) -> None:
        """Persist deduplicated track paths excluded from shuffle."""
        deduped = _dedupe_paths(paths)
        self.set("shuffle_excluded_paths", deduped)
        self.set("shuffle_excluded_items", self.shuffle_excluded_items())

    def add_shuffle_excluded_entries(self, entries: Iterable[Dict[str, Any]]) -> None:
        """Add explicit artist/album/song entries, collapsing narrower covered entries."""
        current = self.shuffle_excluded_items()
        additions = [
            entry
            for raw in entries
            if (entry := _normalize_excluded_entry(raw)) is not None
        ]
        if not additions:
            return
        self.set_shuffle_excluded_items(current + additions)

    def remove_shuffle_excluded_paths(self, paths: Iterable[str]) -> None:
        """Remove paths from exclusions, demoting partially remaining groups to songs."""
        remove_keys = {normalize_track_path(p) for p in paths if isinstance(p, str) and p}
        if not remove_keys:
            return
        updated: List[Dict[str, Any]] = []
        for entry in self.shuffle_excluded_items():
            remaining = [
                p for p in entry["paths"] if normalize_track_path(p) not in remove_keys
            ]
            if len(remaining) == len(entry["paths"]):
                updated.append(entry)
            else:
                for path in remaining:
                    updated.append({"kind": "song", "path": path, "paths": [path]})
        self.set_shuffle_excluded_items(updated)
