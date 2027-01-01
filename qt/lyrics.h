#pragma once
#include "common.h"
class LyricsCanvas : public QWidget {
    QFont face;
    QList<double> tops;
    QScrollBar bar{Qt::Vertical, this};
    QTimer hideBar, resume;
    QVariantAnimation scroll, light;
    int active = -1, prior = -1;
    double pos = 0, level = 1, origin = 0;
    bool dragging = false;
    double limit() const {
        if (rows.empty())
            return 0;
        double last = (tops.last() - tops[rows.size() - 1]) / 2;
        return qMax(0.,
                    tops.last() + 10 + (synced ? qMax(10., height() * .53 - last) : 10) - height());
    }
    void setPos(double y) {
        pos = qBound(0., y, limit());
        QSignalBlocker guard(&bar);
        bar.setValue(qRound(pos));
        update();
    }
    double target() const {
        return active < 0 ? 0
                          : qBound(0., 10 + (tops[active] + tops[active + 1]) / 2 - height() * .47,
                                   limit());
    }
    void follow(bool animate) {
        scroll.stop();
        if (!animate) {
            setPos(target());
            return;
        }
        scroll.setStartValue(pos);
        scroll.setEndValue(target());
        scroll.start();
    }
    void manual() {
        scroll.stop();
        resume.start();
        if (limit() > 0) {
            bar.show();
            hideBar.start();
        }
    }
    void reflow() {
        tops = {0};
        QFontMetrics fm(face);
        for (QJsonValue row : rows) {
            auto r = fm.boundingRect(QRect(0, 0, qMax(50, width() - 48), 10000),
                                     Qt::TextWordWrap | Qt::AlignHCenter, row[1].toString());
            tops << tops.last() + r.height() + 16;
        }
        bar.setGeometry(width() - bar.sizeHint().width() - 1, 4, bar.sizeHint().width(),
                        height() - 8);
        bar.setRange(0, qRound(limit()));
        bar.setPageStep(height());
        follow(false);
    }
    void resizeEvent(QResizeEvent *) override { reflow(); }
    void wheelEvent(QWheelEvent *e) override {
        manual();
        setPos(pos - (e->pixelDelta().y() ? e->pixelDelta().y() : e->angleDelta().y() * .5));
    }
    void mousePressEvent(QMouseEvent *e) override {
        if (e->button() == Qt::LeftButton && !synced && !rows.empty()) {
            dragging = true;
            origin = pos + e->position().y();
            setCursor(Qt::ClosedHandCursor);
        }
    }
    void mouseMoveEvent(QMouseEvent *e) override {
        if (dragging) {
            manual();
            setPos(origin - e->position().y());
        }
    }
    void mouseReleaseEvent(QMouseEvent *e) override {
        if (e->button() != Qt::LeftButton)
            return;
        if (dragging) {
            dragging = false;
            setCursor(Qt::OpenHandCursor);
            return;
        }
        if (!synced)
            return;
        double y = e->position().y() - 10 + pos;
        int i = std::upper_bound(tops.cbegin(), tops.cend(), y) - tops.cbegin() - 1;
        if (i >= 0 && i < rows.size()) {
            resume.stop();
            jump(qMax(0, rows.at(i)[0].toInt() + offset - 240));
            follow(true);
        }
    }
    void paintEvent(QPaintEvent *) override {
        QPainter p(this);
        p.setFont(face);
        if (rows.empty()) {
            p.setPen(QColor("#9E9E9E"));
            p.drawText(rect().adjusted(24, 0, -24, 0), Qt::TextWordWrap | Qt::AlignCenter,
                       tx("lyrics_missing_help"));
            return;
        }
        for (int i = qMax(
                 0,
                 int(std::lower_bound(tops.cbegin(), tops.cend(), pos - 10) - tops.cbegin()) - 1);
             i < rows.size(); i++) {
            double y = 10 + tops[i] - pos;
            if (y > height())
                break;
            auto alpha = [i](int n) {
                return n < 0 ? 60 : i == n ? 255 : abs(i - n) == 1 ? 110 : 60;
            };
            p.setPen(
                QColor(255, 255, 255,
                       synced ? qRound(alpha(prior) * (1 - level) + alpha(active) * level) : 200));
            p.drawText(QRectF(24, y + 5, width() - 48, tops[i + 1] - tops[i] - 10),
                       Qt::AlignCenter | Qt::TextWordWrap, rows.at(i)[1].toString());
        }
        for (bool top : {true, false}) {
            if (top ? pos <= 0 : pos >= limit())
                continue;
            int y = top ? 0 : height() - 24;
            QLinearGradient g(0, y + .5, 0, y + 23.5);
            g.setColorAt(top ? 0 : 1, Qt::black);
            g.setColorAt(top ? 1 : 0, Qt::transparent);
            p.fillRect(0, y, width(), 24, g);
        }
    }

  public:
    Arr rows;
    bool synced = false;
    int offset = 0;
    std::function<void(int)> jump;
    LyricsCanvas() {
        face.setPointSize(17);
        face.setBold(true);
        bar.hide();
        hideBar.setSingleShot(true);
        hideBar.setInterval(1000);
        resume.setSingleShot(true);
        resume.setInterval(5000);
        connect(&hideBar, &QTimer::timeout, &bar, &QWidget::hide);
        connect(&resume, &QTimer::timeout, this, [this] {
            if (synced)
                follow(true);
        });
        connect(&bar, &QScrollBar::valueChanged, this, [this](int v) {
            manual();
            setPos(v);
        });
        scroll.setDuration(300);
        scroll.setEasingCurve(QEasingCurve::InOutCubic);
        light.setDuration(180);
        light.setEasingCurve(QEasingCurve::InOutQuint);
        light.setStartValue(0.);
        light.setEndValue(1.);
        connect(&scroll, &QVariantAnimation::valueChanged, this,
                [this](QVariant v) { setPos(v.toDouble()); });
        connect(&light, &QVariantAnimation::valueChanged, this, [this](QVariant v) {
            level = v.toDouble();
            update();
        });
    }
    int rowHeight() const { return tops.value(1); }
    void set(Arr data) {
        resume.stop();
        hideBar.stop();
        bar.hide();
        light.stop();
        active = prior = -1;
        level = 1;
        rows = data.at(0).toArray();
        offset = data.at(1).toInt();
        synced = !rows.empty() && rows.last().toArray()[0].toInt() > 0;
        setCursor(rows.empty() ? Qt::ArrowCursor
                  : synced     ? Qt::PointingHandCursor
                               : Qt::OpenHandCursor);
        reflow();
        update();
    }
    void position(int ms) {
        if (!synced)
            return;
        int lo = 0, hi = rows.size();
        while (lo < hi) {
            int mid = (lo + hi) / 2;
            if (rows.at(mid)[0].toInt() <= ms + 240 - offset)
                lo = mid + 1;
            else
                hi = mid;
        }
        if (lo - 1 == active)
            return;
        prior = active;
        active = lo - 1;
        light.stop();
        bool animate = abs(prior - active) <= 2;
        if (animate)
            light.start();
        else
            level = 1;
        if (!resume.isActive())
            follow(animate && prior >= 0);
        update();
    }
};
