#pragma once
inline constexpr auto globalStyle = R"wm(
QWidget {
    background-color: #000000;
    color: #FFFFFF;
    font-family: -apple-system, "PingFang SC", "Microsoft YaHei", "Segoe UI", sans-serif;
    font-size: 13px;
}

QListWidget {
    background-color: #000000;
    border: none;
    outline: 0;
    padding: 4px;
}
QListWidget::item {
    padding: 0;
    border-radius: 0;
    margin: 0;
}
QListWidget::item:hover {
    background-color: #1F1F1F;
}
QListWidget::item:selected {
    background-color: #2C2C2C;
    color: #FFFFFF;
}

QScrollBar:vertical {
    background: #000000;
    width: 10px;
    margin: 2px 0 2px 6px;
    border: none;
}
QScrollBar::handle:vertical {
    background: #FFFFFF;
    border-radius: 2px;
    min-height: 24px;
}
QScrollBar::handle:vertical:hover {
    background: #FFFFFF;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
    width: 0;
    background: #000000;
    border: none;
}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: #070707;
    border: none;
}
QScrollBar:horizontal {
    background: transparent;
    height: 4px;
    margin: 0 2px;
}
QScrollBar::handle:horizontal {
    background: #1f1f1f;
    border-radius: 2px;
    min-width: 24px;
}
QScrollBar::handle:horizontal:hover {
    background: #333333;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0;
    background: transparent;
}

QPushButton {
    background: transparent;
    border: none;
    color: #FFFFFF;
}
QPushButton:hover {
    color: #FF5A66;
}

QSlider::groove:horizontal {
    height: 4px;
    background: #3A3A3A;
    border-radius: 2px;
}
QSlider::sub-page:horizontal {
    background: #FFFFFF;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    background: #FFFFFF;
    width: 12px;
    height: 12px;
    margin: -4px 0;
    border-radius: 6px;
}
QSlider::handle:horizontal:hover {
    background: #FF5A66;
}

