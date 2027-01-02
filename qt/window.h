#pragma once
#include "widgets.h"
#include "queue.h"
#include "lyrics.h"

class DirectoryLabel : public QLabel {
    QSize sizeHint() const override { return {0, qMax(14, fontMetrics().height()) + 12}; }
    QSize minimumSizeHint() const override { return sizeHint(); }
    void paintEvent(QPaintEvent *) override {
        QPainter painter(this);
        painter.setPen(palette().color(foregroundRole()));
        auto rect = contentsRect();
        painter.drawText(rect, Qt::AlignLeft | Qt::AlignVCenter,
                         fontMetrics().elidedText(text(), Qt::ElideRight, rect.width()));
    }
};

class ElidedLabel : public QLabel {
    QSize minimumSizeHint() const override { return {0, QLabel::minimumSizeHint().height()}; }
    void paintEvent(QPaintEvent *) override {
        QPainter p(this);
        p.setPen(palette().color(foregroundRole()));
        auto r = contentsRect();
        p.drawText(r, Qt::AlignLeft | Qt::AlignVCenter,
                   fontMetrics().elidedText(text(), Qt::ElideRight, r.width()));
    }
};

struct Page {
    QWidget *widget = new QWidget;
    QLabel *title = new QLabel, *count = new QLabel, *directory = new DirectoryLabel;
    QLineEdit *input = new QLineEdit;
    QHBoxLayout *actions = new QHBoxLayout;
    List *list = new List;
    QVBoxLayout *layout;
    QHash<Str, QPushButton *> buttons;
    QPushButton *add(Str key) {
        auto b = new QPushButton(tx(key));
        buttons[key] = b;
        b->setStyleSheet(buttonStyle);
        b->setCursor(Qt::PointingHandCursor);
        actions->addWidget(b);
        return b;
    }
    QWidget *detailBox = nullptr, *heading = nullptr;
    QFrame *listBox = nullptr;
    QVBoxLayout *listLayout = nullptr;
    QLabel *art = nullptr, *detailTitle = nullptr, *subtitle = nullptr;
    void detail(bool active, Str name, Str sub, Paths thumbs, bool collage = false) {
        layout->setContentsMargins(20, active ? 16 : 6, 20, 16);
        heading->setVisible(!active);
        detailBox->setVisible(active);
        if (listBox) {
            if (active) {
                listBox->setStyleSheet(
                    "QFrame#listBox{background:#000;border:1px solid #1A1A1A;border-radius:4px;}");
                listLayout->setContentsMargins(8, 7, 4, 7);
                list->setStyleSheet("QListWidget{background:#000;border:none;border-radius:0;padding:0;}");
            } else {
                listBox->setStyleSheet("QFrame#listBox{background:transparent;border:none;}");
                listLayout->setContentsMargins(0, 0, 0, 0);
                list->setStyleSheet("QListWidget{padding-left:1px;padding-right:1px;}");
            }
        }
        if (!active)
            return;
        detailTitle->setText(name);
        subtitle->setText(sub);
        art->clear();
        if (thumbs.empty()) {
            art->setText(tx("no_cover"));
        } else if (!collage) {
            QPixmap pix(thumb(thumbs.first()));
            if (pix.isNull())
                art->setText(tx("no_cover"));
            else
                art->setPixmap(pix.scaled(80, 80, Qt::KeepAspectRatio, Qt::SmoothTransformation));
        } else {
            QPixmap canvas(80, 80);
            canvas.fill(QColor("#222"));
            QPainter p(&canvas);
            p.setRenderHint(QPainter::SmoothPixmapTransform);
            for (int j = 0; j < 4; j++) {
                QRect box(j % 2 * 40, j / 2 * 40, 40, 40);
                QPixmap pic;
                auto path = thumbs.value(j);
                if (!path.isEmpty() && pic.load(thumb(path)))
                    p.drawPixmap(box, pic);
                else {
                    p.fillRect(box, QColor("#222"));
                    p.setPen(QColor("#555"));
                    p.drawText(box, Qt::AlignCenter, "♪");
                }
            }
            art->setPixmap(canvas);
        }
    }
    void build(int i) {
        layout = new QVBoxLayout(widget);
        layout->setContentsMargins(20, 6, 20, 16);
        layout->setSpacing(i == 4 ? 6 : 10);
        heading = new QWidget;
        auto header = new QVBoxLayout(heading);
        header->setSpacing(6);
        header->setContentsMargins(0, 0, 0, 0);
        layout->addWidget(heading);
        auto line = new QHBoxLayout;
        line->addWidget(title);
        line->addStretch();
        line->addWidget(count);
        header->addLayout(line);
        title->setStyleSheet("font-size:20px;font-weight:bold;");
        count->setStyleSheet("color:#9E9E9E;");
        actions->setSpacing(6);
        header->addLayout(actions);
        actions->addWidget(input, 1);
        input->setClearButtonEnabled(true);
        input->setVisible(i < 4);
        actions->addWidget(directory);
        directory->setStyleSheet("color:#666;");
        directory->setVisible(i == 5);
        directory->setSizePolicy(QSizePolicy::Ignored, QSizePolicy::Fixed);
        if (i == 0)
            add("scan_library");
        if (i == 3) {
            add("save_as_playlist");
            add("clear");
        }
        if (i == 1 || i == 2 || i == 5) {
            detailBox = new QWidget;
            detailBox->hide();
            auto h = new QHBoxLayout(detailBox);
            h->setContentsMargins(3, 0, 0, 0);
            h->setSpacing(16);
            art = new QLabel;
            art->setFixedSize(80, 80);
            art->setStyleSheet("background-color:#222;border-radius:4px;");
            art->setAlignment(Qt::AlignCenter);
            h->addWidget(art);
            auto col = new QVBoxLayout;
            col->setContentsMargins(0, 0, 0, 0);
            col->setSpacing(1);
            detailTitle = new ElidedLabel;
            subtitle = new ElidedLabel;
            detailTitle->setStyleSheet("font-size:20px;font-weight:bold;color:#FFFFFF;");
            subtitle->setStyleSheet("color:#AAA;font-size:15px;");
            col->addWidget(detailTitle);
            col->addWidget(subtitle);
            col->addStretch(1);
            auto btnRow = new QHBoxLayout;
            btnRow->setContentsMargins(0, 0, 0, 0);
            btnRow->setSpacing(8);
            auto playBtn = new QPushButton(tx("play"));
            playBtn->setCursor(Qt::PointingHandCursor);
            playBtn->setStyleSheet(
                "QPushButton{background:#E63946; color:#FFF; border:none; padding:5px 16px;"
                " border-radius:4px; font-weight:bold; font-size:12px;}"
                "QPushButton:hover{background:#d62828;}");
            buttons["play"] = playBtn;
            auto shufBtn = new ShuffleButton;
            shufBtn->setToolTip(tx("shuffle_play"));
            int bh = playBtn->sizeHint().height();
            shufBtn->setFixedSize(bh + 6, bh);
            buttons["shuffle_play"] = shufBtn;
            btnRow->addWidget(playBtn);
            btnRow->addWidget(shufBtn);
            btnRow->addStretch();
            col->addLayout(btnRow);
            h->addLayout(col, 1);
            layout->addWidget(detailBox);
        }
        list->setStyleSheet("QListWidget{padding-left:1px;padding-right:1px;}");
        list->setHorizontalScrollBarPolicy(Qt::ScrollBarAlwaysOff);
        list->setVerticalScrollMode(QAbstractItemView::ScrollPerPixel);
        list->setMouseTracking(true);
        list->setItemDelegate(new Rows(list));
        list->setSelectionMode(QAbstractItemView::ExtendedSelection);
        list->setContextMenuPolicy(Qt::CustomContextMenu);
        if (i == 1 || i == 2 || i == 5) {
            listBox = new QFrame;
            listBox->setObjectName("listBox");
            listBox->setStyleSheet("QFrame#listBox{background:transparent;border:none;}");
            listLayout = new QVBoxLayout(listBox);
            listLayout->setContentsMargins(0, 0, 0, 0);
            listLayout->setSpacing(0);
            listLayout->addWidget(list);
            layout->addWidget(listBox, 1);
        } else {
            layout->addWidget(list, 1);
        }
    }
};
extern "C" bool wm_media_start(quintptr);
extern "C" void wm_media_stop();
extern "C" qint64 wm_media_poll();
extern "C" void wm_media_cover(const char *, size_t);
struct Window : QMainWindow {
    bool media = false;
    void publish(bool changed = false);
    ~Window() { wm_media_stop(); }
    Player *left = new Player;
    Tab *tabs[6];
    Page pages[6];
    QStackedWidget *stack = new QStackedWidget;
    Paths names = {"library", "artists", "albums", "queue", "lyrics", "playlists"};
    Obj cfg = object(readFile(config + "/settings.json"));
    Str cache = config + "/library_cache.json", lists = root + "/playlists";
    QHash<Str, Obj> tracks;
    Paths library, folders;
    Str artist, album, albumArtist, openPlaylist, openPlaylistName;
    bool fromArtist = false;
    Arr groups;
    int volume = 100;
    LyricsCanvas *canvas = new LyricsCanvas;
    bool playing = false, scanning = false, reset = false, loaded = false;
    Queue queue;
    Mpv mpv;
    Str preload;

