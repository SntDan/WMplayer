#pragma once
#include "common.h"

class HoverTips final : public QWidget {
    QTextDocument doc;
    QTimer appear, dismiss;
    QPointer<QWidget> source;
    QPersistentModelIndex index;
    QPoint anchor;
    bool row = false;

    void clearTip() {
        appear.stop();
        dismiss.stop();
        source.clear();
        index = QModelIndex();
        hide();
    }
    void leaveTip() {
        appear.stop();
        if (isVisible() && !dismiss.isActive())
            dismiss.start();
    }
    void display() {
        if (!source || !source->isVisible() || (row && !index.isValid()))
            return clearTip();
        QPoint p = anchor + QPoint(4, 4);
        if (auto screen = QApplication::screenAt(anchor)) {
            auto bounds = screen->availableGeometry();
            p.setX(qMax(bounds.left(), qMin(p.x(), bounds.right() - width() + 1)));
            if (p.y() + height() > bounds.bottom() + 1)
                p.setY(anchor.y() - height() - 8);
            p.setY(qMax(bounds.top(), p.y()));
        }
        move(p);
        show();
    }
    void hover(QWidget *w, QPoint pos) {
        QModelIndex item;
        Str tip, label;
        QRect box;
        Qt::Alignment align = Qt::AlignCenter;
        for (; w; w = w->parentWidget()) {
            auto view = qobject_cast<QAbstractItemView *>(w->parentWidget());
            if (view && view->viewport() == w) {
                w->setMouseTracking(true);
                item = view->indexAt(w->mapFromGlobal(pos));
                tip = item.data(Qt::ToolTipRole).toString();
                label = item.data().toString();
                QStyleOptionViewItem option;
                option.initFrom(view);
                option.rect = view->visualRect(item);
                option.rect.setWidth(w->width());
                option.text = label;
                option.features = QStyleOptionViewItem::HasDisplay;
                box = view->style()->subElementRect(QStyle::SE_ItemViewItemText, &option, view);
                align = Qt::AlignLeft | Qt::AlignVCenter;
                break;
            }
            tip = w->toolTip();
            if (tip.isEmpty())
                continue;
            w->setMouseTracking(true);
            box = w->contentsRect();
            if (auto check = qobject_cast<QCheckBox *>(w)) {
                QStyleOptionButton option;
                option.initFrom(check);
                box = w->style()->subElementRect(QStyle::SE_CheckBoxContents, &option, w);
                label = check->text();
                align = Qt::AlignLeft | Qt::AlignVCenter;
            } else if (auto l = qobject_cast<QLabel *>(w)) {
                label = l->text();
                align = l->alignment();
                int m = l->margin();
                box.adjust(m, m, -m, -m);
            } else if (auto b = qobject_cast<QAbstractButton *>(w))
                label = b->text();
            break;
        }
        if (!w)
            return leaveTip();
        if (!label.isEmpty()) {
            auto fm = w->fontMetrics();
            box = w->style()->itemTextRect(fm, box, align, true,
                                           fm.elidedText(label, Qt::ElideRight, box.width()));
        }
        if (source != w || index != item)
            clearTip();
        if (tip.isEmpty() || box.isEmpty() ||
            !box.adjusted(-4, -3, 4, 3).contains(w->mapFromGlobal(pos)))
            return leaveTip();
        dismiss.stop();
        anchor = w->mapToGlobal(box.bottomRight());
        if (!source || doc.toPlainText() != tip) {
            source = w;
            index = item;
            row = item.isValid();
            auto font = w->font();
            font.setPixelSize(13);
            doc.setDefaultFont(font);
            doc.setPlainText(tip);
            doc.setTextWidth(-1);
            doc.setTextWidth(qMin(296, qCeil(doc.idealWidth()) + 1));
            setFixedSize(int(doc.textWidth()) + 24, qCeil(doc.size().height()) + 16);
            update();
        }
        if (isVisible())
            display();
        else if (!appear.isActive())
            appear.start();
    }
    bool eventFilter(QObject *obj, QEvent *event) override {
        auto w = qobject_cast<QWidget *>(obj);
        if (!w || w == this)
            return false;
        switch (event->type()) {
        case QEvent::ToolTip: return true;
        case QEvent::Enter:
        case QEvent::MouseMove: {
            auto pos = static_cast<QSinglePointEvent *>(event)->globalPosition().toPoint();
            auto target = QApplication::widgetAt(pos);
            hover(target ? target : w, pos);
            break;
        }
        case QEvent::Leave:
            if (w == source) leaveTip();
            break;
        case QEvent::Hide:
            if (source && (w == source || w->isAncestorOf(source))) clearTip();
            break;
        case QEvent::MouseButtonPress:
        case QEvent::Wheel:
        case QEvent::KeyPress:
        case QEvent::WindowDeactivate: clearTip(); break;
        default: break;
        }
        return false;
    }
    void paintEvent(QPaintEvent *) override {
        QPainter p(this);
        p.setRenderHint(QPainter::Antialiasing);
        p.setBrush(QColor("#171717"));
        p.setPen(QColor("#454545"));
        p.drawRoundedRect(QRectF(rect()).adjusted(.5, .5, -.5, -.5), 8, 8);
        p.translate(12, 8);
        QAbstractTextDocumentLayout::PaintContext ctx;
        ctx.palette.setColor(QPalette::Text, Qt::white);
        doc.documentLayout()->draw(&p, ctx);
    }
public:
    HoverTips() : QWidget(nullptr, Qt::ToolTip | Qt::FramelessWindowHint) {
        setAttribute(Qt::WA_TranslucentBackground);
        setAttribute(Qt::WA_ShowWithoutActivating);
        setAttribute(Qt::WA_TransparentForMouseEvents);
        doc.setDocumentMargin(0);
        QTextOption option;
        option.setWrapMode(QTextOption::WrapAtWordBoundaryOrAnywhere);
        doc.setDefaultTextOption(option);
        appear.setSingleShot(true);
        appear.setInterval(600);
        dismiss.setSingleShot(true);
        dismiss.setInterval(200);
        connect(&appear, &QTimer::timeout, this, &HoverTips::display);
        connect(&dismiss, &QTimer::timeout, this, &HoverTips::clearTip);
        qApp->installEventFilter(this);
    }
    ~HoverTips() override { qApp->removeEventFilter(this); }
};