QDialog {
    background-color: #0a0a0a;
}
QInputDialog QLabel, QInputDialog QDialogButtonBox {
    background-color: transparent;
}
QLineEdit, QSpinBox, QComboBox {
    background-color: #1a1a1a;
    border: 1px solid #333333;
    padding: 4px 6px;
    border-radius: 3px;
}
QCheckBox {
    spacing: 8px;
}
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 1px solid #555555;
    border-radius: 3px;
    background: #0a0a0a;
}
QCheckBox::indicator:checked {
    background: #E63946;
    border: 1px solid #E63946;
}
)wm";
inline constexpr auto buttonStyle = R"wm(QPushButton{background:#1a1a1a; border:1px solid #333; padding:4px 10px; border-radius:4px; color:#FFF;}QPushButton:hover{background:#2a2a2a; border-color:#E63946;}QPushButton:disabled{color:#555;})wm";
inline constexpr auto menuStyle = R"wm(
QMenu {
    background-color: #171717;
    border: 1px solid #454545;
    border-radius: 8px;
    padding: 5px;
}
QMenu::item {
    background-color: transparent;
    border-radius: 4px;
    padding: 6px 10px;
}
QMenu::item:selected {
    background-color: #303030;
}
QMenu::separator {
    height: 1px;
    background: #2C2C2C;
    margin: 4px 8px;
}
QMenu::right-arrow {
    image: none;
    width: 0px;
    height: 0px;
}
)wm";
inline constexpr auto tabStyle = R"wm(
QPushButton {
    background: transparent;
    color: transparent;
    border: none;
    border-bottom: 2px solid transparent;
    margin: 0px 6px 4px 6px;
    padding: 8px 5px 4px 5px;
    font-size: 13px;
}
)wm";
inline constexpr auto translations = R"wm({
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
    "delete_playlist_confirm": "Delete playlist \"{name}\"?\n(Original music files will not be deleted)",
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
    "playlist_summary": "{n} songs {hours} hours",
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
    "album_continuation_hint": "Click an album song to play from there to the album's end, then resume the original queue.",
    "factory_reset": "Factory Reset...",
    "factory_reset_title": "Factory Reset",
    "factory_reset_confirm": "Clear all caches (library index, play queue) and restore default settings, then close the app automatically.\nThis cannot be undone. Continue?",
    "about": "<div style='color:#9E9E9E;font-size:11px;'>Audio engine: mpv &nbsp;|&nbsp; UI: PyQt6<br>Supports: MP3 / FLAC / WAV / ALAC / APE / OGG / Opus / DSD</div>",
    "default_playlist_dir": "Default directory: {path}",
    "sequential_play": "Play in Order",
    "shuffle_play": "Shuffle Play",
    "shuffle": "Shuffle",
    "repeat": "Repeat",
    "back_to_queue": "Back to queue",
    "back": "Back",
    "no_lrc": "No matching .lrc file",
    "plain_text": "Plain Text",
    "lyrics_missing_help": "No lyrics found\n\nPut a matching .lrc file in the same folder as the song\n(for example song.flac -> song.lrc)",
    "clear_queue_title": "Clear Queue",
    "clear_queue_confirm": "Clear the play queue?",
    "save_failed_title": "Save Failed",
    "save_failed_msg": "Could not write the playlist file. Please check playlist directory permissions.",
    "new_playlist": "New Playlist",
    "new_playlist_ellipsis": "New Playlist...",
    "select_playlist": "Select target playlist:",
    "join_playlist": "Add to Playlist",
    "empty_playlist_title": "Empty Playlist",
    "empty_playlist_msg": "Playlist \"{name}\" is empty.",
    "copy_playlist_title": "Copy Playlist to Internal Directory",
    "readonly_edit_msg": "Playlist \"{name}\" is from an additional read-only source. Copy it to the internal default directory and continue editing?\nIts listed location will switch to the internal copy. The original file will be kept.",
    "readonly_save_msg": "Playlist \"{name}\" is from an additional read-only source. Create an internal copy and save the selected songs to it?\nIts listed location will switch to the internal copy. The original file will be kept.",
    "rename_failed_title": "Rename Failed",
    "rename_failed_msg": "The new name may already exist, or the file could not be renamed.",
    "readonly_delete_title": "Cannot Delete",
    "readonly_delete_msg": "This playlist is from an additional read-only source. Delete it manually at its original location."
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
    "play_next": "下一首播放",
    "play_last": "队尾播放",
    "add_to_playlist": "加入歌单...",
    "open_artist": "打开歌手",
    "open_album": "打开专辑",
    "load_and_play": "加载并播放",
    "rename": "重命名...",
    "delete": "删除",
    "new_name": "新名称:",
    "delete_playlist": "删除歌单",
    "delete_playlist_confirm": "确定要删除歌单 \"{name}\" 吗?\n(原始音乐文件不会被删除)",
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
    "playlist_summary": "{n} 首歌曲 {hours} 小时",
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
    "about": "<div style='color:#9E9E9E;font-size:11px;'>音频内核: mpv &nbsp;|&nbsp; UI: PyQt6<br>支持: MP3 / FLAC / WAV / ALAC / APE / OGG / Opus / DSD</div>",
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
    "empty_playlist_msg": "歌单 \"{name}\" 是空的。",
    "copy_playlist_title": "拷贝歌单到内部目录",
    "readonly_edit_msg": "歌单“{name}”来自附加源，为只读歌单。是否拷贝到内部默认目录后继续编辑？\n列表中的原位置将替换为内部位置，外部原文件会保留。",
    "readonly_save_msg": "歌单“{name}”来自附加源，为只读歌单。是否创建内部副本，并将所选歌曲保存到该副本？\n列表中的原位置将替换为内部位置，外部原文件会保留。",
    "rename_failed_title": "重命名失败",
    "rename_failed_msg": "新名称可能已存在,或文件无法重命名。",
    "readonly_delete_title": "无法删除",
    "readonly_delete_msg": "该歌单来自附加源,只读。请到对应位置手动删除。"
  }
})wm";
inline constexpr auto icons = R"wm({
  "play": "M8 5v14l11-7z",
  "pause": "M6 5h4v14H6zM14 5h4v14h-4z",
  "prev": "M5 5 L5 19 L7 19 L7 5 Z M19 5 L19 19 L8 12 Z",
  "next": "M5 5 L5 19 L16 12 Z M17 5 L17 19 L19 19 L19 5 Z",
  "library": "M12 7v14 M3 18a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h5a4 4 0 0 1 4 4 4 4 0 0 1 4-4h5a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1h-6a3 3 0 0 0-3 3 3 3 0 0 0-3-3z",
  "shuffle": "M2 18h1.4c1.3 0 2.5-.6 3.3-1.7l6.1-8.6c.7-1.1 2-1.7 3.3-1.7H22 M18 2l4 4-4 4 M2 6h1.9c1.5 0 2.9.9 3.6 2.2 M22 18h-5.9c-1.3 0-2.6-.7-3.3-1.8l-.5-.8 M18 14l4 4-4 4",
  "repeat": "M17 2 L21 6 L17 10 M21 6 L7 6 A4 4 0 0 0 3 10 L3 11 M7 22 L3 18 L7 14 M3 18 L17 18 A4 4 0 0 0 21 14 L21 13",
  "repeat_one": "M17 2 L21 6 L17 10 M21 6 L7 6 A4 4 0 0 0 3 10 L3 11 M7 22 L3 18 L7 14 M3 18 L17 18 A4 4 0 0 0 21 14 L21 13 M11 9 L13 9 L13 15 M11.5 15 L14.5 15",
  "back": "M9 14 4 9l5-5 M4 9h10.5a5.5 5.5 0 0 1 5.5 5.5 5.5 5.5 0 0 1-5.5 5.5H11",
  "folder": "M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.93a2 2 0 0 1-1.66-.9l-.82-1.2A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z",
  "settings": "M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z",
  "check": "M20 6 9 17l-5-5",
  "chevron_right": "M9 18 15 12 9 6"
})wm";
inline constexpr auto settingsStyle = R"wm(
QTabWidget, QTabBar, QLabel#settingsAbout {
    background: transparent;
}
QTabWidget::pane {
    background: transparent;
    border: none;
    padding: 5px;
}
QTabBar::tab {
    background: transparent;
    border: none;
    padding: 5px 11px;
    margin-right: 2px;
    margin-bottom: 2px;
}
QListWidget {
    background: #0a0a0a;
}
QListWidget, QComboBox, QComboBox QAbstractItemView {
    border: 1px solid #333;
    border-radius: 4px;
}
QCheckBox::indicator {
    border-radius: 4px;
}
)wm";
inline constexpr auto primaryStyle = R"wm(QPushButton{background:#E63946; color:#FFF; border:none; padding:6px 12px; border-radius:4px; font-weight:bold;}QPushButton:hover{background:#d62828;})wm";
