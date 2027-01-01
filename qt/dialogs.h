#pragma once
#include "common.h"

class ContextMenu : public QMenu {
    void paintEvent(QPaintEvent *event) override {
        QMenu::paintEvent(event);
        QPainter p(this);
        p.setRenderHint(QPainter::Antialiasing);
        for (auto a : actions()) {
            bool arrow = a->menu();
            if (!arrow && !a->property("right_checked").toBool())
                continue;
            auto r = actionGeometry(a);
            auto color = arrow ? (activeAction() == a ? "#ffffff" : "#9e9e9e") : "#e63946";
            auto svg =
                Str(R"(<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="%1" stroke-width="%2" stroke-linecap="round" stroke-linejoin="round"><path d="%3"/></svg>)")
                    .arg(color, arrow ? "2.20" : "2.40",
                         arrow ? "M9 18 15 12 9 6" : "M20 6 9 17l-5-5");
            QSvgRenderer(svg.toUtf8())
                .render(&p, QRectF(r.right() - 24, r.y() + (r.height() - 14) / 2., 14, 14));
        }
    }
    void mousePressEvent(QMouseEvent *e) override {
        if (e->button() == Qt::LeftButton)
            return QMenu::mousePressEvent(e);
        auto root = this;
        while (auto parent = dynamic_cast<ContextMenu *>(root->parentWidget()))
            root = parent;
        auto pos = e->globalPosition().toPoint();
        for (auto menu : root->findChildren<QMenu *>())
            if (menu->isVisible() && menu->geometry().contains(pos))
                return;
        if (!root->geometry().contains(pos))
            root->close();
    }
    void mouseReleaseEvent(QMouseEvent *e) override {
        if (e->button() == Qt::LeftButton)
            QMenu::mouseReleaseEvent(e);
    }
    void mouseDoubleClickEvent(QMouseEvent *e) override {
        if (e->button() == Qt::LeftButton)
            QMenu::mouseDoubleClickEvent(e);
    }

  public:
    explicit ContextMenu(QWidget *parent, bool right = false) : QMenu(parent) {
        setWindowFlag(Qt::FramelessWindowHint);
        setAttribute(Qt::WA_TranslucentBackground);
        setStyleSheet(menuStyle);
        ensurePolished();
        setGraphicsEffect(nullptr);
        if (right) {
            setStyleSheet(Str(menuStyle) + "QMenu::item { padding: 6px 32px 6px 10px; }");
            ensurePolished();
        }
    }
};

class NameDialog : public QInputDialog {
    QPoint offset;
    void showEvent(QShowEvent *event) override {
        QInputDialog::showEvent(event);
        layout()->setContentsMargins(16, 14, 16, 14);
        layout()->setSpacing(10);
        for (auto box : findChildren<QDialogButtonBox *>())
            for (auto b : box->buttons()) {
                b->setCursor(Qt::PointingHandCursor);
                b->setStyleSheet(primaryStyle);
            }
        for (auto edit : findChildren<QLineEdit *>())
            edit->setMinimumWidth(240);
        adjustSize();
        auto rect = frameGeometry();
        rect.moveCenter(parentWidget()->window()->frameGeometry().center());
        move(rect.topLeft());
    }
    void paintEvent(QPaintEvent *) override {
        QPainter p(this);
        p.setRenderHint(QPainter::Antialiasing);
        p.setBrush(QColor("#171717"));
        p.setPen(QColor("#454545"));
        p.drawRoundedRect(QRectF(rect()).adjusted(.5, .5, -.5, -.5), 8, 8);
    }
    void mousePressEvent(QMouseEvent *e) override {
        if (e->button() == Qt::LeftButton)
            offset = e->globalPosition().toPoint() - pos();
    }
    void mouseMoveEvent(QMouseEvent *e) override {
        if (e->buttons() & Qt::LeftButton)
            move(e->globalPosition().toPoint() - offset);
    }

  public:
    using QInputDialog::QInputDialog;
    static Str ask(QWidget *parent, Str label, Str text = {}) {
        NameDialog d(parent, Qt::Dialog | Qt::FramelessWindowHint);
        d.setAttribute(Qt::WA_TranslucentBackground);
        d.setStyleSheet(
            "QInputDialog {background:transparent;border:none;}"
            "QInputDialog QLabel,QInputDialog QDialogButtonBox {background:transparent;}"
            "QInputDialog QLineEdit {background-color:#1a1a1a;border:1px solid #333333;"
            "border-radius:4px;padding:6px 8px;color:#FFFFFF;}"
            "QInputDialog QLineEdit:focus {border-color:#555555;}");
        d.setLabelText(label);
        d.setTextValue(text);
        return d.exec() == Accepted ? d.textValue().trimmed() : Str{};
    }
};
