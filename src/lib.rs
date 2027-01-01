mod formats;
mod lyrics;
mod media;
mod probe;
mod search;
use lofty::{config::ParseOptions, prelude::*, probe::Probe};
use search::SearchIndex;
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use std::sync::Mutex;
use std::{
    collections::{HashMap, HashSet},
    ffi::{c_char, CStr},
    fs,
    path::Path,
    time::UNIX_EPOCH,
};

#[derive(Clone, Default, Serialize, Deserialize)]
struct Track {
    path: String,
    title: String,
    artist: String,
    album: String,
    duration_ms: i64,
    sample_rate: i64,
    bits_per_sample: i64,
    track_number: i64,
    disc_number: i64,
    mtime: f64,
}

fn read_track(path: &str) -> Track {
    let file = Path::new(path);
    let mut t = Track {
        path: path.into(),
        title: file
            .file_stem()
            .unwrap_or_default()
            .to_string_lossy()
            .into(),
        artist: "Unknown Artist".into(),
        album: "Unknown Album".into(),
        ..Default::default()
    };
    let ext = file
        .extension()
        .unwrap_or_default()
        .to_string_lossy()
        .to_ascii_lowercase();
    let options = ParseOptions::default().read_cover_art(false);
    if let Ok(audio) = Probe::open(file).and_then(|p| p.options(options).read()) {
        let props = audio.properties();
        t.duration_ms = props.duration().as_millis() as i64;
        t.sample_rate = props.sample_rate().unwrap_or_default().into();
        t.bits_per_sample = props.bit_depth().unwrap_or_default().into();
        // Match the original reader: WAV/AIFF use ID3, not RIFF or AIFF text chunks.
        let tag = if matches!(ext.as_str(), "wav" | "aiff" | "aif") {
            audio.tag(lofty::tag::TagType::Id3v2)
        } else {
            audio.primary_tag().or_else(|| audio.first_tag())
        };
        if ext == "m4a" && t.bits_per_sample == 0 {
            t.bits_per_sample = 16;
        }
        if ext == "opus" {
            t.sample_rate = 0;
        }
        if let Some(tag) = tag {
            for (dest, value) in [
                (&mut t.title, tag.title()),
                (&mut t.artist, tag.artist()),
                (&mut t.album, tag.album()),
            ] {
                if let Some(v) = value.filter(|s| !s.trim().is_empty()) {
                    *dest = v.trim().into()
                }
            }
            t.track_number = tag.track().unwrap_or_default().into();
            t.disc_number = tag.disk().unwrap_or_default().into();
        }
    }
    if t.duration_ms == 0 && file.is_file() {
        let _ = probe::fill(&mut t);
    }
    if let Some(ms) = formats::duration(path, &ext, t.sample_rate) {
        t.duration_ms = ms;
    }
    t
}

fn embedded_cover(path: &str) -> Option<Vec<u8>> {
    if Path::new(path)
        .extension()
        .is_some_and(|e| e.eq_ignore_ascii_case("flac"))
    {
        if let Some(bytes) = formats::picture(path) {
            return (!bytes.is_empty()).then_some(bytes);
        }
    }
    let options = ParseOptions::default().read_properties(false);
    if let Ok(mut audio) = Probe::open(path).and_then(|p| p.options(options).read()) {
        if let Some(kind) = audio
            .tags()
            .iter()
            .find(|tag| !tag.pictures().is_empty())
            .map(|tag| tag.tag_type())
        {
            return Some(audio.tag_mut(kind)?.remove_picture(0).into_data());
        }
    }
    None
}
fn folder_cover(path: &str) -> Option<Vec<u8>> {
    let dir = Path::new(path).parent()?;
    for base in ["cover", "folder", "front", "albumart", "Cover", "Folder"] {
        for ext in ["jpg", "jpeg", "png", "webp"] {
            let f = dir.join(format!("{base}.{ext}"));
            if f.metadata()
                .is_ok_and(|m| m.is_file() && m.len() <= 20 * 1024 * 1024)
            {
                return fs::read(f).ok();
            }
        }
    }
    None
}
fn discover(folders: &[String]) -> Vec<(String, f64)> {
    let mut paths = Vec::new();
    let mut dirs: Vec<_> = folders.iter().rev().map(std::path::PathBuf::from).collect();
    let mut seen = HashSet::new();
    while let Some(dir) = dirs.pop() {
        if !seen.insert(dir.clone()) {
            continue;
        }
        let Ok(entries) = fs::read_dir(dir) else {
            continue;
        };
        let mut sub = Vec::new();
        for entry in entries.flatten() {
            let path = entry.path();
            let Ok(kind) = entry.file_type() else {
                continue;
            };
            if kind.is_dir() {
                sub.push(path);
                continue;
            }
            let ext = path
                .extension()
                .unwrap_or_default()
                .to_string_lossy()
                .to_ascii_lowercase();
            if !matches!(
                ext.as_str(),
                "mp3"
                    | "flac"
                    | "wav"
                    | "m4a"
                    | "aac"
                    | "ogg"
                    | "oga"
                    | "opus"
                    | "ape"
                    | "wma"
                    | "alac"
                    | "aiff"
                    | "aif"
                    | "dsf"
                    | "dff"
            ) {
                continue;
            }
            if let Ok(m) = entry.metadata().and_then(|m| m.modified()) {
                paths.push((
                    path.to_string_lossy().into_owned(),
                    m.duration_since(UNIX_EPOCH)
                        .unwrap_or_default()
                        .as_secs_f64(),
                ));
            }
        }
        dirs.extend(sub.into_iter().rev());
    }
    paths
}
#[derive(Default, Serialize, Deserialize)]
struct Library {
    folders: Vec<String>,
    tracks: Vec<Track>,
}
impl Library {
    fn scan(&mut self, folders: Vec<String>) {
        let mut cache: HashMap<_, _> = self.tracks.drain(..).map(|t| (t.path.clone(), t)).collect();
        self.folders = folders;
        for (path, mtime) in discover(&self.folders) {
            let mut t = cache
                .remove(&path)
                .filter(|t| (t.mtime - mtime).abs() < 1.0)
                .unwrap_or_else(|| read_track(&path));
            t.mtime = mtime;
            self.tracks.push(t)
        }
        self.tracks
            .sort_by_cached_key(|t| (t.title.to_lowercase(), t.artist.to_lowercase()));
    }
    fn display(&self) -> Vec<&Track> {
        let mut ordered = Vec::new();
        let mut best = HashMap::new();
        for t in &self.tracks {
            let key = (
                t.title.trim().to_lowercase(),
                t.artist.trim().to_lowercase(),
                t.album.trim().to_lowercase(),
                t.disc_number.max(1),
            );
            let score = |t: &Track| {
                (
                    t.bits_per_sample > 16 || t.sample_rate > 48000,
                    t.bits_per_sample,
                    t.sample_rate,
                    t.duration_ms,
                )
            };
            let slot = *best.entry(key).or_insert_with(|| {
                ordered.push(t);
                ordered.len() - 1
            });
            if score(t) > score(ordered[slot]) {
                ordered[slot] = t
            }
        }
        ordered
    }
}
fn decode(bytes: &[u8]) -> String {
    if let Ok(s) = std::str::from_utf8(bytes) {
        return s.to_owned();
    }
    for enc in [encoding_rs::GB18030, encoding_rs::BIG5] {
        if let Some(s) = enc.decode_without_bom_handling_and_without_replacement(bytes) {
            return s.into_owned();
        }
    }
    bytes.iter().map(|&c| char::from(c)).collect()
}

