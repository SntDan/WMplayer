# WMplayer

[English](#english) | [中文](#中文)

![WMplayer queue view](assets/queue.png)

---

<a name="english"></a>
## WMplayer

WMplayer is a local desktop music player built with Rust and Qt 6 Widgets. It pairs a classic portable-player layout with a practical library workspace: album art and transport controls stay on the left, while the right side handles library search, artists, albums, queue management, synced lyrics, and playlists.

It uses mpv for playback, reads metadata with Lofty, and supports common lossless and lossy audio formats, including MP3, FLAC, WAV, ALAC, APE, OGG, Opus, and DSD.

## Features

- Local music library scanning with metadata cache
- Album, artist, song, playlist, play queue, and lyrics views
- Search results grouped by artist, album, and song
- M3U/M3U8 playlist loading and saving
- Sequential play, shuffle play, repeat-all, and repeat-one modes
- Optional album continuation: play an album in order, then resume the existing queue without changing its shuffle order
- Artist shuffle playback from the artist detail page
- Cover thumbnails for fast scrolling
- Async cover preloading to reduce cover flicker during track changes
- LRC lyric parsing, synced lyric scrolling, and click-to-seek
- English and Simplified Chinese UI, with English as the default

## Screenshots

### Queue

![Queue view](assets/queue.png)

### Search

![Search view](assets/search.png)

### Lyrics

![Lyrics view](assets/lyrics.png)

## Build and run on Windows

Use 64-bit MinGW with g++ and windres, Rust stable for `x86_64-pc-windows-gnu`, and the Qt 6.10.2 MinGW SDK with Qt Base and SVG. Put the SDK in `build/qt` or pass its root to `build.bat -QtDir "C:\Qt\6.10.2\mingw_64"`.

1. Close the player and double-click [build.bat](build.bat).
2. Keep the DLLs, plugins and assets in `dist/`. Install mpv on PATH or put mpv.exe next to the player.
3. Run `dist/WMplayer.exe`. Add music folders in Settings or use the adjacent `library/` folder.

The player uses the existing settings and queue in `%APPDATA%\MusicPlayer`. Python is only used for [comparison tests](tests/README.md).

## Playlists

WMplayer reads and writes M3U/M3U8 playlists. Playlist files are stored in the `playlists/` folder by default, and additional playlist folders or files can be added in Settings.

```m3u
#EXTM3U
D:\Music\Album\Song 01.flac
D:\Music\Album\Song 02.mp3
```

Lines beginning with `#` are treated as comments when reading playlists.

## Lyrics

Put a `.lrc` file with the same base name next to the audio file:

```text
Song.flac
Song.lrc
```

Synced LRC files scroll automatically with smooth transitions and a focused highlight on the current line. Click a line to seek to it, or use the mouse wheel or scrollbar to browse the lyrics. The scrollbar hides after 1 second without scrolling, and automatic following resumes after 5 seconds without interaction.

Plain text lyric files can also be displayed and scrolled manually, but they do not sync to playback.

## Brand Note

WMplayer is an independent open-source project. It does not use third-party logos, product names, or official branding.

## License

[MIT](LICENSE)

---

<a name="中文"></a>
## WMplayer

WMplayer 是一个使用 Rust 和 Qt 6 Widgets 开发的本地桌面音乐播放器。它把复古随身播放器式的左侧播放区和实用的右侧资料库工作区放在一起：左边负责封面、进度和播放控制，右边负责曲库搜索、歌手、专辑、播放队列、同步歌词和歌单。

播放器基于 mpv 播放音频，使用 Lofty 读取元数据，支持 MP3、FLAC、WAV、ALAC、APE、OGG、Opus、DSD 等常见有损和无损音频格式。

## 功能

- 本地曲库扫描和元数据缓存
- 曲库、歌手、专辑、歌曲、歌单、播放队列和歌词视图
- 搜索结果按歌手、专辑、歌曲分组显示
- 支持读取和保存 M3U/M3U8 歌单
- 支持顺序播放、随机播放、列表循环和单曲循环
- 默认开启「专辑顺播」：点击专辑歌曲后顺播至专辑末尾，再接回原队列，保留随机顺序；关闭时只插入所点歌曲
- 歌手详情页支持随机播放该歌手全部歌曲
- 使用封面缩略图提升长列表滚动性能
- 提前读取封面，减少切歌时的封面闪烁
- 支持 LRC 歌词解析、同步滚动和点击跳转
- 支持英文和简体中文界面，默认使用英文

## 截图

### 播放队列

![播放队列界面](assets/queue.png)

### 搜索

![搜索界面](assets/search.png)

### 歌词

![歌词界面](assets/lyrics.png)

## Windows 构建与运行

准备 64 位 MinGW（含 g++ 和 windres）、Rust stable 的 `x86_64-pc-windows-gnu` 工具链，以及 Qt 6.10.2 MinGW SDK（含 Qt Base 和 SVG）。将 SDK 放在 `build/qt`，也可用 `build.bat -QtDir "C:\Qt\6.10.2\mingw_64"` 指定位置。

1. 退出播放器，双击 [build.bat](build.bat)。中间文件写入 `build/`，程序输出到 `dist/WMplayer.exe`。
2. 保留 `dist/` 中的 DLL、插件和 assets。将 mpv 加入 PATH 或把 mpv.exe 放在播放器旁边。
3. 打开播放器，在设置中添加音乐目录，或使用程序旁的 `library/`。原有歌单可在设置中添加。

新版沿用 `%APPDATA%\MusicPlayer` 中的设置、缓存和播放队列。正式构建和运行无需 Python，只有[原版对照测试](tests/README.md)使用 Python。

## 歌单

WMplayer 支持读取和保存 M3U/M3U8 歌单。默认歌单目录是 `playlists/`，也可以在设置中添加其他歌单文件夹或单独的歌单文件。

```m3u
#EXTM3U
D:\Music\Album\Song 01.flac
D:\Music\Album\Song 02.mp3
```

读取歌单时，`#` 开头的行会被当作注释跳过。

## 歌词

把同名 `.lrc` 文件放在歌曲同一目录下即可：

```text
Song.flac
Song.lrc
```

带时间戳的 LRC 歌词会平滑同步滚动，并集中高亮当前句。点击歌词可跳转到对应播放位置，也可使用鼠标滚轮或拖动滚动条浏览歌词。停止滚动 1 秒后滚动条自动隐藏，无操作 5 秒后自动回到当前播放的歌词位置。

纯文本歌词也可以显示和手动滚动，但不会跟随播放进度。

## 品牌说明

WMplayer 是独立开源项目，不使用第三方 logo、产品名或官方品牌素材。

## 许可证

[MIT](LICENSE)
