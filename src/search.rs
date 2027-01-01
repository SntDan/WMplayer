use crate::Track;
use std::collections::HashMap;

type Ids = Vec<usize>;
type Artists = Vec<(String, Ids)>;
type Albums = Vec<(String, String, Ids)>;

impl Track {
    fn order(&self) -> (i64, i64, &str) {
        let disc = if self.disc_number == 0 {
            1
        } else {
            self.disc_number
        };
        let track = if self.track_number == 0 {
            9999
        } else {
            self.track_number
        };
        (disc, track, &self.title)
    }
}

fn label<'a>(value: &'a str, unknown: &'a str) -> &'a str {
    match value.trim() {
        "" => unknown,
        s => s,
    }
}

pub struct SearchIndex {
    artists: Artists,
    albums: Albums,
    songs: Vec<(usize, String)>,
}

impl SearchIndex {
    pub fn new(tracks: &[&Track], unknown_artist: String, unknown_album: String) -> Self {
        {
            let mut artists: HashMap<&str, Ids> = HashMap::new();
            let mut albums: HashMap<(&str, &str), Ids> = HashMap::new();
            let mut songs = Vec::with_capacity(tracks.len());
            for (i, t) in tracks.iter().enumerate() {
                let artist = label(&t.artist, &unknown_artist);
                let album = label(&t.album, &unknown_album);
                artists.entry(artist).or_default().push(i);
                albums.entry((album, artist)).or_default().push(i);
                songs.push((
                    i,
                    format!("{} {} {}", t.title, t.artist, t.album).to_lowercase(),
                ));
            }
            // The first position breaks case-insensitive ties in insertion order.
            let mut artists: Artists = artists
                .into_iter()
                .map(|(a, ids)| (a.into(), ids))
                .collect();
            artists.sort_by_cached_key(|(a, ids)| (a.to_lowercase(), ids[0]));
            for (_, ids) in &mut artists {
                ids.sort_by_key(|&i| (&tracks[i].album, tracks[i].order()));
            }
            let mut albums: Albums = albums
                .into_iter()
                .map(|((a, b), ids)| (a.into(), b.into(), ids))
                .collect();
            albums.sort_by_cached_key(|(a, b, ids)| (a.to_lowercase(), b.to_lowercase(), ids[0]));
            for (_, _, ids) in &mut albums {
                ids.sort_by_key(|&i| tracks[i].order());
            }
            songs.sort_by_cached_key(|&(i, _)| {
                let t = &tracks[i];
                let (disc, number, title) = t.order();
                (
                    t.artist.to_lowercase(),
                    t.album.to_lowercase(),
                    disc,
                    number,
                    title.to_lowercase(),
                )
            });
            Self {
                artists,
                albums,
                songs,
            }
        }
    }

    pub fn search(&self, query: &str) -> (Vec<&(String, Ids)>, Vec<&(String, String, Ids)>, Ids) {
        {
            let matches = |s: &str| query.is_empty() || s.to_lowercase().contains(query);
            let artists = self.artists.iter().filter(|(a, _)| matches(a)).collect();
            let albums = self
                .albums
                .iter()
                .filter(|(a, b, _)| matches(a) || matches(b))
                .collect();
            let songs = self
                .songs
                .iter()
                .filter_map(|(i, s)| s.contains(query).then_some(*i))
                .collect();
            (artists, albums, songs)
        }
    }
}
