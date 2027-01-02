#pragma once
#include "common.h"
struct Tab : QPushButton {
    QVariantAnimation fade;
    double level = 0;
    Tab() {
        setCheckable(true);
        setAutoExclusive(true);
        setCursor(Qt::PointingHandCursor);
        setStyleSheet(tabStyle);
        fade.setDuration(160);
        fade.setEasingCurve(QEasingCurve::OutCubic);
        connect(&fade, &QVariantAnimation::valueChanged, this, [this](QVariant v) {
            level = v.toDouble();
            update();
        });
        connect(this, &QPushButton::toggled, this, [this](bool on) {
            fade.stop();
            fade.setStartValue(level);
            fade.setEndValue(on ? 1. : 0.);
            fade.start();
        });
    }
    void paintEvent(QPaintEvent *e) override {
        QPushButton::paintEvent(e);
        QStyleOptionButton opt;
        initStyleOption(&opt);
        QPainter p(this);
        int c = underMouse() ? 255 : qRound(153 + 102 * level);
        p.setPen(QColor(c, c, c));
        p.drawText(style()->subElementRect(QStyle::SE_PushButtonContents, &opt, this),
                   Qt::AlignCenter, text());
        p.setOpacity(level);
        p.fillRect(6, height() - 6, width() - 12, 2, QColor("#E63946"));
    }
};
struct Icon : QPushButton {
    Str name;
    bool lit = true;
    Icon(QWidget *parent, Str icon, int w) : QPushButton(parent), name(icon) {
        setFixedSize(w, icon == "library" ? 46 : w);
        setCursor(Qt::PointingHandCursor);
        setObjectName(icon);
    }
    void paintEvent(QPaintEvent *) override {
        static auto paths = object(icons);
        QPainter p(this);
        p.setRenderHint(QPainter::Antialiasing);
        bool circle = width() > 32;
        Str color = lit ? (underMouse() && circle ? "#CCCCCC" : "#FFFFFF") : "#555555";
        if (circle) {
            p.setPen(QPen(QColor(color), qMax(1.6, width() * .03)));
            p.drawEllipse(QRectF(2, 2, width() - 4, height() - 4));
        }
        if (name.startsWith("repeat") && lit) {
            p.setPen(Qt::NoPen);
            p.setBrush(QColor(255, 255, 255, 28));
            p.drawEllipse(rect().adjusted(2, 2, -2, -2));
        }
        Str attr =
            circle
                ? "fill=\"" + color + "\""
                : "fill=\"none\" stroke=\"" + color +
                      "\" stroke-width=\"2.20\" stroke-linecap=\"round\" stroke-linejoin=\"round\"";
        QSvgRenderer svg(("<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 24 24\" " +
                          attr + "><path d=\"" + paths[name].toString() + "\"/></svg>")
                             .toUtf8());
        double s = width() * (circle ? .42 : .8);
        svg.render(
            &p, QRectF((width() - s) / 2, (height() - s) / 2 + (name == "library" ? 14 : 0), s, s));
    }
};
struct ShuffleButton : QPushButton {
    ShuffleButton() {
        setCursor(Qt::PointingHandCursor);
        setStyleSheet("QPushButton{background:#1a1a1a;border:1px solid #333;border-radius:4px;}"
                      "QPushButton:hover{background:#2a2a2a;border-color:#E63946;}");
    }
    void paintEvent(QPaintEvent *e) override {
        QPushButton::paintEvent(e);
        static QSvgRenderer svg(("<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 24 24\" "
                                 "fill=\"none\" stroke=\"#FFFFFF\" stroke-width=\"2.20\" "
                                 "stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"" +
                                 object(icons)["shuffle"].toString() + "\"/></svg>")
                                    .toUtf8());
        QPainter p(this);
        p.setRenderHint(QPainter::Antialiasing);
        double s = 15.0;
        svg.render(&p, QRectF((width() - s) / 2.0, (height() - s) / 2.0, s, s));
    }
};
struct Seek : QWidget {
    int pos = 0, dur = 0;
    std::function<void(int)> jump;
    using QWidget::QWidget;
    void mousePressEvent(QMouseEvent *e) override { mouseMoveEvent(e); }
    void mouseMoveEvent(QMouseEvent *e) override {
        if (dur && e->buttons() & Qt::LeftButton)
            jump(qBound(0, int((e->position().x() - 7) * dur / (width() - 14)), dur));
    }
    void paintEvent(QPaintEvent *) override {
        QPainter p(this);
        p.setRenderHint(QPainter::Antialiasing);
        p.setPen(Qt::NoPen);
        p.setBrush(QColor("#3A3A3A"));
        p.drawRoundedRect(QRectF(7, 4, width() - 14, 4), 2, 2);
        if (dur) {
            double w = (width() - 14) * qBound(0., pos / double(dur), 1.);
            p.setBrush(Qt::white);
            p.drawRoundedRect(QRectF(7, 4, w, 4), 2, 2);
            p.drawEllipse(QPointF(7 + w, 6), 5, 5);
        }
    }
};
struct Marquee : QLabel {
    using QLabel::QLabel;
    int offset = 0;
    std::function<void()> action;
    void mouseDoubleClickEvent(QMouseEvent *) override {
        if (action)
            action();
    }
    int limit() const { return qMax(0, fontMetrics().horizontalAdvance(text()) - width()); }
    void paintEvent(QPaintEvent *e) override {
        if (!limit()) {
            QLabel::paintEvent(e);
            return;
        }
        QPainter p(this);
        p.setPen(palette().windowText().color());
        p.drawText(QRect(-qMin(offset, limit()), 0, width() + limit(), height()),
                   Qt::AlignLeft | Qt::AlignVCenter, text());
    }
};
inline void paintBadge(QPainter &p, QPointF center, double scale) {
    static const auto glyph = [] {
        QFont f("Bahnschrift");
        f.setPixelSize(100);
        f.setBold(true);
        QPainterPath path;
        path.addText(0, 0, f, "HR");
        path = path.simplified();
        auto bounds = path.boundingRect();
        QTransform tr;
        tr.scale(16.4 / bounds.width(), 11.2 / bounds.height());
        tr.translate(-bounds.x(), -bounds.y());
        path = tr.map(path);
        QPainterPathStroker stroke;
        stroke.setWidth(.38);
        stroke.setJoinStyle(Qt::RoundJoin);
        return path.united(stroke.createStroke(path)).simplified();
    }();
    p.save();
    p.setRenderHint(QPainter::Antialiasing);
    p.translate(center);
    p.scale(scale, scale);
    QColor gold("#D4AF37");
    p.setPen(QPen(gold, 1.4));
    p.setBrush(Qt::NoBrush);
    p.drawRoundedRect(QRectF(-12, -9, 24, 18), 2.7, 2.7);
    p.translate(QPointF(.65, 0) - glyph.boundingRect().center());
    p.fillPath(glyph, gold);
    p.restore();
}
struct Badge : QWidget {
    using QWidget::QWidget;
    void paintEvent(QPaintEvent *) override {
        QPainter p(this);
        paintBadge(p, {width() / 2., height() / 2.}, 1);
    }
};
struct AlbumCover : QWidget {
    using QWidget::QWidget;
    QPixmap original, scaled;
    QRect target() const {
        int side = int(qMin(width(), height()) * .97);
        int x = (width() - side) / 2;
        return {x, qMin(x, (height() - side) / 2), side, side};
    }
    void setArt(QPixmap image) {
        original = std::move(image);
        rescale();
    }
    void rescale() {
        scaled = original.isNull() ? QPixmap() :
            original.scaled(target().size(), Qt::KeepAspectRatio, Qt::SmoothTransformation);
        update();
    }
    void resizeEvent(QResizeEvent *) override { rescale(); }
    void paintEvent(QPaintEvent *) override {
        QPainter p(this);
        p.setRenderHints(QPainter::Antialiasing | QPainter::SmoothPixmapTransform);
        auto r = target();
        if (scaled.isNull())
            p.fillRect(r, Qt::black);
        else
            p.drawPixmap(r.x() + (r.width() - scaled.width()) / 2,
                         r.y() + (r.height() - scaled.height()) / 2, scaled);
    }
};
struct Player : QWidget {
    AlbumCover *cover = new AlbumCover(this);
    QLabel *elapsed = new QLabel("00:00", this),
           *number = new QLabel("0/0", this), *duration = new QLabel("00:00", this);
    Badge *badge = new Badge(this);
    Marquee *title = new Marquee(this), *artist = new Marquee(this), *album = new Marquee(this);
    Seek *progress = new Seek(this);
    QHash<Str, Icon *> btn;
    int offset = 0, step = 1, wait = 12;
    Player() {
        cover->setContextMenuPolicy(Qt::CustomContextMenu);
        for (auto l : {elapsed, number, duration}) {
            QFont f;
            f.setPointSize(12);
            l->setFont(f);
            l->setStyleSheet("color:#FFF;padding-bottom:5px;");
        }
        number->setAlignment(Qt::AlignCenter);
        duration->setAlignment(Qt::AlignRight | Qt::AlignVCenter);
        progress->setCursor(Qt::PointingHandCursor);
        for (auto l : {title, artist, album}) {
            l->setAlignment(Qt::AlignCenter);
            l->setStyleSheet(Str("font-size:%1px;font-weight:%2;color:%3;")
                                 .arg(l == title ? 20 : 16)
                                 .arg(l == title ? 700 : 400)
                                 .arg(l == album ? "#9E9E9E" : "#FFF"));
            if (l != title)
                l->setCursor(Qt::PointingHandCursor);
        }
        badge->hide();
        for (Str n :
             {"library", "shuffle", "prev", "play", "next", "repeat", "back", "folder", "settings"})
            btn[n] = new Icon(this, n, n == "play" ? 68 : n == "prev" || n == "next" ? 52 : 32);
        for (auto n : {"library", "shuffle", "repeat"})
            btn[n]->lit = false;
        auto timer = new QTimer(this);
        connect(timer, &QTimer::timeout, this, [this] {
            int end = std::max({title->limit(), artist->limit(), album->limit()});
            if (!end)
                return;
            if (wait > 0) {
                wait--;
                return;
            }
            offset = qBound(0, offset + step, end);
            if (offset == end || !offset) {
                step = -step;
                wait = 12;
            }
            for (auto l : {title, artist, album}) {
                l->offset = offset;
                l->update();
            }
        });
        timer->start(60);
    }
    void resizeEvent(QResizeEvent *) override {
        int w = width(), y = height() - 295, c = (w - 48) / 3, m = w / 2,
            b = qBound(240, int(w * .7), 420);
        cover->setGeometry(24, 24, w - 48, w - 48);
        elapsed->setGeometry(24, y, c, 24);
        number->setGeometry(24 + c, y, w - 48 - 2 * c, 24);
        duration->setGeometry(w - 24 - c, y, c, 24);
        progress->setGeometry(24, y + 24, w - 48, 12);
        title->setGeometry((w - b + 1) / 2, y + 52, b, 29);
        artist->setGeometry((w - b + 1) / 2, y + 84, b, 25);
        album->setGeometry((w - b + 1) / 2, y + 112, b, 25);
        badge->setGeometry(w - 56, y + 113, 32, 21);
        btn["library"]->move(24, y + 91);
        btn["shuffle"]->move(24, y + 171);
        btn["prev"]->move(m - 95, y + 161);
        btn["play"]->move(m - 33, y + 153);
        btn["next"]->move(m + 45, y + 161);
        btn["repeat"]->move(w - 56, y + 171);
        btn["settings"]->move(24, y + 239);
        btn["folder"]->move(m - 15, y + 239);
        btn["back"]->move(w - 56, y + 239);
    }
};
enum Roles { PathsRole = Qt::UserRole, Subtitle, Playing, HighRes, Heading, Kind, File, Position };
struct Rows : QStyledItemDelegate {
    bool compactHeading = false;
    explicit Rows(QObject *parent = nullptr, bool compact = false)
        : QStyledItemDelegate(parent), compactHeading(compact) {}
    QSize sizeHint(const QStyleOptionViewItem &, const QModelIndex &i) const override {
        if (!i.data(Heading).toBool())
            return QSize(200, 52);
        return QSize(200, compactHeading ? (i.row() ? 34 : 26) : (i.row() ? 42 : 30));
    }
    void paint(QPainter *p, const QStyleOptionViewItem &o, const QModelIndex &i) const override {
        p->save();
        auto r = o.rect;
        p->setClipRect(r, Qt::IntersectClip);
        p->setRenderHint(QPainter::SmoothPixmapTransform);
        p->setRenderHint(QPainter::Antialiasing);
        auto f = o.font;
        int pt = f.pointSize() > 0 ? f.pointSize() : qMax(8, qRound(f.pixelSize() / 1.333));
        if (i.data(Heading).toBool()) {
            f.setBold(true);
            if (!compactHeading)
                f.setPointSize(pt + 3);
            p->setFont(f);
            p->setPen(Qt::white);
            p->drawText(r.adjusted(0, i.row() ? 8 : 0, 0, -4),
                        Qt::AlignLeft | (i.row() ? Qt::AlignVCenter : Qt::AlignTop),
                        i.data().toString());
        } else {
            if (o.state & QStyle::State_Selected)
                p->fillRect(r, QColor("#3a1010"));
            else if (o.state & QStyle::State_MouseOver)
                p->fillRect(r, QColor("#1a1a1a"));
            auto paths = i.data(PathsRole).toStringList();
            int tiles = i.data(Kind) == "playlist" ? 4 : 1;
            for (int j = 0; j < tiles; j++) {
                int d = tiles == 1 ? 52 : 26;
                QRect box(r.left() + j % 2 * d, r.top() + j / 2 * d, d, d);
                auto path = paths.value(j);
                QPixmap pic;
                if (!path.isEmpty() && !QPixmapCache::find(path, &pic)) {
                    auto file = thumb(path);
                    auto size = QFileInfo(file).size();
                    if (size == 0 || (size > 0 && pic.load(file)))
                        QPixmapCache::insert(path, pic);
                }
                if (!pic.isNull())
                    p->drawPixmap(box, pic);
                else {
                    p->fillRect(box, QColor("#222"));
                    p->setPen(QColor("#555"));
                    f.setPointSize(pt + (tiles == 1 ? 4 : 0));
                    p->setFont(f);
                    p->drawText(box, Qt::AlignCenter, "♪");
                }
            }
            if (i.data(HighRes).toBool())
                paintBadge(*p, QPointF(r.right() - 27, r.top() + 26), .875);
            bool current = i.data(Playing).toBool();
            r.setLeft(r.left() + 61);
            QFont sub = o.font;
            sub.setPointSize(pt - 1);
            f.setPointSize(pt + 1);
            f.setBold(current || f.bold());
            int a = QFontMetrics(f).height(), b = QFontMetrics(sub).height(),
                y = r.top() + (52 - a - b - 2) / 2;
            for (int k : {0, 1}) {
                p->setFont(k ? sub : f);
                p->setPen(QColor(k ? "#9A9A9A" : current ? "#E63946" : "#FFF"));
                QRect line(r.x(), y, r.width() - 51, k ? b : a);
                p->drawText(line, Qt::AlignLeft | Qt::AlignVCenter,
                            p->fontMetrics().elidedText(
                                i.data(k ? int(Subtitle) : int(Qt::DisplayRole)).toString(),
                                Qt::ElideRight, line.width()));
                y += a + 1;
            }
        }
        p->setPen(QColor("#202020"));
        p->drawLine(r.bottomLeft(), r.bottomRight());
        p->restore();
    }
};
struct List : QListWidget {
    struct Edge : QWidget {
        List *view;
        bool top;
        Edge(List *v, bool t) : view(v), top(t) {
            setAttribute(Qt::WA_TransparentForMouseEvents);
            setAttribute(Qt::WA_OpaquePaintEvent);
            hide();
        }
        void sync() {
            if (!view->isVisible()) {
                hide();
                return;
            }
            if (parent() != view->parentWidget())
                setParent(view->parentWidget());
            auto bar = view->verticalScrollBar();
            auto port = view->viewport();
            if (top ? bar->value() == 0 : bar->value() == bar->maximum()) {
                hide();
                return;
            }
            setGeometry(
                QRect(port->mapTo(parentWidget(), QPoint(0, top ? -6 : port->height() - 10)),
                      QSize(port->width(), 16)));
            show();
            raise();
            update();
        }
        void paintEvent(QPaintEvent *) override {
            QPainter p(this);
            p.fillRect(rect(), Qt::black);
            int y = top ? -6 : view->viewport()->height() - 10;
            auto hover = view->indexAt(view->viewport()->mapFromGlobal(QCursor::pos()));
            int last = -1;
            for (int n = y; n < y + 16; n++) {
                auto index = view->indexAt({0, n});
                if (!index.isValid() || last == index.row())
                    continue;
                last = index.row();
                QStyleOptionViewItem o;
                view->initViewItemOption(&o);
                o.rect = view->visualRect(index).translated(0, -y);
                o.rect.setWidth(width());
                if (view->selectionModel()->isSelected(index))
                    o.state |= QStyle::State_Selected;
                if (index == hover)
                    o.state |= QStyle::State_MouseOver;
                view->itemDelegateForIndex(index)->paint(&p, o, index);
            }
            QLinearGradient g(0, .5, 0, 15.5);
            g.setColorAt(top ? 0 : 1, Qt::black);
            g.setColorAt(top ? 1 : 0, Qt::transparent);
            p.fillRect(rect(), g);
        }
    };
    Edge upper{this, true}, lower{this, false};
    void paintEvent(QPaintEvent *e) override {
        QListWidget::paintEvent(e);
        upper.sync();
        lower.sync();
    }
    void hideEvent(QHideEvent *e) override {
        upper.hide();
        lower.hide();
        QListWidget::hideEvent(e);
    }
};
