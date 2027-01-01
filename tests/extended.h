#pragma once
// These tests run outside benchmark sampling and only touch the isolated test root.
inline void extra(Window &w, Obj &report) {
    auto check = [&](Str key, bool ok) {
        report[key] = ok;
        save(root + "/extended.json", json(report));
    };
    auto click = [](QWidget *b) { QTest::mouseClick(b, Qt::LeftButton); };
    if (qEnvironmentVariableIsSet("WM_TEST_VISIBLE")) {
        auto button = w.left->btn["settings"];
        auto center = button->rect().center();
        QEnterEvent enter(center, button->mapTo(&w, center), button->mapToGlobal(center));
        QApplication::sendEvent(button, &enter);
        auto tip = []() -> QWidget * {
            for (auto popup : QApplication::topLevelWidgets())
                if (popup->windowType() == Qt::ToolTip && popup->isVisible())
                    return popup;
            return nullptr;
        };
        QTest::qWait(250);
        bool delayed = !tip();
        QTest::qWait(500);
        auto popup = tip();
        if (popup)
            popup->grab().save(root + "/tooltip.png");
        check("tooltipShow", delayed && popup && popup->width() <= 320);
        QEvent leave(QEvent::Leave);
        QApplication::sendEvent(button, &leave);
        QTest::qWait(300);
        check("tooltipHide", !tip());
    }
    auto dialog = [](Str name) {
        QTimer::singleShot(100, [name] {
            if (auto d = qobject_cast<QInputDialog *>(QApplication::activeModalWidget())) {
                d->setTextValue(name);
                d->accept();
            }
        });
    };
    auto a = w.library[0], b = w.library[1];
    Paths pair = {a, b, a};
    w.queue.replace(pair, 0);
    w.play(0, false);
    QTest::qWait(450);
    w.view(3);
    auto name = "WM-Test-" + QUuid::createUuid().toString(QUuid::Id128);
    auto file = w.lists + "/" + name + ".m3u8";
    dialog(name);
    click(w.pages[3].buttons["save_as_playlist"]);
    check("playlistCreate", playlist(file) == pair);
    w.view(5);
    auto list = w.pages[5].list;
    auto action = [&](Str title, int index) {
        auto found = list->findItems(title, Qt::MatchExactly);
        if (found.empty())
            return;
        list->scrollToItem(found.first());
        QTest::qWait(60);
        QTimer::singleShot(90, [index] {
            if (auto menu = qobject_cast<QMenu *>(QApplication::activePopupWidget())) {
                menu->setActiveAction(menu->actions()[index]);
                QTest::keyClick(menu, Qt::Key_Return);
            }
        });
        if (index == 1)
            QTimer::singleShot(170, [&] { dialog(name + "-copy"); });
        if (index == 2)
            QTimer::singleShot(220, [] {
                if (auto box = qobject_cast<QMessageBox *>(QApplication::activeModalWidget()))
                    box->button(QMessageBox::Yes)->click();
            });
        w.contextMenu(5, list->visualItemRect(found.first()).center());
    };
    action(name, 1);
    auto renamed = w.lists + "/" + name + "-copy.m3u8";
    check("playlistRename", !QFileInfo::exists(file) && playlist(renamed) == pair);
    action(name + "-copy", 0);
    QTest::qWait(300);
    check("playlistLoad",
          w.stack->currentIndex() == 3 && w.queue.paths(w.queue.songs) == pair && w.playing);
    w.view(5);
    action(name + "-copy", 2);
    check("playlistDelete",
          !QFileInfo::exists(renamed) && QFileInfo::exists(a) && QFileInfo::exists(b));
    w.view(0);
    w.pages[0].input->setText("track 001");
    QTest::qWait(200);
    check("titleFilter", w.pages[0].list->count() == 4);
    w.pages[0].input->clear();
    QTest::qWait(160);
    w.queue.excluded = {a};
    w.cfg["shuffle_excluded_items"] = w.exclusionItems();
    QTimer::singleShot(200, [&] {
        if (auto d = qobject_cast<QDialog *>(QApplication::activeModalWidget())) {
            auto tabs = d->findChild<QTabWidget *>();
            for (int i = 0; i < tabs->count(); i++)
                tabs->setCurrentIndex(i);
            tabs->setCurrentIndex(0);
            for (auto button : d->findChildren<QPushButton *>())
                if (button->text() == tx("exempt_all"))
                    button->click();
            d->accept();
        }
    });
    click(w.left->btn["settings"]);
    check("exemptAll", w.queue.excluded.empty());
    auto backend = w.mpv.eventReceived;
    Arr transitions;
    w.mpv.eventReceived = [&](Obj event) {
        if (event.contains("event") && event["event"] != "property-change")
            transitions.append(event);
        backend(event);
    };
    auto ape = QDir::toNativeSeparators(root + "/../ape/silence.ape");
    auto track = w.track(ape);
    check("apeMetadata", track["duration_ms"].toInt() == 1000 &&
                         track["sample_rate"].toInt() == 44100);
    w.queue.replace({ape}, 0);
    w.play(0);
    w.backend({{"event","end-file"},{"reason","eof"}});
    check("lateEof", w.playing && !w.loaded && w.queue.path()==ape);
    QTest::qWait(450);
    check("apePlayback", w.loaded && w.playing && w.left->progress->pos > 0);
    for (Str extension : {"dsf", "dff"}) {
        auto path = QDir::toNativeSeparators(root + "/../dsd/test." + extension);
        auto meta = w.track(path);
        w.queue.replace({path}, 0);
        w.play(0);
        QTest::qWait(900);
        report[extension + "State"] = Obj{{"metadata",meta},{"loaded",w.loaded},{"playing",w.playing},{"position",w.left->progress->pos},{"events",transitions}};
        check("dsd_" + extension, meta["duration_ms"].toInt() > 1500 && w.loaded && w.playing &&
                                      w.left->progress->pos > 0);
    }
    w.mpv.eventReceived = backend;
    w.queue.replace(pair, 1);
    w.play(1, false);
    QTest::qWait(400);
    w.seek(3000);
    QTest::qWait(300);
    w.cfg["auto_resume"] = true;
    w.view(3);
    w.close();
    QThreadPool::globalInstance()->waitForDone();
    check("savedQueue", playlist(config + "/queue.m3u8") == pair);
}
