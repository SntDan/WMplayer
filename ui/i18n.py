from __future__ import annotations

from typing import Any, Optional

from PyQt6.QtCore import QCoreApplication, QTranslator

_LANG = "en"
_QT_TRANSLATOR: Optional[QTranslator] = None

_QT_ZH_STRINGS = {
    "OK": "确定",
    "&OK": "确定",
    "Cancel": "取消",
    "&Cancel": "取消",
    "Yes": "是",
    "&Yes": "是",
    "No": "否",
    "&No": "否",
    "Close": "关闭",
    "&Close": "关闭",
    "Apply": "应用",
    "&Apply": "应用",
    "Reset": "重置",
    "&Reset": "重置",
    "Save": "保存",
    "&Save": "保存",
    "Open": "打开",
    "&Open": "打开",
    "Restore Defaults": "恢复默认",
    "&Undo": "撤销",
    "&Redo": "重做",
    "Cu&t": "剪切",
    "&Copy": "复制",
    "&Paste": "粘贴",
    "Delete": "删除",
    "Select All": "全选",
}


class _QtZhTranslator(QTranslator):
    def isEmpty(self) -> bool:  # noqa: N802
        return False

    def translate(
        self,
        context: Optional[str],
        sourceText: Optional[str],  # noqa: N803
        disambiguation: Optional[str] = None,
        n: int = -1,
    ) -> str:
        if not sourceText:
            return ""
        return _QT_ZH_STRINGS.get(sourceText, "")


