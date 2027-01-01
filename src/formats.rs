use std::fs::File;
use std::io::{BufReader, Read, Seek, SeekFrom};

fn be32(r: &mut impl Read) -> Option<u32> {
    let mut b = [0; 4];
    r.read_exact(&mut b).ok()?;
    Some(u32::from_be_bytes(b))
}

// Skip unrelated FLAC metadata. Leave unusual layouts to the general reader.
pub fn picture(path: &str) -> Option<Vec<u8>> {
    let mut r = BufReader::new(File::open(path).ok()?);
    if be32(&mut r)? != u32::from_be_bytes(*b"fLaC") {
        return None;
    }
    for _ in 0..128 {
        let h = be32(&mut r)?;
        let size = h & 0xffffff;
        if h >> 24 & 127 == 6 {
            let mut remaining = size.checked_sub(32)?;
            be32(&mut r)?;
            for _ in 0..2 {
                let n = be32(&mut r)?;
                remaining = remaining.checked_sub(n)?;
                r.seek_relative(n.into()).ok()?;
            }
            r.seek_relative(16).ok()?;
            if remaining == 0 || be32(&mut r)? != remaining {
                return None;
            }
            let mut data = vec![0; remaining as usize];
            r.read_exact(&mut data).ok()?;
            return Some(data);
        }
        if h >> 31 != 0 {
            return Some(Vec::new());
        }
        r.seek_relative(size.into()).ok()?;
    }
    None
}

// Match the reference ADTS size estimate using up to 100 complete frames.
fn adts(r: &mut BufReader<File>, rate: u64) -> Option<i64> {
    let mut bytes = 0u64;
    let mut samples = 0;
    let length = r.get_ref().metadata().ok()?.len();
    let mut frames = 0;
    for _ in 0..100 {
        let mut h = [0; 7];
        if r.read_exact(&mut h).is_err() || h[0] != 255 || h[1] & 0xf6 != 0xf0 {
            break;
        }
        let n = u64::from(u32::from_be_bytes(h[2..6].try_into().ok()?) >> 5 & 8191);
        if n < 7 || bytes + n > length {
            break;
        }
        samples += 1024 * (1 + u64::from(h[6] & 3));
        bytes += n;
        frames += 1;
        r.seek_relative(n as i64 - 7).ok()?;
    }
    (frames >= 3 && rate > 0)
        .then(|| (samples as f64 * (length - 1) as f64 / (bytes * rate) as f64 * 1000.) as i64)
}

pub fn duration(path: &str, ext: &str, rate: i64) -> Option<i64> {
    if !matches!(ext, "aac" | "mp3" | "wma") || rate <= 0 {
        return None;
    }
    let mut r = BufReader::new(File::open(path).ok()?);
    if ext == "aac" {
        return adts(&mut r, rate as u64);
    }
    if ext == "wma" {
        // ASF File Properties: play time in 100 ns units, preroll in ms.
        r.seek(SeekFrom::Start(30)).ok()?;
        let mut data = [0; 88];
        r.read_exact(&mut data).ok()?;
        if data[..16]
            != [
                0xa1, 0xdc, 0xab, 0x8c, 0x47, 0xa9, 0xcf, 0x11, 0x8e, 0xe4, 0, 0xc0, 0x0c, 0x20,
                0x53, 0x65,
            ]
        {
            return None;
        }
        let field = |i| u64::from_le_bytes(data[i..i + 8].try_into().unwrap()) as f64;
        return Some(((field(64) / 1e7 - field(80) / 1000.) * 1000.).max(0.) as i64);
    }
    let mut h = [0; 10];
    r.read_exact(&mut h).ok()?;
    let offset = if &h[..3] == b"ID3" {
        10 + h[6..]
            .iter()
            .fold(0u64, |n, b| n * 128 + u64::from(b & 127))
    } else {
        0
    };
    r.seek(SeekFrom::Start(offset)).ok()?;
    let header = be32(&mut r)?;
    if header & 0xfffe0000 != 0xfffa0000 {
        return None;
    }
    r.seek_relative(if header >> 6 & 3 == 3 { 17 } else { 32 })
        .ok()?;
    if be32(&mut r)? != u32::from_be_bytes(*b"Info") || be32(&mut r)? & 1 == 0 {
        return None;
    }
    let frames = be32(&mut r)?;
    (frames > 0).then(|| i64::from(frames) * 1152000 / rate)
}