    QProgressBar *progress = new QProgressBar;
    Obj track(Str path) {
        if (!tracks.contains(path))
            tracks[path] = object(request("track", path.toUtf8()));
        return tracks.value(path);
    }
    qreal frameRatio = devicePixelRatioF();
    bool event(QEvent *e) override;
    explicit Window() {
#ifdef WM_QA
        // winId() below creates the native window before show().
        if (!qEnvironmentVariableIsSet("WM_TEST_VISIBLE")) {
            setScreen(QGuiApplication::primaryScreen());
            move(screen()->availableGeometry().topLeft() + QPoint(50, 50));
        }
#endif
        lang = cfg["language"].toString("en");
        setWindowTitle("WMplayer");
        setMinimumSize(983, 760);
        resize(983, 760);
        setStyleSheet(globalStyle);
        auto center = new QWidget;
        setCentralWidget(center);
        auto layout = new QHBoxLayout(center);
        layout->setContentsMargins(0, 0, 0, 0);
        layout->setSpacing(0);
        layout->addWidget(left);
        auto sep = new QWidget;
        sep->setFixedWidth(1);
        sep->setStyleSheet("background:#333;");
        layout->addWidget(sep);
        auto right = new QVBoxLayout;
        right->setSpacing(0);
        layout->addLayout(right, 1);
        auto bar = new QWidget;
        auto row = new QHBoxLayout(bar);
        row->setContentsMargins(12, 4, 12, 0);
        row->setSpacing(0);
        right->addWidget(bar);
        right->addWidget(stack, 1);
        for (int i = 0; i < 6; i++) {
            tabs[i] = new Tab;
            row->addWidget(tabs[i]);
            connect(tabs[i], &QPushButton::clicked, this, [this, i] {
                if (i == 1)
                    artist.clear();
                if (i == 2)
                    album.clear();
                if (i == 5) {
                    openPlaylist.clear();
                    openPlaylistName.clear();
                }
                fromArtist = false;
                view(i);
            });
            auto &p = pages[i];
            p.build(i);
            stack->addWidget(p.widget);
            auto delay = new QTimer(this);
            delay->setInterval(90);
            delay->setSingleShot(true);
            connect(p.input, &QLineEdit::textChanged, this, [delay] { delay->start(); });
            connect(delay, &QTimer::timeout, this, [this, i] { refresh(i, true); });
            connect(p.input, &QLineEdit::returnPressed, p.list, &QListWidget::scrollToTop);
            connect(p.list, &QListWidget::itemDoubleClicked, this,
                    [this, i](auto item) { activate(i, item); });
            connect(p.list, &QListWidget::customContextMenuRequested, this,
                    [this, i](QPoint pt) { contextMenu(i, pt); });
        }
        row->addStretch();
        progress->hide();
        pages[0].layout->insertWidget(1, progress);
        pages[4].list->hide();
        pages[4].layout->addWidget(canvas, 1);
        canvas->jump = [this](int ms) { seek(ms); };
        QDir().mkpath(lists);
        QDir().mkpath(config);
        sources();
        wire();
        translate();
        mpv.eventReceived = [this](Obj e) { backend(e); };
        media = wm_media_start(winId());
        if (media) {
            auto events = new QTimer(this);
            connect(events, &QTimer::timeout, this, [this] {
                auto command = wm_media_poll();
                switch (command) {
                case -11:
                    next();
                    break;
                case -12:
                    prev();
                    break;
                case -13:
                    mpv.send({"stop"});
                    playing = loaded = false;
                    position(0);
                    display();
                    break;
                case -46:
                    if (!playing)
                        toggle();
                    break;
                case -47:
                    if (playing)
                        toggle();
                    break;
                default:
                    if (command >= 0)
                        seek(int(command));
                }
            });
            events->start(50);
            auto clock = new QTimer(this);
            connect(clock, &QTimer::timeout, this, [this] {
                if (playing)
                    publish();
            });
            clock->start(1000);
        }
        mpv.start(media, [this] { statusBar()->showMessage("mpv.exe unavailable"); });
        setVolume(cfg["volume"].toInt(100));
        installLibrary(ScanResult(request("load", scanArgs())));
        queue.repeat = cfg["repeat"].toString("none");
        queue.excluded = cfg["shuffle_excluded_paths"].toVariant().toStringList();
        auto saved = playlist(config + "/queue.m3u8");
        int last = cfg["last_queue_index"].toInt(-1);
        Str path = cfg["last_track_path"].toString();
        if (last < 0 || saved.value(last) != path)
            last = saved.indexOf(path);
        queue.restore(saved, playlist(config + "/queue_original.m3u8"), last,
                      cfg["shuffled"].toBool());
        if (queue.current >= 0)
            play(0, false, cfg["auto_resume"].toBool() ? cfg["last_position_ms"].toInt() : 0);
        else
            display();
        if (cfg.contains("window_geometry"))
            restoreGeometry(QByteArray::fromBase64(cfg["window_geometry"].toString().toLatin1()));
        view(qBound(0, cfg["right_panel_state"].toObject()["view"].toInt(3), 5));
        if (library.empty() && !folders.empty())
            scan();
    }
    void resizeEvent(QResizeEvent *e) override {
        QMainWindow::resizeEvent(e);
        left->setFixedWidth(qMax(280, qMin(height() - 271, (width() - 1) / 2)));
    }
    void sources() {
        folders = cfg["library_folders"].toVariant().toStringList();
        if (QFileInfo(root + "/library").isDir())
            folders.prepend(QDir::toNativeSeparators(root + "/library"));
        folders.removeDuplicates();
    }
    QByteArray scanArgs() {
        return json(Obj{{"cache", cache}, {"folders", Arr::fromStringList(folders)}});
    }
    void scan() {
        if (scanning)
            return;
        scanning = true;
        pages[0].buttons["scan_library"]->setEnabled(false);
        progress->setRange(0, 0);
        progress->setFormat(tx("scanning"));
        progress->show();
        auto watcher = new QFutureWatcher<ScanResult>(this);
        connect(watcher, &QFutureWatcher<ScanResult>::progressRangeChanged, progress,
                &QProgressBar::setRange);
        connect(watcher, &QFutureWatcher<ScanResult>::progressValueChanged, this, [this](int n) {
            progress->setValue(n);
            progress->setFormat(tx("scan_progress").replace("{done}", "%v").replace("{total}", "%m"));
        });
        connect(watcher, &QFutureWatcher<ScanResult>::finished, this, [this, watcher] {
            auto result = watcher->result();
            watcher->deleteLater();
            scanning = false;
            pages[0].buttons["scan_library"]->setEnabled(true);
            progress->hide();
            if (reset || result.data.isEmpty())
                return;
            if (result.changed)
                save(cache, result.data);
            installLibrary(result);
            for (int i : {0, 1, 2, 3})
                refresh(i);
        });
        watcher->setFuture(QtConcurrent::run([args = scanArgs(), path = cache](QPromise<ScanResult> &promise) {
            ScanResult result(request("scan", args));
            result.changed = readFile(path) != result.data;
            thumbnails(result.tracks, &promise);
            promise.addResult(std::move(result));
        }));
    }
    void installLibrary(const ScanResult &result) {
        tracks.clear();
        library.clear();
        for (QJsonValue t : result.tracks)
            tracks[t["path"].toString()] = t.toObject();
        for (QJsonValue t : array(request("index", result.data)))
            library << t.toString();
        groups = array(request("search", ""));
    }
    void translate() {
        for (int i = 0; i < 6; i++) {
            auto &p = pages[i];
            tabs[i]->setText(tx(names[i]));
            p.title->setText(tx(names[i]));
            p.input->setPlaceholderText(tx("search_" + names[i]));
            for (auto it = p.buttons.begin(); it != p.buttons.end(); ++it)
                if (it.key() == "shuffle_play")
                    it.value()->setToolTip(tx(it.key()));
                else
                    it.value()->setText(tx(it.key()));
        }
        for (Str n : {"folder", "library", "back", "settings", "shuffle", "repeat"})
            left->btn[n]->setToolTip(tx(n == "folder"    ? "library"
                                        : n == "library" ? "lyrics"
                                        : n == "back"    ? "back_to_queue"
                                                         : n));
        syncBackTip();
        canvas->update();
    }
    bool inDetail() const {
        int cur = stack->currentIndex();
        return (cur == 1 && !artist.isEmpty()) || (cur == 2 && !album.isEmpty()) ||
               (cur == 5 && !openPlaylist.isEmpty());
    }
    void syncBackTip() { left->btn["back"]->setToolTip(tx(inDetail() ? "back" : "back_to_queue")); }
    void view(int i) {
        stack->setCurrentIndex(i);
        tabs[i]->setChecked(true);
        refresh(i, !pages[i].input->text().trimmed().isEmpty());
        syncBackTip();
    }
    void wire();
    void refresh(int i, bool resetScroll = false);
    void activate(int i, QListWidgetItem *);
    void contextMenu(int i, QPoint pt);
    void menu(Paths paths, QPoint global, int page = -1, QList<int> indices = {});
    Arr exclusionItems();
    void settings();
    void removeRows(QList<int> ids, bool hide = false);
    QList<QPair<Str, Str>> playlistFiles() const;
    bool writePlaylist(Str source, Str name, Paths items);
    void savePlaylist(Paths paths);
    void display();
    void position(int ms);
    void backend(Obj e);
    void play(int i, bool start = true, int resume = 0);
    void prepare();
    void toggle();
    void next() { play(queue.next(false)); }
    void prev() {
        if (left->progress->pos > 3000)
            seek(0);
        else
            play(queue.prev());
    }
    void seek(int ms) {
        ms = qBound(0, ms, left->progress->dur);
        mpv.send({"seek", ms / 1000., "absolute+exact"});
        position(ms);
    }
    void setVolume(int v) {
        volume = qBound(0, v, 100);
        mpv.send({"set_property", "volume", volume});
    }
    void insert(Paths paths, bool last, bool now = false) {
        int n = queue.songs.size();
        queue.insert(paths, last);
        if (now && n < queue.songs.size())
            play(queue.current + 1);
        else {
            refresh(3);
            prepare();
        }
    }
    void closeEvent(QCloseEvent *) override;
};