_STRINGS = {
    "en": {
        "language": "Language",
        "language_en": "English",
        "language_zh": "Chinese",
        "library": "Library",
        "artists": "Artists",
        "albums": "Albums",
        "queue": "Queue",
        "lyrics": "Lyrics",
        "playlists": "Playlists",
        "playback": "Playback",
        "general": "General",
        "settings": "Settings",
        "search_library": "Search artists / albums / songs",
        "search_queue": "Search queue",
        "search_artists": "Search artists...",
        "search_albums": "Search albums...",
        "scan_library": "Scan Library",
        "save_as_playlist": "Save as Playlist",
        "clear": "Clear",
        "play": "Play",
        "play_now": "Play Now",
        "play_next": "Play Next",
        "play_last": "Play Last",
        "add_to_playlist": "Add to Playlist...",
        "open_artist": "Open Artist",
        "open_album": "Open Album",
        "load_and_play": "Load and Play",
        "rename": "Rename...",
        "delete": "Delete",
        "new_name": "New name:",
        "delete_playlist": "Delete Playlist",
        "delete_playlist_confirm": 'Delete playlist "{name}"?\n(Original music files will not be deleted)',
        "playlist_name": "Playlist name:",
        "remove_from_queue": "Remove from Queue",
        "exclude_from_shuffle": "Exclude from Shuffle",
        "shuffle_excluded_tracks": "Excluded from Shuffle",
        "exempt": "Exempt",
        "exempt_all": "Exempt All",
        "tracks_count": "{n} songs",
        "albums_count": "{n} albums",
        "artists_count": "{n} artists",
        "playlists_count": "{n} playlists",
        "artist_header": "Artists ({n})",
        "album_header": "Albums ({n})",
        "song_header": "Songs ({n})",
        "album_track_count": "{albums} albums · {tracks} songs",
        "artist_track_count": "{artist} · {tracks} songs",
        "unknown_artist": "Unknown Artist",
        "unknown_album": "Unknown Album",
        "song_placeholder": "Song",
        "artist_placeholder": "Artist",
        "album_placeholder": "Album",
        "no_cover": "No Cover",
        "scanning": "Scanning...",
        "scan_progress": "Scanning {done}/{total}",
        "default_path": "{path} (Default)",
        "library_sources_hint": "Add music folders to include their songs in your library.",
        "playlist_sources_hint": "Playlists in the default folder are detected and listed automatically.",
        "add_folder": "+ Add Folder",
        "add_playlist_file": "+ Add Playlist File",
        "remove_selected": "Remove Selected",
        "choose_library_root": "Choose Library Root",
        "choose_playlist_file": "Choose Playlist File",
        "m3u_playlist_filter": "M3U Playlist (*.m3u8 *.m3u)",
        "volume": "Volume",
        "auto_resume": "Restore last playback position on startup",
        "album_continuation": "Play remaining album tracks in order",
        "album_continuation_hint": (
            "Click an album song to play from there to the album's end, then resume "
            "the original queue."
        ),
        "factory_reset": "Factory Reset...",
        "factory_reset_title": "Factory Reset",
        "factory_reset_confirm": (
            "Clear all caches (library index, play queue) and restore default settings, "
            "then close the app automatically.\nThis cannot be undone. Continue?"
        ),
        "about": (
            "<div style='color:#9E9E9E;font-size:11px;'>"
            "Audio engine: mpv &nbsp;|&nbsp; UI: PyQt6<br>"
            "Supports: MP3 / FLAC / WAV / ALAC / APE / OGG / Opus / DSD"
            "</div>"
        ),
        "default_playlist_dir": "Default directory: {path}",
        "sequential_play": "Play in Order",
        "shuffle_play": "Shuffle Play",
        "shuffle": "Shuffle",
        "repeat": "Repeat",
        "back_to_queue": "Back to queue",
        "back": "Back",
        "no_lrc": "No matching .lrc file",
        "plain_text": "Plain Text",
        "lyrics_missing_help": (
            "No lyrics found\n\n"
            "Put a matching .lrc file in the same folder as the song\n"
            "(for example song.flac -> song.lrc)"
        ),
        "clear_queue_title": "Clear Queue",
        "clear_queue_confirm": "Clear the play queue?",
        "save_failed_title": "Save Failed",
        "save_failed_msg": "Could not write the playlist file. Please check playlist directory permissions.",
        "new_playlist": "New Playlist",
        "new_playlist_ellipsis": "New Playlist...",
        "select_playlist": "Select target playlist:",
        "join_playlist": "Add to Playlist",
        "empty_playlist_title": "Empty Playlist",
        "empty_playlist_msg": 'Playlist "{name}" is empty.',
        "copy_playlist_title": "Copy Playlist to Internal Directory",
        "readonly_edit_msg": 'Playlist "{name}" is from an additional read-only source. Copy it to the internal default directory and continue editing?\nIts listed location will switch to the internal copy. The original file will be kept.',
        "readonly_save_msg": 'Playlist "{name}" is from an additional read-only source. Create an internal copy and save the selected songs to it?\nIts listed location will switch to the internal copy. The original file will be kept.',
        "rename_failed_title": "Rename Failed",
        "rename_failed_msg": "The new name may already exist, or the file could not be renamed.",
        "readonly_delete_title": "Cannot Delete",
        "readonly_delete_msg": "This playlist is from an additional read-only source. Delete it manually at its original location.",
    },
    "zh": {
        "language": "语言",
        "language_en": "英文",
        "language_zh": "中文",
        "library": "曲库",
        "artists": "歌手",
        "albums": "专辑",
        "queue": "播放队列",
        "lyrics": "歌词",
        "playlists": "歌单",
        "playback": "播放",
        "general": "通用",
        "settings": "设置",
        "search_library": "搜索歌手 / 专辑 / 歌曲",
        "search_queue": "搜索队列内",
        "search_artists": "搜索歌手...",
        "search_albums": "搜索专辑...",
        "scan_library": "扫描曲库",
        "save_as_playlist": "另存为歌单",
        "clear": "清空",
        "play": "播放",
        "play_now": "立即播放",
        "play_next": "插播",
        "play_last": "队尾播放",
        "add_to_playlist": "加入歌单...",
        "open_artist": "打开歌手",
        "open_album": "打开专辑",
        "load_and_play": "加载并播放",
        "rename": "重命名...",
        "delete": "删除",
        "new_name": "新名称:",
        "delete_playlist": "删除歌单",
        "delete_playlist_confirm": '确定要删除歌单 "{name}" 吗?\n(原始音乐文件不会被删除)',
        "playlist_name": "歌单名称:",
        "remove_from_queue": "从队列移除",
        "exclude_from_shuffle": "剔除随机播放",
        "shuffle_excluded_tracks": "剔除随机播放的项目",
        "exempt": "豁免",
        "exempt_all": "全部豁免",
        "tracks_count": "{n} 首",
        "albums_count": "{n} 张专辑",
        "artists_count": "{n} 位歌手",
        "playlists_count": "{n} 个歌单",
        "artist_header": "歌手 ({n})",
        "album_header": "专辑 ({n})",
        "song_header": "歌曲 ({n})",
        "album_track_count": "{albums} 张专辑 · {tracks} 首",
        "artist_track_count": "{artist} · {tracks} 首",
        "unknown_artist": "未知歌手",
        "unknown_album": "未知专辑",
        "song_placeholder": "歌曲",
        "artist_placeholder": "歌手",
        "album_placeholder": "专辑",
        "no_cover": "无封面",
        "scanning": "正在扫描...",
        "scan_progress": "扫描中 {done}/{total}",
        "default_path": "{path}（默认）",
        "library_sources_hint": "添加音乐文件夹，将其中的歌曲加入曲库。",
        "playlist_sources_hint": "默认文件夹中的歌单会自动识别并列出。",
        "add_folder": "+ 添加文件夹",
        "add_playlist_file": "+ 添加歌单文件",
        "remove_selected": "移除选中",
        "choose_library_root": "选择曲库根目录",
        "choose_playlist_file": "选择歌单文件",
        "m3u_playlist_filter": "M3U 歌单 (*.m3u8 *.m3u)",
        "volume": "音量",
        "auto_resume": "启动时恢复上次播放进度",
        "album_continuation": "点击专辑歌曲后顺播剩余曲目",
        "album_continuation_hint": "点击专辑歌曲，从该曲顺播至专辑末尾，再接回原队列。",
        "factory_reset": "恢复出厂设置...",
        "factory_reset_title": "恢复出厂设置",
        "factory_reset_confirm": "将清除所有缓存(曲库索引、播放队列)并恢复默认设置，然后自动关闭程序。\n此操作不可撤销，是否继续？",
        "about": (
            "<div style='color:#9E9E9E;font-size:11px;'>"
            "音频内核: mpv &nbsp;|&nbsp; UI: PyQt6<br>"
            "支持: MP3 / FLAC / WAV / ALAC / APE / OGG / Opus / DSD"
            "</div>"
        ),
        "default_playlist_dir": "默认目录: {path}",
        "sequential_play": "顺序播放",
        "shuffle_play": "随机播放",
        "shuffle": "随机播放",
        "repeat": "循环播放",
        "back_to_queue": "返回播放队列",
        "back": "返回",
        "no_lrc": "没有同名 .lrc 文件",
        "plain_text": "纯文本",
        "lyrics_missing_help": "未找到歌词\n\n把同名 .lrc 文件放在歌曲同一目录下\n(例如 song.flac -> song.lrc)",
        "clear_queue_title": "清空队列",
        "clear_queue_confirm": "确定要清空播放队列吗?",
        "save_failed_title": "保存失败",
        "save_failed_msg": "无法写入歌单文件,请检查歌单目录权限。",
        "new_playlist": "新建歌单",
        "new_playlist_ellipsis": "新建歌单...",
        "select_playlist": "选择目标歌单:",
        "join_playlist": "加入歌单",
        "empty_playlist_title": "歌单为空",
        "empty_playlist_msg": '歌单 "{name}" 是空的。',
        "copy_playlist_title": "拷贝歌单到内部目录",
        "readonly_edit_msg": '歌单“{name}”来自附加源，为只读歌单。是否拷贝到内部默认目录后继续编辑？\n列表中的原位置将替换为内部位置，外部原文件会保留。',
        "readonly_save_msg": '歌单“{name}”来自附加源，为只读歌单。是否创建内部副本，并将所选歌曲保存到该副本？\n列表中的原位置将替换为内部位置，外部原文件会保留。',
        "rename_failed_title": "重命名失败",
        "rename_failed_msg": "新名称可能已存在,或文件无法重命名。",
        "readonly_delete_title": "无法删除",
        "readonly_delete_msg": "该歌单来自附加源,只读。请到对应位置手动删除。",
    },
}


def _sync_qt_translator(lang: str) -> None:
    global _QT_TRANSLATOR
    app = QCoreApplication.instance()
    if app is None:
        return
    if _QT_TRANSLATOR is not None:
        app.removeTranslator(_QT_TRANSLATOR)
        _QT_TRANSLATOR = None
    if lang == "zh":
        _QT_TRANSLATOR = _QtZhTranslator(app)
        app.installTranslator(_QT_TRANSLATOR)


def set_language(lang: str) -> None:
    global _LANG
    _LANG = "zh" if lang == "zh" else "en"
    _sync_qt_translator(_LANG)


def language() -> str:
    return _LANG


def tr(key: str, **kwargs: Any) -> str:
    text = _STRINGS.get(_LANG, _STRINGS["en"]).get(key, _STRINGS["en"].get(key, key))
    if kwargs:
        return text.format(**kwargs)
    return text
