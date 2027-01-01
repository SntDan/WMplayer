//! Fall back to the installed playback engine for formats Lofty cannot read.
use crate::Track;
use std::{
    os::windows::process::CommandExt,
    process::{Command, Stdio},
};

pub fn fill(t: &mut Track) -> Option<()> {
    let exe = std::env::var_os("WMPLAYER_MPV").unwrap_or_else(|| "mpv.exe".into());
    let fields = [
        "=duration",
        "audio-params/samplerate",
        "metadata/by-key/title",
        "metadata/by-key/artist",
        "metadata/by-key/album",
        "metadata/by-key/track",
        "metadata/by-key/disc",
    ];
    let message = fields
        .iter()
        .map(|name| format!("${{{name}:}}"))
        .collect::<Vec<_>>()
        .join("||WM_TAG||");
    let mut child = Command::new(exe)
        .args([
            "--no-config",
            "--load-scripts=no",
            "--no-video",
            "--ao=null",
            "--length=0.01",
            "--sub-auto=no",
            "--media-controls=no",
            "--no-input-default-bindings",
            "--no-input-terminal",
        ])
        .arg(format!("--term-playing-msg=WM_INFO:{message}"))
        .arg("--")
        .arg(&t.path)
        .creation_flags(0x08000000)
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .spawn()
        .ok()?;
    for _ in 0..150 {
        if child.try_wait().ok()?.is_some() {
            break;
        }
        std::thread::sleep(std::time::Duration::from_millis(10));
    }
    if child.try_wait().ok()?.is_none() {
        let _ = child.kill();
        let _ = child.wait();
        return None;
    }
    let output = child.wait_with_output().ok()?;
    let text = String::from_utf8_lossy(&output.stdout);
    let mut parts = text
        .split_once("WM_INFO:")?
        .1
        .lines()
        .next()?
        .split("||WM_TAG||");
    t.duration_ms = (parts.next()?.parse::<f64>().unwrap_or_default() * 1000.) as i64;
    t.sample_rate = parts.next()?.parse().unwrap_or_default();
    let asf = std::path::Path::new(&t.path)
        .extension()
        .is_some_and(|s| s.eq_ignore_ascii_case("wma"));
    for (i, field) in [&mut t.title, &mut t.artist, &mut t.album]
        .into_iter()
        .enumerate()
    {
        let value = parts.next()?.trim();
        // mpv maps ASF Author to artist. The original reader only accepts Artist.
        if !value.is_empty() && !(asf && i == 1) {
            *field = value.to_owned();
        }
    }
    for field in [&mut t.track_number, &mut t.disc_number] {
        *field = parts.next()?.split('/').next()?.parse().unwrap_or_default();
    }
    Some(())
}
