#pragma once
#include <QtWidgets/QtWidgets>
#include <QtSvg/QSvgRenderer>
#include <QtNetwork/QLocalSocket>
#include <QtConcurrent/QtConcurrentRun>
#include "theme.h"
using Obj = QJsonObject;
using Arr = QJsonArray;
using Str = QString;
using Paths = QStringList;
extern "C" void wm_request(const char *, const char *, void *,
                           void (*)(void *, const unsigned char *, size_t));
inline QByteArray request(const char *op, const QByteArray &arg) {
    QByteArray out;
    wm_request(op, arg.constData(), &out, [](void *p, const unsigned char *data, size_t n) {
        *static_cast<QByteArray *>(p) = QByteArray(reinterpret_cast<const char *>(data), n);
    });
    return out;
}
inline QByteArray json(const Obj &doc) {
    return QJsonDocument(doc).toJson(QJsonDocument::Compact);
}
inline Obj object(const QByteArray &data) {
    return QJsonDocument::fromJson(data).object();
}
inline Arr array(const QByteArray &data) {
    return QJsonDocument::fromJson(data).array();
}
inline QByteArray readFile(Str path) {
    QFile f(path);
    return f.open(QFile::ReadOnly) ? f.readAll() : QByteArray();
}
inline bool save(Str path, QByteArray data) {
    QSaveFile f(path);
    return f.open(QFile::WriteOnly) && f.write(data) == data.size() && f.commit();
}
inline Str config, root, lang = "en";
inline Str tx(Str key, int n = 0) {
    static auto strings = object(translations);
    return strings[lang][key]
        .toString(strings["en"][key].toString(key))
        .replace("{n}", Str::number(n));
}
inline Str stamp(int ms) {
    return Str("%1:%2").arg(ms / 60000, 2, 10, QChar('0')).arg(ms / 1000 % 60, 2, 10, QChar('0'));
}
inline Str thumb(Str path) {
    return config + "/thumbnails/" +
           QCryptographicHash::hash(path.toUtf8(), QCryptographicHash::Md5).toHex() + ".jpg";
}
inline bool hr(Obj t) {
    return t["bits_per_sample"].toInt() > 16 || t["sample_rate"].toInt() > 48000;
}
struct ScanResult {
    QByteArray data;
    Arr tracks;
    bool changed = false;
    explicit ScanResult(QByteArray bytes)
        : data(std::move(bytes)), tracks(object(data)["tracks"].toArray()) {}
};
inline void thumbnails(Arr tracks, QPromise<ScanResult> *progress = nullptr) {
    QDir().mkpath(config + "/thumbnails");
    auto names = QDir(config + "/thumbnails").entryList({"*.jpg"}, QDir::Files, QDir::NoSort);
    QSet<Str> existing(names.begin(), names.end());
    if (progress)
        progress->setProgressRange(0, tracks.size());
    int done = 0;
    Str lastDir;
    QImage folderImage;
    for (QJsonValue item : tracks) {
        ++done;
        if (progress && (done % 25 == 0 || done == tracks.size()))
            progress->setProgressValue(done);
        auto path = item["path"].toString(), file = thumb(path);
        if (existing.contains(file.right(36)))
            continue;
        auto bytes = request("embedded", path.toUtf8());
        QImage img;
        if (bytes.isEmpty()) {
            auto dir = QFileInfo(path).path();
            if (dir != lastDir) {
                lastDir = dir;
                folderImage = QImage::fromData(request("folder", path.toUtf8()));
            }
            img = folderImage;
        } else {
            img = QImage::fromData(bytes);
        }
        if (img.isNull()) {
            save(file, {});
            continue;
        }
        auto s = img.scaled(128, 128, Qt::KeepAspectRatioByExpanding, Qt::SmoothTransformation);
        s.copy((s.width() - 128) / 2, (s.height() - 128) / 2, 128, 128).save(file, "JPG", 82);
    }
}
inline Paths playlist(Str file) {
    Paths paths;
    auto dir = QFileInfo(file).absoluteDir();
    for (auto s : Str::fromUtf8(request("text", file.toUtf8())).split('\n')) {
        s = s.trimmed();
        if (s.startsWith(QChar(0xfeff)))
            s.remove(0, 1);
        if (!s.isEmpty() && !s.startsWith('#'))
            paths << QDir::toNativeSeparators(QDir::cleanPath(dir.absoluteFilePath(s)));
    }
    return paths;
}
inline bool writeList(Str file, const Paths &paths) {
    return save(
        file,
        ("#EXTM3U\n#" + QFileInfo(file).fileName() + "\n" + paths.join('\n') + "\n").toUtf8());
}
class Mpv : public QObject {
    QProcess process;
    QLocalSocket socket;
    QTimer retry;
    QByteArray pending;
    bool connecting = false;

  public:
    std::function<void(Obj)> eventReceived;
    bool ready() const { return socket.state() == QLocalSocket::ConnectedState; }
    void send(Arr cmd) {
        auto data = json(Obj{{"command", cmd}}) + "\n";
        if (connecting)
            pending += data;
        else if (ready()) {
            socket.write(data);
            socket.flush();
        }
    }
    void start(bool media, std::function<void()> failed) {
        auto name = "wmplayer-" + QUuid::createUuid().toString(QUuid::Id128);
        Str binary = QDir::fromNativeSeparators(qEnvironmentVariable("LOCALAPPDATA")) +
                     "/Programs/mpv/mpv.exe";
        if (!QFileInfo::exists(binary))
            binary = QStandardPaths::findExecutable("mpv.exe");
        if (binary.isEmpty())
            binary =
                QFileInfo::exists(root + "/mpv.exe") ? root + "/mpv.exe" : root + "/mpv/mpv.exe";
        qputenv("WMPLAYER_MPV", binary.toUtf8());
        process.start(binary,
                      {"--no-video", "--idle=yes", "--terminal=no", "--force-window=no",
                       "--audio-display=no", "--gapless-audio=yes", "--keep-open=no",
                       "--audio-buffer=0.5", "--cache=yes", "--demuxer-readahead-secs=20",
                       "--demuxer-max-bytes=128MiB", "--input-default-bindings=no", "--ao=wasapi",
                       media ? "--media-controls=no" : "--media-controls=yes",
                       "--input-ipc-server=\\\\.\\pipe\\" + name});
        connecting = true;
        connect(&socket, &QLocalSocket::readyRead, this, [this] {
            while (socket.canReadLine()) {
                auto msg = object(socket.readLine());
                if (eventReceived)
                    eventReceived(msg);
            }
        });
        connect(&socket, &QLocalSocket::connected, this, [this] {
            connecting = false;
            retry.stop();
            int id = 0;
            for (auto key : {"time-pos", "duration", "pause", "path"})
                send({"observe_property", ++id, key});
            socket.write(pending);
            pending.clear();
            socket.flush();
        });
        QElapsedTimer elapsed;
        elapsed.start();
        connect(&retry, &QTimer::timeout, this, [this, name, failed, elapsed] {
            if (process.state() == QProcess::NotRunning || elapsed.elapsed() > 3000) {
                retry.stop();
                connecting = false;
                pending.clear();
                socket.abort();
                failed();
            } else if (socket.state() == QLocalSocket::UnconnectedState)
                socket.connectToServer(name);
        });
        retry.start(10);
    }
    ~Mpv() {
        retry.stop();
        eventReceived = {};
        send({"quit"});
        if (!process.waitForFinished(1200) && process.state() != QProcess::NotRunning) {
            process.kill();
            process.waitForFinished();
        }
    }
};