// For large albums, collect sibling names in one directory read. Fall back to
// is_file for missing entries, case changes, inaccessible directories and links.
fn retain_files(tracks: &mut Vec<Track>) {
    let mut counts = HashMap::new();
    for t in tracks.iter() {
        if let Some(dir) = Path::new(&t.path).parent() {
            *counts.entry(dir).or_insert(0usize) += 1;
        }
    }
    let mut files = HashSet::new();
    for (dir, n) in counts {
        if n < 4 {
            continue;
        }
        if let Ok(entries) = fs::read_dir(dir) {
            for item in entries.flatten() {
                if item.file_type().is_ok_and(|ty| ty.is_file()) {
                    files.insert(item.path());
                }
            }
        }
    }
    tracks.retain(|t| {
        let path = Path::new(&t.path);
        files.contains(path) || path.is_file()
    });
}
static INDEX: Mutex<Option<SearchIndex>> = Mutex::new(None);
fn dispatch(op: &str, arg: &str) -> Option<Vec<u8>> {
    let data = match op {
        "media" => {
            media::update(arg);
            return None;
        }
        "cover" => return embedded_cover(arg).or_else(|| folder_cover(arg)),
        "embedded" => return embedded_cover(arg),
        "folder" => return folder_cover(arg),
        "track" => json!(read_track(arg)),
        "lrc" => json!(lyrics::parse(arg)?),
        "text" => return Some(decode(&fs::read(arg).ok()?).into_bytes()),
        "discover" => json!(discover(&serde_json::from_str::<Vec<String>>(arg).ok()?)),
        "scan" | "load" => {
            let args: Value = serde_json::from_str(arg).ok()?;
            let mut lib: Library = fs::read(args["cache"].as_str()?)
                .ok()
                .and_then(|s| serde_json::from_slice(&s).ok())
                .unwrap_or_default();
            if op == "scan" {
                lib.scan(serde_json::from_value(args["folders"].clone()).ok()?);
            } else {
                retain_files(&mut lib.tracks);
            }
            return serde_json::to_vec(&lib).ok();
        }
        "index" => {
            let lib: Library = serde_json::from_str(arg).ok()?;
            let display = lib.display();
            *INDEX.lock().ok()? = Some(SearchIndex::new(
                &display,
                "Unknown Artist".into(),
                "Unknown Album".into(),
            ));
            return serde_json::to_vec(&display.iter().map(|t| &t.path).collect::<Vec<_>>()).ok();
        }
        "search" => return serde_json::to_vec(&INDEX.lock().ok()?.as_ref()?.search(arg)).ok(),
        _ => return None,
    };
    serde_json::to_vec(&data).ok()
}

// Inputs live for this call. The receiver copies bytes before the Rust buffer drops.
#[no_mangle]
pub unsafe extern "C" fn wm_request(
    op: *const c_char,
    arg: *const c_char,
    ctx: *mut std::ffi::c_void,
    receive: extern "C" fn(*mut std::ffi::c_void, *const u8, usize),
) {
    if let Ok(Some(bytes)) = std::panic::catch_unwind(|| {
        dispatch(
            CStr::from_ptr(op).to_str().ok()?,
            CStr::from_ptr(arg).to_str().ok()?,
        )
    }) {
        receive(ctx, bytes.as_ptr(), bytes.len())
    }
}
