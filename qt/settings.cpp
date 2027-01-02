#include "window.h"
class SettingsTabs : public QTabWidget {
    void paintEvent(QPaintEvent *) override {
        if (currentIndex() < 0)
            return;
        QStyleOptionTabWidgetFrame o;
        initStyleOption(&o);
        auto pane = QRectF(style()->subElementRect(QStyle::SE_TabWidgetTabPane, &o, this))
                        .adjusted(.5, .5, -.5, -.5);
        auto tab = QRectF(tabBar()->tabRect(currentIndex()).translated(tabBar()->pos()))
                       .adjusted(.5, .5, -2.5, -2.5);
        double l = tab.left(), r = tab.right(), t = tab.top(), y = pane.top(), x = pane.left(),
               b = pane.bottom(), end = pane.right();
        QPainterPath p;
        p.moveTo(l + 4, t);
        p.lineTo(r - 4, t);
        p.quadTo(r, t, r, t + 4);
        p.lineTo(r, y - 4);
        p.quadTo(r, y, r + 4, y);
        p.lineTo(end - 4, y);
        p.quadTo(end, y, end, y + 4);
        p.lineTo(end, b - 4);
        p.quadTo(end, b, end - 4, b);
        p.lineTo(x + 4, b);
        p.quadTo(x, b, x, b - 4);
        if (l > x + 8) {
            p.lineTo(x, y + 4);
            p.quadTo(x, y, x + 4, y);
            p.lineTo(l - 4, y);
            p.quadTo(l, y, l, y - 4);
        }
        p.lineTo(l, t + 4);
        p.quadTo(l, t, l + 4, t);
        p.closeSubpath();
        QPainter painter(this);
        painter.setRenderHint(QPainter::Antialiasing);
        painter.setPen(QColor("#333"));
        painter.setBrush(Qt::black);
        painter.drawPath(p);
    }
};
void Window::settings() {
    QDialog d(this);
    d.setWindowTitle(tx("settings"));
    d.setMinimumSize(620, 500);
    d.setStyleSheet(settingsStyle);
    auto outer = new QVBoxLayout(&d);
    auto tab = new SettingsTabs;
    outer->addWidget(tab, 1);
    auto page = [&](Str key) {
        auto w = new QWidget;
        tab->addTab(w, tx(key));
        auto l = new QVBoxLayout(w);
        l->setSpacing(10);
        return l;
    };
    auto button = [](Str key, QLayout *l) {
        auto b = new QPushButton(tx(key));
        b->setStyleSheet(buttonStyle);
        b->setCursor(Qt::PointingHandCursor);
        l->addWidget(b);
        return b;
    };
    auto play = page("playback");
    auto formPlay = new QFormLayout;
    formPlay->setContentsMargins(0, 0, 0, 0);
    play->addLayout(formPlay);
    auto wrap = new QWidget;
    auto line = new QHBoxLayout(wrap);
    line->setContentsMargins(0, 0, 0, 0);
    formPlay->addRow(tx("volume"), wrap);
    auto slider = new QSlider(Qt::Horizontal);
    slider->setRange(0, 100);
    slider->setValue(volume);
    line->addWidget(slider);
    auto value = new QLabel(Str::number(volume) + "%");
    line->addWidget(value);
    int old = volume;
    connect(slider, &QSlider::valueChanged, &d, [=, this](int v) {
        setVolume(v);
        value->setText(Str::number(v) + "%");
    });
    auto resume = new QCheckBox(tx("auto_resume"));
    resume->setChecked(cfg["auto_resume"].toBool());
    formPlay->addRow(resume);
    auto chain = new QCheckBox(tx("album_continuation"));
    chain->setChecked(cfg["album_continuation"].toBool(true));
    chain->setToolTip(tx("album_continuation_hint"));
    formPlay->addRow(chain);
    auto separator = new QFrame;
    separator->setFrameShape(QFrame::HLine);
    separator->setStyleSheet("color:#333;");
    play->addWidget(separator);
    auto heading = new QLabel(tx("shuffle_excluded_tracks"));
    heading->setStyleSheet("font-weight:bold;");
    play->addWidget(heading);
    auto exclusionsBox = new QFrame;
    exclusionsBox->setObjectName("exclusionsBox");
    exclusionsBox->setStyleSheet(
        "QFrame#exclusionsBox{background:#000;border:1px solid #333;border-radius:4px;}");
    auto exclusionsLayout = new QVBoxLayout(exclusionsBox);
    exclusionsLayout->setContentsMargins(8, 7, 4, 7);
    exclusionsLayout->setSpacing(0);
    auto exclusions = new List;
    exclusions->setItemDelegate(new Rows(exclusions, true));
    exclusions->setSelectionMode(QListWidget::ExtendedSelection);
    exclusions->setHorizontalScrollBarPolicy(Qt::ScrollBarAlwaysOff);
    exclusions->setVerticalScrollMode(QAbstractItemView::ScrollPerPixel);
    exclusions->setMouseTracking(true);
    exclusions->setStyleSheet(
        "QListWidget{background:#000;border:none;border-radius:0;padding:0;}");
    exclusionsLayout->addWidget(exclusions);
    play->addWidget(exclusionsBox, 1);
    auto bar = new QHBoxLayout;
    play->addLayout(bar);
    auto one = button("exempt", bar), all = button("exempt_all", bar);
    bar->addStretch();
    auto remove = [](QListWidget *list) {
        for (auto item : list->selectedItems())
            if (!item->data(Qt::UserRole).toBool())
                delete item;
    };
    Arr entries = exclusionItems();
    auto refreshExcluded = [&] {
        exclusions->clear();
        one->setEnabled(false);
        all->setEnabled(!entries.empty());
        for (Str kind : {"artist", "album", "song"}) {
            int n = 0;
            for (QJsonValue x : entries)
                if (x["kind"] == kind)
                    n++;
            if (!n)
                continue;
            auto head = new QListWidgetItem(tx(kind + "_header", n), exclusions);
            head->setData(Heading, true);
            head->setFlags(Qt::NoItemFlags);
            for (int i = 0; i < entries.size(); i++) {
                auto x = entries.at(i);
                if (x["kind"] != kind)
                    continue;
                auto paths = x["paths"].toVariant().toStringList();
                auto t = track(paths.value(0));
                auto name = kind == "song" ? t["title"].toString() : x[kind].toString();
                auto item = new QListWidgetItem(name, exclusions);
                if (kind == "song")
                    item->setToolTip(paths.value(0));
                item->setData(PathsRole, paths);
                item->setData(Position, i);
                QSet<Str> albums;
                for (auto path : paths)
                    albums.insert(track(path)["album"].toString());
                auto label = kind == "song"
                                 ? t["artist"].toString() + " - " + t["album"].toString()
                                 : tx(kind == "album" ? "artist_track_count" : "album_track_count")
                                       .replace("{artist}", x["artist"].toString())
                                       .replace("{albums}", Str::number(albums.size()))
                                       .replace("{tracks}", Str::number(paths.size()));
                item->setData(Subtitle, label);
                item->setData(HighRes, kind != "artist" && hr(t));
            }
        }
    };
    refreshExcluded();
    connect(exclusions, &QListWidget::itemSelectionChanged, &d,
            [=] { one->setEnabled(!exclusions->selectedItems().empty()); });
    connect(one, &QPushButton::clicked, &d, [&] {
        QList<int> ids;
        for (auto it : exclusions->selectedItems())
            ids << it->data(Position).toInt();
        std::sort(ids.begin(), ids.end(), std::greater<int>());
        for (auto k : ids)
            entries.removeAt(k);
        refreshExcluded();
    });
    connect(new QShortcut(Qt::Key_Delete, exclusions), &QShortcut::activated, one,
            &QPushButton::click);
    connect(all, &QPushButton::clicked, &d, [&] {
        entries = {};
        refreshExcluded();
    });
    auto source = [&](bool music) {
        auto l = page(music ? "library" : "playlists");
        auto hint = new QLabel(tx(music ? "library_sources_hint" : "playlist_sources_hint"));
        l->setSpacing(8);
        hint->setStyleSheet("color:#888;");
        hint->setWordWrap(true);
        l->addWidget(hint);
        auto list = new QListWidget;
        l->addWidget(list);
        list->setSelectionMode(QListWidget::ExtendedSelection);
        Str base = music ? root + "/library" : lists;
        auto defaults =
            music ? Paths{base} : QDir(base).entryList({"*.m3u", "*.m3u8"}, QDir::Files);
        for (auto path : defaults) {
            auto item = new QListWidgetItem(
                music ? tx("default_path").replace("{path}", QDir::toNativeSeparators(path))
                      : QDir::toNativeSeparators(base + "/" + path),
                list);
            item->setData(Qt::UserRole, true);
            item->setToolTip(QDir::toNativeSeparators(music ? path : base + "/" + path));
        }
        auto addPath = [list](Str path) {
            (new QListWidgetItem(path, list))->setToolTip(path);
        };
        for (auto path : cfg[music ? "library_folders" : "playlist_locations"].toVariant().toStringList())
            addPath(path);
        auto row = new QHBoxLayout;
        l->addLayout(row);
        connect(
            button(music ? "add_folder" : "add_playlist_file", row), &QPushButton::clicked, &d,
            [=, &d] {
                Paths paths =
                    music ? Paths{QFileDialog::getExistingDirectory(&d, tx("choose_library_root"))}
                          : QFileDialog::getOpenFileNames(&d, tx("choose_playlist_file"), {},
                                                          tx("m3u_playlist_filter"));
                for (auto path : paths)
                    if (!path.isEmpty() && list->findItems(path, Qt::MatchExactly).empty())
                        addPath(path);
            });
        auto drop = button("remove_selected", row);
        drop->setEnabled(false);
        connect(list, &QListWidget::itemSelectionChanged, &d, [=] {
            auto item = list->currentItem();
            drop->setEnabled(item && !item->data(Qt::UserRole).toBool());
        });
        connect(drop, &QPushButton::clicked, &d, [=] { remove(list); });
        row->addStretch();
        return list;
    };
    auto music = source(true), playlists = source(false);
    auto general = page("general");
    auto form = new QFormLayout;
    general->addLayout(form);
    auto language = new QComboBox;
    language->addItems({tx("language_en"), tx("language_zh")});
    language->setCurrentIndex(lang.startsWith("zh"));
    form->addRow(tx("language"), language);
    general->addStretch();
    auto about = new QLabel(tx("about"));
    about->setObjectName("settingsAbout");
    about->setWordWrap(true);
    general->addWidget(about);
    separator = new QFrame;
    separator->setFrameShape(QFrame::HLine);
    separator->setStyleSheet("color:#333;");
    general->addWidget(separator);
    auto resetButton = button("factory_reset", general);
    resetButton->setStyleSheet("QPushButton{background:#1a0505;border:1px solid #5a1a1a;"
        "padding:5px 12px;border-radius:4px;color:#FF6B6B;}"
        "QPushButton:hover{background:#2a0808;border-color:#E63946;color:#FFF;}");
    connect(resetButton, &QPushButton::clicked, &d, [&] {
        if (QMessageBox::question(&d, tx("factory_reset_title"), tx("factory_reset_confirm"),
                                  QMessageBox::Yes | QMessageBox::Cancel, QMessageBox::Cancel) ==
            QMessageBox::Yes) {
            reset = true;
            d.reject();
        }
    });
    auto box = new QDialogButtonBox(QDialogButtonBox::Ok | QDialogButtonBox::Cancel);
    auto footer = new QHBoxLayout;
    footer->setContentsMargins(0, 0, 8, 0);
    footer->addStretch();
    footer->addWidget(box);
    outer->addLayout(footer);
    connect(box, &QDialogButtonBox::accepted, &d, &QDialog::accept);
    connect(box, &QDialogButtonBox::rejected, &d, &QDialog::reject);
    for (auto b : box->buttons())
        b->setStyleSheet(primaryStyle);
    if (!d.exec()) {
        setVolume(old);
        if (reset) {
            QThreadPool::globalInstance()->waitForDone();
            for (Str f :
                 {"settings.json", "library_cache.json", "queue.m3u8", "queue_original.m3u8"})
                QFile::remove(config + "/" + f);
            close();
        }
        return;
    }
    auto items = [](QListWidget *l) {
        Paths paths;
        for (int i = 0; i < l->count(); i++)
            if (!l->item(i)->data(Qt::UserRole).toBool())
                paths << l->item(i)->text();
        return paths;
    };
    cfg["auto_resume"] = resume->isChecked();
    cfg["album_continuation"] = chain->isChecked();
    cfg["shuffle_excluded_items"] = entries;
    queue.excluded.clear();
    for (QJsonValue x : entries)
        queue.excluded << x["paths"].toVariant().toStringList();
    queue.excluded.removeDuplicates();
    cfg["library_folders"] = Arr::fromStringList(items(music));
    cfg["playlist_locations"] = Arr::fromStringList(items(playlists));
    lang = language->currentIndex() ? "zh" : "en";
    cfg["language"] = lang;
    auto prev = folders;
    sources();
    translate();
    display();
    refresh(stack->currentIndex());
    if (prev != folders)
        scan();
}
Arr Window::exclusionItems() {
    Arr result;
    QSet<Str> covered;
    for (Str kind : {"artist", "album", "song"})
        for (QJsonValue item : cfg["shuffle_excluded_items"].toArray()) {
            if (item["kind"] != kind)
                continue;
            auto paths = item["paths"].toVariant().toStringList();
            if (paths.empty() || !std::all_of(paths.cbegin(), paths.cend(),
                                              [&](auto &s) { return queue.hidden(s); }))
                continue;
            if (std::all_of(paths.cbegin(), paths.cend(),
                            [&](auto &s) { return covered.contains(s.toLower()); }))
                continue;
            result.append(item);
            for (auto p : paths)
                covered.insert(p.toLower());
        }
    for (auto path : queue.excluded)
        if (!covered.contains(path.toLower()))
            result.append(Obj{{"kind", "song"}, {"path", path}, {"paths", Arr{path}}});
    return result;
}
