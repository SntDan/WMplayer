#include "window.h"
void Window::wire() {
    auto on = [&](Str key, auto fn) { connect(left->btn[key], &QPushButton::clicked, this, fn); };
    on("play", [this] { toggle(); });
    on("next", [this] { next(); });
    on("prev", [this] { prev(); });
    on("shuffle", [this] {
        queue.shuffle(!queue.shuffled);
        display();
        prepare();
    });
    on("repeat", [this] {
        auto &r = queue.repeat;
        r = r == "none" ? "all" : r == "all" ? "one" : "none";
        display();
        prepare();
    });
    on("back", [this] {
        if (stack->currentIndex() == 1 && !artist.isEmpty()) {
            artist.clear();
            refresh(1);
        } else if (stack->currentIndex() == 2 && !album.isEmpty()) {
            album.clear();
            view(fromArtist ? 1 : 2);
            fromArtist = false;
        } else if (stack->currentIndex() == 5 && !openPlaylist.isEmpty()) {
            openPlaylist.clear();
            openPlaylistName.clear();
            refresh(5);
        } else
            view(3);
    });
    on("library", [this] { view(4); });
    on("folder", [this] { view(0); });
    on("settings", [this] { settings(); });
    left->artist->action = [this] {
        if (queue.current >= 0) {
            artist = left->artist->text();
            view(1);
        }
    };
    left->album->action = [this] {
        if (queue.current >= 0) {
            fromArtist = false;
            album = left->album->text();
            albumArtist = left->artist->text();
            view(2);
        }
    };
    connect(left->cover, &QWidget::customContextMenuRequested, this, [this](QPoint pt) {
        if (queue.current >= 0 && left->cover->target().contains(pt))
            menu({queue.path()}, left->cover->mapToGlobal(pt));
    });
    left->progress->jump = [this](int ms) { seek(ms); };
    auto click = [&](int i, Str key, auto fn) {
        connect(pages[i].buttons[key], &QPushButton::clicked, this, fn);
    };
    click(0, "scan_library", [this] { scan(); });
    click(3, "save_as_playlist", [this] { if (!queue.songs.empty()) savePlaylist(queue.paths(queue.songs)); });
    click(3, "clear", [this] {
        if (!queue.songs.empty() &&
            QMessageBox::question(this, tx("clear_queue_title"), tx("clear_queue_confirm")) ==
                QMessageBox::Yes) {
            queue.replace({}, -1);
            play(-1);
        }
    });
    for (int i : {1, 2}) {
        connect(pages[i].list, &QListWidget::itemClicked, this, [this, i](auto item) {
            if (item->data(Kind) != "song")
                activate(i, item);
        });
    }
    for (int i : {1, 2, 5}) {
        auto run = [this, i](bool shuffled) {
            Paths paths;
            auto list = pages[i].list;
            for (int j = 0; j < list->count(); j++)
                paths << list->item(j)->data(PathsRole).toStringList();
            if (paths.empty()) {
                if (i == 5)
                    QMessageBox::information(
                        this, tx("empty_playlist_title"),
                        tx("empty_playlist_msg").replace("{name}", openPlaylistName));
                return;
            }
            if (!shuffled && i == 2) {
                insert(paths, false, true);
                return;
            }
            queue.shuffle(false);
            queue.replace(paths, -1);
            queue.repeat = "none";
            if (shuffled)
                queue.shuffle(true);
            play(0);
        };
        click(i, "play", [run] { run(false); });
        click(i, "shuffle_play", [run] { run(true); });
    }
    auto shortcut = [&](QKeySequence seq, auto fn) {
        auto s = new QShortcut(seq, this);
        connect(s, &QShortcut::activated, this, fn);
    };
    shortcut(Qt::Key_Space, [this] { toggle(); });
    shortcut(Qt::Key_MediaPlay, [this] { toggle(); });
    shortcut(Qt::Key_MediaNext, [this] { next(); });
    shortcut(Qt::Key_MediaPrevious, [this] { prev(); });
    shortcut(Qt::Key_Left, [this] { seek(left->progress->pos - 5000); });
    shortcut(Qt::Key_Right, [this] { seek(left->progress->pos + 5000); });
    shortcut(Qt::Key_Up, [this] { setVolume(volume + 5); });
    shortcut(Qt::Key_Down, [this] { setVolume(volume - 5); });
    shortcut(Qt::Key_Delete, [this] {
        if (stack->currentIndex() != 3)
            return;
        QList<int> ids;
        for (auto it : pages[3].list->selectedItems())
            ids << pages[3].list->row(it);
        removeRows(ids);
    });
}
void Window::removeRows(QList<int> ids, bool hide) {
    std::sort(ids.begin(), ids.end(), std::greater<int>());
    int current = queue.current;
    bool removed = ids.contains(current);
    for (auto k : ids) {
        queue.remove(k, hide);
        if (k < current)
            current--;
    }
    if (removed)
        play(hide && current >= queue.songs.size() ? 0 : qMin(current, int(queue.songs.size()) - 1),
             playing);
    else {
        display();
        prepare();
    }
}
void Window::publish(bool changed) {
    if (!media)
        return;
    Obj state{{"active", queue.current >= 0},
              {"playing", playing},
              {"position", left->progress->pos},
              {"duration", left->progress->dur}};
    if (changed && queue.current >= 0)
        state["track"] = track(queue.path());
    request("media", json(state));
}
void Window::display() {
    publish();
    left->number->setText(Str("%1/%2").arg(queue.current + 1).arg(queue.songs.size()));
    left->btn["shuffle"]->lit = queue.shuffled;
    left->btn["repeat"]->lit = queue.repeat != "none";
    left->btn["repeat"]->name = queue.repeat == "one" ? "repeat_one" : "repeat";
    left->btn["play"]->name = playing ? "pause" : "play";
    left->btn["library"]->lit = !canvas->rows.empty();
    for (auto b : left->btn)
        b->update();
    auto t = queue.current < 0 ? Obj{} : track(queue.path());
    left->title->setText(t["title"].toString(tx("song_placeholder")));
    left->artist->setText(t["artist"].toString(tx("artist_placeholder")));
    left->album->setText(t["album"].toString(tx("album_placeholder")));
    left->badge->setVisible(hr(t));
    pages[4].count->setText(queue.current < 0 ? ""
                            : canvas->rows.empty()
                                ? tx("no_lrc")
                                : left->title->text() + " - " + left->artist->text() +
                                      (canvas->synced ? Str{} : " - " + tx("plain_text")));
    refresh(3);
    if (queue.current >= 0)
        pages[3].list->scrollToItem(pages[3].list->item(queue.current));
}
void Window::position(int ms) {
    left->elapsed->setText(stamp(ms));
    left->progress->pos = ms;
    left->progress->update();
    canvas->position(ms);
}
void Window::toggle() {
    if (queue.current < 0) {
        if (!queue.songs.empty())
            play(0);
        return;
    }
    if (!loaded && !playing) {
        play(queue.current);
        return;
    }
    playing = !playing;
    mpv.send({"set_property", "pause", !playing});
    left->btn["play"]->name = playing ? "pause" : "play";
    left->btn["play"]->update();
}
void Window::prepare() {
    if (queue.current < 0 || !loaded)
        return;
    auto next = queue.songs.value(queue.next(true)).path;
    if (preload == next)
        return;
    mpv.send({"playlist-clear"});
    preload = next;
    if (!next.isEmpty())
        mpv.send({"loadfile", next, "append"});
}
void Window::backend(Obj e) {
    auto event = e["event"].toString(), key = e["name"].toString();
    auto v = e.value("data");
    if (event == "file-loaded") {
        loaded = true;
        prepare();
    } else if (event == "property-change" && !v.isNull() && !v.isUndefined()) {
        if (key == "time-pos")
            position(qMax(0, int(1000 * v.toDouble())));
        if (key == "duration") {
            left->progress->dur = int(1000 * v.toDouble());
            left->duration->setText(stamp(left->progress->dur));
        }
        if (key == "pause" && queue.current >= 0) {
            playing = !v.toBool();
            publish();
            left->btn["play"]->name = playing ? "pause" : "play";
            left->btn["play"]->update();
        }
    } else if (event == "end-file" && e["reason"] == "eof") {
        // An earlier file can finish while metadata for its replacement is loading.
        // Only advance the queue after the selected file has received file-loaded.
        if (!loaded)
            return;
        int target = queue.next(true);
        loaded = false;
        if (target < 0) {
            playing = false;
            position(0);
            display();
        } else {
            bool queued = !preload.isEmpty() && queue.songs[target].path == preload;
            play(target, true, queued ? -1 : 0);
        }
    } else if (event == "end-file" && e["reason"] == "error") {
        playing = loaded = false;
        display();
        statusBar()->showMessage(e["file_error"].toString(), 3500);
    }
}
void Window::play(int i, bool start, int resume) {
    queue.current = i >= 0 && i < queue.songs.size() ? i : -1;
    auto path = queue.path();
    playing = start && !path.isEmpty();
    loaded = false;
    preload.clear();
    if (path.isEmpty())
        mpv.send({"stop"});
    else if (resume >= 0) {
        mpv.send({"set_property", "pause", !start});
        mpv.send({"loadfile", path, "replace", -1, "start=" + Str::number(resume / 1000.)});
    }
    left->progress->dur = path.isEmpty() ? 0 : track(path)["duration_ms"].toInt();
    left->duration->setText(stamp(left->progress->dur));
    left->offset = 0;
    left->step = 1;
    left->wait = 12;
    for (auto l : {left->title, left->artist, left->album})
        l->offset = 0;
    left->cover->setArt({});
    if (!path.isEmpty()) {
        struct Artwork { QByteArray bytes; QImage image; };
        auto watcher = new QFutureWatcher<Artwork>(this);
        connect(watcher, &QFutureWatcher<Artwork>::finished, this, [this, watcher, path] {
            watcher->deleteLater();
            if (queue.path() != path)
                return;
            auto art = watcher->result();
            left->cover->setArt(QPixmap::fromImage(art.image));
            if (media && !art.bytes.isEmpty())
                wm_media_cover(art.bytes.constData(), art.bytes.size());
        });
        watcher->setFuture(QtConcurrent::run([path] {
            auto bytes = request("cover", path.toUtf8());
            return Artwork{bytes, QImage::fromData(bytes)};
        }));
    }
    QFileInfo info(path);
    auto lrc = info.absolutePath() + "/" + info.completeBaseName() + ".lrc";
    auto data = path.isEmpty() ? Arr{} : array(request("lrc", request("text", lrc.toUtf8())));
    canvas->set(data);
    display();
    position(qMax(resume, 0));
    publish(true);
}
void Window::closeEvent(QCloseEvent *) {
    if (reset)
        return;
    cfg["volume"] = volume;
    cfg["shuffled"] = queue.shuffled;
    cfg["repeat"] = queue.repeat;
    cfg["last_position_ms"] = left->progress->pos;
    cfg["last_track_path"] = queue.path();
    cfg["last_queue_index"] = queue.current;
    cfg["window_geometry"] = Str::fromLatin1(saveGeometry().toBase64());
    cfg["right_panel_state"] = Obj{{"view", stack->currentIndex()}};
    cfg["shuffle_excluded_items"] = exclusionItems();
    cfg["shuffle_excluded_paths"] = Arr::fromStringList(queue.excluded);
    save(config + "/settings.json", json(cfg));
    writeList(config + "/queue.m3u8", queue.paths(queue.songs));
    if (queue.shuffled)
        writeList(config + "/queue_original.m3u8", queue.paths(queue.original));
    else
        QFile::remove(config + "/queue_original.m3u8");
}
