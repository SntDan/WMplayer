use regex::Regex;
use std::sync::LazyLock;

static TIME: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"\[(\d{1,3}):(\d{1,2})(?:[.:](\d{1,3}))?\]").unwrap());
static META: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"^\[([a-zA-Z]+):([^\]]*)\]").unwrap());

type Parsed = (Vec<(u32, String)>, i64, String, String, String);

pub fn parse(content: &str) -> Option<Parsed> {
    let mut lines = Vec::new();
    let mut offset = 0;
    let (mut title, mut artist, mut album) = Default::default();
    let mut stamps = Vec::new();
    for raw in content.split([
        '\r', '\n', '\x0b', '\x0c', '\x1c', '\x1d', '\x1e', '\u{85}', '\u{2028}', '\u{2029}',
    ]) {
        let line = raw.trim().trim_start_matches('\u{feff}');
        if line.is_empty() {
            continue;
        }
        stamps.clear();
        let mut end = 0;
        for tag in TIME.captures_iter(line) {
            let minutes = tag[1].parse::<u32>().ok()?;
            let seconds = tag[2].parse::<u32>().ok()?;
            let fraction = tag.get(3).map_or("0", |m| m.as_str());
            let millis = fraction.parse::<u32>().ok()? * 10u32.pow(3 - fraction.len() as u32);
            stamps.push(minutes * 60000 + seconds * 1000 + millis);
            end = tag.get(0).unwrap().end();
        }
        if !stamps.is_empty() {
            let text = line[end..].trim();
            if !text.is_empty() {
                lines.extend(stamps.iter().map(|&ms| (ms, text.to_owned())));
            }
        } else if let Some(meta) = META.captures(line) {
            let value = meta[2].trim();
            match meta[1].to_ascii_lowercase().as_str() {
                "ti" => title = value.to_owned(),
                "ar" => artist = value.to_owned(),
                "al" => album = value.to_owned(),
                "offset" => offset = value.parse().unwrap_or(offset),
                _ => {}
            }
        } else {
            lines.push((0, line.to_owned()));
        }
    }
    lines.sort_by_key(|line| line.0);
    Some((lines, offset, title, artist, album))
}
