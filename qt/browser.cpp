#include "window.h"
#include "dialogs.h"
using Item = QListWidgetItem;
static Paths resolve(const Arr &ids, const Paths &library) {
    Paths paths;
    paths.reserve(ids.size());
    for (auto id : ids)
        paths << library.value(id.toInt());
    return paths;
}
QList<QPair<Str, Str>> Window::playlistFiles() const {
    Paths sources = cfg["playlist_locations"].toVariant().toStringList();
    sources.prepend(lists);
    Paths files;
    for (auto source : sources) {
        if (QFileInfo(source).isDir()) {
            QDir d(source);
            for (auto f : d.entryList({"*.m3u", "*.m3u8"}, QDir::Files))
                files << d.absoluteFilePath(f);
        } else if (QFileInfo(source).isFile())
            files << source;
    }
    QList<QPair<Str, Str>> out;
    QSet<Str> used;
    for (auto file : files) {
        auto info = QFileInfo(file);
        auto name = info.completeBaseName();
        if (used.contains(name) || !Paths{"m3u", "m3u8"}.contains(info.suffix().toLower()))
            continue;
        used.insert(name);
        out.append({name, file});
    }
    return out;
}
void Window::refresh(int i, bool resetScroll) {
    if (i == 4)
        return;
    auto &p = pages[i];
    auto list = p.list;
    int scroll = resetScroll ? 0 : list->verticalScrollBar()->value();
    list->setUpdatesEnabled(false);
    list->clear();
    auto q = p.input->text().trimmed().toLower();
    list->setUniformItemSizes(i != 0 || q.isEmpty());
    auto row = [&](Str text, Str sub, Paths paths, Str kind, bool high = false) {
        auto it = new Item(text, list);
        it->setData(PathsRole, paths);
        it->setData(Kind, kind);
        it->setData(Subtitle, sub);
        it->setData(HighRes, high);
        return it;
    };
    auto header = [&](Str key, int n) {
        auto it = new Item(tx(key, n), list);
        it->setData(Heading, true);
        it->setFlags(Qt::NoItemFlags);
    };
    auto songs = [&](const Paths &items) {
        int k = 0;
        for (auto &s : items) {
            auto t = track(s);
            auto a = t["artist"].toString(), b = t["album"].toString(),
                 name = t["title"].toString();
            auto it = row(name, i == 0 || i == 5 ? a + " - " + b : a, {s}, "song", hr(t));
            it->setData(Position, k);
            it->setData(Playing, i == 3 && queue.current == k);
            if (i != 0 && !q.isEmpty())
                it->setHidden(!(name + " " + a + " " + b).contains(q, Qt::CaseInsensitive));
            k++;
        }
    };
    if (i == 3) {
        p.count->setText(tx("tracks_count", queue.songs.size()));
        songs(queue.paths(queue.songs));
    } else if (i == 5) {
        if (!openPlaylist.isEmpty() && !QFileInfo::exists(openPlaylist)) {
            openPlaylist.clear();
            openPlaylistName.clear();
        }
        if (!openPlaylist.isEmpty()) {
            auto items = playlist(openPlaylist);
            double totalMs = 0;
            for (auto &s : items)
                totalMs += track(s)["duration_ms"].toDouble();
            Str sub = tx("playlist_summary", items.size())
                          .replace("{hours}", Str::number(totalMs / 3600000.0, 'f', 1));
            p.detail(true, openPlaylistName, sub, items.mid(0, 4), true);
            songs(items);
        } else {
            p.detail(false, {}, {}, {});
            p.directory->setToolTip(
                tx("default_playlist_dir").replace("{path}", QDir::toNativeSeparators(lists)));
            p.directory->setText(p.directory->toolTip());
            auto pls = playlistFiles();
            for (auto &entry : pls) {
                auto paths = playlist(entry.second);
                row(entry.first, tx("tracks_count", paths.size()), paths, "playlist")
                    ->setData(File, entry.second);
            }
            p.count->setText(tx("playlists_count", pls.size()));
        }
    } else {
        bool search = i == 0 && !q.isEmpty();
        Arr result = search ? array(request("search", q.toUtf8())) : groups;
        auto artists = result.at(0).toArray(), albums = result.at(1).toArray();
        bool detail = i == 1 ? !artist.isEmpty() : i == 2 && !album.isEmpty();
        p.title->setText(detail ? (i == 1 ? artist : album) : tx(names[i]));
        if (detail)
            q.clear();
        if (i == 0)
            p.count->setText(tx("tracks_count", library.size()));
        if (search)
            header("artist_header", artists.size());
        if (search || (i == 1 && !detail)) {
            for (auto x : artists) {
                Str name = x[0].toString();
                if (!search && !name.contains(q, Qt::CaseInsensitive))
                    continue;
                auto paths = resolve(x[1].toArray(), library);
                QSet<Str> unique;
                for (auto &s : paths)
                    unique.insert(track(s)["album"].toString());
                Str sub = search ? tx("album_track_count")
                                       .replace("{albums}", Str::number(unique.size()))
                                       .replace("{tracks}", Str::number(paths.size()))
                                 : tx("albums_count", unique.size());
                row(name, sub, paths, "artist");
            }
            if (i == 1)
                p.count->setText(tx("artists_count", artists.size()));
        }
        if (search)
            header("album_header", albums.size());
        if (!search && i == 2 && (!detail || albumArtist.isEmpty())) {
            QMap<Str, Paths> merged;
            for (auto &path : library) {
                auto name = track(path)["album"].toString().trimmed();
                merged[name.isEmpty() ? tx("unknown_album") : name] << path;
            }
            int n = 0;
            for (auto it = merged.begin(); it != merged.end(); ++it) {
                if (detail ? it.key() != album : !it.key().contains(q, Qt::CaseInsensitive))
                    continue;
                auto &items = it.value();
                auto order = [&](Str path) {
                    auto t = track(path);
                    int disc = t["disc_number"].toInt(), num = t["track_number"].toInt();
                    return std::tuple(disc ? disc : 1, num ? num : 9999, t["title"].toString());
                };
                std::stable_sort(items.begin(), items.end(),
                                 [&](const Str &a, const Str &b) { return order(a) < order(b); });
                if (detail)
                    songs(items);
                else
                    row(it.key(), track(items.first())["artist"].toString(), items, "album",
                        std::all_of(items.cbegin(), items.cend(),
                                    [&](auto &s) { return hr(track(s)); }));
                n++;
            }
            p.count->setText(tx("albums_count", merged.size()));
        }
        if (search || (i == 1 && detail)) {
            int n = 0;
            for (auto x : albums) {
                Str name = x[0].toString(), a = x[1].toString();
                if (i == 1 && artist != a)
                    continue;
                n++;
                if (!search && !(name + " " + a).contains(q, Qt::CaseInsensitive))
                    continue;
                auto paths = resolve(x[2].toArray(), library);
                auto sub = search ? tx("artist_track_count")
                                        .replace("{artist}", a)
                                        .replace("{tracks}", Str::number(paths.size()))
                                  : a;
                row(name, sub, paths, "album",
                    std::all_of(paths.cbegin(), paths.cend(),
                                [&](auto &s) { return hr(track(s)); }))
                    ->setData(File, a);
            }
            if (i != 0)
                p.count->setText(tx("albums_count", n));
        }
        if (i == 2 && detail && !albumArtist.isEmpty()) {
            for (auto x : albums)
                if (x[0].toString() == album && x[1].toString() == albumArtist) {
                    auto paths = resolve(x[2].toArray(), library);
                    p.count->setText(tx("tracks_count", paths.size()));
                    songs(paths);
                    break;
                }
        }
        if (i == 1 || i == 2) {
            auto first =
                list->count() ? list->item(0)->data(PathsRole).toStringList().value(0) : Str();
            p.detail(detail, i == 1 ? artist : album,
                     i == 1            ? p.count->text()
                     : first.isEmpty() ? Str()
                                       : track(first)["artist"].toString(),
                     first.isEmpty() ? Paths{} : Paths{first});
        }
        if (search) {
            auto items = resolve(result.at(2).toArray(), library);
            header("song_header", items.size());
            songs(items);
        } else if (i == 0)
            songs(library);
    }
    list->verticalScrollBar()->setValue(scroll);
    list->setUpdatesEnabled(true);
    syncBackTip();
}
void Window::activate(int i, Item *item) {
    if (!item || item->data(Heading).toBool())
        return;
    auto kind = item->data(Kind).toString();
    auto paths = item->data(PathsRole).toStringList();
    if (kind == "artist") {
        artist = item->text();
        pages[1].input->clear();
        view(1);
    } else if (kind == "album") {
        fromArtist = i == 1;
        album = item->text();
        albumArtist = item->data(File).toString();
        pages[2].input->clear();
        view(2);
    } else if (i == 0) {
        queue.replace(library, library.indexOf(paths.value(0)));
        play(queue.current);
    } else if (i == 2) {
        if (cfg["album_continuation"].toBool(true))
            for (int k = pages[i].list->row(item) + 1; k < pages[i].list->count(); k++)
                paths << pages[i].list->item(k)->data(PathsRole).toStringList();
        insert(paths, false, true);
    } else if (i == 3)
        play(item->data(Position).toInt());
    else if (kind == "playlist") {
        openPlaylist = item->data(File).toString();
        openPlaylistName = item->text();
        refresh(5, true);
    } else if (i == 5) {
        Paths all;
        auto list = pages[5].list;
        for (int k = 0; k < list->count(); k++)
            all << list->item(k)->data(PathsRole).toStringList();
        queue.replace(all, list->row(item));
        play(queue.current);
    }
}
bool Window::writePlaylist(Str source, Str name, Paths items) {
    bool outside = QFileInfo(source).absoluteDir() != QDir(lists);
    auto dest = outside ? lists + "/" + name + ".m3u8" : source;
    if (outside) {
        if (QFileInfo::exists(dest) ||
            QMessageBox::question(
                this, tx("copy_playlist_title"),
                tx("readonly_edit_msg").replace("{name}", QFileInfo(source).completeBaseName()),
                QMessageBox::Yes | QMessageBox::Cancel, QMessageBox::Cancel) != QMessageBox::Yes)
            return false;
    }
    if (!writeList(dest, items)) {
        QMessageBox::warning(this, tx("save_failed_title"), tx("save_failed_msg"));
        return false;
    }
    if (outside) {
        Paths locations = cfg["playlist_locations"].toVariant().toStringList();
        locations.removeIf([&](auto loc) { return QFileInfo(loc) == QFileInfo(source); });
        cfg["playlist_locations"] = Arr::fromStringList(locations);
        if (openPlaylist == source)
            openPlaylist = dest;
    }
    return true;
}
void Window::savePlaylist(Paths paths) {
    auto name = NameDialog::ask(this, tx("playlist_name"));
    if (name.isEmpty() || name.contains(QRegularExpression(R"([\\/:*?"<>|])")))
        return;
    Str dest = lists + "/" + name + ".m3u8";
    if (QFileInfo::exists(dest) &&
        QMessageBox::question(this, tx("save_as_playlist"), name + " ?") != QMessageBox::Yes)
        return;
    if (!writeList(dest, paths))
        QMessageBox::warning(this, tx("save_failed_title"), tx("save_failed_msg"));
    refresh(5);
}
void Window::contextMenu(int i, QPoint pt) {
    auto list = pages[i].list;
    auto it = list->itemAt(pt);
    if (!it || it->data(Heading).toBool() || i == 4)
        return;
    auto global = list->viewport()->mapToGlobal(pt);
    if (i == 5 && openPlaylist.isEmpty()) {
        auto file = it->data(File).toString();
        auto name = it->text();
        ContextMenu m(this);
        auto load = m.addAction(tx("load_and_play"));
        auto rename = m.addAction(tx("rename"));
        auto del = m.addAction(tx("delete"));
        bool writable = QFileInfo(file).absoluteDir() == QDir(lists);
        del->setEnabled(writable);
        auto action = m.exec(global);
        if (action == load) {
            auto paths = it->data(PathsRole).toStringList();
            if (paths.empty())
                QMessageBox::information(this, tx("empty_playlist_title"),
                                         tx("empty_playlist_msg").replace("{name}", name));
            else {
                queue.replace(paths, -1);
                play(0);
                view(3);
            }
            return;
        }
        if (action == rename) {
            auto newName =
                NameDialog::ask(this, tx("new_name"), name);
            if (!newName.isEmpty() && !newName.contains(QRegularExpression(R"([\\/:*?"<>|])"))) {
                if (writable)
                    QFile::rename(file, lists + "/" + newName + "." + QFileInfo(file).suffix());
                else
                    writePlaylist(file, newName, playlist(file));
            }
        }
        if (action == del &&
            QMessageBox::question(this, tx("delete_playlist"),
                                  tx("delete_playlist_confirm").replace("{name}", name)) ==
                QMessageBox::Yes)
            QFile::remove(file);
        refresh(5);
        return;
    }
    Paths paths;
    QList<int> ids;
    for (int k = 0; k < list->count(); k++) {
        auto item = list->item(k);
        if (item->isSelected() && !item->isHidden()) {
            paths << item->data(PathsRole).toStringList();
            ids << k;
        }
    }
    if (paths.empty()) {
        paths = it->data(PathsRole).toStringList();
        ids << list->row(it);
    }
    menu(paths, global, i, ids);
}
void Window::menu(Paths paths, QPoint global, int page, QList<int> ids) {
    if (paths.empty())
        return;
    ContextMenu m(this, true);
    auto add = [&](Str key, auto fn) { m.addAction(tx(key), this, fn); };
    if (page == 3) {
        add("play", [=, this] { play(ids.first()); });
        add("remove_from_queue", [=, this] { removeRows(ids); });
    } else if (page >= 0) {
        add("play_now", [=, this] { insert(paths, false, true); });
        add("play_next", [=, this] { insert(paths, false); });
        add("play_last", [=, this] { insert(paths, true); });
    }
    auto pls = playlistFiles();
    auto sub = new ContextMenu(&m, !pls.empty());
    sub->setTitle(tx("join_playlist"));
    m.addMenu(sub);
    for (auto &entry : pls) {
        Str name = entry.first, file = entry.second;
        auto existing = playlist(file);
        bool all = std::all_of(paths.cbegin(), paths.cend(),
                               [&](auto &s) { return existing.contains(s, Qt::CaseInsensitive); });
        auto act = sub->addAction(Str(name).replace("&","&&"), this, [=, this]() mutable {
            for (auto &s : paths) {
                if (all)
                    existing.removeAll(s);
                else if (!existing.contains(s, Qt::CaseInsensitive))
                    existing << s;
            }
            writePlaylist(file, QFileInfo(file).completeBaseName(), existing);
            refresh(5);
        });
        act->setProperty("right_checked", all);
    }
    auto t = track(paths.first());
    if (!pls.empty()) sub->addSeparator();
    sub->addAction(tx("new_playlist_ellipsis"), this, [=, this] { savePlaylist(paths); });
    bool exclude =
        !std::all_of(paths.cbegin(), paths.cend(), [&](auto &s) { return queue.hidden(s); });
    add("exclude_from_shuffle", [=, this] {
        for (auto &s : paths) {
            queue.excluded.removeAll(s);
            if (exclude)
                queue.excluded << s;
        }
        if (exclude && (page == 1 || page == 2 || page == 0)) {
            auto selected = pages[page].list;
            if (ids.size() == 1) {
                auto item = selected->item(ids[0]);
                auto kind = item->data(Kind).toString();
                if (kind == "artist" || kind == "album") {
                    auto entries = cfg["shuffle_excluded_items"].toArray();
                    entries.append(
                        Obj{{"kind", kind},
                            {"artist", kind == "artist" ? item->text() : t["artist"].toString()},
                            {"album", t["album"].toString()},
                            {"paths", Arr::fromStringList(paths)}});
                    cfg["shuffle_excluded_items"] = entries;
                }
            }
        }
        cfg["shuffle_excluded_items"] = exclusionItems();
        if (exclude && queue.shuffled) {
            QList<int> remove;
            for (int j = 0; j < queue.songs.size(); j++)
                if (queue.hidden(queue.songs[j].path))
                    remove << j;
            removeRows(remove, true);
        }
    });
    m.actions().last()->setProperty("right_checked", !exclude);
    m.exec(global);
}
