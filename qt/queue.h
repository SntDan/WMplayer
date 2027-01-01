#pragma once
#include "common.h"
#include <random>
// Separate occurrence ids keep repeated paths distinct during shuffle and edits.
struct Queue {
    struct Song {
        Str path;
        int id;
        bool operator==(const Song &o) const { return id == o.id; }
    };
    QList<Song> songs, original;
    int current = -1, serial = 0;
    bool shuffled = false;
    Str repeat = "none";
    Paths excluded;
    Paths paths(const QList<Song> &items) const {
        Paths out;
        for (auto &t : items)
            out << t.path;
        return out;
    }
    Str path() const { return songs.value(current).path; }
    bool hidden(Str s) const { return excluded.contains(s, Qt::CaseInsensitive); }
    int next(bool automatic) const {
        if (songs.empty())
            return -1;
        if (automatic && repeat == "one")
            return qMax(current, 0);
        if (current + 1 < songs.size())
            return current + 1;
        return automatic && repeat != "all" ? -1 : 0;
    }
    int prev() const {
        return songs.empty()     ? -1
               : current > 0     ? current - 1
               : repeat == "all" ? int(songs.size()) - 1
                                 : 0;
    }
    void shuffle(bool on) {
        if (on == shuffled)
            return;
        shuffled = on;
        auto active = songs.value(current);
        if (on) {
            original = songs;
            songs.removeIf([&](auto &t) { return t == active || hidden(t.path); });
            std::shuffle(songs.begin(), songs.end(), *QRandomGenerator::global());
            if (current >= 0) {
                songs.prepend(active);
                current = 0;
            }
        } else {
            songs = original;
            original.clear();
            current = songs.indexOf(active);
        }
    }
    void insert(Paths paths, bool last) {
        int pos = last ? songs.size() : current + 1;
        int source = last ? original.size() : original.indexOf(songs.value(current)) + 1;
        for (auto &p : paths) {
            if (!QFileInfo::exists(p))
                continue;
            Song s{p, ++serial};
            songs.insert(pos++, s);
            if (shuffled)
                original.insert(source++, s);
        }
    }
    void replace(Paths paths, int index) {
        bool mode = shuffled;
        shuffled = false;
        songs.clear();
        original.clear();
        current = -1;
        insert(paths, true);
        if (index >= 0 && index < songs.size())
            current = index;
        shuffle(mode);
    }
    void remove(int index, bool hide = false) {
        if (index < 0 || index >= songs.size())
            return;
        if (!hide)
            original.removeOne(songs[index]);
        songs.removeAt(index);
        if (index == current)
            current = -1;
        else if (index < current)
            current--;
    }
    void restore(Paths paths, Paths prior, int index, bool mode) {
        replace(paths, -1);
        if (mode) {
            shuffled = true;
            QHash<Str, QList<Song>> ids;
            for (auto &t : songs)
                ids[t.path].append(t);
            for (auto &p : prior) {
                if (!ids[p].empty())
                    original.append(ids[p].takeFirst());
                else if (hidden(p))
                    original.append({p, ++serial});
            }
            if (original.empty())
                original = songs;
        }
        for (int i = 0; i < index && !songs.empty(); i++)
            remove(0);
        current = index >= 0 && !songs.empty() ? 0 : -1;
    }
};
