#include <QtTest/QTest>
#include <psapi.h>
#include "extended.h"
int exercise(Window &w, int full) {
    save(root + "/ready", "1");
    QElapsedTimer limit;
    limit.start();
    while (!w.mpv.ready() && limit.elapsed() < 3200)
        QTest::qWait(5);
    auto ipcWait = limit.elapsed();
    while (w.scanning && limit.elapsed() < 20000)
        QTest::qWait(10);
    QTest::qWait(350);
    PROCESS_MEMORY_COUNTERS mem{};
    GetProcessMemoryInfo(GetCurrentProcess(), &mem, sizeof(mem));
    Obj report{{"rss", double(mem.WorkingSetSize) / 1048576}, {"count", int(w.library.size())}};
    auto check = [&](Str name, bool ok) {
        report[name] = ok;
        save(root + "/result.json", json(report));
    };
    auto click = [](QWidget *b) { QTest::mouseClick(b, Qt::LeftButton); };
    report["transport"] = w.media ? "WinRT" : "mpv";
    const auto frame = w.grab();
    report["windowSize"] = Arr{w.width(), w.height()};
    report["framePixels"] = Arr{frame.width(), frame.height()};
    report["pixelRatio"] = frame.devicePixelRatio();
    check("size", w.size() == QSize(983, 760) &&
          frame.size() == w.size() * frame.devicePixelRatio());
    report["ipcWait"] = double(ipcWait);
    check("ipcConnected", w.mpv.ready());
    check("library", w.library.size() == 240);
    if (full == 2) {
        extra(w, report);
        return 0;
    }
    if (full == 3) {
        QTest::qWait(750);
        report["resumeTrack"] = w.queue.path() == w.library.value(1) && w.queue.current == 0 &&
                                w.queue.songs.size() == 2;
        report["resumeTime"] = w.loaded && !w.playing && abs(w.left->progress->pos - 3000) < 150;
        save(root + "/restore.json", json(report));
    }
    if (full == 1) {
        Obj formats;
        QDir directory(root + "/../formats");
        for (auto file : directory.entryList(QDir::Files)) {
            auto meta = object(request("track", directory.filePath(file).toUtf8()));
            formats[file] = meta;
        }
        save(root + "/formats.json", json(formats));
        check("formats", formats.size() == 9 &&
                             !std::any_of(formats.constBegin(), formats.constEnd(), [](auto x) {
                                 return x.toObject().value("duration_ms").toInt() <= 0;
                             }));

        auto measure = [&](Str key, int n, auto fn) {
            QList<double> times;
            for (int j = 0; j < 7; j++) {
                QElapsedTimer t;
                t.start();
                for (int k = 0; k < n; k++)
                    fn();
                times << t.nsecsElapsed() / 1.e6 / n;
            }
            std::sort(times.begin(), times.end());
            report[key] = times[3];
        };
        auto args = w.scanArgs();
        auto folder = QJsonDocument(Arr::fromStringList(w.folders)).toJson(QJsonDocument::Compact);
        auto data = readFile(w.cache);
        auto lrc = readFile(root + "/../music/000.lrc");
        auto cold = object(args);
        cold["cache"] = root + "/missing";
        measure("metadata", 1, [&] {
            for (const auto &path : w.library) object(request("track", path.toUtf8()));
        });
        measure("cover", 5, [&] { request("cover", w.library.first().toUtf8()); });
        measure("discover", 10, [&] { request("discover", folder); });
        measure("lrc", 100, [&] { array(request("lrc", lrc)); });
        measure("search", 50, [&] {
            auto res = array(request("search", "artist 0"));
            for (auto a : res.at(0).toArray())
                resolve(a[1].toArray(), w.library);
            for (auto a : res.at(1).toArray())
                resolve(a[2].toArray(), w.library);
            resolve(res.at(2).toArray(), w.library);
        });
        measure("load", 1, [&] { w.installLibrary(ScanResult(request("load", args))); });
        measure("save", 1, [&] { save(w.cache, json(object(data))); });
        measure("writeBytes", 1, [&] { save(w.cache, data); });
        measure("compareBytes", 1, [&] { if (readFile(w.cache) != data) save(w.cache, data); });
        measure("scan", 1,
                [&] { thumbnails(object(request("scan", json(cold)))["tracks"].toArray()); });
        measure("rescan", 1,
                [&] { thumbnails(object(request("scan", args))["tracks"].toArray()); });
        for (int i : {3, 0, 1, 2, 4, 5, 0}) {
            click(w.tabs[i]);
            QTest::qWait(270);
            check("view" + Str::number(i), w.stack->currentIndex() == i);
            w.grab().save(root + "/" + Str::number(i) + ".png");
            if (i == 5) {
                w.resize(1400, 850);
                QTest::qWait(350);
                w.grab().save(root + "/wide.png");
                w.resize(983, 760);
                QTest::qWait(350);
            }
        }
        auto &page = w.pages[0];
        auto menuShot = [&](int i, Str name) {
            auto list = w.pages[i].list;
            QTimer::singleShot(120, &w, [name] {
                if (auto m = qobject_cast<QMenu *>(QApplication::activePopupWidget())) {
                    m->setActiveAction(nullptr);
                    m->grab().save(root + "/" + name + ".png");
                    m->close();
                }
            });
            if (name == "coverMenu")
                w.menu({w.queue.path()}, w.mapToGlobal(QPoint(90,90)));
            else
                w.contextMenu(i, list->visualItemRect(list->item(0)).center());
        };
        auto button=w.left->btn["settings"];
        auto center=button->rect().center();
        QEnterEvent enter(center,button->mapTo(&w,center),button->mapToGlobal(center));
        QApplication::sendEvent(button,&enter);
        QTest::qWait(750);
        for(auto popup: QApplication::topLevelWidgets())
            if(popup->windowType()==Qt::ToolTip && popup->isVisible())
                popup->grab().save(root + "/tooltip.png");
        QEvent leave(QEvent::Leave);
        QApplication::sendEvent(button,&leave);
        QTest::qWait(250);
        menuShot(0,"libraryMenu");
        auto bar = page.list->verticalScrollBar();
        bar->setValue(bar->maximum());
        QTest::qWait(300);
        auto viewport = page.list->viewport();
        QEvent out(QEvent::Leave);
        QApplication::sendEvent(viewport, &out);
        w.grab().save(root + "/scroll.png");
        measure("render", 5, [&] { viewport->grab(); });
        check("scrolledBeforeSearch", bar->value() > 0);
        QTest::keyClicks(page.input, "artist 0");
        QTest::qWait(450);
        check("searchAtTop", bar->value() == 0 && page.list->indexAt({1, 1}).row() == 0);
        w.grab().save(root + "/search.png");
        check("searchRows", page.list->count() == 275);
        auto scrollDown = [&] {
            bar->setValue(bar->maximum());
            return bar->value() > 0;
        };
        bool moved = scrollDown();
        QTest::keyClick(page.input, Qt::Key_Backspace);
        QTest::qWait(180);
        check("editedSearchAtTop", moved && bar->value() == 0);
        moved = scrollDown();
        QTest::keyClick(page.input, Qt::Key_Return);
        check("repeatSearchAtTop", moved && bar->value() == 0);
        moved = scrollDown();
        click(w.tabs[3]);
        click(w.tabs[0]);
        QTest::qWait(200);
        check("reopenedSearchAtTop", moved && bar->value() == 0);
        moved = scrollDown();
        page.input->clear();
        QTest::qWait(180);
        check("clearedSearchAtTop", moved && bar->value() == 0 && page.list->count() == 240);
        for (int i : {1, 2}) {
            click(w.tabs[i]);
            QTest::qWait(220);
            auto list = w.pages[i].list;
            menuShot(i, i==1 ? "artistMenu" : "albumMenu");
            QTest::mouseClick(list->viewport(), Qt::LeftButton, Qt::NoModifier,
                              list->visualItemRect(list->item(0)).center());
            QTest::qWait(230);
            w.grab().save(root + (i == 1 ? "/artist.png" : "/album.png"));
            check(i == 1 ? "artistDetail" : "albumDetail", list->count() == (i == 1 ? 3 : 10));
            click(w.pages[i].buttons["back"]);
        }
        click(w.tabs[5]);
        QTest::qWait(250);
        menuShot(5,"playlistMenu");
        click(w.tabs[0]);
        QTest::qWait(230);
        auto point = page.list->visualItemRect(page.list->item(0)).center();
        QTest::mouseClick(page.list->viewport(), Qt::LeftButton, Qt::NoModifier, point);
        QTest::mouseDClick(page.list->viewport(), Qt::LeftButton, Qt::NoModifier, point);
        QTest::qWait(850);
        check("loadTrack", w.queue.current == 0 && w.queue.songs.size() == 240);
        check("mpv", w.loaded && w.playing && w.left->progress->pos > 0);
        check("artwork", !w.left->cover->original.isNull());
        auto artwork = readFile(root + "/assets/wmplayer.png");
        check("embeddedImageBytes", !artwork.isEmpty() &&
              request("cover", w.library.first().toUtf8()) == artwork);
        QTemporaryDir coverDir(root + "/artwork-XXXXXX");
        if (coverDir.isValid()) {
            auto path = coverDir.filePath("sample.flac");
            bool ready = QFile::copy(w.library[1], path) &&
                         save(coverDir.filePath("folder.png"), artwork) &&
                         save(coverDir.filePath("cover.png"), "priority");
            check("folderArtwork", ready && request("cover", path.toUtf8()) == "priority" &&
                  QFile::remove(coverDir.filePath("cover.png")) &&
                  request("cover", path.toUtf8()) == artwork);
        }
        check("lyrics", w.canvas->rows.size() == 300);
        click(w.left->btn["play"]);
        QTest::qWait(200);
        check("pause", !w.playing);
        click(w.left->btn["library"]);
        QTest::qWait(250);
        w.grab().save(root + "/playing.png");
        w.seek(0);
        QTest::qWait(700);
        w.grab().save(root + "/paused.png");
        click(w.tabs[3]);
        QTest::qWait(250);
        w.grab().save(root + "/loaded.png");
        menuShot(3,"queueMenu");
        menuShot(3,"coverMenu");
        QTimer::singleShot(150, &w, [] {
            if (auto d = qobject_cast<QInputDialog *>(QApplication::activeModalWidget())) {
                d->grab().save(root + "/saveDialog.png");
                d->reject();
            }
        });
        click(w.pages[3].buttons["save_as_playlist"]);
        click(w.tabs[4]);
        QTest::qWait(250);
        if (w.canvas->rows.size() > 4) {
            QTest::mouseClick(w.canvas, Qt::LeftButton, Qt::NoModifier,
                              QPoint(130, 10 + int(4.5 * w.canvas->rowHeight())));
            QTest::qWait(180);
            check("lyricSeek", abs(w.left->progress->pos - 3760) < 100);
        }
        click(w.left->btn["next"]);
        QTest::qWait(300);
        check("next", w.queue.current == 1);
        click(w.left->btn["prev"]);
        QTest::qWait(300);
        check("prev", w.queue.current == 0);
        click(w.left->btn["shuffle"]);
        check("shuffle", w.queue.shuffled && w.queue.current == 0);
        click(w.left->btn["shuffle"]);
        check("unshuffle", w.queue.paths(w.queue.songs) == w.library);
        click(w.left->btn["repeat"]);
        check("repeat", w.queue.repeat == "all");
        click(w.left->btn["repeat"]);
        check("repeatOne", w.queue.next(true) == w.queue.current);
        click(w.left->btn["back"]);
        QTest::qWait(230);
        w.grab().save(root + "/queue.png");
        QTimer::singleShot(250, [&] {
            if (auto d = qobject_cast<QDialog *>(QApplication::activeModalWidget())) {
                d->grab().save(root + "/settings.png");
                auto tabs=d->findChild<QTabWidget *>();
                for (int i=1; i<tabs->count(); ++i) {
                    tabs->setCurrentIndex(i);
                    QTest::qWait(100);
                    d->grab().save(root + "/settings" + Str::number(i) + ".png");
                }
                d->reject();
            }
        });
        click(w.left->btn["settings"]);
        check("settings", QFileInfo::exists(root + "/settings.png"));
        Queue q;
        auto a = w.library[0], b = w.library[1], c = w.library[2];
        q.replace({a, b, a, c}, 2);
        q.excluded = {b};
        q.shuffle(true);
        check("exclude", q.songs.size() == 3 && q.path() == a && q.current == 0);
        q.insert({b, c}, false);
        q.shuffle(false);
        check("duplicateInsert", q.paths(q.songs) == Paths{a, b, a, b, c, c} && q.current == 2);
        q.remove(0);
        check("duplicateRemove", q.path() == a && q.current == 1);
        q.restore({b, c, a}, {a, b, c}, 1, true);
        q.shuffle(false);
        check("restore", q.paths(q.songs) == Paths{a, c} && q.current == 1);
        q.repeat = "none";
        check("autoStop", q.next(true) == -1 && q.next(false) == 0);
        q.repeat = "all";
        check("wrap", q.next(true) == 0);
        auto file = root + "/MusicPlayer/test.m3u8";
        check("m3u8", writeList(file, {a, b, a}) && playlist(file) == Paths{a, b, a});
        check("relativePlaylist",
              save(file, "#EXTM3U\n../../music/000.flac\n") && playlist(file) == Paths{a});
        auto lyrics = array(request("lrc", "[offset:-10]\n[0:1.1][0:2:001]Hi\n[00:01.1]Same"));
        check("timeTags",
              lyrics.at(1) == -10 && lyrics.at(0)[2][0] == 2001 && lyrics.at(0)[1][1] == "Same");
        w.queue.repeat = "none";
        w.play(0);
        QTest::qWait(350);
        w.seek(11600);
        QTest::qWait(1000);
        check("gaplessHandoff", w.queue.current == 1 && w.playing && w.loaded);
        w.play(0, false);
        QTest::qWait(300);
        w.insert({b, c}, false, true);
        QTest::qWait(250);
        check("albumInsert",
              w.queue.current == 1 && w.queue.songs[2].path == c && w.queue.songs[3].path == b);
        w.removeRows({1, 2});
        QTest::qWait(250);
        check("removeCurrent", w.queue.current == 1 && w.queue.path() == b);
        w.play(0, false);
        for (auto file : directory.entryList(QDir::Files)) {
            auto path = directory.filePath(file);
            w.queue.replace({path}, 0);
            w.play(0);
            limit.restart();
            while (!w.loaded && limit.elapsed() < 3500)
                QTest::qWait(25);
            QTest::qWait(140);
            check("decode_" + file, w.loaded && w.playing && w.left->progress->pos > 0);
        }
        w.queue.replace(w.library, 1);
        w.play(1, false);
        QTest::qWait(200);
        w.resize(1200, 850);
        QTest::qWait(120);
        check("resize", w.left->width() == 579);
        w.resize(983, 760);
        QTimer::singleShot(200, [&] {
            if (auto d = qobject_cast<QDialog *>(QApplication::activeModalWidget())) {
                d->findChild<QComboBox *>()->setCurrentIndex(1);
                d->findChild<QSlider *>()->setValue(0);
                d->accept();
            }
        });
        click(w.left->btn["settings"]);
        check("language", lang == "zh" && w.tabs[0]->text() == tx("library"));
        w.grab().save(root + "/zh.png");
        auto selected = w.queue.path();
        auto before = w.queue.songs.size();
        w.cfg["auto_resume"] = true;
        w.seek(2000);
        QTest::qWait(200);
        w.close();
        QTest::qWait(100);
        auto stored = object(readFile(config + "/settings.json"));
        check("sessionSave", stored["last_track_path"] == selected &&
                                 stored["last_queue_index"].toInt() == 1 &&
                                 playlist(config + "/queue.m3u8").size() == before);
        w.show();
        w.scan();
        limit.restart();
        while (w.scanning && limit.elapsed() < 15000)
            QTest::qWait(20);
        check("asyncRescan", !w.scanning && w.library.size() == 240);
    }
    w.close();
    QThreadPool::globalInstance()->waitForDone();
    return 0;
}

